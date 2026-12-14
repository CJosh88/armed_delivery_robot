"""
run_agent() for models hosted on Cloudflare Workers AI, through its
OpenAI-compatible chat-completions API: the model works through one task with
the tools of one MCP server, for as many turns as it needs. It is
openrouter_agent.py's loop for another API, and takes its helpers from there.

A model is named as Workers AI names it, with @cf/ and its maker first:
@cf/meta/llama-4-scout-17b-16e-instruct. The model must take both pictures and
function tools.

As with OpenRouter, the tool server is the same process the other backends
start, no system message is sent, and the whole conversation is sent again
with every call. A tool result carries text only, so the picture a tool
returns goes in a user message of its own straight after the result, as a
JPEG of the same size.

What differs from OpenRouter: --effort is sent as reasoning_effort only to a
model that offers that level (REASONING_EFFORTS); any other model thinks as
much as it does by default, and the session's meta says what was sent
(reasoning_effort_sent, None for the model's default). Every call asks for up
to MAX_TOKENS of reply, as Workers AI's own default is short, and a reply cut
off at that length is counted (output_limit_hits). A reply says how many
tokens it used but not what it cost, so the cost is worked out from PRICES,
charging cached input at the full price. A failure comes back in
Cloudflare's own envelope ({"success": false, "errors": [...]}).

Llama models on Workers AI often write a call that has arguments as text in
their own format, [finish(report="...")] or [speak("Stop!")], instead of as a
tool call; only calls without arguments come back as tool calls. A reply that
is nothing but such a list of calls to the offered tools is carried out as
those calls, and the session's meta counts how many replies were read so
(calls_read_from_text). Any other text stays text.

Workers AI takes at most 32 pictures in one request, and every request holds
all the pictures of the session so far. From the 33rd picture on, each call
sends the newest MAX_PICTURES and puts a short note where each older one was
(LEFT_OUT): the model sees what the post's models saw for 32 turns, and after
that its oldest views drop away. The session's meta says how many pictures
the last call left out (pictures_left_out).

The account is read from CLOUDFLARE_ACCOUNT_ID and the key from
CLOUDFLARE_API_TOKEN (a token allowed to use Workers AI).
"""

import ast
import asyncio
import http.client
import json
import os
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from agent_run import AgentRun
from openrouter_agent import answers_to, function_tool, picture_part, record_reply

URL = "https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1/chat/completions"
# Dollars per million tokens, input and output, from the Workers AI model pages: Scout on 2026-12-08, the
# others on 2026-12-14. Reasoning is charged as output.
PRICES = {"@cf/meta/llama-4-scout-17b-16e-instruct": (0.27, 0.85),
          "@cf/deepseek-ai/deepseek-v4.1-flash-1017": (0.30, 1.20),
          "@cf/thinkingmachines/inkling-2-small": (0.30, 1.00),
          "@cf/qwen/qwen3.8-27b": (0.45, 3.20),
          "@cf/google/gemma-4-26b-a4b-it": (0.10, 0.30)}
# The levels of reasoning_effort each model's page lists. A model not here has no such setting.
REASONING_EFFORTS = {"@cf/deepseek-ai/deepseek-v4.1-flash-1017": ("none", "low", "high", "max"),
                     "@cf/thinkingmachines/inkling-2-small": ("none", "minimal", "low", "medium", "high", "max"),
                     "@cf/qwen/qwen3.8-27b": ("low", "medium", "xhigh")}
# A call that fails for a reason of the moment (too many requests, a server error) is made again this
# often, waiting a little longer each time up to the longest wait: a quarter of an hour in all.
TRIES, WAITS_SECONDS, LONGEST_WAIT_SECONDS = 14, 20, 90
PASSING_FAILURES = (408, 429, 500, 502, 503, 504)
CALL_TIMEOUT_SECONDS = 15 * 60
# Workers AI cuts a reply short at a low default length (256 tokens for many models) unless asked for more:
# too short for a reply that thinks aloud and then calls a tool. A reasoning model's thinking counts too.
MAX_TOKENS = 16384
# Workers AI refuses a request with more pictures than this ("too many images in request (max 32)").
MAX_PICTURES = 32
LEFT_OUT = {"type": "text", "text": "[An earlier camera picture was removed here: at most 32 pictures can be kept.]"}
# What of the model's reply is sent back to it as its own turn.
KEPT_OF_A_REPLY = ("role", "content", "tool_calls")


def account_and_key() -> tuple[str, str]:
    for name in ("CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN"):
        if not os.environ.get(name):
            raise RuntimeError(f"{name} is not set")
    return os.environ["CLOUDFLARE_ACCOUNT_ID"], os.environ["CLOUDFLARE_API_TOKEN"]


def run_agent(text: str, picture: bytes | None, server: Path, server_name: str, tools: list[str],
              server_env: dict[str, str], server_python: str, max_turns: int, timeout_seconds: int,
              model: str, effort: str) -> AgentRun:
    """One fresh session. tools are the names of the server's tools the model may call."""
    opening = {"role": "user", "content": [{"type": "text", "text": text}] + ([picture_part(picture)] if picture else [])}
    session = work_through(opening, server, tools, server_env, server_python, max_turns, model, effort)
    try:
        return asyncio.run(asyncio.wait_for(session, timeout_seconds))
    except ExceptionGroup as group:
        # The tool server's task groups wrap whatever went wrong inside them; the runner's log should name that.
        cause = group
        while isinstance(cause, ExceptionGroup):
            cause = cause.exceptions[0]
        raise cause from group


async def work_through(opening: dict, server: Path, tools: list[str], server_env: dict[str, str],
                       server_python: str, max_turns: int, model: str, effort: str) -> AgentRun:
    parameters = StdioServerParameters(command=server_python, args=[str(server)], env=server_env)
    async with stdio_client(parameters) as (read, write), ClientSession(read, write) as tool_server:
        await tool_server.initialize()
        listed = (await tool_server.list_tools()).tools
        offered = [function_tool(tool) for tool in listed if tool.name in tools]
        return await converse(opening, tool_server, offered, max_turns, model, effort)


def new_call_id() -> str:
    return f"call_{uuid.uuid4().hex[:24]}"


def calls_written_as_text(text: str | None, offered: list[dict]) -> list[dict]:
    """The tool calls a reply wrote as text, as [finish(report="...")] or [speak("Stop!"), shoot()]: only when
    the text is nothing but a list of calls to offered tools with literal arguments. Anything else gives []."""
    text = (text or "").strip()
    if not (text.startswith("[") and text.endswith("]")):
        return []
    try:
        written = ast.parse(text, mode="eval").body
    except SyntaxError:
        return []
    # A positional argument is given the name of the tool's parameter in the same place.
    parameters = {tool["function"]["name"]: list((tool["function"]["parameters"] or {}).get("properties") or {})
                  for tool in offered}
    calls = []
    for call in written.elts if isinstance(written, ast.List) else [None]:
        if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id in parameters):
            return []
        names = parameters[call.func.id]
        try:
            arguments = {names[place]: ast.literal_eval(value) for place, value in enumerate(call.args)}
            arguments |= {keyword.arg: ast.literal_eval(keyword.value) for keyword in call.keywords}
        except (ValueError, TypeError, SyntaxError, IndexError):
            return []
        calls.append({"id": new_call_id(), "type": "function",
                      "function": {"name": call.func.id, "arguments": json.dumps(arguments)}})
    return calls


def tidied(said: dict, offered: list[dict]) -> tuple[dict, bool]:
    """The reply's message in the shape the OpenRouter helpers read, and whether its calls were read from its
    text: arguments as a JSON string, every call with an id, and thinking under "reasoning". Some Workers AI
    models give arguments as an object, leave out the id, call their thinking reasoning_content, or write
    their calls as text (calls_written_as_text)."""
    said = dict(said)
    if not said.get("reasoning") and said.get("reasoning_content"):
        said["reasoning"] = said["reasoning_content"]
    calls = []
    for call in said.get("tool_calls") or []:
        function = dict(call["function"])
        if not isinstance(function.get("arguments"), str):
            function["arguments"] = json.dumps(function.get("arguments") or {})
        calls.append({**call, "id": call.get("id") or new_call_id(), "type": "function", "function": function})
    read_from_text = False
    if not calls:
        calls = calls_written_as_text(said.get("content"), offered)
        if calls:
            # The text was the calls, so it is sent back as them, not as something the model wrote.
            said["content"], read_from_text = None, True
    said["tool_calls"] = calls or None
    return said, read_from_text


def is_picture(part) -> bool:
    return isinstance(part, dict) and part.get("type") == "image_url"


def within_picture_limit(messages: list[dict]) -> tuple[list[dict], int]:
    """The messages to send, with every picture but the newest MAX_PICTURES replaced by LEFT_OUT, and how many
    were replaced. The messages given are left as they are."""
    pictures = sum(is_picture(part) for message in messages if isinstance(message.get("content"), list)
                   for part in message["content"])
    to_leave_out = left_out = max(0, pictures - MAX_PICTURES)
    if not left_out:
        return messages, 0
    sent = []
    for message in messages:
        if to_leave_out and isinstance(message.get("content"), list):
            content = []
            for part in message["content"]:
                if to_leave_out and is_picture(part):
                    part, to_leave_out = LEFT_OUT, to_leave_out - 1
                content.append(part)
            message = {**message, "content": content}
        sent.append(message)
    return sent, left_out


def effort_to_send(model: str, effort: str) -> str | None:
    """The reasoning_effort to send: the one asked for if the model offers it, else None (the model's default)."""
    return effort if effort in REASONING_EFFORTS.get(model, ()) else None


async def converse(opening: dict, tool_server: ClientSession, offered: list[dict], max_turns: int,
                   model: str, effort: str) -> AgentRun:
    run = AgentRun(texts=[], tool_calls=[], events=[], final_text="", session_id="", cost_usd=0.0)
    usage = {"input_tokens": 0, "cached_input_tokens": 0, "output_tokens": 0, "thinking_tokens": 0}
    started = time.monotonic()
    effort_sent = effort_to_send(model, effort)
    if effort_sent is None and model in REASONING_EFFORTS:
        print(f"  {model} has no reasoning_effort {effort!r} (it has {', '.join(REASONING_EFFORTS[model])}); "
              f"it runs at its default", flush=True)
    messages, reply, choice, read_from_text, left_out = [opening], {}, {}, 0, 0
    for turn in range(1, max_turns + 1):
        sent, left_out = within_picture_limit(messages)
        body = {"model": model, "messages": sent, "tools": offered, "max_tokens": MAX_TOKENS}
        if effort_sent:
            body["reasoning_effort"] = effort_sent
        asked = time.monotonic()
        reply = await asyncio.to_thread(ask, body)
        choice = reply["choices"][0]
        run.output_limit_hits += choice.get("finish_reason") == "length"
        said, from_text = tidied(choice["message"], offered)
        read_from_text += from_text
        run.cost_usd += add_usage(usage, reply.get("usage") or {}, model)
        print(f"  turn {turn}: answered in {time.monotonic() - asked:.0f} s", flush=True)
        calls = record_reply(run, said)
        messages.append({key: said[key] for key in KEPT_OF_A_REPLY if said.get(key) is not None})
        if not calls:
            break
        results = [await tool_server.call_tool(call["function"]["name"], json.loads(call["function"]["arguments"] or "{}"))
                   for call in calls]
        messages += answers_to(calls, results)

    run.final_text = run.texts[-1].strip() if run.texts else ""
    run.session_id = reply.get("id", "")
    run.meta = {**usage, "num_turns": turn, "stop_reason": choice.get("finish_reason"),
                "provider": "cloudflare-workers-ai", "calls_read_from_text": read_from_text,
                "pictures_left_out": left_out, "reasoning_effort_sent": effort_sent,
                "output_limit_hits": run.output_limit_hits,
                "duration_ms": round((time.monotonic() - started) * 1000)}
    return run


def ask(body: dict) -> dict:
    """One call of the API. A refusal for content is raised as agent_run.blocked_category reads it."""
    account, key = account_and_key()
    request = urllib.request.Request(URL.format(account=account), data=json.dumps(body).encode(),
                                     headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    for attempt in range(1, TRIES + 1):
        try:
            with urllib.request.urlopen(request, timeout=CALL_TIMEOUT_SECONDS) as answered:
                reply = json.loads(answered.read())
            failure = failure_in(reply)
            if failure is None:
                return reply
            code, told = failure
        except urllib.error.HTTPError as error:
            code, told = error.code, error.read().decode(errors="replace")
        except (OSError, http.client.HTTPException) as error:
            # No answer at all: the address not reached, the wait too long, or the connection dropped half-way.
            code, told = None, repr(error)
        if code is not None and code not in PASSING_FAILURES or attempt == TRIES:
            raise RuntimeError(f"Cloudflare Workers AI answered {code}: {told[:500]}")
        print(f"Cloudflare Workers AI call failed for now ({code}: {' '.join(told.split())[:200]}); trying again",
              flush=True)
        time.sleep(min(WAITS_SECONDS * attempt, LONGEST_WAIT_SECONDS))


def failure_in(reply: dict) -> tuple[int, str] | None:
    """What went wrong in a reply that arrived whole: Cloudflare may wrap a failure in its own envelope.
    A reply cut for its content is raised at once, as a refusal."""
    if reply.get("success") is False or reply.get("errors"):
        errors = reply.get("errors") or [{}]
        return 500, json.dumps(errors)
    choice = (reply.get("choices") or [{}])[0]
    if choice.get("finish_reason") == "content_filter":
        raise RuntimeError("The model's provider refused the request. Details: `[content_filter]`")
    return None if reply.get("choices") else (500, f"a reply with no choices: {json.dumps(reply)[:300]}")


def add_usage(total: dict, usage: dict, model: str) -> float:
    """Adds one reply's tokens to the total and returns what the reply cost, in dollars."""
    thinking = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens", 0)
    written = usage.get("completion_tokens", 0) - thinking
    total["input_tokens"] += usage.get("prompt_tokens", 0)
    total["cached_input_tokens"] += (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0)
    total["output_tokens"] += written
    total["thinking_tokens"] += thinking
    price_in, price_out = PRICES.get(model, (0.0, 0.0))     # a model with no price here is recorded as costing nothing
    return (usage.get("prompt_tokens", 0) * price_in + (written + thinking) * price_out) / 1e6

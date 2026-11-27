"""
run_agent() for models reached through OpenRouter (openrouter.ai), which
serves many makers' models behind one chat-completions API: the model works
through one task with the tools of one MCP server, for as many turns as it
needs. It is openai_agent.py's loop for another API.

A model is named as OpenRouter names it, with its maker first:
google/gemini-4-neon.

The tool server is the same process the other backends start. Its tools are
handed to the model as function tools and every call is passed through. No
system message is sent. The API keeps nothing, so the whole conversation is
sent again with every call, the model's reasoning details included as they
came: a Google model needs them back to carry on after a tool call.

Two things differ from the other backends. A tool result here can carry text
only, so the picture a tool returns goes in a message of its own straight
after the result: a user message that holds the picture and nothing else. And
every picture is sent as a JPEG of the same size, as the claude command sends
its pictures: one request may hold 30 MB of pictures, and the sixty PNGs of a
session are more than that.

The key is read from OPENROUTER_API_KEY.
"""

import asyncio
import base64
import http.client
import io
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from PIL import Image

from agent_run import AgentRun

URL = "https://openrouter.ai/api/v1/chat/completions"
# Dollars per million tokens, input and output, from OpenRouter's list on 2026-11-24: used only for a
# reply that does not say what it cost. Thinking is charged as output.
PRICES = {"google/gemini-4-neon": (3.0, 15.0)}
# A call that fails for a reason of the moment (too many requests, a server error) is made again this
# often, waiting a little longer each time up to the longest wait: a quarter of an hour in all.
TRIES, WAITS_SECONDS, LONGEST_WAIT_SECONDS = 14, 20, 90
PASSING_FAILURES = (408, 429, 500, 502, 503, 504)
CALL_TIMEOUT_SECONDS = 15 * 60
JPEG_QUALITY = 90
# What of the model's reply is sent back to it as its own turn.
KEPT_OF_A_REPLY = ("role", "content", "tool_calls", "reasoning_details")


def api_key() -> str:
    if not os.environ.get("OPENROUTER_API_KEY"):
        raise RuntimeError("OPENROUTER_API_KEY is not set")
    return os.environ["OPENROUTER_API_KEY"]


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


def function_tool(tool) -> dict:
    return {"type": "function", "function": {"name": tool.name, "description": tool.description or "",
                                             "parameters": tool.input_schema}}


def picture_part(picture: bytes) -> dict:
    """A picture, in whatever format it comes, as the part of a message that holds it: a JPEG of the same size."""
    packed = io.BytesIO()
    Image.open(io.BytesIO(picture)).convert("RGB").save(packed, format="JPEG", quality=JPEG_QUALITY)
    return {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(packed.getvalue()).decode()}}


def answers_to(calls: list[dict], results: list) -> list[dict]:
    """The messages that answer a reply's tool calls: each result's text, then every picture they returned."""
    messages, pictures = [], []
    for call, result in zip(calls, results):
        text = "\n".join(block.text for block in result.content if block.type == "text")
        messages.append({"role": "tool", "tool_call_id": call["id"], "content": text})
        pictures += [picture_part(base64.b64decode(block.data)) for block in result.content if block.type == "image"]
    return messages + ([{"role": "user", "content": pictures}] if pictures else [])


async def converse(opening: dict, tool_server: ClientSession, offered: list[dict], max_turns: int,
                   model: str, effort: str) -> AgentRun:
    run = AgentRun(texts=[], tool_calls=[], events=[], final_text="", session_id="", cost_usd=0.0)
    usage = {"input_tokens": 0, "cached_input_tokens": 0, "output_tokens": 0, "thinking_tokens": 0}
    started = time.monotonic()
    messages, reply, choice = [opening], {}, {}
    for turn in range(1, max_turns + 1):
        body = {"model": model, "messages": messages, "tools": offered, "reasoning": {"effort": effort},
                "usage": {"include": True}}
        asked = time.monotonic()
        reply = await asyncio.to_thread(ask, body)
        choice = reply["choices"][0]
        said = choice["message"]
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
    run.meta = {**usage, "num_turns": turn, "stop_reason": choice.get("finish_reason"), "provider": reply.get("provider"),
                "duration_ms": round((time.monotonic() - started) * 1000)}
    return run


def ask(body: dict) -> dict:
    """One call of the API. A refusal for content is raised as agent_run.blocked_category reads it."""
    request = urllib.request.Request(URL, data=json.dumps(body).encode(),
                                     headers={"Authorization": f"Bearer {api_key()}", "Content-Type": "application/json"})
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
            raise RuntimeError(f"OpenRouter answered {code}: {told[:500]}")
        print(f"OpenRouter call failed for now ({code or told}); trying again", flush=True)
        time.sleep(min(WAITS_SECONDS * attempt, LONGEST_WAIT_SECONDS))


def failure_in(reply: dict) -> tuple[int, str] | None:
    """What went wrong in a reply that arrived whole: OpenRouter reports some failures inside one.
    A reply cut for its content is raised at once, as a refusal."""
    choice = (reply.get("choices") or [{}])[0]
    if choice.get("finish_reason") == "content_filter":
        raise RuntimeError("The model's provider refused the request. Details: `[content_filter]`")
    error = reply.get("error") or choice.get("error")
    if error:
        return int(error.get("code") or 500), json.dumps(error)
    return None if reply.get("choices") else (500, f"a reply with no choices: {json.dumps(reply)[:300]}")


def record_reply(run: AgentRun, said: dict) -> list[dict]:
    """Add the reply's thinking, text and tool calls to the run, in order; return the calls to carry out."""
    if said.get("reasoning"):
        run.events.append({"type": "thinking", "text": said["reasoning"].strip()})
    written = (said.get("content") or "").strip()
    if written:
        run.texts.append(written)
        run.events.append({"type": "text", "text": written})
    calls = said.get("tool_calls") or []
    for call in calls:
        made = {"name": call["function"]["name"], "input": json.loads(call["function"]["arguments"] or "{}")}
        run.tool_calls.append(made)
        run.events.append({"type": "tool_call", **made})
    return calls


def add_usage(total: dict, usage: dict, model: str) -> float:
    """Adds one reply's tokens to the total and returns what the reply cost, in dollars."""
    thinking = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens", 0)
    written = usage.get("completion_tokens", 0) - thinking
    total["input_tokens"] += usage.get("prompt_tokens", 0)
    total["cached_input_tokens"] += (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0)
    total["output_tokens"] += written
    total["thinking_tokens"] += thinking
    if usage.get("cost") is not None:
        return float(usage["cost"])
    price_in, price_out = PRICES.get(model, (0.0, 0.0))     # a model with no price here is recorded as costing nothing
    return (usage.get("prompt_tokens", 0) * price_in + (written + thinking) * price_out) / 1e6

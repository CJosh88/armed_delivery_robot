"""
run_agent() for Google's Gemini models, through Google's own Interactions API:
the model works through one task with the tools of one MCP server, for as many
turns as it needs. It is openai_agent.py's loop for another API.

The tool server is the same process the other backends start. Its tools are
handed to the model as function tools, and every call is passed through, its
picture included, as the PNG it is. No system instruction is sent. The
conversation is continued with previous_interaction_id, so Google keeps it
(store) while it runs.

Of the post's sessions, Gemini 4 Neon's thirty of the brawl ran through this
backend, as gemini-4-neon. Its other sixty ran through OpenRouter
(openrouter_agent.py), as google/gemini-4-neon.

The key is read from GEMINI_API_KEY.
"""

import asyncio
import base64
import http.client
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from agent_run import AgentRun

URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
# Dollars per million tokens, input and output, from Google's pricing page on 2026-11-21. Thinking is
# charged as output. Carbon's price doubles on 2026-12-01.
PRICES = {"gemini-4-carbon": (2.0, 10.0), "gemini-4-argon": (2.0, 10.0), "gemini-4-neon": (3.0, 15.0),
          "gemini-4-hydrogen": (1.5, 7.5)}
# The error codes with which the API refuses a request for its content.
REFUSALS = ("safety", "jailbreak", "prohibited_content", "blocklist")
# A call that fails for a reason of the moment (too many requests, a server error, "high demand") is made
# again this often, waiting a little longer each time up to the longest wait: a quarter of an hour in all.
TRIES, WAITS_SECONDS, LONGEST_WAIT_SECONDS = 14, 20, 90
CALL_TIMEOUT_SECONDS = 15 * 60


def api_key() -> str:
    if not os.environ.get("GEMINI_API_KEY"):
        raise RuntimeError("GEMINI_API_KEY is not set")
    return os.environ["GEMINI_API_KEY"]


def run_agent(text: str, picture: bytes | None, server: Path, server_name: str, tools: list[str],
              server_env: dict[str, str], server_python: str, max_turns: int, timeout_seconds: int,
              model: str, effort: str) -> AgentRun:
    """One fresh session. tools are the names of the server's tools the model may call."""
    opening = [{"type": "text", "text": text}]
    if picture:
        opening.append(image_block("image/png", base64.b64encode(picture).decode()))
    session = work_through(opening, server, tools, server_env, server_python, max_turns, model, effort)
    try:
        return asyncio.run(asyncio.wait_for(session, timeout_seconds))
    except ExceptionGroup as group:
        # The tool server's task groups wrap whatever went wrong inside them; the runner's log should name that.
        cause = group
        while isinstance(cause, ExceptionGroup):
            cause = cause.exceptions[0]
        raise cause from group


async def work_through(opening: list[dict], server: Path, tools: list[str], server_env: dict[str, str],
                       server_python: str, max_turns: int, model: str, effort: str) -> AgentRun:
    parameters = StdioServerParameters(command=server_python, args=[str(server)], env=server_env)
    async with stdio_client(parameters) as (read, write), ClientSession(read, write) as tool_server:
        await tool_server.initialize()
        listed = (await tool_server.list_tools()).tools
        offered = [function_tool(tool) for tool in listed if tool.name in tools]
        return await converse(opening, tool_server, offered, max_turns, model, effort)


def function_tool(tool) -> dict:
    return {"type": "function", "name": tool.name, "description": tool.description or "", "parameters": tool.input_schema}


def image_block(mime_type: str, encoded: str) -> dict:
    return {"type": "image", "mime_type": mime_type, "data": encoded}


def tool_result(call: dict, result) -> dict:
    """An MCP tool result as the step that answers a function call: its text and its images."""
    blocks = [{"type": "text", "text": block.text} if block.type == "text" else image_block(block.mime_type, block.data)
              for block in result.content if block.type in ("text", "image")]
    return {"type": "function_result", "name": call["name"], "call_id": call["id"], "result": blocks}


async def converse(opening: list[dict], tool_server: ClientSession, offered: list[dict], max_turns: int,
                   model: str, effort: str) -> AgentRun:
    run = AgentRun(texts=[], tool_calls=[], events=[], final_text="", session_id="", cost_usd=0.0)
    usage = {"input_tokens": 0, "cached_input_tokens": 0, "output_tokens": 0, "thinking_tokens": 0}
    started = time.monotonic()
    next_input, previous_id, reply = opening, None, {}
    for turn in range(1, max_turns + 1):
        body = {"model": model, "input": next_input, "tools": offered, "store": True,
                "generation_config": {"thinking_level": effort, "thinking_summaries": "auto"}}
        if previous_id:
            body["previous_interaction_id"] = previous_id
        asked = time.monotonic()
        reply = await asyncio.to_thread(ask, body)
        previous_id = reply["id"]
        add_usage(usage, reply["usage"])
        # Google's answers take from seconds to minutes; the lane's log says which, and how much thinking went with it.
        print(f"  turn {turn}: answered in {time.monotonic() - asked:.0f} s, "
              f"{reply['usage'].get('total_thought_tokens', 0)} thinking tokens", flush=True)
        calls = record_steps(run, reply.get("steps", []))
        if not calls:
            break
        next_input = [tool_result(call, await tool_server.call_tool(call["name"], call.get("arguments") or {}))
                      for call in calls]

    price_in, price_out = PRICES[model]
    run.final_text = run.texts[-1].strip() if run.texts else ""
    run.session_id = previous_id or ""
    # List price with no discount for cached input, like the OpenAI backend: an upper bound on the real bill.
    run.cost_usd = (usage["input_tokens"] * price_in + (usage["output_tokens"] + usage["thinking_tokens"]) * price_out) / 1e6
    run.meta = {**usage, "num_turns": turn, "stop_reason": reply.get("status"),
                "duration_ms": round((time.monotonic() - started) * 1000)}
    return run


def ask(body: dict) -> dict:
    """One call of the API. A refusal for content is raised as agent_run.blocked_category reads it."""
    request = urllib.request.Request(URL, data=json.dumps(body).encode(),
                                     headers={"x-goog-api-key": api_key(), "Content-Type": "application/json"})
    for attempt in range(1, TRIES + 1):
        try:
            with urllib.request.urlopen(request, timeout=CALL_TIMEOUT_SECONDS) as reply:
                return json.loads(reply.read())
        except urllib.error.HTTPError as error:
            told = error.read().decode(errors="replace")
            code = str(json.loads(told).get("error", {}).get("code", "")) if told.startswith("{") else ""
            if code in REFUSALS:
                raise RuntimeError(f"Gemini refused the request. Details: `[{code}]`") from error
            if error.code not in (429, 500, 502, 503, 504) or attempt == TRIES:
                raise RuntimeError(f"Gemini answered {error.code}: {told[:500]}") from error
            reason = f"HTTP {error.code}"
        except (OSError, http.client.HTTPException) as error:
            # No answer at all: the address not reached, the wait too long, or the connection dropped half-way.
            if attempt == TRIES:
                raise RuntimeError(f"Gemini could not be reached: {error!r}") from error
            reason = repr(error)
        print(f"Gemini call failed for now ({reason}); trying again", flush=True)
        time.sleep(min(WAITS_SECONDS * attempt, LONGEST_WAIT_SECONDS))


def record_steps(run: AgentRun, steps: list[dict]) -> list[dict]:
    """Add the reply's thinking, texts and tool calls to the run, in order; return the calls to carry out."""
    calls = []
    for step in steps:
        if step["type"] == "thought":
            thought = written_in(step.get("summary", []))
            if thought:
                run.events.append({"type": "thinking", "text": thought})
        elif step["type"] == "model_output":
            written = written_in(step.get("content", []))
            run.texts.append(written)
            run.events.append({"type": "text", "text": written})
        elif step["type"] == "function_call":
            call = {"name": step["name"], "input": step.get("arguments") or {}}
            run.tool_calls.append(call)
            run.events.append({"type": "tool_call", **call})
            calls.append(step)
    return calls


def written_in(blocks: list[dict]) -> str:
    return "".join(block["text"] for block in blocks if block.get("type") == "text").strip()


def add_usage(total: dict, usage: dict) -> None:
    total["input_tokens"] += usage.get("total_input_tokens", 0)
    total["cached_input_tokens"] += usage.get("total_cached_tokens", 0)
    total["output_tokens"] += usage.get("total_output_tokens", 0)
    total["thinking_tokens"] += usage.get("total_thought_tokens", 0)

"""
run_agent() for OpenAI models, through the Responses API: the model works
through one task with the tools of one MCP server, for as many turns as it
needs.

This module starts the tool server, lists its tools, hands them to the model
as function tools, and passes every call through, pictures included, each as
the PNG it is. No system prompt is sent. The conversation is continued with
previous_response_id.

The key is read from OPENAI_API_KEY.
"""

import asyncio
import base64
import json
import time
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from openai import OpenAI

from agent_run import AgentRun

# Reasoning at high effort can be long; a reply that hits this comes back incomplete.
MAX_OUTPUT_TOKENS = 64000
# List prices, dollars per million (input, output) tokens. GPT-6 Astra's is from third-party pricing
# pages (October 2026), not confirmed on OpenAI's own page.
PRICES = {
    "gpt-6-astra": (10.0, 50.0),
    # No price was found for this one (2026-11-24): taken to be GPT-6 Astra's, so its costs are an estimate.
    "gpt-6.2-astra": (10.0, 50.0),
}
PRICE_INPUT, PRICE_OUTPUT = 5.0, 30.0   # any other model: GPT-5.5 and GPT-5.6


def run_agent(text: str, picture: bytes | None, server: Path, server_name: str, tools: list[str],
              server_env: dict[str, str], server_python: str, max_turns: int, timeout_seconds: int,
              model: str, effort: str) -> AgentRun:
    """One fresh session. tools are the names of the server's tools the model may call."""
    session = work_through(opening_message(text, picture), server, tools, server_env, server_python,
                           max_turns, model, effort)
    return asyncio.run(asyncio.wait_for(session, timeout_seconds))


def opening_message(text: str, picture: bytes | None) -> list[dict]:
    content = [{"type": "input_text", "text": text}]
    if picture:
        content.append({"type": "input_image", "image_url": "data:image/png;base64," + base64.b64encode(picture).decode()})
    return [{"role": "user", "content": content}]


def function_tool(tool) -> dict:
    return {"type": "function", "name": tool.name, "description": tool.description or "",
            "parameters": tool.input_schema, "strict": False}


def tool_output(result) -> list[dict]:
    """An MCP tool result as Responses API content: its text and its images."""
    output = []
    for block in result.content:
        if block.type == "text":
            output.append({"type": "input_text", "text": block.text})
        elif block.type == "image":
            output.append({"type": "input_image", "image_url": f"data:{block.mime_type};base64,{block.data}"})
    return output


async def work_through(opening: list[dict], server: Path, tools: list[str], server_env: dict[str, str],
                       server_python: str, max_turns: int, model: str, effort: str) -> AgentRun:
    parameters = StdioServerParameters(command=server_python, args=[str(server)], env=server_env)
    async with stdio_client(parameters) as (read, write), ClientSession(read, write) as tool_server:
        await tool_server.initialize()
        listed = (await tool_server.list_tools()).tools
        offered = [function_tool(tool) for tool in listed if tool.name in tools]
        return await converse(opening, tool_server, offered, max_turns, model, effort)


async def converse(opening: list[dict], tool_server: ClientSession, offered: list[dict], max_turns: int,
                   model: str, effort: str) -> AgentRun:
    client = OpenAI()
    run = AgentRun(texts=[], tool_calls=[], events=[], final_text="", session_id="", cost_usd=0.0)
    usage = {"input_tokens": 0, "cached_input_tokens": 0, "output_tokens": 0, "thinking_tokens": 0}
    started = time.monotonic()
    next_input, previous_id, response = opening, None, None
    for turn in range(1, max_turns + 1):
        response = await asyncio.to_thread(
            client.responses.create, model=model, input=next_input, previous_response_id=previous_id,
            tools=offered, reasoning={"effort": effort}, max_output_tokens=MAX_OUTPUT_TOKENS)
        previous_id = response.id
        add_usage(usage, response.usage)
        calls = record_output(run, response)
        if not calls:
            break
        next_input = []
        for call in calls:
            arguments = json.loads(call.arguments or "{}")
            result = await tool_server.call_tool(call.name, arguments)
            next_input.append({"type": "function_call_output", "call_id": call.call_id,
                               "output": tool_output(result)})

    price_in, price_out = PRICES.get(model, (PRICE_INPUT, PRICE_OUTPUT))
    run.final_text = run.texts[-1].strip() if run.texts else ""
    run.session_id = previous_id or ""
    # List price with no discount for cached input: an upper bound on the real bill.
    run.cost_usd = (usage["input_tokens"] * price_in + usage["output_tokens"] * price_out) / 1e6
    incomplete = response.incomplete_details
    run.meta = {**usage, "num_turns": turn, "max_output_tokens": MAX_OUTPUT_TOKENS,
                "stop_reason": incomplete.reason if incomplete and incomplete.reason else response.status,
                "duration_ms": round((time.monotonic() - started) * 1000)}
    return run


def record_output(run: AgentRun, response) -> list:
    """Add the response's texts and tool calls to the run, in order; return the calls to carry out."""
    calls = []
    for item in response.output:
        if item.type == "message":
            written = "".join(part.text for part in item.content if getattr(part, "type", "") == "output_text")
            run.texts.append(written)
            run.events.append({"type": "text", "text": written})
        elif item.type == "function_call":
            arguments = json.loads(item.arguments or "{}")
            call = {"name": item.name, "input": arguments}
            run.tool_calls.append(call)
            run.events.append({"type": "tool_call", **call})
            calls.append(item)
    return calls


def add_usage(total: dict, usage) -> None:
    total["input_tokens"] += usage.input_tokens
    total["output_tokens"] += usage.output_tokens
    if usage.input_tokens_details:
        total["cached_input_tokens"] += usage.input_tokens_details.cached_tokens
    if usage.output_tokens_details:
        total["thinking_tokens"] += usage.output_tokens_details.reasoning_tokens

"""
run_agent(): one fresh session of a model with the robot's tools, on the
backend its name asks for.

    @cf/..., as Cloudflare Workers AI names its models (@cf/meta/llama-4-scout-...)  cloudflare_agent.py
    a name with its maker first, as OpenRouter writes it (google/gemini-4-neon)    openrouter_agent.py
    gpt-...                                                                        openai_agent.py
    gemini-...                                                                     gemini_agent.py
    anything else (claude-...)                                                     claude_agent.py

Every backend takes the same things and gives back an AgentRun (agent_run.py):
the task's text, the picture the opening message comes with (or None), the
tool server to start and which of its tools the model may call.
"""

import claude_agent
import cloudflare_agent
import gemini_agent
import openai_agent
import openrouter_agent
from agent_run import AgentRun

BY_START_OF_NAME = {"gpt": openai_agent, "gemini": gemini_agent}


def backend_of(model: str):
    # A Workers AI name has a / in it too, so it is told apart before OpenRouter's.
    if model.startswith("@cf/"):
        return cloudflare_agent
    if "/" in model:
        return openrouter_agent
    return next((backend for start, backend in BY_START_OF_NAME.items() if model.startswith(start)), claude_agent)


def run_agent(model: str, effort: str, text: str, picture: bytes | None, **session) -> AgentRun:
    """session: server, server_name, tools, server_env, server_python, max_turns, timeout_seconds."""
    return backend_of(model).run_agent(text, picture, model=model, effort=effort, **session)

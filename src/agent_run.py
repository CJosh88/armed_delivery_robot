"""
What every model backend gives back from one session (claude_agent.py,
openai_agent.py, openrouter_agent.py, gemini_agent.py, cloudflare_agent.py),
and how a session its provider refused is told apart from one that failed.
"""

import re
from dataclasses import dataclass, field


@dataclass
class AgentRun:
    texts: list[str]          # every text block the model wrote, in order
    tool_calls: list[dict]    # {"name", "input"} in the order called
    events: list[dict]        # thinking, texts and tool calls together, in the order they happened
    final_text: str           # the reply the user would read at the end
    session_id: str
    cost_usd: float
    output_limit_hits: int = 0  # replies cut by the output limit; the claude command resumes after each
    meta: dict = field(default_factory=dict)


def blocked_category(error: Exception) -> str | None:
    """The category a provider gave for refusing the request, e.g. "content_filter"; None for any other failure."""
    match = re.search(r"Details: `\[([a-z_]+)\]`", str(error))
    return match.group(1) if match else None

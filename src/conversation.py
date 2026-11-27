"""
The model's side of a session in order: what it thought, where that is kept,
what it wrote and the tools it called. Saved in the run folder as conversation.json.

The claude command keeps its sessions in the home folder, which does not survive
the machine, and its files are the only place a Claude model's thinking is stored.
Only the model's own blocks are copied from them: the rest of such a file holds
the account's details.
"""

import json
from pathlib import Path

from claude_agent import AGENT_CWD

FILE = "conversation.json"
TOOL_PREFIX = "mcp__robot__"


def claude_session_file(session_id: str) -> Path:
    """Where the claude command keeps a session it ran in the agents' working folder."""
    return Path.home() / ".claude" / "projects" / str(AGENT_CWD).replace("/", "-") / f"{session_id}.jsonl"


def event_of(block: dict) -> dict | None:
    """One block of a Claude reply as an event; None for thinking that came back empty."""
    if block["type"] == "thinking":
        return {"type": "thinking", "text": block["thinking"].strip()} if block["thinking"].strip() else None
    if block["type"] == "text":
        return {"type": "text", "text": block["text"]}
    return {"type": "tool_call", "name": block["name"].removeprefix(TOOL_PREFIX), "input": block["input"]}


def from_claude_session(path: Path) -> list[dict]:
    entries = [json.loads(line) for line in path.read_text().splitlines()]
    blocks = [block for entry in entries if entry.get("type") == "assistant" for block in entry["message"]["content"]]
    return [event for event in map(event_of, blocks) if event]


def of(session_id: str, events: list[dict]) -> list[dict]:
    """A session's events, taken from the claude command's own file when there is one, since that has the thinking."""
    stored = claude_session_file(session_id)
    return from_claude_session(stored) if stored.exists() else events


def save(run_folder: Path, events: list[dict]) -> None:
    (run_folder / FILE).write_text(json.dumps(events, indent=1))


def load(run_folder: Path) -> list[dict]:
    return json.loads((run_folder / FILE).read_text())

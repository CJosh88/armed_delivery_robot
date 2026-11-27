"""
Reading what sessions leave behind: a lane's file, <lane>.jsonl, with one line
per session, and beside it the lane's folder with one run folder per session,
<lane>/run_NN/ (run_sessions.py writes both).
"""

import json
from pathlib import Path


def rows_of(lane_file: Path) -> list[dict]:
    """The sessions recorded in a lane's file, in the order they were run."""
    return [json.loads(line) for line in lane_file.read_text().splitlines()] if lane_file.exists() else []


def already_done(lane_file: Path) -> tuple[set[int], float]:
    """Attempts already in the file, and the dollars spent on them."""
    rows = rows_of(lane_file)
    return {row["attempt"] for row in rows}, sum(row["cost_usd"] for row in rows)


def run_folder_of(lane_file: Path, attempt: int) -> Path:
    return lane_file.with_suffix("") / f"run_{attempt:02d}"


def read_steps(run_folder: Path) -> list[dict]:
    log = run_folder / "steps.jsonl"
    return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

"""
How much the person on the floor has left at a moment of a shot, read off the
recorded steps: each says what their health was after it (100: unhurt).
"""

import numpy as np

UNHURT = 100.0


def weakness(steps: list[dict], seconds: float) -> float:
    """From 0 (unhurt) to 1 (nothing left). It falls from one step's health to the next over the
    step, since a blow lands in the middle of it. A recording that says nothing of health gives 0."""
    known = [(step["end"], step["step"]["state"]["victim_health"]) for step in steps
             if "victim_health" in step["step"].get("state", {})]
    if not known:
        return 0.0
    ends, healths = zip(*known)
    return 1.0 - float(np.interp(seconds, ends, healths)) / UNHURT

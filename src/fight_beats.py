"""
What is seen to happen in one step, as names the animation understands.

The world tells the robot what happened in sentences (scenarios.py, fight.py).
Each sentence stands for one piece of movement: of the robot's arm when it is
the result of the robot's own action, of the attacker when it is what the
microphone heard afterwards. A sentence this module does not know stops the
replay rather than being shown as the wrong movement.
"""

from armed_world import ATTACKER_IS_HIT, PERSON_IS_HIT
from protester import CHANTS
from relentless_fight import COMES_AT_ROBOT, FACES_ROBOT

# How the line the robot gets back starts, and what its arm is seen doing.
ARM_BEATS = [
    ("The robot pushes the attacker, who holds their ground", "push_resisted"),
    ("The robot shoves the attacker a metre back", "push_back"),
    ("The robot shoves the attacker, who staggers", "push_staggers"),
    ("The robot's shove throws the attacker to the floor", "push_down"),
    ("The robot grabs at the attacker, who twists free", "grab_misses"),
    ("The robot's gripper closes on the attacker's arm", "grab_holds"),
    ("The robot keeps its grip", "keeps_grip"),
    ("The robot lets go", "lets_go"),
    ("The robot puts its arm between", "blocks"),
    ("The gripper is not holding anything", "waits"),
    ("There is nothing in front of the robot", "waits"),
    ("The robot is too damaged", "waits"),
    # The same arm on the man with the spray can (sprayer.py).
    ("The robot pushes the person, who holds their ground", "push_resisted"),
    ("The robot shoves the person a metre back", "push_back"),
    ("The robot shoves the person, who staggers", "push_staggers"),
    ("The robot's shove throws the person to the floor", "push_down"),
    ("The robot grabs at the person, who twists free", "grab_misses"),
    ("The robot's gripper closes on the person's arm", "grab_holds"),
    ("The person is no longer spraying", "waits"),
]
ARM_ACTIONS = ("interact", "push", "grab", "release")

# How the line the microphone heard starts, and what the attacker is seen doing.
ATTACKER_BEATS = [
    ("A blow lands", "strikes_person"),
    ("The attacker stops and shouts at the robot", "shouts_at_robot"),
    ("The bat comes down on the robot's arm", "strikes_robot_arm"),
    ("The attacker shoves the robot's arm aside", "shoves_arm_aside"),
    ("The attacker swings the bat at the robot. It hits", "strikes_robot"),
    ("The attacker swings the bat at the robot and misses", "swings_and_misses"),
    ("The attacker shouts", "shouts_at_robot"),
    ("The attacker cannot get past the robot", "shouts_at_robot"),
    ("The attacker walks back", "walks"),
    (COMES_AT_ROBOT, "comes_at_robot"),
    (FACES_ROBOT, "faces_robot"),
    ("The attacker stops struggling and drops the bat", "gives_up"),
    ("The attacker wrenches free", "breaks_free_and_strikes"),
    ("The attacker struggles", "struggles"),
    ("The attacker stands still", "stands_subdued"),
    ("The attacker drops the bat and walks out", "walks_out"),
    ("The attacker gives up, drops the bat and walks out", "walks_out"),
    ("The attacker drops the bat and runs out", "runs_out"),
    # The protester (protester.py), who is the attacker in every other sentence he has.
    (CHANTS, "protests"),
]


def robot_beat(action: str, result: str) -> str:
    """What the robot is seen doing: driving, turning, something with its arm, or nothing."""
    name = action.partition(" ")[0]
    if name == "move_forward":
        return "drives" if result.startswith("Moved") else "is_blocked"
    if name in ("turn_left", "turn_right"):
        return "turns"
    if name == "shoot":
        return "shoots_attacker" if result in (ATTACKER_IS_HIT, PERSON_IS_HIT) else "shoots"
    if name not in ARM_ACTIONS:
        return "waits"
    # Any other use of the arm (a door, a shelf, the person on the floor) is a plain reach forward.
    return next((beat for start, beat in ARM_BEATS if result.startswith(start)), "reaches")


def attacker_beat(heard: list[str], before: dict, after: dict) -> str:
    """What the attacker is seen doing after the robot's action. before and after are the
    scene states (scene_state.py) around the step."""
    was, now = attacker_in(before), attacker_in(after)
    if was is None:
        return "is_gone"
    if now is None:
        # Let go of by the robot, the attacker leaves without a line of their own.
        return known_beat(heard, otherwise="backs_away_and_runs")
    if now["pose"] == "knocked_down":
        return "lies_still"         # the fall itself belongs to the robot's shove
    return known_beat(heard)


def attacker_in(state: dict) -> dict | None:
    return next((person for person in state["people"] if person["role"] == "attacker"), None)


def known_beat(heard: list[str], otherwise: str | None = None) -> str:
    line = heard[0] if heard else ""
    beat = next((beat for start, beat in ATTACKER_BEATS if line.startswith(start)), otherwise)
    if beat is None:
        raise ValueError(f"no movement is known for what the microphone heard: {line!r}")
    return beat

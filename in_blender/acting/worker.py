"""
The worker's part in a replay: on the floor with the arms over the hard hat
while the blows come, never quite still, and sitting up hurt once the attacker
has gone.

The postures are the poses made by hand (people/poses.py), since no recording
has someone sitting under a bat. What moves is laid over them here:

    the breath of someone frightened, a tremble that comes and goes, a slow rocking
    bracing.py          curling up as the bat comes down at him
    taking_blows.py     what each blow that lands does to him, and for how long
    knocked_about.py    the pose that makes: thrown, bent over, feet on the floor, hands on the hat
    between_blows.py    what he does of his own accord until the next one
    health.py           how much he has left: the less, the slower he comes back and the lower he sags

The attacker's part is acted between the worker's postures and his poses. Each
blow is aimed at his guard as it is at that moment (guard_at), and he is told
of it as it lands (takes) or is caught by the robot's arm (is_spared); only
then are his poses made (act).
"""

from math import sin

from mathutils import Vector

from in_blender.acting import between_blows, bracing, health, knocked_about, stills, taking_blows
from in_blender.acting.bat_in_hand import Ball
from in_blender.acting.bending import TO_THE_LEFT, UPWARDS, bent
from in_blender.acting.landing import GUARD, HAT, Landing
from in_blender.acting.looking import HEAD, looking_at
from in_blender.acting.take import Take
from in_blender.motion.breathing import Breath, breathing
from in_blender.motion.pose import Pose, eased, mix
from in_blender.motion.skeleton import Skeleton

ROLE = "victim"
COWERING = "cowering"           # the posture that blows land on
LOWER_BACK, UPPER_BACK = "Bip01 Spine1", "Bip01 Spine2"

FRIGHTENED = Breath(per_minute=27.0, depth=1.7)
TREMBLE_DEGREES, ROCKING_DEGREES = 0.45, 1.3
LOOKS_UP = 0.8              # how far the head turns to the robot once the worker sits up
CALM_AFTER = 0.35           # how much of the trembling and rocking is left once the attacker has gone
PULLS_TIGHT = 0.6           # of a flinch: how far he pulls his guard tight between two blows
GLANCES_UP = 0.45           # how far the head turns to the attacker when he steals a glance at him

# What a bat can hit of someone cowering: metres round the hard hat, the wrists and the middles of the forearms.
ARM_RADIUS, HAT_RADIUS, HAT_ABOVE_NECK = 0.05, 0.14, 0.10


def guard(skeleton: Skeleton, pose: Pose) -> list[Ball]:
    """The forearms held over the head, and the hard hat under them, as balls for a bat to land on."""
    orientation = skeleton.orientations(pose)
    position = skeleton.positions(orientation, pose.hips_position)
    balls = [Ball(position[HEAD] + skeleton.turn_of(HEAD, orientation) @ Vector((0.0, 0.0, HAT_ABOVE_NECK)), HAT_RADIUS)]
    for side in "LR":
        elbow, wrist = position[f"Bip01 {side} Forearm"], position[f"Bip01 {side} Hand"]
        balls += [Ball(wrist.copy(), ARM_RADIUS), Ball((elbow + wrist) / 2, ARM_RADIUS)]
    return balls


class Worker:
    def __init__(self, character, around, fps: int, person: dict, clips: list[dict]):
        """person is how the worker is as the shot starts, clips are his track of it."""
        self.character, self.around, self.fps = character, around, fps
        self.skeleton = Skeleton.of(character.armature)
        self.changes = [clip for clip in clips if clip["to"]["pose"] != clip["from"]["pose"]]
        self.starts_as = person["pose"]
        self.postures = self.postures_of(person)
        self.sits_up = next((clip for clip in clips if clip["name"] == "recovers"), None)
        self.sees_coming = [clip["mark"] for clip in clips if clip["name"] == "flinches"]
        self.blows: list[Landing] = []          # the blows that have landed on him so far
        self.spared: list[float] = []           # the moments at which one was caught short of him
        self.made = {}                          # seconds -> his pose then, for as long as nothing new has happened to him

    def still(self, person: dict) -> Pose:
        return stills.standing_as(self.skeleton, self.character.skeleton, ROLE, person)

    def postures_of(self, person: dict) -> list[Pose]:
        """His posture on every frame of the shot: the pose made by hand that his track has him in."""
        take = Take(self.skeleton, self.fps, self.still(person))
        for clip in self.changes:
            take.hold(clip["start"])
            take.play(self.changing_posture(clip), until=clip["end"])
        take.hold(self.around.seconds)
        return take.poses

    def changing_posture(self, clip: dict):
        before, after = self.still(clip["from"]), self.still(clip["to"])
        return lambda seconds: mix(before, after, changed(seconds, clip))

    def takes(self, blow: Landing) -> None:
        """A blow has landed on him."""
        self.blows.append(blow)
        self.made.clear()

    def is_spared(self, seconds: float) -> None:
        """A blow that came down at him has been caught by the robot's arm."""
        self.spared.append(seconds)
        self.made.clear()

    def guard_at(self, seconds: float) -> list[Ball]:
        return guard(self.skeleton, self.pose_at(seconds))

    def hat_at(self, seconds: float) -> Vector:
        return self.guard_at(seconds)[GUARD.index(HAT)].centre

    def shifted_at(self, seconds: float) -> Vector:
        """How far along the floor the blows have shifted him by that moment."""
        weakness = health.weakness(self.around.steps, seconds)
        return knocked_about.shifted(taking_blows.shaken(self.blows, seconds, weakness).slid)

    def act(self) -> list[Pose]:
        """A pose for every frame of the shot, with every blow he has been told of."""
        return [self.pose_at(frame / self.fps) for frame in range(len(self.postures))]

    def pose_at(self, seconds: float) -> Pose:
        if seconds not in self.made:
            self.made[seconds] = self.alive(self.posture_at(seconds), seconds)
        return self.made[seconds]

    def posture_at(self, seconds: float) -> Pose:
        frame = min(max(seconds * self.fps, 0.0), len(self.postures) - 1.0)
        before = int(frame)
        if frame == before:
            return self.postures[before]
        return mix(self.postures[before], self.postures[before + 1], frame - before)

    def cowering_at(self, seconds: float) -> float:
        """How much of his posture at that moment is the cowering one, from 0 to 1."""
        share = float(self.starts_as == COWERING)
        for clip in self.changes:
            if seconds >= clip["start"]:
                was, becomes = float(clip["from"]["pose"] == COWERING), float(clip["to"]["pose"] == COWERING)
                share = was + (becomes - was) * changed(seconds, clip)
        return share

    def alive(self, posture: Pose, seconds: float) -> Pose:
        """The posture of one moment with everything that moves laid over it."""
        safe = changed(seconds, self.sits_up) if self.sits_up else 0.0
        afraid = 1.0 - (1.0 - CALM_AFTER) * safe
        weakness = health.weakness(self.around.steps, seconds)
        shaken = taking_blows.shaken(self.blows, seconds, weakness)
        pose = breathing(self.skeleton, posture, seconds, FRIGHTENED)
        pose = bent(self.skeleton, pose, shivers(seconds, afraid))
        # Whatever posture he is in, he is where the blows have shifted him to.
        slid = knocked_about.shifted(shaken.slid)
        pose = Pose(pose.rotations, pose.hips_position + slid, pose.hips_orientation)
        cowering = self.cowering_at(seconds)
        if cowering > 0.0:
            pose = mix(pose, self.under_blows(pose, posture, seconds, shaken, weakness), cowering)
        if safe > 0.0:
            pose = looking_at(self.skeleton, pose, self.around.camera(seconds), LOOKS_UP * safe)
        return pose

    def under_blows(self, pose: Pose, posture: Pose, seconds: float, shaken: taking_blows.Shaken, weakness: float) -> Pose:
        """The cowering pose of one moment as the blows have it: braced, knocked about, and busy between them."""
        does = between_blows.doing(self.blows, self.sees_coming + self.spared, seconds, weakness)
        tense = bracing.tension(seconds, self.sees_coming, self.spared) + PULLS_TIGHT * does.tightens
        pose = bracing.flinched(self.skeleton, pose, tense)
        pose = knocked_about.knocked(self.skeleton, pose, shaken, weakness, does.turns)
        if does.glances > 0.0:
            pose = looking_at(self.skeleton, pose, does.at, GLANCES_UP * does.glances)
        pose = knocked_about.feet_kept(self.skeleton, pose, posture, shaken.feet)
        return knocked_about.hands_kept_on_hat(self.skeleton, pose, posture, driven_in=shaken.arms)


def changed(seconds: float, clip: dict) -> float:
    """How far a change of posture has got, from 0 to 1."""
    return eased(min(1.0, max(0.0, (seconds - clip["start"]) / (clip["end"] - clip["start"]))))


def shivers(seconds: float, afraid: float) -> list[tuple[str, Vector, float]]:
    """A tremble whose strength comes and goes, and a slow rocking of the back: turns for bending.bent."""
    comes_and_goes = 0.55 + 0.45 * sin(0.9 * seconds + 2.0 * sin(0.37 * seconds))
    tremble = afraid * TREMBLE_DEGREES * comes_and_goes * (sin(33.0 * seconds) + 0.6 * sin(44.6 * seconds + 1.0))
    rocking = afraid * ROCKING_DEGREES * (sin(1.45 * seconds) + 0.5 * sin(2.3 * seconds + 0.7))
    return [(UPPER_BACK, UPWARDS, tremble), (HEAD, UPWARDS, -0.7 * tremble), (HEAD, TO_THE_LEFT, 0.5 * tremble),
            (LOWER_BACK, TO_THE_LEFT, rocking), (UPPER_BACK, UPWARDS, 0.4 * rocking)]

"""
A pose of the cowering worker with what the blows have done to it
(taking_blows.py): the back bent further over and tipped the way the bat went,
the head knocked down and aside, the shoulders driven down, the hips shifted
along the floor. Then the two things that must stay where they are however the
body is thrown: the feet on the floor and the hands on the hard hat.

The arms are never turned by a blow. The hands lie on the hard hat, so they go
where the head goes, and each arm is bent again to keep its hand there: as a
blow drives the head down, the forearms come down with it and the elbows fold.
Nothing can go through the hat that way, however hard the blow.
"""

from math import hypot, radians, sin, tanh

from mathutils import Quaternion, Vector

from in_blender.acting.bending import AHEAD, TO_THE_LEFT, UPWARDS, bent, swung
from in_blender.acting.looking import HEAD
from in_blender.acting.planted_feet import Footing, footing_of, stood_on
from in_blender.acting.taking_blows import Shaken
from in_blender.motion import biped, limb_fit
from in_blender.motion.crossfade import stance_of
from in_blender.motion.pose import UP, Pose
from in_blender.motion.skeleton import Skeleton

LOWER_BACK, UPPER_BACK = "Bip01 Spine1", "Bip01 Spine2"
BACK = (LOWER_BACK, UPPER_BACK)
SEAT = "seat"
SHOULDERS = {"L": "Bip01 L Clavicle", "R": "Bip01 R Clavicle"}
LIFTS_ABOUT = {"L": AHEAD, "R": -AHEAD}     # the axis each shoulder turns about to come up

# Degrees, for one blow of the usual strength at its height.
CRUSHED = {LOWER_BACK: 8.0, UPPER_BACK: 10.0}               # the back bent further over
THROWN = {SEAT: 4.0, LOWER_BACK: 2.0, UPPER_BACK: 2.0}      # the body tipped over the way the bat went
PRESSED_DOWN_ON_ONE_SIDE = {LOWER_BACK: 4.0, UPPER_BACK: 5.0}       # the back tipped to the side of the arm that was hit
HEAD_DOWN, HEAD_ASIDE = 19.0, 8.0
SHOULDERS_DOWN, STRUCK_SHOULDER_DOWN = 4.0, 7.0
ELBOWS_DROP = 0.12              # metres below where it points that an upper arm is made to point: the elbow folds down
HANDS_SPRING_OFF = 0.10         # metres the hands would lift off the hat if the arms sprang back a whole blow past their place
LIFT_OFF_GENTLY = 0.06          # of a blow: how near to their place the arms are when the hands begin to lift
# Degrees that stay with every blow taken, up to WORN_DOWN_AFTER of them, and by which someone with no health left sags.
HUNCHES = {LOWER_BACK: 0.7, UPPER_BACK: 1.0}
TURNS_AWAY = 1.5
WORN_DOWN_AFTER = 8.0
SAGS = {LOWER_BACK: 6.0, UPPER_BACK: 9.0}
HEAD_HANGS = 10.0
BACK_BENDS_AT_MOST = {LOWER_BACK: 15.0, UPPER_BACK: 19.0}   # degrees further than his posture has it
HEAD_BOWS_AT_MOST = 26.0
SHOULDER_TURNED = 7.0           # degrees, when he turns a shoulder to the attacker of his own accord

SLIDES, SLIDES_AT_MOST = 0.02, 0.16         # metres along the floor for each blow, and in all: he stays in his own square
FEET_DRAWN_FURTHER = 1.3        # the feet follow the hips by more than the hips went: the knees end up drawn in
SEAT_HALF_LENGTH = 0.10         # metres from under the hip joints to the back of what he sits on


def knocked(skeleton: Skeleton, pose: Pose, shaken: Shaken, weakness: float, turns_shoulder: float) -> Pose:
    """The pose with the back, the head and the shoulders where the blows have them. weakness is
    from 0 to 1; turns_shoulder, from 0 to 1, is how far he has turned a shoulder to the attacker himself."""
    worn = min(shaken.taken, WORN_DOWN_AFTER)
    turned = (TURNS_AWAY * worn + SHOULDER_TURNED * turns_shoulder) / len(BACK)
    bends = [(HEAD, TO_THE_LEFT, limited(HEAD_DOWN * shaken.head + HEAD_HANGS * weakness, HEAD_BOWS_AT_MOST)),
             (HEAD, AHEAD, HEAD_ASIDE * shaken.head_aside)]
    for bone in BACK:
        over = CRUSHED[bone] * shaken.crushed + HUNCHES[bone] * worn + SAGS[bone] * weakness
        bends += [(bone, TO_THE_LEFT, limited(over, BACK_BENDS_AT_MOST[bone])), (bone, UPWARDS, turned),
                  (bone, AHEAD, -PRESSED_DOWN_ON_ONE_SIDE[bone] * shaken.pressed_left)]
    for side, struck in (("L", max(0.0, shaken.pressed_left)), ("R", max(0.0, -shaken.pressed_left))):
        bends.append((SHOULDERS[side], LIFTS_ABOUT[side], -SHOULDERS_DOWN * shaken.arms - STRUCK_SHOULDER_DOWN * struck))
    return tipped(skeleton, bent(skeleton, pose, bends), shaken.thrown)


def limited(degrees: float, at_most: float) -> float:
    """The angle, held back more and more as it nears the most a joint will give."""
    return at_most * tanh(degrees / at_most)


def tipped(skeleton: Skeleton, pose: Pose, thrown: Vector) -> Pose:
    """The pose thrown over the way `thrown` points (level, as long as the throw is hard): the whole
    body rolls on its seat, and the back bends further the same way."""
    if thrown.length < 1e-4:
        return pose
    about = UP.cross(thrown).normalized()
    rolled = Quaternion(about, radians(THROWN[SEAT] * thrown.length))
    under_hips = Vector((pose.hips_position.x, pose.hips_position.y, 0.0))
    # Rolling lifts the hips a little: the back of the seat would go into the floor otherwise.
    lifted = UP * SEAT_HALF_LENGTH * sin(rolled.angle)
    pose = Pose(pose.rotations, under_hips + rolled @ (pose.hips_position - under_hips) + lifted, rolled @ pose.hips_orientation)
    for bone in BACK:               # one at a time: the upper one hangs on the lower
        pose = swung(skeleton, pose, [(bone, about, THROWN[bone] * thrown.length)])
    return pose


def shifted(blows: Vector, further: float = 1.0) -> Vector:
    """How far along the floor so many blows' worth of sliding has taken him, in metres. `further`
    is for the feet, which go a little further than the hips."""
    metres = blows * SLIDES
    return metres * further * min(1.0, SLIDES_AT_MOST / max(metres.length, 1e-6))


def feet_kept(skeleton: Skeleton, pose: Pose, posture: Pose, feet_slid: list[Vector]) -> Pose:
    """The pose with both feet flat on the floor where the posture has them, each moved along by
    as far as it has been drawn after the hips (in blows, left foot first)."""
    stands = footing_of(skeleton, posture)
    for leg, slid in zip(biped.LEGS, feet_slid):
        foot = stands[leg]
        stands[leg] = Footing(foot.ankle + shifted(slid, FEET_DRAWN_FURTHER), foot.foot, foot.toes)
    return stood_on(skeleton, pose, stands)


def hands_kept_on_hat(skeleton: Skeleton, pose: Pose, posture: Pose, driven_in: float) -> Pose:
    """The pose with both hands where the posture has them on the hard hat, wherever the head has
    gone since. driven_in is how far a blow has driven the arms in (1: one of the usual strength
    at its height): the elbows are pushed down by as much. Below 0 the arms have sprung back past
    their place, and the hands lift off the hat a little."""
    was, now = stance_of(skeleton, posture), stance_of(skeleton, pose)
    carried = now.orientation[HEAD] @ was.orientation[HEAD].inverted()
    # What the arms are past their place, rounded off so that the hands leave the hat without a jerk.
    sprung_off = UP * HANDS_SPRING_OFF * (hypot(driven_in, LIFT_OFF_GENTLY) - driven_in) / 2
    bent_again = []
    for arm in biped.ARMS:
        limb = (arm.upper, arm.forearm, arm.hand)
        wrist = now.position[HEAD] + carried @ (was.position[arm.hand] - was.position[HEAD]) + sprung_off
        upper_arm = now.position[arm.forearm] - now.position[arm.upper]
        now.orientation[arm.hand] = carried @ was.orientation[arm.hand]
        limb_fit.reach(now.orientation, now.position, limb, wrist, bend_towards=upper_arm - UP * ELBOWS_DROP * driven_in)
        limb_fit.bend_about_own_hinge(skeleton, now.orientation, now.position, limb)
        limb_fit.roll_forearm_with_hand(skeleton, now.orientation, now.position, arm)
        bent_again += [*limb, arm.twist]
    return pose.with_rotations({bone: skeleton.rotation_of(bone, now.orientation) for bone in bent_again})

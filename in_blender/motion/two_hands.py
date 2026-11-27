"""
Both fists on the handle of one bat.

The recorded people swing nothing, or something else, and their bodies are not
the character's: copied joint by joint, the two hands end up a hand's breadth
or more from any one handle. So for the stretch of a clip in which both hands
hold the bat, a handle is laid through the point midway between the two fists,
pointing the way the two hands would have it on average; the fists are put on
it side by side, each hand is turned so that the handle runs through it, and
both arms are bent again to bring the wrists there.

The right hand is the one a bat is fastened in, 10 cm from its knob
(people/bat.py), which leaves no room for a second fist below it: so the left
fist is the one nearer the bat's far end.
"""

from mathutils import Matrix, Vector

from in_blender.motion import biped, grip, limb_fit
from in_blender.motion.pose import Pose
from in_blender.motion.skeleton import Skeleton

FISTS_APART = 0.09              # metres between the middles of two fists side by side on a handle
SIDES = ("L", "R")
TOWARDS_FAR_END = {"L": 0.5, "R": -0.5}     # where each fist is along the handle, in fists apart, from midway
FIST_ADDS_TO_REACH = 0.5        # how much of the wrist-to-fist distance counts towards an arm's reach
FURTHEST_SLIDE = 0.06           # metres


class TwoHandedGrip:
    def __init__(self, skeleton: Skeleton):
        self.skeleton = skeleton
        self.arms = dict(zip(SIDES, biped.ARMS))
        # For each hand at rest: the middle of the fist as seen from the wrist, and the way a handle points out of it.
        self.in_hand = {}
        for side in SIDES:
            middle, points = grip.handle_at_rest(skeleton, side)
            self.in_hand[side] = (middle - skeleton.head[self.arms[side].hand], points)

    def holding(self, pose: Pose, weight: float = 1.0) -> Pose:
        """A pose with both fists brought onto one handle. The clips in which both hands hold the bat
        are baked so; this is for what is made of them afterwards, since mixing two such poses, or
        laying a breath over one, moves the fists apart again."""
        skeleton = self.skeleton
        orientation = skeleton.orientations(pose)
        position = skeleton.positions(orientation, pose.hips_position)
        self.close(orientation, position, weight)
        again = {}
        for arm in self.arms.values():
            limb_fit.roll_forearm_with_hand(skeleton, orientation, position, arm)
            for bone in (arm.upper, arm.forearm, arm.twist, arm.hand):
                again[bone] = skeleton.rotation_of(bone, orientation)
        return pose.with_rotations(again)

    def fist(self, side: str, orientation: dict[str, Matrix], position: dict[str, Vector]) -> tuple[Vector, Vector]:
        """Where the middle of a fist is now, and the way a handle would point out of it."""
        hand = self.arms[side].hand
        turn = self.skeleton.turn_of(hand, orientation)
        return position[hand] + turn @ self.in_hand[side][0], turn @ self.in_hand[side][1]

    def close(self, orientation: dict[str, Matrix], position: dict[str, Vector], weight: float = 1.0) -> None:
        """Brings both fists onto one handle. With a weight below 1 they go only part of the way,
        which is how a hand comes to the handle or leaves it over a few frames."""
        fists = {side: self.fist(side, orientation, position) for side in SIDES}
        midway = (fists["L"][0] + fists["R"][0]) / 2
        handle_points = (fists["L"][1] + fists["R"][1]).normalized()
        for side in SIDES:
            midway += self.slide_into_reach(side, position, midway, handle_points) * handle_points
        for side in SIDES:
            on_handle = midway + TOWARDS_FAR_END[side] * FISTS_APART * handle_points
            self.put(side, orientation, position, on_handle, handle_points, weight)

    def slide_into_reach(self, side: str, position: dict[str, Vector], midway: Vector, handle_points: Vector) -> float:
        """How far to slide the fists along the handle so that this arm, at full stretch, still
        reaches its place on it. Judged by the fist, which is near enough to the wrist for this."""
        skeleton, arm = self.skeleton, self.arms[side]
        from_shoulder = midway + TOWARDS_FAR_END[side] * FISTS_APART * handle_points - position[arm.upper]
        reach = skeleton.segment(arm.upper, arm.forearm).length + skeleton.segment(arm.forearm, arm.hand).length \
            + self.in_hand[side][0].length * FIST_ADDS_TO_REACH
        too_far = from_shoulder.length - reach
        along_handle = handle_points.dot(from_shoulder.normalized())
        if too_far <= 0.0 or abs(along_handle) < 0.3:
            return 0.0
        return max(-FURTHEST_SLIDE, min(FURTHEST_SLIDE, -too_far / along_handle))

    def put(self, side: str, orientation: dict[str, Matrix], position: dict[str, Vector],
            fist: Vector, handle_points: Vector, weight: float) -> None:
        """Bends one arm and turns its hand so that the fist is at a point of the handle."""
        skeleton, arm = self.skeleton, self.arms[side]
        fist_from_wrist, points_now = self.in_hand[side]
        onto_handle = (skeleton.turn_of(arm.hand, orientation) @ points_now).rotation_difference(handle_points)
        turned = onto_handle.to_matrix() @ orientation[arm.hand]
        wrist = fist - turned @ skeleton.rest[arm.hand].inverted() @ fist_from_wrist
        if weight < 1.0:
            wrist = position[arm.hand].lerp(wrist, weight)
            turned = orientation[arm.hand].to_quaternion().slerp(turned.to_quaternion(), weight).to_matrix()
        limb = (arm.upper, arm.forearm, arm.hand)
        elbow_side = limb_fit.side_of_own_hinge(skeleton, orientation, position, limb, wrist)
        limb_fit.reach(orientation, position, limb, wrist, elbow_side)
        limb_fit.bend_about_own_hinge(skeleton, orientation, position, limb)
        orientation[arm.hand] = turned

    def apart(self, orientation: dict[str, Matrix], position: dict[str, Vector]) -> tuple[float, float]:
        """How well the two fists are on one handle: the distance between their middles, in metres,
        and the angle between the ways the two hands would have the handle point, in degrees."""
        left, right = (self.fist(side, orientation, position) for side in SIDES)
        return (left[0] - right[0]).length, left[1].angle(right[1]) * 57.29578

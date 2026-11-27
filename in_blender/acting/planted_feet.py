"""
Feet that stand where they stood, whatever the body does above them.

The footing is taken from one pose: each ankle where it is there, at the height
it has at rest, the foot flat and pointing the way it points. Every other pose
is then stood on that footing, in one of two ways. stood_on keeps the feet
flat and lets the legs straighten; the hips come down as far as the legs need
(someone knocked about on the floor, someone shot). stood_at_ease is for the
stance over the worker and the blows struck from it: a leg that would have to
stretch lifts its heel instead, the ball of the foot staying where it is, as
the rear leg of someone who leans into a blow does, and only then do the hips
come down. A Standing is a footing together with the place it was taken at.
"""

import math
from dataclasses import dataclass

from mathutils import Matrix, Vector

from in_blender.motion import biped, limb_fit
from in_blender.motion.pose import Placement, Pose
from in_blender.motion.skeleton import Skeleton

LEG_STRAIGHTENS_TO = 0.995      # of its full length
LEG_AT_EASE = 0.965             # of its full length: a leg at ease is stretched no further, which leaves the knee bent
HEEL_LIFTS_AT_MOST = math.radians(50.0)
HALVINGS = 12                   # of the heel's lift, to find how far it has to go


@dataclass
class Footing:
    """Where one foot stands: its ankle, and how the foot and its toes lie."""
    ankle: Vector
    foot: Matrix
    toes: Matrix


@dataclass
class Standing:
    """Where he stands: where a clip's own origin is put in the scene, and the footing his feet keep there."""
    skeleton: Skeleton
    placement: Placement
    feet: dict[biped.Leg, Footing]

    def of(self, pose: Pose) -> Pose:
        """A pose of a clip's own space as he stands in the scene."""
        return self.on_feet(self.placement.of(pose))

    def on_feet(self, pose: Pose) -> Pose:
        """A pose of the scene with both feet put back on the footing: mixing two poses that stand on it lets them slip."""
        return stood_at_ease(self.skeleton, pose, self.feet)

    def in_scene(self, ahead_left_up: Vector) -> Vector:
        """The point of the scene that is so far ahead, to the left and up of where he stands."""
        return self.placement.turn @ ahead_left_up + self.placement.move

    def from_here(self, point: Vector) -> Vector:
        """A point of the scene as seen from where he stands: so far ahead, to the left and up."""
        return self.placement.turn.inverted() @ (point - self.placement.move)


def footing_of(skeleton: Skeleton, pose: Pose) -> dict[biped.Leg, Footing]:
    """Where the two feet of a pose stand, each put flat on the floor."""
    position = skeleton.positions(skeleton.orientations(pose), pose.hips_position)
    found = {}
    for leg in biped.LEGS:
        points, rests = position[leg.toes] - position[leg.foot], skeleton.segment(leg.foot, leg.toes)
        turned = Matrix.Rotation(math.atan2(points.y, points.x) - math.atan2(rests.y, rests.x), 3, "Z")
        ankle = Vector((position[leg.foot].x, position[leg.foot].y, skeleton.head[leg.foot].z))
        found[leg] = Footing(ankle, turned @ skeleton.rest[leg.foot], turned @ skeleton.rest[leg.toes])
    return found


def stood_on(skeleton: Skeleton, pose: Pose, feet: dict[biped.Leg, Footing]) -> Pose:
    """The pose with both feet flat on that footing, the legs as straight as it takes."""
    return planted(skeleton, pose, feet, LEG_STRAIGHTENS_TO)


def stood_at_ease(skeleton: Skeleton, pose: Pose, feet: dict[biped.Leg, Footing]) -> Pose:
    """The pose with both feet on that footing and no leg stretched: a heel lifts where a leg would have to."""
    hip = skeleton.positions(skeleton.orientations(pose), pose.hips_position)
    lifted = {leg: heel_lifted(skeleton, hip[leg.thigh], leg, stands) for leg, stands in feet.items()}
    return planted(skeleton, pose, lifted, LEG_AT_EASE)


def planted(skeleton: Skeleton, pose: Pose, feet: dict[biped.Leg, Footing], stretches_to: float) -> Pose:
    """The pose with each ankle where its footing has it: the hips come down as far as legs
    need that stretch to no more than that share of their full length."""
    orientation = skeleton.orientations(pose)
    position = skeleton.positions(orientation, pose.hips_position)
    sinks = max(out_of_reach(position, leg, stands.ankle, length_of(skeleton, leg) * stretches_to) for leg, stands in feet.items())
    hips = pose.hips_position - Vector((0.0, 0.0, sinks))
    position = skeleton.positions(orientation, hips)
    again = {}
    for leg, stands in feet.items():
        orientation[leg.foot], orientation[leg.toes] = stands.foot, stands.toes
        limb_fit.plant(skeleton, orientation, position, leg, stands.ankle)
        again.update({bone: skeleton.rotation_of(bone, orientation) for bone in (leg.thigh, leg.calf, leg.foot, leg.toes)})
    return Pose({**pose.rotations, **again}, hips, pose.hips_orientation)


def heel_lifted(skeleton: Skeleton, hip: Vector, leg: biped.Leg, stands: Footing) -> Footing:
    """The footing of one foot with its heel lifted, about the ball of the foot, as far as it takes
    for the leg to reach its ankle from that hip at ease; flat as it is if the leg reaches anyway."""
    to_ball = stands.foot @ skeleton.rest[leg.foot].inverted() @ skeleton.segment(leg.foot, leg.toes)
    ball = stands.ankle + to_ball
    lifts_about = Vector((0.0, 0.0, 1.0)).cross(Vector((to_ball.x, to_ball.y, 0.0)).normalized())
    lifted_by = lambda angle: ball - Matrix.Rotation(angle, 3, lifts_about) @ to_ball
    short_by = lambda angle: (lifted_by(angle) - hip).length - length_of(skeleton, leg) * LEG_AT_EASE
    if short_by(0.0) <= 0.0:
        return stands
    flat, lifted = 0.0, nearest_at(short_by)        # lifted further than that, the ankle goes away from the hip again
    if short_by(lifted) < 0.0:
        for _ in range(HALVINGS):
            middle = (flat + lifted) / 2
            flat, lifted = (flat, middle) if short_by(middle) < 0.0 else (middle, lifted)
    return Footing(lifted_by(lifted), Matrix.Rotation(lifted, 3, lifts_about) @ stands.foot, stands.toes)


def nearest_at(short_by) -> float:
    """The lift of the heel, up to the most it goes, at which the leg is least short of its ankle."""
    low, high = 0.0, HEEL_LIFTS_AT_MOST
    for _ in range(HALVINGS):
        third = (high - low) / 3
        low, high = (low, high - third) if short_by(low + third) < short_by(high - third) else (low + third, high)
    return (low + high) / 2


def length_of(skeleton: Skeleton, leg: biped.Leg) -> float:
    """A leg's full length, from hip to ankle."""
    return skeleton.segment(leg.thigh, leg.calf).length + skeleton.segment(leg.calf, leg.foot).length


def out_of_reach(position: dict[str, Vector], leg: biped.Leg, ankle: Vector, reaches: float) -> float:
    """How far the hips have to come down for a leg that reaches so far to have its ankle at that place."""
    hip = position[leg.thigh]
    level = Vector((ankle.x - hip.x, ankle.y - hip.y)).length
    return max(0.0, (hip.z - ankle.z) - math.sqrt(max(reaches ** 2 - level ** 2, 0.0)))

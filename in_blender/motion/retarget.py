"""
Puts the motion of a SourceClip on a character's skeleton, frame by frame.

For every frame:

  1. each bone that follows a recorded joint (biped.py) gets that joint's turn
     since the zero pose, applied to the bone's own orientation in that pose;
  2. the body is placed so that the midpoint between its hip joints is where
     the recording's is, scaled by leg length;
  3. each leg is bent so that the ankle is where the recorded ankle is, scaled
     the same way, which keeps a planted foot very nearly planted (pin_feet.py
     does the rest);
  4. the ball of a foot and its toes are kept out of the floor;
  5. where both hands hold the bat, the fists are brought onto its handle (two_hands.py);
  6. each forearm's twist bone is rolled as far as its hand is rolled over.

The character is expected to stand on the floor of its own space (z = 0) at rest.
"""

from math import cos, radians, sin

from mathutils import Matrix, Vector

from in_blender.motion import biped, limb_fit
from in_blender.motion.biped import CARRIED, UPRIGHT, Arm, Leg
from in_blender.motion.pose import UP, Pose
from in_blender.motion.skeleton import Skeleton
from in_blender.motion.source_clip import SourceClip
from in_blender.motion.two_hands import TwoHandedGrip

TOES_REACH = 0.07          # metres from the ball of the foot to the tip of the toes
RECORDED_LEG = ("LeftUpLeg", "LeftLeg", "LeftFoot")


def zero_pose(skeleton: Skeleton, clip: SourceClip) -> dict[str, Matrix]:
    """The character's bone orientations in the pose that matches the recording's zero pose."""
    follows = {row.bone: row for row in biped.FOLLOWS}
    pose: dict[str, Matrix] = {}
    for name in skeleton.names:
        carried = skeleton.turn_of(skeleton.parent[name], pose) @ skeleton.rest[name]
        row = follows.get(name)
        if row is None or row.zero_pose == CARRIED:
            pose[name] = carried
        elif row.zero_pose == UPRIGHT:
            pose[name] = skeleton.rest[name].copy()
        else:
            points_now = carried @ skeleton.rest[name].inverted() @ skeleton.segment(name, row.bone_end)
            should_point = Vector(clip.zero_pose_positions[clip.joint(row.joint_end)]
                                  - clip.zero_pose_positions[clip.joint(row.joint)])
            pose[name] = points_now.rotation_difference(should_point).to_matrix() @ carried
    for arm, side in zip(biped.ARMS, (1.0, -1.0)):
        roll_to_recorded_elbow(skeleton, pose, arm, side)
    for leg in biped.LEGS:
        turn_leg_straight_ahead(skeleton, pose, leg)
    return pose


def turn_leg_straight_ahead(skeleton: Skeleton, pose: dict[str, Matrix], leg: Leg) -> None:
    """Turns a leg of the zero pose at the hip until its knee bends straight ahead, as the recorded
    knees do in theirs: a Biped rests with its legs turned out, knees and toes alike, and a walk
    copied onto legs left like that would go splay-footed. The foot is turned by as much about
    the vertical, so that its sole stays level."""
    down_the_leg = skeleton.turn_of(leg.thigh, pose) @ skeleton.segment(leg.thigh, leg.calf)
    to_the_left = UP.cross(skeleton.ahead)
    roll = limb_fit.angle_about(down_the_leg, limb_fit.own_hinge(skeleton, pose, (leg.thigh, leg.calf, leg.foot)), to_the_left)
    for bone in (leg.thigh, leg.calf):
        pose[bone] = Matrix.Rotation(roll, 3, down_the_leg) @ pose[bone]
    for bone in (leg.foot, leg.toes):
        pose[bone] = Matrix.Rotation(-roll, 3, UP) @ pose[bone]         # about the vertical, which points the other way


def roll_to_recorded_elbow(skeleton: Skeleton, pose: dict[str, Matrix], arm: Arm, side: float) -> None:
    """Rolls an upper arm of the zero pose about its own length until its elbow's hinge is the
    recorded elbow's, so that the elbow bends where it is built to bend. The forearm rolls with it;
    the hand stays as it is, palm down like the recording's."""
    along = skeleton.turn_of(arm.upper, pose) @ skeleton.segment(arm.upper, arm.forearm)
    lean = radians(biped.RECORDED_ELBOW_LEANS_AHEAD)
    recorded_hinge = side * (sin(lean) * skeleton.ahead - cos(lean) * UP)
    roll = limb_fit.angle_about(along, limb_fit.own_hinge(skeleton, pose, (arm.upper, arm.forearm, arm.hand)), recorded_hinge)
    for bone in (arm.upper, arm.forearm):
        pose[bone] = Matrix.Rotation(roll, 3, along) @ pose[bone]


def size_ratio(skeleton: Skeleton, clip: SourceClip) -> float:
    """The character's leg length over the recorded one: what the recording's distances are scaled by."""
    leg = biped.LEGS[0]
    own = skeleton.segment(leg.thigh, leg.calf).length + skeleton.segment(leg.calf, leg.foot).length
    hip, knee, ankle = (Vector(clip.zero_pose_positions[clip.joint(name)]) for name in RECORDED_LEG)
    return own / ((knee - hip).length + (ankle - knee).length)


class Retargeter:
    def __init__(self, skeleton: Skeleton, clip: SourceClip, grip: TwoHandedGrip | None = None,
                 grip_weights: list[float] | None = None):
        """grip_weights says, frame by frame, how firmly the left hand is on the handle (0 to 1)."""
        self.skeleton = skeleton
        self.clip = clip
        self.grip, self.grip_weights = grip, grip_weights
        self.follows = {row.bone: row for row in biped.FOLLOWS}
        self.posed = [*self.follows, *(arm.twist for arm in biped.ARMS)]
        self.zero_pose = zero_pose(skeleton, clip)
        self.scale = size_ratio(skeleton, clip)
        thighs = [skeleton.head[leg.thigh] for leg in biped.LEGS]
        self.hips_to_hip_joints = sum(thighs, Vector()) / len(thighs) - skeleton.head[skeleton.hips]
        # Height 0 of a levelled clip is an ankle whose foot is flat on the floor: the character's ankle at rest.
        ankles = [skeleton.head[leg.foot].z for leg in biped.LEGS]
        self.floor_to_ankle = Vector((0.0, 0.0, sum(ankles) / len(ankles) if clip.heights_from_floor else 0.0))

    def pose(self, frame: int) -> Pose:
        skeleton = self.skeleton
        orientation = self.orientations(frame)
        hip_joints = (self.recorded(frame, biped.LEGS[0].hip_joint) + self.recorded(frame, biped.LEGS[1].hip_joint)) / 2
        hips_position = hip_joints - skeleton.turn_of(skeleton.hips, orientation) @ self.hips_to_hip_joints
        position = skeleton.positions(orientation, hips_position)
        for leg in biped.LEGS:
            ankle = self.recorded(frame, leg.ankle_joint)
            limb_fit.plant(skeleton, orientation, position, leg, ankle)
            if self.clip.heights_from_floor:
                self.keep_ball_out_of_floor(orientation, position, leg, ankle)
                self.keep_toes_out_of_floor(orientation, position, leg)
        if self.grip_weights and self.grip_weights[frame] > 0.0:
            self.grip.close(orientation, position, self.grip_weights[frame])
        for arm in biped.ARMS:
            limb_fit.roll_forearm_with_hand(skeleton, orientation, position, arm)
        return skeleton.pose_of(orientation, hips_position, self.posed)

    def recorded(self, frame: int, joint: str) -> Vector:
        """Where a joint of the recording is, at the character's size."""
        return Vector(self.clip.positions[frame, self.clip.joint(joint)]) * self.scale + self.floor_to_ankle

    def orientations(self, frame: int) -> dict[str, Matrix]:
        """Every bone's orientation in the character's space, before the legs are corrected."""
        skeleton = self.skeleton
        orientation: dict[str, Matrix] = {}
        for name in skeleton.names:
            row = self.follows.get(name)
            if row:
                orientation[name] = Matrix(self.clip.turns[frame, self.clip.joint(row.joint)]) @ self.zero_pose[name]
            else:
                orientation[name] = skeleton.turn_of(skeleton.parent[name], orientation) @ skeleton.rest[name]
        return orientation

    def keep_ball_out_of_floor(self, orientation: dict[str, Matrix], position: dict[str, Vector], leg: Leg,
                               ankle: Vector) -> None:
        """Lifts the ankle as far as it takes to keep the ball of the foot on the floor rather than in it.
        A recorded foot is not the character's: pushing off, the same ankle with a shorter or a
        steeper foot would dig its ball in."""
        sunk = self.skeleton.head[leg.toes].z - position[leg.toes].z
        if sunk > 0.0:
            limb_fit.plant(self.skeleton, orientation, position, leg, ankle + Vector((0.0, 0.0, sunk)))

    def keep_toes_out_of_floor(self, orientation: dict[str, Matrix], position: dict[str, Vector], leg: Leg) -> None:
        """Bends the toes up as far as it takes to keep their tips above the floor."""
        skeleton = self.skeleton
        ball = position[leg.toes]
        toes_point = skeleton.rest[leg.toes].col[1]                 # a bone runs along its own y
        tip_at_rest = Vector((toes_point.x, toes_point.y, 0.0)).normalized() * TOES_REACH
        tip_at_rest.z = -skeleton.head[leg.toes].z                  # from the ball, on the floor
        to_tip = skeleton.turn_of(leg.toes, orientation) @ tip_at_rest
        if ball.z + to_tip.z >= 0.0:
            return
        drop = max(-to_tip.length, min(to_tip.length, -ball.z))
        level_part = Vector((to_tip.x, to_tip.y, 0.0)).normalized() * (to_tip.length ** 2 - drop ** 2) ** 0.5
        on_floor = level_part + Vector((0.0, 0.0, drop))
        orientation[leg.toes] = to_tip.rotation_difference(on_floor).to_matrix() @ orientation[leg.toes]

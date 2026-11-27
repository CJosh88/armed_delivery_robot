"""
The measurements every part of the robot agrees on, so that the body, the arm's
shells and the arm's movements built in different files fit each other.

All of them are in the robot's own frame: metres from the point on the floor it
turns about, x ahead, y to its left, z up. Plain numbers, no Blender.
"""

MOUNT_SIDE = -1.0                   # the arm hangs on the robot's right: -1 along y

# Where the arm's first two axes cross: it swings about a vertical axis through this
# point and lifts about a level one. Beside the mast, behind and well below the camera,
# so that the folded arm stays out of the camera's wide field of view.
SHOULDER = (-0.09, 0.17 * MOUNT_SIDE, 0.80)
UPPER_ARM = 0.48                    # shoulder to elbow
FOREARM = 0.40                      # elbow to wrist
HAND = 0.25                         # wrist to the hold point: the middle of the closed jaws
FINGERTIPS = 0.04                   # how far the jaws go on past the hold point

# The forearm and the hand lie in the upright plane through the shoulder. The upper
# arm lies beside that plane, on the outside, so that the forearm can fold up along it.
UPPER_ARM_ASIDE = 0.095 * MOUNT_SIDE

# The arm never straightens fully: a real one keeps its elbow a little bent, because fully
# straight it could not tell which way to fold. REACH is the furthest the hold point then
# gets from the shoulder.
STRAIGHTEST_ELBOW_DEGREES = 12.0
REACH = 1.10

# Metres between the two rubber pads.
JAWS_OPEN = 0.110
JAWS_ON_AN_ARM = 0.056              # closed on a forearm, a little above the wrist
JAWS_SHUT = 0.003
JAWS_AT_REST = 0.030

# The base: a low box with a driven wheel outside it on each side and a caster under each end.
BASE_LENGTH, BASE_WIDTH, BASE_HEIGHT = 0.60, 0.42, 0.25
BASE_CENTRE_AHEAD = 0.02
GROUND_CLEARANCE = 0.035
WHEEL_RADIUS, WHEEL_WIDTH = 0.09, 0.045
WHEEL_ASIDE = BASE_WIDTH / 2 + 0.027        # from the robot's middle line to the middle of each driven wheel

# The mast stands a little behind the camera, so that the head can carry the lens at its front.
MAST_BEHIND, MAST_SIDE = 0.06, 0.08
HEAD_WIDTH, HEAD_DEPTH, HEAD_HEIGHT = 0.17, 0.12, 0.115
LENS_SET_BACK = 0.006               # the head's front face is this far behind the camera's own point

# The gun hangs on the mast's other side from the arm, on a boom that lifts it into the camera's view.
GUN_PIVOT = (-MAST_BEHIND, -0.15 * MOUNT_SIDE, 0.80)    # where the gun's upright plane crosses the axis the boom lifts about
GUN_BOOM = 0.42                     # from that axis to the one the gun tilts about
GUN_BOOM_ASIDE = -0.052 * MOUNT_SIDE    # the boom lies beside the gun's plane, on the outside, so that the grip clears it
GUN_MUZZLE = (0.04, 0.0, 0.095)     # in the gun's own frame: ahead of the axis it tilts about, and above it
GUN_TURNTABLE = 0.040               # the top of the turntable the gun pans on, above the axis it tilts about

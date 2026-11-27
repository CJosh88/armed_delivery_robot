"""
The bat: a wooden baseball bat turned from one piece of ash, 83 centimetres
long, lacquered once and knocked about since.

Its own origin is where a hand holds it, and its +Z runs up the handle to the
barrel, which is how Character.hold takes a thing.
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from in_blender.people.nodes import Nodes

LENGTH = 0.83
HELD_AT = 0.10              # metres from the knob's end to the middle of the hand that holds it
AROUND = 40                 # faces round the bat
RINGS_BETWEEN = 6           # rings of faces put between two points of the profile

# (metres from the knob's end, radius): the knob, the thin handle, the long taper, the barrel, its rounded end.
PROFILE = [(0.0, 0.0), (0.0005, 0.014), (0.005, 0.0228), (0.013, 0.0255), (0.021, 0.0236), (0.029, 0.0182),
           (0.038, 0.0146), (0.050, 0.0131), (0.070, 0.0125), (0.250, 0.0122), (0.340, 0.0138), (0.430, 0.0185),
           (0.520, 0.0255), (0.600, 0.0305), (0.680, 0.0325), (0.790, 0.0325), (0.812, 0.0310), (0.824, 0.0265),
           (0.829, 0.0180), (LENGTH, 0.0)]
KNOB, BARREL = (0.013, 0.0255), (0.735, 0.0325)     # where it touches the floor when it lies on it

ASH, ASH_PORES, GRIME = (0.69, 0.50, 0.30), (0.40, 0.26, 0.13), (0.10, 0.085, 0.07)
YEAR_RING = 0.0035          # metres from one year's ring to the next
# The tree's own middle ran this far beside the bat, and not quite parallel to it: that is what
# draws long arches on two sides of a turned piece and straight lines on the other two.
TREE_BESIDE, TREE_TILT_DEGREES = 0.055, 2.5


class Bat:
    def __init__(self, scene: bpy.types.Scene):
        self.object = bpy.data.objects.new("bat", turned_mesh("bat", smooth_profile(), HELD_AT))
        self.object.data.materials.append(wood())
        scene.collection.objects.link(self.object)

    def lie(self, position: list[float], yaw_degrees: float, frame: float | None = None) -> None:
        """Flat on the floor with its middle at [x, y], the barrel pointing along yaw."""
        (knob_at, knob_radius), (barrel_at, barrel_radius) = KNOB, BARREL
        tilt = math.asin((barrel_radius - knob_radius) / (barrel_at - knob_at))      # it rests on the knob and the barrel
        along = Matrix.Rotation(math.radians(yaw_degrees), 4, "Z") @ Matrix.Rotation(math.pi / 2 - tilt, 4, "Y")
        points = along.col[2].to_3d()                   # from the knob to the barrel
        middle = Vector((position[0], position[1], knob_radius + (LENGTH / 2 - knob_at) * points.z))
        self.object.matrix_world = Matrix.Translation(middle + points * (HELD_AT - LENGTH / 2)) @ along
        if frame is not None:
            self.object.keyframe_insert("location", frame=frame)
            self.object.keyframe_insert("rotation_euler", frame=frame)

    def hide(self, hidden: bool, frame: float | None = None) -> None:
        self.object.hide_render = hidden
        if frame is not None:
            self.object.keyframe_insert("hide_render", frame=frame)


def turned_mesh(name: str, profile: list[tuple[float, float]], held_at: float) -> bpy.types.Mesh:
    """A profile of (metres along, radius) turned about its own z, the point it is held at at the origin."""
    bm = bmesh.new()
    rings = [ring(bm, at - held_at, radius) for at, radius in profile]
    for lower, upper in zip(rings, rings[1:]):
        for number in range(AROUND):
            corners = [lower[number % len(lower)], lower[(number + 1) % len(lower)],
                       upper[(number + 1) % len(upper)], upper[number % len(upper)]]
            bm.faces.new(list(dict.fromkeys(corners))).smooth = True
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def ring(bm: bmesh.types.BMesh, z: float, radius: float) -> list:
    if radius == 0.0:
        return [bm.verts.new((0.0, 0.0, z))]
    turns = [2 * math.pi * number / AROUND for number in range(AROUND)]
    return [bm.verts.new((radius * math.cos(turn), radius * math.sin(turn), z)) for turn in turns]


def smooth_profile() -> list[tuple[float, float]]:
    """The profile with rings put in between its points, on a smooth curve through them that
    never swells or sinks past a point (a monotone cubic). The two ends on the axis are left as they are."""
    points = PROFILE[1:-1]
    slopes = [(end[1] - start[1]) / (end[0] - start[0]) for start, end in zip(points, points[1:])]
    # Through each point the curve runs at a slope between those of its two sides, and level at a crest or a hollow.
    through = [slopes[0]] + [0.0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(slopes, slopes[1:])] + [slopes[-1]]
    smooth = [PROFILE[0]]
    for (start, end), (slope_in, slope_out) in zip(zip(points, points[1:]), zip(through, through[1:])):
        length = end[0] - start[0]
        for step in range(RINGS_BETWEEN):
            t = step / RINGS_BETWEEN
            radius = ((2 * t ** 3 - 3 * t ** 2 + 1) * start[1] + (t ** 3 - 2 * t ** 2 + t) * length * slope_in
                      + (3 * t ** 2 - 2 * t ** 3) * end[1] + (t ** 3 - t ** 2) * length * slope_out)
            smooth.append((start[0] + t * length, radius))
    return smooth + PROFILE[-2:]


def wood() -> bpy.types.Material:
    """Ash under a worn lacquer. Everything is worked out from the place on the bat, nothing is painted on."""
    nodes = Nodes("bat wood")
    place = nodes.add("ShaderNodeTexCoord").outputs["Object"]
    grain = year_rings(nodes, place)
    fibres = nodes.noise(place, 900.0, 2.0, stretch=(1.0, 1.0, 0.03))             # fine streaks along the length
    timber = nodes.mixed(nodes.spread(fibres, 0.3, 0.7, 0.0, 0.22), nodes.mixed(grain, ASH, ASH_PORES), ASH_PORES)
    dirty = dirt(nodes, place)
    worn = nodes.spread(nodes.noise(place, 14.0, 5.0), 0.42, 0.62, 0.0, 1.0)      # where the lacquer has gone
    nodes.set(nodes.surface, {
        "Base Color": nodes.mixed(dirty, timber, GRIME),
        "Roughness": nodes.sum(nodes.spread(worn, 0.0, 1.0, 0.42, 0.62), nodes.times(dirty, 0.2)),
        "Coat Weight": nodes.spread(worn, 0.0, 1.0, 0.55, 0.05), "Coat Roughness": 0.22,
        "Normal": nodes.bumps(dents(nodes, place), 1.0, 0.0006, on_top_of=nodes.bumps(grain, 0.25, 0.0002)),
    })
    return nodes.material


def year_rings(nodes: Nodes, place):
    """0 across the pale wood of each year and 1 on the thin dark line of pores that starts the next."""
    # Drawn out along the bat, so that a ring wanders slowly along the length, as wood's do.
    from_tree = nodes.add("ShaderNodeMapping", {"Vector": place, "Location": (TREE_BESIDE, 0.012, 0.0),
                                                "Rotation": (math.radians(TREE_TILT_DEGREES), 0.0, 0.0),
                                                "Scale": (1.0, 1.0, 0.12)}).outputs["Vector"]
    # The wave texture draws one ring for every 2 pi / 20 of distance from its axis.
    rings = nodes.add("ShaderNodeTexWave", {"Vector": from_tree, "Scale": math.pi / (10.0 * YEAR_RING), "Distortion": 1.6,
                                            "Detail": 2.0, "Detail Scale": 2.0, "Detail Roughness": 0.6},
                      wave_type="RINGS", rings_direction="Z", wave_profile="SAW").outputs["Fac"]
    return nodes.spread(rings, 0.72, 0.97, 0.0, 1.0)


def dirt(nodes: Nodes, place):
    """How dirty each place is, from 0 to 1: smears all over, more on the barrel, which does the
    hitting, and a handle darkened by hands."""
    along = nodes.add("ShaderNodeSeparateXYZ", {"Vector": place}).outputs["Z"]
    on_barrel = nodes.spread(along, 0.30, 0.55, 0.0, 1.0)
    on_handle = nodes.spread(along, 0.14, -0.02, 0.0, 1.0)
    smears = nodes.spread(nodes.noise(place, 26.0, 6.0, stretch=(1.0, 1.0, 0.35)), 0.5, 0.74, 0.0, 1.0)
    much = nodes.sum(nodes.times(smears, nodes.spread(on_barrel, 0.0, 1.0, 0.35, 0.8)), nodes.times(on_handle, 0.32))
    return nodes.spread(much, 0.0, 1.0, 0.0, 0.85)


def dents(nodes: Nodes, place):
    """Small pits knocked into the wood here and there: 1 on untouched wood, lower inside a pit."""
    pits = nodes.spread(nodes.add("ShaderNodeTexVoronoi", {"Vector": place, "Scale": 55.0},
                                  feature="F1").outputs["Distance"], 0.0, 0.25, 0.0, 1.0)
    untouched = nodes.spread(nodes.noise(place, 20.0, 2.0), 0.55, 0.6, 1.0, 0.0)
    return nodes.add("ShaderNodeMath", {0: pits, 1: untouched}, operation="MAXIMUM").outputs["Value"]

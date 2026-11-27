"""
What a used back area has on its walls and floor without the robot ever using
it: a broom in a corner, a slim rubbish bin, a fire extinguisher over a
keep-clear box, a blank junction box on its conduit, the monitoring camera, a
floor drain, and the streaks roof water leaves on the walls.

The robot and the people use every cell of floor, so whatever stands or hangs
within reach stays inside CLEAR_OF_WALL; and nothing is put on a stretch of wall
that a thing of the layout needs (spots.py).
"""

import math

import bpy
from mathutils import Euler, Vector

from in_blender.asset_import import models
from in_blender.asset_import.assets_folder import asset_folder
from in_blender.asset_import.materials import add_decal, mask_material
from in_blender.asset_import.node_graph import Graph
from in_blender.asset_import.retouch import retouch
from in_blender.warehouse.building import grid, spots
from in_blender.warehouse.building.meshes import Parts
from in_blender.warehouse.building.plan import Plan, Space, WallFace
from in_blender.warehouse.building.sizes import CLEAR_OF_WALL, DECK_HEIGHT
from in_blender.warehouse.building.surfaces import Surfaces, plain

BROOM_FROM_CORNER = 0.3
BIN_WIDTH, BIN_DEPTH, BIN_HEIGHT, BIN_BOTTOM = 0.34, 0.13, 0.42, 0.5
EXTINGUISHER_BOTTOM = 0.62
# Lettering on the scanned props, as boxes of pixels in their colour pictures (see retouch.py):
# the extinguisher's printed label, the maker's mark on its hose, and the figures on its gauge.
EXTINGUISHER_LABELS = [(188, 590, 440, 696), (922, 86, 998, 184), (604, 14, 676, 88)]
CAMERA_BADGE = (12, 980, 150, 1016)
BROOM_BADGE = (732, 826, 775, 928)
KEEP_CLEAR_ALONG, KEEP_CLEAR_OUT = 0.7, 0.5
BOX_HEIGHT, BOX_SIZE, BOX_DEPTH = 1.45, 0.1, 0.05
CAMERA_HEIGHT, CAMERA_FROM_CORNER = 3.3, 0.4
CAMERA_PAN_DEGREES, CAMERA_TILT_DEGREES = 25.0, 14.0
CAMERA_PLATE = (0.0, 0.303, 0.04)       # the middle of the bracket's wall plate, in the model's own space
DRAIN_SIZE = 0.3
STREAK_HEIGHT = 0.8                     # short enough to stay above the wall kept free over the doors
STREAK = (0.035, 0.03, 0.022)


def build(plan: Plan, surfaces: Surfaces) -> None:
    free = spots.free_faces(plan, plan.hall)
    corner = next((face for face in free if spots.in_corner(plan, face)), None)
    if corner:
        add_broom(plan, corner)
    others = [face for face in free if face is not corner]
    for face, add in zip(others, (add_bin, add_extinguisher, add_junction_box)):
        add(face, surfaces)
    add_camera(plan.hall)
    add_drain(plan.hall, surfaces)
    add_streaks(plan.hall)


def load(asset: str) -> bpy.types.Collection:
    """One of the scanned props, from the file its asset comes with."""
    return models.load_blend_model(asset_folder(asset) / f"{asset}_1k.blend")


def on_wall(face: WallFace, along: float, out: float, height: float) -> tuple[float, float, float]:
    """A point given by how far it is along a face from its middle, out from the wall, and up."""
    (x, y), (ax, ay), (nx, ny) = face.middle, face.along, face.normal
    return x + ax * along + nx * out, y + ay * along + ny * out, height


def yaw_back_to_wall(face: WallFace) -> float:
    """The turn that points a model's +Y at the wall, so that its -Y side faces the room."""
    nx, ny = face.normal
    return math.degrees(math.atan2(nx, -ny))


def add_broom(plan: Plan, face: WallFace) -> None:
    """A broom stood nearly upright in the corner, its handle resting against the wall."""
    broom = load("plastic_broom")
    retouch(broom, "plastic_broom_diff", cover=[BROOM_BADGE])
    models.use_8_bit_pictures(broom)
    upright, low, high = stood_upright(broom, CLEAR_OF_WALL - 0.01)
    corner_x, corner_y = spots.corner_of(plan, face)
    towards_corner = corner_x * face.along[0] + corner_y * face.along[1]
    x, y, _ = on_wall(face, towards_corner * (0.5 - BROOM_FROM_CORNER), high.y + 0.005, 0.0)
    models.place(broom, (x, y, -low.z), (upright, 0.0, yaw_back_to_wall(face)))


def stood_upright(model: bpy.types.Collection, depth: float) -> tuple[float, Vector, Vector]:
    """How far a leaning model must be tipped back about its X axis to stand within depth of
    a wall behind it, and its lowest and highest corner once tipped."""
    points = [Vector(point) for obj in models.meshes_in(model) for point in models.points_of(obj)[::7]]
    for degrees in range(0, 45):
        tip = Euler((math.radians(degrees), 0.0, 0.0)).to_matrix()
        tipped = [tip @ point for point in points]
        low = Vector([min(point[axis] for point in tipped) for axis in range(3)])
        high = Vector([max(point[axis] for point in tipped) for axis in range(3)])
        if high.y - low.y <= depth:
            return float(degrees), low, high
    raise ValueError(f"{model.name} cannot be stood within {depth} m of a wall")


def add_bin(face: WallFace, surfaces: Surfaces) -> None:
    """A slim steel rubbish bin hung on the wall, with the rim of its black bag folded over the top."""
    half, top = BIN_WIDTH / 2, BIN_BOTTOM + BIN_HEIGHT
    body, bag = Parts(), Parts()
    add_wall_box(body, face, (-half, half), (0.0, BIN_DEPTH), (BIN_BOTTOM, top - 0.01))
    add_wall_box(bag, face, (-half - 0.004, half + 0.004), (0.0, BIN_DEPTH + 0.004), (top - 0.05, top))
    body.build("bin", surfaces.steel_paint, bevel_m=0.004)
    bag.build("bin_bag", surfaces.black_plastic, bevel_m=0.003)


def add_wall_box(parts: Parts, face: WallFace, along: tuple, out: tuple, heights: tuple) -> None:
    """A box against a wall, given by its extent along the face, out from it and in height."""
    parts.box(on_wall(face, along[0], out[0], heights[0]), on_wall(face, along[1], out[1], heights[1]))


def add_extinguisher(face: WallFace, surfaces: Surfaces) -> None:
    """The scanned extinguisher without its floor stand and paper tag, on a wall bracket over a hatched box."""
    extinguisher = load("korean_fire_extinguisher_01")
    models.remove_pieces_below(extinguisher, 0.15)
    models.remove_material(extinguisher, "paper")
    retouch(extinguisher, "body_diff", smudge=EXTINGUISHER_LABELS)
    models.use_8_bit_pictures(extinguisher)
    low, high = models.bounds(extinguisher)
    scale = min(1.0, (CLEAR_OF_WALL - 0.012) / (high.y - low.y))
    middle = (low.x + high.x) / 2 * scale       # the model's +X runs against the face's own direction
    x, y, z = on_wall(face, middle, 0.01 + high.y * scale, EXTINGUISHER_BOTTOM - low.z * scale)
    models.place(extinguisher, (x, y, z), (0.0, 0.0, yaw_back_to_wall(face)), scale)
    bracket = Parts()
    add_wall_box(bracket, face, (-0.025, 0.025), (0.0, 0.01), (EXTINGUISHER_BOTTOM + 0.05, EXTINGUISHER_BOTTOM + 0.42))
    bracket.build("extinguisher_bracket", surfaces.steel_paint)
    add_keep_clear_box(face)


def add_keep_clear_box(face: WallFace) -> None:
    """Worn yellow hatching painted on the floor under the extinguisher."""
    x, y, _ = on_wall(face, 0.0, KEEP_CLEAR_OUT / 2 + 0.02, 0.0)
    turn = math.degrees(math.atan2(face.along[1], face.along[0]))
    add_decal(hatching_material(), KEEP_CLEAR_ALONG, KEEP_CLEAR_OUT, (x, y, 0.0), (0.0, 0.0, turn), name="keep_clear")


def hatching_material() -> bpy.types.Material:
    material = plain("hatching", (0.62, 0.42, 0.03), roughness=0.5)
    graph = Graph(material)
    u, v, _ = graph.xyz(graph.uv())
    slanted = graph.math("ADD", graph.math("MULTIPLY", u, KEEP_CLEAR_ALONG), graph.math("MULTIPLY", v, KEEP_CLEAR_OUT))
    stripe = graph.above(graph.math("PINGPONG", slanted, 0.07), 0.03, 0.036)
    edge = graph.math("MINIMUM", graph.math("MULTIPLY", graph.math("PINGPONG", u, 0.5), KEEP_CLEAR_ALONG),
                      graph.math("MULTIPLY", graph.math("PINGPONG", v, 0.5), KEEP_CLEAR_OUT))
    border = graph.below(edge, 0.05, 0.056)
    worn = graph.above(graph.noise(graph.position(), scale=9.0, detail=5.0, roughness=0.7), 0.42, 0.58)
    graph.set("Alpha", graph.math("MULTIPLY", graph.math("MAXIMUM", stripe, border), worn))
    return material


def add_junction_box(face: WallFace, surfaces: Surfaces) -> None:
    """A blank grey box at hand height, fed by conduit that comes down the wall from the roof."""
    half = BOX_SIZE / 2
    box, conduit = Parts(), Parts()
    add_wall_box(box, face, (-half, half), (0.0, BOX_DEPTH), (BOX_HEIGHT - half, BOX_HEIGHT + half))
    add_wall_box(box, face, (-half + 0.008, half - 0.008), (BOX_DEPTH, BOX_DEPTH + 0.004),
                 (BOX_HEIGHT - half + 0.008, BOX_HEIGHT + half - 0.008))
    conduit.tube(on_wall(face, 0.0, 0.016, BOX_HEIGHT + half), on_wall(face, 0.0, 0.016, DECK_HEIGHT), 0.01)
    height = BOX_HEIGHT + 0.5
    while height < DECK_HEIGHT - 0.3:
        add_wall_box(conduit, face, (-0.022, 0.022), (0.0, 0.028), (height - 0.008, height + 0.008))
        height += 0.9
    box.build("junction_box", surfaces.grey_plastic, bevel_m=0.003)
    conduit.build("junction_conduit", surfaces.galvanised, smooth=True)


def add_camera(hall: Space) -> None:
    """The monitoring camera on the east wall just under the roof in the hall's north-east corner,
    turned to look down the length of the hall."""
    camera = load("security_camera_01")
    retouch(camera, "security_camera_01_diff", cover=[CAMERA_BADGE])
    models.use_8_bit_pictures(camera)
    _, _, east, north = hall.bounds
    turn = Euler((math.radians(CAMERA_TILT_DEGREES), 0.0, math.radians(-90.0 + CAMERA_PAN_DEGREES)))
    plate = Vector((east, north - CAMERA_FROM_CORNER, CAMERA_HEIGHT))
    location = plate - turn.to_matrix() @ Vector(CAMERA_PLATE)
    models.place(camera, location, [math.degrees(angle) for angle in turn])


def add_drain(hall: Space, surfaces: Surfaces) -> None:
    """A square cast-iron gully grate let into the floor."""
    x, y = grid.drain_point(hall)
    half, bar, rise = DRAIN_SIZE / 2, 0.018, 0.004
    pit, grate = Parts(), Parts()
    pit.level(x - half, y - half, x + half, y + half, 0.0006)
    for offset in (-half, half - bar):
        grate.box((x - half, y + offset, 0.0), (x + half, y + offset + bar, rise))
        grate.box((x + offset, y - half, 0.0), (x + offset + bar, y + half, rise))
    slots = 6
    for number in range(1, slots):
        across = x - half + DRAIN_SIZE * number / slots
        grate.box((across - bar / 2, y - half, 0.0), (across + bar / 2, y + half, rise))
    pit.build("drain_pit", plain("drain_pit", (0.004, 0.004, 0.004), roughness=0.9))
    grate.build("drain_grate", plain("cast_iron", (0.035, 0.032, 0.03), roughness=0.55, metallic=0.6), bevel_m=0.0015)


def add_streaks(hall: Space) -> None:
    """Dirty streaks down the long walls from where each rafter sits in them: years of roof water finding its way in."""
    mask = next(asset_folder("Leaking003").glob("*_Opacity.jpg"))
    material = mask_material(mask, "wall_streaks", colour=STREAK, roughness=0.9, low=0.02, high=0.7, strength=0.7)
    graph = Graph(material)
    # The mask ends abruptly at its sides: fade it out there, or each streak shows as a rectangle.
    sideways = graph.xyz(graph.uv())[0]
    graph.set("Alpha", graph.math("MULTIPLY", graph.current("Alpha"), graph.within(sideways, 0.35, 0.65, edge=0.35)))
    low, high = hall.width_span
    for number, line in enumerate(grid.rafter_lines(hall)):
        for wall, facing in ((low, 1.0), (high, -1.0)):
            width = 1.5 + 0.7 * ((number + (facing > 0)) % 2)
            x, y = hall.point(line + 0.15 * facing, wall)
            normal = hall.point(0.0, facing)
            turn = math.degrees(math.atan2(normal[1], normal[0])) + 90.0
            middle = (x, y, DECK_HEIGHT - STREAK_HEIGHT / 2)
            add_decal(material, width, STREAK_HEIGHT, middle, (90.0, 0.0, turn), name="wall_streak")

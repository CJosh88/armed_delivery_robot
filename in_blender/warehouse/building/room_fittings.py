"""
What the rooms have on their walls besides the things of the layout: a panel
radiator with its two pipes in the plastered rooms, and an air grille up near
the ceiling of every room. Each goes on a stretch of wall that no thing needs
(spots.py), and the radiator keeps within CLEAR_OF_WALL.
"""

from in_blender.warehouse.building import spots
from in_blender.warehouse.building.dressing import add_wall_box, on_wall
from in_blender.warehouse.building.meshes import Parts
from in_blender.warehouse.building.plan import Plan, WallFace
from in_blender.warehouse.building.surfaces import Surfaces, is_plastered

RADIATOR_WIDTH, RADIATOR_HEIGHT, RADIATOR_BOTTOM = 0.9, 0.5, 0.16
RADIATOR_GAP, RADIATOR_DEPTH = 0.035, 0.06      # it stands off the wall, and is this thick
FIN_SPACING = 0.045
GRILLE_WIDTH, GRILLE_HEIGHT, GRILLE_MIDDLE = 0.36, 0.2, 2.35
SLATS = 7


def build(plan: Plan, surfaces: Surfaces) -> None:
    radiators, grilles, shadows = Parts(), Parts(), Parts()
    for room in plan.rooms:
        free = spots.free_faces(plan, room)
        if not free:
            continue
        if is_plastered(room):
            add_radiator(radiators, free[0])
        add_grille(grilles, shadows, free[-1])
    radiators.build("radiators", surfaces.white_metal, bevel_m=0.003)
    grilles.build("air_grilles", surfaces.white_metal, bevel_m=0.002)
    shadows.build("air_grille_openings", surfaces.black_plastic)


def add_radiator(parts: Parts, face: WallFace) -> None:
    """A pressed steel panel with upright ribs, hung a hand's breadth above the floor, and its two pipes."""
    half, top = RADIATOR_WIDTH / 2, RADIATOR_BOTTOM + RADIATOR_HEIGHT
    front = RADIATOR_GAP + RADIATOR_DEPTH
    add_wall_box(parts, face, (-half, half), (RADIATOR_GAP, front), (RADIATOR_BOTTOM, top))
    position = -half + FIN_SPACING / 2
    while position < half:
        rib = (position - 0.012, position + 0.012)
        add_wall_box(parts, face, rib, (front, front + 0.007), (RADIATOR_BOTTOM + 0.03, top - 0.03))
        position += FIN_SPACING
    for side in (-1, 1):
        along, out = side * (half - 0.04), RADIATOR_GAP + 0.03
        parts.tube(on_wall(face, along, out, 0.0), on_wall(face, along, out, RADIATOR_BOTTOM), 0.008, sides=8)
        add_wall_box(parts, face, (along - 0.03, along + 0.03), (0.0, RADIATOR_GAP), (top - 0.1, top - 0.06))


def add_grille(parts: Parts, shadows: Parts, face: WallFace) -> None:
    """A louvred air grille: a frame, slats, and the dark of the duct behind them."""
    half_w, half_h = GRILLE_WIDTH / 2, GRILLE_HEIGHT / 2
    low, high = GRILLE_MIDDLE - half_h, GRILLE_MIDDLE + half_h
    add_wall_box(shadows, face, (-half_w + 0.01, half_w - 0.01), (0.0, 0.004), (low + 0.01, high - 0.01))
    for along in ((-half_w, -half_w + 0.02), (half_w - 0.02, half_w)):
        add_wall_box(parts, face, along, (0.0, 0.016), (low, high))
    for heights in ((low, low + 0.02), (high - 0.02, high)):
        add_wall_box(parts, face, (-half_w, half_w), (0.0, 0.016), heights)
    for number in range(SLATS):
        height = low + 0.02 + (GRILLE_HEIGHT - 0.04) * (number + 0.5) / SLATS
        add_wall_box(parts, face, (-half_w + 0.02, half_w - 0.02), (0.004, 0.014), (height - 0.006, height + 0.006))

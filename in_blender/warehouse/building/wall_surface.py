"""
Painted walls: a scanned brick or plaster surface under a coat of paint, with a
darker band up to dado height where wanted, and the dirt a working wall
collects: grime rising from the floor, black scuffs where trolleys rub along it,
pale scratches through the dark paint, and patches painted over later in a
paint that does not quite match.
"""

from dataclasses import dataclass

import bpy

from in_blender.asset_import.assets_folder import asset_folder
from in_blender.asset_import.materials import material_from_maps, mean_luminance
from in_blender.asset_import.node_graph import Graph
from in_blender.warehouse.building.sizes import DADO_HEIGHT

GRIME = (0.09, 0.075, 0.06)
RUBBER = (0.03, 0.03, 0.03)
UNDERCOAT = (0.5, 0.48, 0.44)
BARE_GREY = 0.6                         # how far what shows under flaked paint is greyed: never a red stain
SCUFFS_FROM, SCUFFS_TO = 0.1, 1.0       # the heights between which trolleys, pallets and boots touch a wall
RUB_HEIGHT = 0.9                        # where loads, hands and shoulders have smudged a wall along its length
PATCH_WIDTH, PATCH_HEIGHT = 1.3, 0.8


@dataclass(frozen=True)
class Finish:
    """How one kind of wall is painted. Colours are scene-linear RGB."""
    scan: str                       # the asset whose maps give the surface under the paint
    tile_size_m: float
    upper: tuple
    lower: tuple | None = None      # the colour of the band below dado height, if there is one
    keep_pattern: float = 0.5       # how much of the scan's own light and dark shows through the paint
    gloss: float = 0.45             # roughness of the dark band's paint where it is clean
    dirt: float = 1.0


def painted_wall(name: str, finish: Finish) -> bpy.types.Material:
    material = material_from_maps(asset_folder(finish.scan), name, finish.tile_size_m)
    graph = Graph(material)
    scanned, scanned_roughness = graph.current("Base Color"), graph.current("Roughness")
    along = graph.xyz(graph.uv())[0]
    height = graph.xyz(graph.position())[2]
    in_band = lower_band(graph, along, height) if finish.lower else 0.0
    paint = graph.mix(in_band, finish.upper, finish.lower or finish.upper)
    paint = graph.mix(repainted_patches(graph), paint, graph.scaled(paint, 1.12))
    graph.set("Base Color", graph.scaled(paint, pattern_of(graph, scanned, finish.keep_pattern)))
    graph.set("Roughness", graph.blend(in_band, scanned_roughness, finish.gloss))
    add_uneven_tone(graph, height)
    add_flaking(graph, height, scanned, scanned_roughness, finish.dirt)
    add_scuffs(graph, height, in_band, finish.dirt)
    add_foot_grime(graph, height, finish.dirt)
    return material


def pattern_of(graph: Graph, scanned, keep: float):
    """The scan's brightness relative to its average: joints, pores and stains without its colour."""
    relative = graph.math("DIVIDE", graph.brightness(scanned), mean_luminance(scanned.node.image))
    return graph.blend(keep, 1.0, relative)


def lower_band(graph: Graph, along, height):
    """1 below dado height, 0 above. The edge wanders by a few millimetres, as a line painted by hand does."""
    wander = graph.math("MULTIPLY_ADD", graph.noise(graph.vector(along, 0.0), scale=2.5), 0.02, -0.01)
    return graph.below(graph.math("ADD", height, wander), DADO_HEIGHT - 0.003, DADO_HEIGHT + 0.003)


def repainted_patches(graph: Graph):
    """1 inside a few rectangles of newer paint, picked at random from a grid of patch-sized fields."""
    fields = graph.nodes.new("ShaderNodeTexBrick")
    graph.feed(graph.uv(), fields.inputs["Vector"])
    fields.inputs["Color1"].default_value, fields.inputs["Color2"].default_value = (0, 0, 0, 1), (1, 1, 1, 1)
    fields.inputs["Scale"].default_value, fields.inputs["Mortar Size"].default_value = 1.0, 0.0
    fields.inputs["Brick Width"].default_value, fields.inputs["Row Height"].default_value = PATCH_WIDTH, PATCH_HEIGHT
    return graph.above(fields.outputs["Color"], 0.86, 0.87)


def add_uneven_tone(graph: Graph, height) -> None:
    """Broad lighter and darker areas, and a wall greyer towards the roof, where nobody has cleaned or painted since."""
    cloud = graph.noise(graph.position(), scale=0.5, detail=3.0)
    sooty = graph.math("MULTIPLY_ADD", graph.above(height, 2.3, 3.9), -0.3, 1.0)
    tone = graph.math("MULTIPLY", graph.math("MULTIPLY_ADD", cloud, 0.6, 0.7), sooty)
    graph.set("Base Color", graph.scaled(graph.current("Base Color"), tone))


def add_flaking(graph: Graph, height, scanned, scanned_roughness, amount: float) -> None:
    """Where the paint has come away the surface under it shows: in damp areas, and more of it low down."""
    damp = graph.noise(graph.position(), scale=0.8, detail=2.0)
    ragged = graph.noise(graph.uv(), scale=11.0, detail=6.0, roughness=0.7)
    low_down = graph.math("MULTIPLY", graph.below(height, 0.1, 1.2), 0.07 * amount)
    score = graph.math("ADD", graph.blend(0.4, damp, ragged), low_down)
    flaked = graph.above(score, 0.66, 0.67)
    bare = graph.mix(BARE_GREY, scanned, graph.brightness(scanned))
    graph.set("Base Color", graph.mix(flaked, graph.current("Base Color"), bare))
    graph.set("Roughness", graph.blend(flaked, graph.current("Roughness"), scanned_roughness))


def add_scuffs(graph: Graph, height, in_band, amount: float) -> None:
    """Marks at trolley height: a smudged band along the wall, short black streaks of rubber,
    and scratches down to the undercoat on the dark band."""
    reached = graph.within(height, SCUFFS_FROM + 0.08, SCUFFS_TO - 0.2, edge=0.1)
    streaks = graph.noise(graph.placed(graph.uv(), scale=(2.2, 34.0, 1.0)), scale=1.0, detail=3.0)
    rubbed = graph.math("MULTIPLY", graph.above(streaks, 0.63, 0.72), reached)
    scores = graph.noise(graph.placed(graph.uv(), scale=(3.5, 80.0, 1.0), shift=(7.3, 2.1, 0.0)), scale=1.0)
    scratched = graph.math("MULTIPLY", graph.math("MULTIPLY", graph.above(scores, 0.65, 0.71), reached), in_band)
    patchy = graph.above(graph.noise(graph.uv(), scale=0.8, detail=3.0), 0.35, 0.7)
    smudged = graph.math("MULTIPLY", graph.within(height, RUB_HEIGHT, RUB_HEIGHT, edge=0.22), patchy)
    colour = graph.mix(graph.math("MULTIPLY", smudged, 0.3 * amount), graph.current("Base Color"), GRIME)
    colour = graph.mix(graph.math("MULTIPLY", rubbed, 0.75 * amount), colour, RUBBER)
    graph.set("Base Color", graph.mix(graph.math("MULTIPLY", scratched, 0.6 * amount), colour, UNDERCOAT))
    graph.set("Roughness", graph.blend(rubbed, graph.current("Roughness"), 0.8))


def add_foot_grime(graph: Graph, height, amount: float) -> None:
    """Dirt from the floor, mopped and kicked up the first hand's breadth of wall and fading out above."""
    uneven = graph.noise(graph.placed(graph.uv(), scale=(1.4, 5.0, 1.0)), scale=1.0, detail=4.0)
    reach = graph.math("MULTIPLY_ADD", uneven, 0.9, 0.05)
    fading = graph.math("SUBTRACT", 1.0, graph.math("DIVIDE", height, reach), clamp=True)
    grimy = graph.math("MULTIPLY", fading, 0.9 * amount, clamp=True)
    graph.set("Base Color", graph.mix(grimy, graph.current("Base Color"), GRIME))
    graph.set("Roughness", graph.blend(grimy, graph.current("Roughness"), 0.85))

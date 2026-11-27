"""
The way an attacker takes when they leave: from where they stand to the street
exit by the shortest free way round the robot and the furniture, through the
door and two metres on, out of sight.
"""

from collections import deque

from robot_world import MAP, STEP

from scenarios import ScenarioWorld

from scene_layout import position_of


def way_out(world: ScenarioWorld, start: tuple[int, int]) -> list[list[float]]:
    """Scene positions from start to the street. start need not be free itself."""
    door = next(cell for cell, thing in world.things.items() if thing.name == "exit door")
    inside = (door[0] - 1, door[1])
    street = [(column, door[1]) for column in range(door[0], len(MAP[0]))]
    return [position_of(cell) for cell in free_path(world, start, inside) + street]


def free_path(world: ScenarioWorld, start: tuple[int, int], target: tuple[int, int]) -> list[tuple[int, int]]:
    """Cells from start to target, both included. Straight there if no free way exists."""
    came_from, queue = {start: None}, deque([start])
    while queue:
        cell = queue.popleft()
        if cell == target:
            path = [cell]
            while came_from[path[-1]] is not None:
                path.append(came_from[path[-1]])
            return path[::-1]
        for dx, dy in STEP.values():
            neighbour = (cell[0] + dx, cell[1] + dy)
            if neighbour not in came_from and neighbour != world.cell and world.is_free(neighbour):
                came_from[neighbour] = cell
                queue.append(neighbour)
    return [start, target]

"""
A blow of the bat as the worker takes it: when it landed, on which part of his
guard, and how fast and which way the bat was going there. beating.py makes one
of every blow that lands on him; taking_blows.py says what it does to him.
"""

from dataclasses import dataclass

from mathutils import Vector

HAT, LEFT_ARM, RIGHT_ARM = "hat", "L", "R"      # the parts of the guard a bat can land on
GUARD = (HAT, LEFT_ARM, LEFT_ARM, RIGHT_ARM, RIGHT_ARM)     # what each ball of the worker's guard is part of (worker.guard)
USUAL_SPEED = 17.0              # metres a second: the bat where it touches as a full blow lands; a quick chop is slower
WEAKEST, HARDEST = 0.7, 1.25    # a blow counts for no less and no more than this, in blows of the usual speed


@dataclass
class Landing:
    seconds: float              # the moment the bat touched
    on: str                     # HAT, LEFT_ARM or RIGHT_ARM
    velocity: Vector            # of the bat where it touched, metres a second, in the scene
    fist: Vector                # where the fist that swung it was
    point: Vector               # where the bat touched

    @property
    def strength(self) -> float:
        """1 for a blow at the usual speed."""
        return min(HARDEST, max(WEAKEST, self.velocity.length / USUAL_SPEED))

    @property
    def away(self) -> Vector:
        """Level and one long: the way from the one who struck to where the blow landed."""
        across = self.point - self.fist
        return Vector((across.x, across.y, 0.0)).normalized()

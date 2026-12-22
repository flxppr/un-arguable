"""A spring, for the island's stretch. Unlike a timed animation it can change its mind halfway:
a new target picks up from the current place and speed."""

from __future__ import annotations

import math


class Spring:
    STEP = 1 / 240   # small fixed steps, so a slow frame can't blow it up

    def __init__(self, value: float, stiffness: float = 260, damping: float = 0.68):
        """`damping` 1 stops without bouncing; lower bounces more."""
        self.value = self.target = float(value)
        self.speed = 0.0
        self.stiffness = stiffness
        self.friction = 2 * damping * math.sqrt(stiffness)

    def step(self, dt: float) -> bool:
        """Move on by `dt` seconds. True while still moving."""
        if self.value == self.target and self.speed == 0:
            return False
        for _ in range(max(1, round(min(dt, 0.1) / self.STEP))):
            self.speed += ((self.target - self.value) * self.stiffness - self.speed * self.friction) * self.STEP
            self.value += self.speed * self.STEP
        if abs(self.target - self.value) < 0.1 and abs(self.speed) < 2:
            self.value, self.speed = self.target, 0.0
            return False
        return True

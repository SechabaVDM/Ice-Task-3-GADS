from __future__ import annotations

import pygame

from .world_data import BodyData, WorldData


class Player:
    SPEED = 180
    SIZE = 22

    def __init__(self, x: float, y: float) -> None:
        self.x = x
        self.y = y
        self.facing = pygame.Vector2(0, 1)

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.SIZE // 2),
            int(self.y - self.SIZE // 2),
            self.SIZE,
            self.SIZE,
        )

    def move(self, world: WorldData, dx: float, dy: float, dt: float) -> None:
        if dx or dy:
            self.facing = pygame.Vector2(dx, dy)
            if self.facing.length_squared() > 0:
                self.facing = self.facing.normalize()

        for axis, delta in ((0, dx * self.SPEED * dt), (1, dy * self.SPEED * dt)):
            if axis == 0:
                self.x += delta
            else:
                self.y += delta
            if self._collides(world):
                if axis == 0:
                    self.x -= delta
                else:
                    self.y -= delta

    def _collides(self, world: WorldData) -> bool:
        r = self.rect.inflate(4, 4)
        corners = [
            (r.left, r.top),
            (r.right, r.top),
            (r.left, r.bottom),
            (r.right, r.bottom),
        ]
        ts = world.tile_size
        for px, py in corners:
            gx, gy = int(px // ts), int(py // ts)
            if world.is_wall(gx, gy):
                return True
        return False


class BodySprite:
    INTERACT_RANGE = 56

    def __init__(self, data: BodyData, tile_size: int) -> None:
        self.data = data
        self.tile_size = tile_size
        self.x = data.grid_x * tile_size + tile_size // 2
        self.y = data.grid_y * tile_size + tile_size // 2

    @property
    def rect(self) -> pygame.Rect:
        s = 28
        return pygame.Rect(int(self.x - s // 2), int(self.y - s // 2), s, s)

    def distance_to(self, player: Player) -> float:
        return pygame.Vector2(self.x, self.y).distance_to(
            pygame.Vector2(player.x, player.y)
        )

    def in_range(self, player: Player) -> bool:
        return self.distance_to(player) <= self.INTERACT_RANGE


class GhostSprite:
    def __init__(self, body: BodySprite) -> None:
        self.body = body
        self.x = body.x
        self.y = body.y - 20
        self.phase = 0.0

    def update(self, dt: float) -> None:
        self.phase += dt * 3
        offset = pygame.math.Vector2(0, 4).rotate(self.phase * 40).y
        self.y = self.body.y - 24 + offset

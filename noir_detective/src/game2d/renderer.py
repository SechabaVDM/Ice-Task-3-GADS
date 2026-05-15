from __future__ import annotations

import pygame

from .entities import BodySprite, GhostSprite, Player
from .retro import INTERNAL_H, INTERNAL_W, pixel_font
from .world_data import WorldData

# Retro 8-bit palette
COLORS = {
    "#": (28, 28, 48),
    ".": (48, 48, 72),
    "+": (72, 56, 48),
    "A": (40, 44, 60),
    "B": (64, 40, 48),
    "C": (56, 40, 72),
    "D": (36, 52, 68),
    "H": (60, 56, 72),
    "P": (68, 60, 52),
    "W": (44, 48, 56),
}


class WorldRenderer:
    def __init__(self, world: WorldData) -> None:
        self.world = world

    def draw_map(self, surface: pygame.Surface, camera: pygame.Vector2) -> None:
        ts = self.world.tile_size
        w, h = surface.get_size()
        start_gx = max(0, int(camera.x // ts) - 1)
        start_gy = max(0, int(camera.y // ts) - 1)
        end_gx = min(self.world.map_width, start_gx + w // ts + 3)
        end_gy = min(self.world.map_height, start_gy + h // ts + 3)

        for gy in range(start_gy, end_gy):
            row = self.world.tiles[gy]
            for gx in range(start_gx, min(len(row), end_gx)):
                ch = row[gx]
                color = COLORS.get(ch, COLORS["."])
                px = int(gx * ts - camera.x)
                py = int(gy * ts - camera.y)
                rect = pygame.Rect(px, py, ts, ts)
                pygame.draw.rect(surface, color, rect)
                # Pixel dither on floor
                if ch in ".ABCDHPW" and (gx + gy) % 2 == 0:
                    pygame.draw.rect(
                        surface,
                        tuple(max(0, c - 8) for c in color),
                        rect.inflate(-ts // 2, -ts // 2),
                    )
                if ch == "+":
                    pygame.draw.rect(surface, (100, 80, 60), rect.inflate(-18, -18))

    def draw_body(
        self,
        surface: pygame.Surface,
        camera: pygame.Vector2,
        body: BodySprite,
        near: bool,
    ) -> None:
        px = int(body.x - camera.x)
        py = int(body.y - camera.y)
        # Retro corpse (always visible)
        pygame.draw.rect(surface, (120, 40, 50), (px - 10, py, 20, 6))
        pygame.draw.rect(surface, (200, 180, 160), (px - 4, py - 8, 8, 8))
        pygame.draw.line(surface, (80, 30, 40), (px - 8, py + 2), (px + 8, py + 2), 2)
        # X eyes
        pygame.draw.line(surface, (40, 20, 30), (px - 3, py - 6), (px - 1, py - 4), 1)
        pygame.draw.line(surface, (40, 20, 30), (px - 1, py - 6), (px - 3, py - 4), 1)

        if near:
            font = pixel_font(11)
            txt = font.render("[E] TALK", True, (255, 255, 120))
            surface.blit(txt, (px - txt.get_width() // 2, py - 22))

    def draw_ghost(
        self,
        surface: pygame.Surface,
        camera: pygame.Vector2,
        ghost: GhostSprite,
    ) -> None:
        px = int(ghost.x - camera.x)
        py = int(ghost.y - camera.y)
        for i in range(3):
            pygame.draw.rect(
                surface,
                (100, 200, 255),
                (px - 6 + i, py - 18 + i * 2, 12 - i * 2, 14 - i),
                1,
            )
        pygame.draw.rect(surface, (180, 230, 255), (px - 4, py - 20, 8, 8))

    def draw_player(
        self,
        surface: pygame.Surface,
        camera: pygame.Vector2,
        player: Player,
    ) -> None:
        px = int(player.x - camera.x)
        py = int(player.y - camera.y)
        # 8-bit detective
        pygame.draw.rect(surface, (60, 70, 100), (px - 6, py - 4, 12, 10))
        pygame.draw.rect(surface, (220, 190, 160), (px - 4, py - 12, 8, 8))
        pygame.draw.rect(surface, (30, 30, 40), (px - 6, py - 16, 12, 4))

    def draw_vignette(self, surface: pygame.Surface) -> None:
        border = pygame.Surface((INTERNAL_W, INTERNAL_H), pygame.SRCALPHA)
        border.fill((0, 0, 0, 0))
        pygame.draw.rect(border, (0, 0, 0, 80), border.get_rect(), width=12)
        surface.blit(border, (0, 0))

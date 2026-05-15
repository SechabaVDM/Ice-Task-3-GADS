from __future__ import annotations

import pygame

# Logical resolution (scaled up with nearest-neighbor for chunky pixels)
INTERNAL_W = 400
INTERNAL_H = 300
SCALE = 2


def display_size() -> tuple[int, int]:
    return INTERNAL_W * SCALE, INTERNAL_H * SCALE


def pixel_font(size: int) -> pygame.font.Font:
    for name in ("Courier New", "Consolas", "monospace"):
        path = pygame.font.match_font(name)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.Font(None, size)


def blit_scaled(screen: pygame.Surface, virtual: pygame.Surface) -> None:
    scaled = pygame.transform.scale(virtual, display_size())
    screen.blit(scaled, (0, 0))


def draw_scanlines(surface: pygame.Surface) -> None:
    w, h = surface.get_size()
    for y in range(0, h, 3):
        pygame.draw.line(surface, (0, 0, 0), (0, y), (w, y))

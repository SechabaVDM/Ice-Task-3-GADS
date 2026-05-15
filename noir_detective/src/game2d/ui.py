from __future__ import annotations

import pygame

from .retro import INTERNAL_H, INTERNAL_W, pixel_font


class TypewriterBubble:
    """Single speech bubble with character-by-character reveal."""

    def __init__(
        self,
        speaker: str,
        full_text: str,
        *,
        chars_per_second: float = 32.0,
        color: tuple[int, int, int] = (220, 230, 255),
    ) -> None:
        self.speaker = speaker
        self.full_text = full_text
        self.color = color
        self.chars_per_second = chars_per_second
        self.visible_chars = 0
        self._timer = 0.0
        self.complete = not full_text

    def update(self, dt: float) -> None:
        if self.complete:
            return
        self._timer += dt
        step = 1.0 / max(1.0, self.chars_per_second)
        while self._timer >= step and not self.complete:
            self._timer -= step
            self.visible_chars += 1
            if self.visible_chars >= len(self.full_text):
                self.complete = True

    def skip(self) -> None:
        self.visible_chars = len(self.full_text)
        self.complete = True

    @property
    def visible_text(self) -> str:
        return self.full_text[: self.visible_chars]

    @property
    def is_typing(self) -> bool:
        return not self.complete


class BodySpeechUI:
    """Speech bubbles anchored above a body in world space."""

    PRESET_QUESTIONS = [
        "How did you die?",
        "Who killed you?",
        "Where did it happen?",
        "Last thing you saw?",
    ]

    BOX_W = 168
    LINE_H = 13
    PAD = 6

    def __init__(self) -> None:
        self.font = pixel_font(11)
        self.font_lg = pixel_font(12)
        self.victim_name = ""
        self.bubble: TypewriterBubble | None = None
        self.waiting_ollama = False
        self._wait_timer = 0.0
        self.custom_input = False
        self.input_buffer = ""
        self.selected_preset = 0
        self.show_prompts = True

    def open_talk(self, victim_name: str, examine_text: str) -> None:
        self.victim_name = victim_name
        self.waiting_ollama = False
        self.custom_input = False
        self.show_prompts = False
        self.bubble = TypewriterBubble(
            victim_name.upper(),
            examine_text,
            chars_per_second=28.0,
            color=(200, 220, 255),
        )

    def show_player_ask(self, question: str) -> None:
        self.show_prompts = False
        self.bubble = TypewriterBubble(
            "YOU",
            question,
            chars_per_second=40.0,
            color=(180, 255, 200),
        )

    def show_ghost_reply(self, reply: str) -> None:
        self.waiting_ollama = False
        self.show_prompts = False
        self.bubble = TypewriterBubble(
            self.victim_name.upper(),
            reply,
            chars_per_second=30.0,
            color=(200, 230, 255),
        )

    def set_waiting(self, waiting: bool) -> None:
        self.waiting_ollama = waiting
        if waiting:
            self.bubble = None
            self._wait_timer = 0.0
            self.show_prompts = False

    def update(self, dt: float) -> None:
        if self.waiting_ollama:
            self._wait_timer += dt
            return
        if self.bubble:
            self.bubble.update(dt)
            if self.bubble.complete and not self.custom_input:
                self.show_prompts = True

    def can_accept_input(self) -> bool:
        if self.waiting_ollama:
            return False
        if self.custom_input:
            return True
        if self.bubble and self.bubble.is_typing:
            return False
        return True

    def skip_typewriter(self) -> bool:
        """Returns True if skipped typing; False if nothing to skip."""
        if self.bubble and self.bubble.is_typing:
            self.bubble.skip()
            self.show_prompts = True
            return True
        return False

    def _wrap_visible(self, text: str, width: int) -> list[str]:
        words = text.split()
        lines: list[str] = []
        current = ""
        for word in words:
            test = f"{current} {word}".strip()
            if len(test) <= width:
                current = test
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines or [""]

    def _bubble_height(self, line_count: int, has_title: bool) -> int:
        h = self.PAD * 2 + line_count * self.LINE_H
        if has_title:
            h += 14
        return max(36, h)

    def draw(
        self,
        surface: pygame.Surface,
        camera: pygame.Vector2,
        anchor_x: float,
        anchor_y: float,
    ) -> None:
        screen_x = anchor_x - camera.x
        screen_y = anchor_y - camera.y

        if self.waiting_ollama:
            self._draw_bubble(
                surface,
                screen_x,
                screen_y - 44,
                self.victim_name.upper(),
                self._waiting_dots(),
                (160, 200, 255),
            )
            return

        if self.bubble:
            self._draw_bubble(
                surface,
                screen_x,
                screen_y - 44,
                self.bubble.speaker,
                self.bubble.visible_text,
                self.bubble.color,
                show_cursor=self.bubble.is_typing,
            )

        if self.show_prompts and not self.custom_input:
            self._draw_prompt_strip(surface, screen_x, screen_y + 8)

        if self.custom_input:
            self._draw_input_bubble(surface, screen_x, screen_y - 70)

    def _waiting_dots(self) -> str:
        n = int(self._wait_timer * 4) % 4
        return "." * (n + 1)

    def _draw_bubble(
        self,
        surface: pygame.Surface,
        cx: float,
        cy: float,
        speaker: str,
        text: str,
        text_color: tuple[int, int, int],
        show_cursor: bool = False,
    ) -> None:
        display = text + ("|" if show_cursor and int(pygame.time.get_ticks() / 400) % 2 == 0 else "")
        lines = self._wrap_visible(display, 24)
        box_h = self._bubble_height(len(lines), has_title=True)
        box_w = self.BOX_W

        bx = int(cx - box_w // 2)
        by = int(cy - box_h)
        bx = max(4, min(bx, INTERNAL_W - box_w - 4))
        by = max(28, min(by, INTERNAL_H - box_h - 20))

        rect = pygame.Rect(bx, by, box_w, box_h)
        pygame.draw.rect(surface, (12, 14, 28), rect)
        pygame.draw.rect(surface, (255, 255, 255), rect, 2)
        pygame.draw.rect(surface, (70, 70, 110), rect.inflate(-3, -3), 1)

        # Tail pointing down toward body
        tail_cx = int(cx)
        tail_cx = max(rect.left + 12, min(tail_cx, rect.right - 12))
        pygame.draw.polygon(
            surface,
            (12, 14, 28),
            [(tail_cx - 6, rect.bottom), (tail_cx + 6, rect.bottom), (tail_cx, rect.bottom + 8)],
        )
        pygame.draw.line(surface, (255, 255, 255), (tail_cx - 6, rect.bottom), (tail_cx, rect.bottom + 8), 1)
        pygame.draw.line(surface, (255, 255, 255), (tail_cx + 6, rect.bottom), (tail_cx, rect.bottom + 8), 1)

        y = rect.top + self.PAD
        title = self.font_lg.render(speaker[:14], True, (255, 220, 100))
        surface.blit(title, (rect.left + self.PAD, y))
        y += 14

        for line in lines:
            surf = self.font.render(line, True, text_color)
            surface.blit(surf, (rect.left + self.PAD, y))
            y += self.LINE_H

    def _draw_prompt_strip(self, surface: pygame.Surface, cx: float, cy: float) -> None:
        w, h = 140, 28
        bx = int(cx - w // 2)
        by = int(cy)
        bx = max(4, min(bx, INTERNAL_W - w - 4))
        rect = pygame.Rect(bx, by, w, h)
        pygame.draw.rect(surface, (20, 20, 36), rect)
        pygame.draw.rect(surface, (120, 120, 160), rect, 1)
        hint = self.font.render("1-4 ask  C type", True, (140, 140, 160))
        surface.blit(hint, (rect.left + 4, rect.top + 4))
        q = self.PRESET_QUESTIONS[self.selected_preset][:18]
        qs = self.font.render(q, True, (255, 255, 120))
        surface.blit(qs, (rect.left + 4, rect.top + 14))

    def _draw_input_bubble(self, surface: pygame.Surface, cx: float, cy: float) -> None:
        text = f">{self.input_buffer}_"
        self._draw_bubble(surface, cx, cy, "YOU", text, (180, 255, 180), show_cursor=True)

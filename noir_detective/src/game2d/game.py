from __future__ import annotations

import enum
import json
import threading
from pathlib import Path

import pygame

from .entities import BodySprite, GhostSprite, Player
from .ollama_client import OllamaClient
from .renderer import WorldRenderer
from .retro import (
    INTERNAL_H,
    INTERNAL_W,
    blit_scaled,
    display_size,
    draw_scanlines,
    pixel_font,
)
from .ui import BodySpeechUI
from .world_data import WorldData


class GameState(enum.Enum):
    INTRO = "intro"
    PLAYING = "playing"
    TALK = "talk"


class PhantomGame:
    def __init__(self, world_path: Path, save_path: Path | None = None) -> None:
        self.world = WorldData.load(world_path)
        self.save_path = save_path or world_path.parent.parent / "saves" / "phantom_2d.json"
        self.ollama = OllamaClient(model=self.world.ollama_model)
        ts = self.world.tile_size
        sx, sy = self.world.player_spawn
        self.player = Player(sx * ts + ts // 2, sy * ts + ts // 2)
        self.bodies = [BodySprite(b, ts) for b in self.world.bodies]
        self.ghost: GhostSprite | None = None
        self.active_body: BodySprite | None = None
        self.renderer = WorldRenderer(self.world)
        self.ui = BodySpeechUI()
        self.state = GameState.INTRO
        self.camera = pygame.Vector2(0, 0)
        self.clock = pygame.time.Clock()
        self._ollama_result: str | None = None
        self._ollama_busy = False
        self._pending_reply: str | None = None
        self._load_progress()
        self._intro_lines = self._wrap(self.world.intro)
        self._intro_bubble: str | None = None
        self._intro_char = 0
        self._intro_timer = 0.0

    def _wrap(self, text: str) -> list[str]:
        words = text.split()
        lines, cur = [], ""
        for w in words:
            t = f"{cur} {w}".strip()
            if len(t) <= 42:
                cur = t
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        return lines

    def _load_progress(self) -> None:
        if not self.save_path.is_file():
            return
        try:
            with self.save_path.open(encoding="utf-8") as f:
                data = json.load(f)
            for entry in data.get("bodies", []):
                for body in self.bodies:
                    if body.data.id == entry["id"]:
                        body.data.talked = entry.get("talked", False)
                        body.data.ghost_lines = list(entry.get("ghost_lines", []))
        except (json.JSONDecodeError, OSError, KeyError):
            pass

    def _save_progress(self) -> None:
        self.save_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "world_id": self.world.id,
            "bodies": [
                {
                    "id": b.data.id,
                    "talked": b.data.talked,
                    "ghost_lines": b.data.ghost_lines,
                }
                for b in self.bodies
            ],
        }
        with self.save_path.open("w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)

    def run(self) -> None:
        pygame.init()
        pygame.display.set_caption("NOIR DETECTIVE")
        screen = pygame.display.set_mode(display_size())
        virtual = pygame.Surface((INTERNAL_W, INTERNAL_H))
        running = True

        while running:
            dt = self.clock.tick(60) / 1000.0

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    running = self._on_keydown(event.key)

            self._update(dt)
            self._poll_ollama()

            virtual.fill((20, 20, 36))
            self.renderer.draw_map(virtual, self.camera)

            for body in self.bodies:
                near = body.in_range(self.player)
                self.renderer.draw_body(virtual, self.camera, body, near)

            if self.ghost and self.state == GameState.TALK:
                self.ghost.update(dt)
                self.renderer.draw_ghost(virtual, self.camera, self.ghost)

            self.renderer.draw_player(virtual, self.camera, self.player)

            if self.state == GameState.TALK and self.active_body:
                self.ui.draw(
                    virtual,
                    self.camera,
                    self.active_body.x,
                    self.active_body.y,
                )

            self.renderer.draw_vignette(virtual)
            self._draw_hud(virtual)

            if self.state == GameState.INTRO:
                self._draw_intro(virtual, dt)

            draw_scanlines(virtual)
            blit_scaled(screen, virtual)
            pygame.display.flip()

        self._save_progress()
        pygame.quit()

    def _nearest_body(self) -> BodySprite | None:
        best: BodySprite | None = None
        best_d = 9999.0
        for body in self.bodies:
            if body.in_range(self.player):
                d = body.distance_to(self.player)
                if d < best_d:
                    best_d = d
                    best = body
        return best

    def _update(self, dt: float) -> None:
        if self.state == GameState.PLAYING:
            keys = pygame.key.get_pressed()
            dx = float(
                (keys[pygame.K_d] or keys[pygame.K_RIGHT])
                - (keys[pygame.K_a] or keys[pygame.K_LEFT])
            )
            dy = float(
                (keys[pygame.K_s] or keys[pygame.K_DOWN])
                - (keys[pygame.K_w] or keys[pygame.K_UP])
            )
            self.player.move(self.world, dx, dy, dt)
        elif self.state == GameState.TALK:
            self.ui.update(dt)
            if self._ollama_busy and self._ollama_result is None:
                if not self.ui.bubble or self.ui.bubble.complete:
                    if not self.ui.waiting_ollama:
                        self.ui.set_waiting(True)
            if self._pending_reply and (
                not self.ui.bubble or self.ui.bubble.complete
            ):
                self.ui.show_ghost_reply(self._pending_reply)
                self._pending_reply = None
        elif self.state == GameState.INTRO:
            self._update_intro_typewriter(dt)
        self._update_camera()

    def _update_intro_typewriter(self, dt: float) -> None:
        if not self._intro_lines:
            return
        full = " ".join(self._intro_lines)
        if self._intro_bubble is None:
            self._intro_bubble = full
        if self._intro_char < len(full):
            self._intro_timer += dt
            while self._intro_timer >= 0.03 and self._intro_char < len(full):
                self._intro_timer -= 0.03
                self._intro_char += 1

    def _update_camera(self) -> None:
        focus = self.active_body if self.state == GameState.TALK and self.active_body else self.player
        target_x = focus.x - INTERNAL_W / 2
        target_y = focus.y - INTERNAL_H / 2
        max_x = self.world.map_width * self.world.tile_size - INTERNAL_W
        max_y = self.world.map_height * self.world.tile_size - INTERNAL_H
        self.camera.x += (target_x - self.camera.x) * 0.15
        self.camera.y += (target_y - self.camera.y) * 0.15
        self.camera.x = max(0, min(self.camera.x, max(0, max_x)))
        self.camera.y = max(0, min(self.camera.y, max(0, max_y)))

    def _on_keydown(self, key: int) -> bool:
        if key == pygame.K_ESCAPE:
            if self.state == GameState.TALK:
                self.state = GameState.PLAYING
                self.ghost = None
                self.active_body = None
                return True
            if self.state == GameState.PLAYING:
                return False
            return True

        if self.state == GameState.INTRO:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                if self._intro_char < len(" ".join(self._intro_lines)):
                    self._intro_char = 9999
                else:
                    self.state = GameState.PLAYING
            return True

        if self.state == GameState.TALK:
            return self._talk_key(key)

        if key == pygame.K_e:
            self._talk_to_body()
        return True

    def _talk_to_body(self) -> None:
        body = self._nearest_body()
        if not body:
            return
        self.active_body = body
        body.data.talked = True
        self.ghost = GhostSprite(body)
        self.ui.open_talk(body.data.name, body.data.examine_text)
        self.state = GameState.TALK
        self._save_progress()

    def _talk_key(self, key: int) -> bool:
        if key in (pygame.K_RETURN, pygame.K_SPACE):
            if self.ui.skip_typewriter():
                return True

        if not self.ui.can_accept_input():
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.ui.skip_typewriter()
            return True

        if self._ollama_busy:
            return True

        if self.ui.custom_input:
            if key == pygame.K_RETURN:
                q = self.ui.input_buffer.strip()
                self.ui.input_buffer = ""
                self.ui.custom_input = False
                if q:
                    self._ask(q)
            elif key == pygame.K_BACKSPACE:
                self.ui.input_buffer = self.ui.input_buffer[:-1]
            elif key == pygame.K_ESCAPE:
                self.ui.custom_input = False
            else:
                ch = pygame.key.name(key)
                if len(ch) == 1:
                    self.ui.input_buffer += ch
            return True

        if key == pygame.K_c:
            self.ui.custom_input = True
            self.ui.input_buffer = ""
            self.ui.show_prompts = False
            return True

        if key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
            idx = key - pygame.K_1
            self._ask(BodySpeechUI.PRESET_QUESTIONS[idx])
            return True

        if key == pygame.K_UP:
            self.ui.selected_preset = (self.ui.selected_preset - 1) % 4
        elif key == pygame.K_DOWN:
            self.ui.selected_preset = (self.ui.selected_preset + 1) % 4
        elif key == pygame.K_RETURN:
            self._ask(BodySpeechUI.PRESET_QUESTIONS[self.ui.selected_preset])
        return True

    def _ask(self, question: str) -> None:
        if not self.active_body or self._ollama_busy:
            return
        self.ui.show_player_ask(question)
        self._ollama_busy = True
        body = self.active_body

        def worker() -> None:
            self._ollama_result = self.ollama.ghost_reply(
                body.data.name,
                body.data.death_canon,
                question,
                body.data.ghost_lines,
            )

        threading.Thread(target=worker, daemon=True).start()

    def _poll_ollama(self) -> None:
        if not self._ollama_busy or self._ollama_result is None:
            return
        reply = self._ollama_result
        self._ollama_result = None
        self._ollama_busy = False
        if self.active_body:
            self.active_body.data.ghost_lines.append(f"Ghost: {reply}")
            if self.ui.bubble and self.ui.bubble.is_typing:
                self._pending_reply = reply
            else:
                self.ui.show_ghost_reply(reply)
            self._save_progress()

    def _draw_hud(self, surface: pygame.Surface) -> None:
        font = pixel_font(11)
        talked = sum(1 for b in self.bodies if b.data.talked)
        hud = f"DEAD:{talked}/{len(self.bodies)}  WASD  E TALK"
        if self.state == GameState.TALK:
            hud += "  SPACE skip"
        surface.blit(font.render(hud, True, (200, 200, 220)), (8, 6))

    def _draw_intro(self, surface: pygame.Surface, dt: float) -> None:
        font_lg = pixel_font(16)
        font = pixel_font(11)
        title = font_lg.render(self.world.title, True, (255, 220, 100))
        surface.blit(title, (INTERNAL_W // 2 - title.get_width() // 2, 24))

        full = " ".join(self._intro_lines)
        shown = full[: self._intro_char]
        if shown:
            self.ui._draw_bubble(
                surface,
                INTERNAL_W / 2,
                INTERNAL_H / 2 + 20,
                "DETECTIVE",
                shown,
                (200, 200, 220),
                show_cursor=self._intro_char < len(full),
            )

        hint = font.render("ENTER start / skip text", True, (255, 255, 120))
        surface.blit(hint, (INTERNAL_W // 2 - hint.get_width() // 2, INTERNAL_H - 24))

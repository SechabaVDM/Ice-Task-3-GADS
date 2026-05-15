from __future__ import annotations

import json
import random
import urllib.error
import urllib.request
from typing import Any


class OllamaClient:
    """Talks to a local Ollama server for ghost dialogue."""

    DEFAULT_URL = "http://localhost:11434/api/generate"

    def __init__(self, model: str = "llama3.2", base_url: str | None = None) -> None:
        self.model = model
        self.base_url = base_url or self.DEFAULT_URL
        self.available = False
        self._check()

    def _check(self) -> None:
        try:
            req = urllib.request.Request(
                "http://localhost:11434/api/tags",
                method="GET",
            )
            with urllib.request.urlopen(req, timeout=2) as resp:
                self.available = resp.status == 200
        except (urllib.error.URLError, TimeoutError, OSError):
            self.available = False

    def ghost_reply(
        self,
        victim_name: str,
        death_canon: str,
        detective_question: str,
        prior_lines: list[str] | None = None,
    ) -> str:
        history = ""
        if prior_lines:
            history = "Previous things you already said:\n" + "\n".join(
                f"- {line}" for line in prior_lines[-4:]
            )

        prompt = (
            f"You are the ghost of {victim_name}, speaking to a detective in a noir city.\n"
            f"RULES (strict):\n"
            f"- You may ONLY talk about how you died, when you died, where, and who might have killed you.\n"
            f"- Do NOT discuss the weather, the living world, philosophy, or anything unrelated to your death.\n"
            f"- If asked about something else, refuse briefly and repeat a detail about your death.\n"
            f"- 1 or 2 sentences only. First person. Haunted, fragmented tone.\n\n"
            f"Truth of your death (stay consistent):\n{death_canon}\n\n"
            f"{history}\n\n"
            f'Detective asks: "{detective_question}"\n\n'
            f"Ghost:"
        )
        return self._generate(prompt)

    def _generate(self, prompt: str) -> str:
        if not self.available:
            return self._fallback(prompt)

        payload: dict[str, Any] = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.7, "num_predict": 120},
        }
        try:
            data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                self.base_url,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            text = body.get("response", "").strip()
            return text or self._fallback(prompt)
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
            return self._fallback(prompt)

    def _fallback(self, prompt: str) -> str:
        lines = [
            "Cold... so cold. It was the knife between the presses — I never saw their face.",
            "The water filled my lungs. Someone pushed me from the pier.",
            "I drank the champagne and the room spun. Poison. She wanted the photos.",
            "The office door was locked. The shot was one breath after midnight.",
            "The rope tightened. I knew too much about the ledgers.",
        ]
        if "Ollama" not in prompt:
            pass
        return random.choice(lines) + " (Ollama offline — start with: ollama serve)"

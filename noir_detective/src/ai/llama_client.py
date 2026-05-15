from __future__ import annotations

import random
from pathlib import Path
from typing import Any

from .prompt_builder import PromptBuilder


class LlamaClient:
    """Wraps llama-cpp-python with graceful fallback when the model is unavailable."""

    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config
        self.enabled = bool(config.get("use_ai", True))
        self._llm = None
        self._load_attempted = False

    def _try_load(self) -> bool:
        if self._load_attempted:
            return self._llm is not None
        self._load_attempted = True
        if not self.enabled:
            return False

        model_path = Path(self.config.get("model_path", ""))
        if not model_path.is_file():
            print(
                f"\n  [AI] Model not found at '{model_path}'. "
                "Using scripted fallback text.\n"
            )
            self.enabled = False
            return False

        try:
            from llama_cpp import Llama

            self._llm = Llama(
                model_path=str(model_path),
                n_ctx=int(self.config.get("n_ctx", 4096)),
                n_gpu_layers=int(self.config.get("n_gpu_layers", 0)),
                verbose=False,
            )
            print(f"\n  [AI] Loaded local model: {model_path.name}\n")
            return True
        except ImportError:
            print(
                "\n  [AI] llama-cpp-python not installed. "
                "Run: pip install -r requirements.txt\n"
            )
            self.enabled = False
            return False
        except Exception as exc:
            print(f"\n  [AI] Could not load model: {exc}\n")
            self.enabled = False
            return False

    def complete(self, messages: list[dict[str, str]], max_tokens: int | None = None) -> str:
        if self._try_load() and self._llm is not None:
            return self._generate_chat(messages, max_tokens)
        return self._fallback_from_messages(messages)

    def _generate_chat(self, messages: list[dict[str, str]], max_tokens: int | None) -> str:
        assert self._llm is not None
        limit = max_tokens or int(self.config.get("max_tokens", 256))
        temp = float(self.config.get("temperature", 0.75))

        response = self._llm.create_chat_completion(
            messages=messages,
            max_tokens=limit,
            temperature=temp,
        )
        content = response["choices"][0]["message"]["content"]
        return content.strip()

    def _fallback_from_messages(self, messages: list[dict[str, str]]) -> str:
        user = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        pool = [
            "Rain needles the alley. Somewhere a siren dies young.",
            "Neon bleeds across wet brick. The city keeps its secrets.",
            "Cigarette smoke curls like a confession half-written.",
            "Footsteps echo — yours, or someone who knows you're close.",
            "The night smells of iron and cheap perfume.",
        ]
        if "Reply in first person" in user or "first person" in user.lower():
            replies = [
                "I already told you — I wasn't anywhere near there.",
                "You're fishing. I don't have to like your questions.",
                "Check the books if you don't believe me.",
                "I've got nothing else for you, detective.",
                "Say that again and I'll call my lawyer.",
            ]
            return random.choice(replies)
        if "examination note" in user.lower() or "examines:" in user:
            return (
                "You turn it over under the streetlamp. "
                "Details align — and something doesn't. You jot it in the notebook."
            )
        return random.choice(pool)

    def scene_description(
        self,
        case_title: str,
        scene_name: str,
        base_description: str,
        collected_clues: list[str],
        seed_detail: str,
    ) -> str:
        messages = PromptBuilder.scene_description(
            case_title, scene_name, base_description, collected_clues, seed_detail
        )
        return self.complete(messages)

    def clue_examination(
        self,
        case_title: str,
        scene_name: str,
        evidence_name: str,
        base_description: str,
        tags: list[str],
    ) -> str:
        messages = PromptBuilder.randomized_clue(
            case_title, scene_name, evidence_name, base_description, tags
        )
        return self.complete(messages)

    def suspect_reply(
        self,
        case,
        suspect,
        player_line: str,
        topic: str | None,
        evidence_held: list[str],
    ) -> str:
        messages = PromptBuilder.suspect_reply(
            case, suspect, player_line, topic, evidence_held
        )
        return self.complete(messages)

    def reaction(self, suspect, event: str) -> str:
        messages = PromptBuilder.dynamic_reaction(suspect, event)
        return self.complete(messages, max_tokens=80)

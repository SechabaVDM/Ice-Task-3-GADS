from __future__ import annotations

from ..models.case import Case
from ..models.suspect import Suspect


class PromptBuilder:
    """Constructs consistent noir-style prompts for the local Llama model."""

    SYSTEM_NOIR = (
        "You are the narrative engine for a 1940s film-noir detective text game. "
        "Write in terse, atmospheric prose: rain, smoke, neon, moral gray. "
        "Stay in character. Never break the fourth wall. "
        "Keep responses under 120 words. No bullet lists."
    )

    @staticmethod
    def scene_description(
        case_title: str,
        scene_name: str,
        base_description: str,
        collected_clues: list[str],
        seed_detail: str,
    ) -> list[dict[str, str]]:
        clues = ", ".join(collected_clues) if collected_clues else "none yet"
        user = (
            f"Case: {case_title}. Location: {scene_name}.\n"
            f"Canonical facts: {base_description}\n"
            f"Detective already found: {clues}.\n"
            f"Add one fresh sensory detail inspired by: {seed_detail}.\n"
            "Describe the scene for the detective arriving now. Do not invent new suspects."
        )
        return [
            {"role": "system", "content": PromptBuilder.SYSTEM_NOIR},
            {"role": "user", "content": user},
        ]

    @staticmethod
    def randomized_clue(
        case_title: str,
        scene_name: str,
        evidence_name: str,
        base_description: str,
        tags: list[str],
    ) -> list[dict[str, str]]:
        tag_str = ", ".join(tags) if tags else "mystery"
        user = (
            f"Case: {case_title}. At {scene_name}, the detective examines: {evidence_name}.\n"
            f"True nature: {base_description}\n"
            f"Tags: {tag_str}.\n"
            "Write a vivid 2-3 sentence examination note. "
            "Include one concrete forensic or behavioral observation. "
            "Do not reveal the killer's name."
        )
        return [
            {"role": "system", "content": PromptBuilder.SYSTEM_NOIR},
            {"role": "user", "content": user},
        ]

    @staticmethod
    def suspect_reply(
        case: Case,
        suspect: Suspect,
        player_line: str,
        topic: str | None,
        evidence_held: list[str],
    ) -> list[dict[str, str]]:
        secrets_left = [s for s in suspect.secrets if s not in suspect.topics_discussed]
        user = (
            f"Case: {case.title}. Interrogation.\n"
            f"Suspect profile: {suspect.character_brief()}\n"
            f"Stress {suspect.stress}/100, trust {suspect.trust}/100, "
            f"hostility {suspect.hostility}/100.\n"
            f"Guilty: {'yes' if suspect.is_guilty else 'no'} — "
            f"{'deflect and lie subtly' if suspect.is_guilty else 'tell truth but hide embarrassing details'}.\n"
            f"Undisclosed secrets: {secrets_left or 'none'}.\n"
            f"Detective's evidence: {evidence_held or 'none'}.\n"
            f"Topic: {topic or 'general'}.\n"
            f"Detective says: \"{player_line}\"\n"
            f"Reply in first person as {suspect.name}. "
            "One paragraph. Match mood to stress level."
        )
        return [
            {"role": "system", "content": PromptBuilder.SYSTEM_NOIR},
            {"role": "user", "content": user},
        ]

    @staticmethod
    def dynamic_reaction(suspect: Suspect, event: str) -> list[dict[str, str]]:
        user = (
            f"{suspect.name} ({suspect.role}) just experienced: {event}.\n"
            f"Mood: {suspect.mood_label()}. Stress {suspect.stress}.\n"
            f"Give a short in-character reaction (1-2 sentences), first person."
        )
        return [
            {"role": "system", "content": PromptBuilder.SYSTEM_NOIR},
            {"role": "user", "content": user},
        ]

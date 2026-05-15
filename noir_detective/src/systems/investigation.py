from __future__ import annotations

import random

from ..ai.llama_client import LlamaClient
from ..models.case import Case
from ..models.player_state import PlayerState
from ..ui.console import Console
from .evidence_notebook import EvidenceNotebook


class InvestigationSystem:
    """Scene examination and travel."""

    SEED_DETAILS = [
        "a broken watch frozen at midnight",
        "lipstick on a discarded cigarette",
        "muddy shoe prints leading to the service elevator",
        "a receipt stamped fifteen minutes before the gunshot",
        "faded perfume on the curtain",
        "a security camera blind spot",
    ]

    def __init__(
        self,
        console: Console,
        ai: LlamaClient,
        notebook: EvidenceNotebook,
    ) -> None:
        self.console = console
        self.ai = ai
        self.notebook = notebook
        self._evidence_ai: dict[str, str] = {}

    @property
    def evidence_ai(self) -> dict[str, str]:
        return self._evidence_ai

    def restore_evidence_ai(self, data: dict[str, str]) -> None:
        self._evidence_ai = dict(data)

    def examine_scene(self, case: Case, state: PlayerState) -> None:
        scene = case.scenes[state.current_scene_id]
        state.examined_scenes.add(scene.id)

        self.console.section(scene.name.upper())
        clue_names = self.notebook.evidence_names(case, state)
        seed = random.choice(self.SEED_DETAILS)
        description = self.ai.scene_description(
            case.title,
            scene.name,
            scene.base_description,
            clue_names,
            seed,
        )
        self.console.narrator(description)

        if scene.evidence_ids:
            self.console.subsection("You can examine")
            for i, eid in enumerate(scene.evidence_ids, start=1):
                ev = case.evidence[eid]
                status = " [collected]" if eid in state.collected_evidence else ""
                self.console.print(f"  {i}. {ev.name}{status}")
            self.console.print(f"  {len(scene.evidence_ids) + 1}. Leave evidence alone")

            pick = self.console.prompt_int(
                "Examine",
                min_val=1,
                max_val=len(scene.evidence_ids) + 1,
            )
            if pick <= len(scene.evidence_ids):
                self._examine_evidence(case, state, scene.evidence_ids[pick - 1], scene.name)
        else:
            self.console.dim("Nothing more to dust for prints here.")

    def _examine_evidence(
        self,
        case: Case,
        state: PlayerState,
        evidence_id: str,
        scene_name: str,
    ) -> None:
        item = case.evidence.get(evidence_id)
        if not item:
            return

        if evidence_id not in self._evidence_ai:
            detail = self.ai.clue_examination(
                case.title,
                scene_name,
                item.name,
                item.description,
                item.tags,
            )
            self._evidence_ai[evidence_id] = detail
            item.ai_detail = detail

        self.console.highlight(item.name)
        self.console.narrator(self._evidence_ai[evidence_id])

        collected = self.notebook.collect(case, state, evidence_id)
        if collected:
            self.console.dim(f"Added to notebook: {collected.name}")

    def travel_menu(self, case: Case, state: PlayerState) -> bool:
        """Returns False if player backs out to main hub."""
        scene = case.scenes[state.current_scene_id]
        destinations = [
            case.scenes[sid]
            for sid in scene.connected_scenes
            if sid in case.scenes
        ]
        if not destinations:
            self.console.dim("No adjacent locations from here.")
            return True

        self.console.print("\nWhere to?")
        for i, dest in enumerate(destinations, start=1):
            self.console.print(f"  {i}. {dest.name}")
        self.console.print(f"  {len(destinations) + 1}. Stay put")

        pick = self.console.prompt_int(
            "Travel",
            min_val=1,
            max_val=len(destinations) + 1,
        )
        if pick <= len(destinations):
            state.current_scene_id = destinations[pick - 1].id
            self.console.dim(f"You head to {destinations[pick - 1].name}.")
        return True

    def list_suspects_here(self, case: Case, state: PlayerState) -> list[str]:
        scene = case.scenes[state.current_scene_id]
        return [sid for sid in scene.suspect_ids if sid in case.suspects]

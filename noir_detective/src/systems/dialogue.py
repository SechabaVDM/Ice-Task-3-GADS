from __future__ import annotations

from ..ai.llama_client import LlamaClient
from ..models.case import Case, DialogueChoice, DialogueNode
from ..models.player_state import PlayerState
from ..models.suspect import Suspect
from ..ui.console import Console
from .evidence_notebook import EvidenceNotebook


class DialogueSystem:
    """Branching interrogations with Llama-enhanced suspect replies."""

    def __init__(
        self,
        console: Console,
        ai: LlamaClient,
        notebook: EvidenceNotebook,
    ) -> None:
        self.console = console
        self.ai = ai
        self.notebook = notebook

    def interrogate(
        self,
        case: Case,
        suspect: Suspect,
        state: PlayerState,
        tree: dict[str, DialogueNode],
    ) -> None:
        state.interviewed_suspects.add(suspect.id)
        self.console.section(f"INTERROGATION — {suspect.name.upper()}")
        self.console.dim(f"{suspect.role} | Mood: {suspect.mood_label()}")

        node_id = "start"
        while node_id:
            node = tree.get(node_id)
            if not node:
                self.console.error("Dialogue broken. Returning to case.")
                break

            self._speak_node(case, suspect, state, node)

            if node.is_exit or not node.choices:
                break

            choice = self._pick_choice(case, state, suspect, node)
            if choice is None:
                break

            self._apply_choice(case, suspect, state, choice)
            node_id = choice.next_node

        self.console.dim(f"\n{suspect.name} stares into the smoke. Interview over.")

    def _speak_node(
        self,
        case: Case,
        suspect: Suspect,
        state: PlayerState,
        node: DialogueNode,
    ) -> None:
        if node.speaker == "detective":
            self.console.player(node.text)
            return

        if node.speaker == "suspect":
            event = f"During interrogation, say something in line with this: {node.text}"
            reply = self.ai.reaction(suspect, event)
            self.console.npc(suspect.name, reply)
            return

        self.console.narrator(node.text)

    def _pick_choice(
        self,
        case: Case,
        state: PlayerState,
        suspect: Suspect,
        node: DialogueNode,
    ) -> DialogueChoice | None:
        available: list[tuple[int, DialogueChoice]] = []
        for i, choice in enumerate(node.choices, start=1):
            if choice.requires_evidence and not state.has_evidence(choice.requires_evidence):
                continue
            available.append((i, choice))

        if not available:
            self.console.dim("No further angles. You step back.")
            return None

        self.console.blank()
        self.console.print("Your move:")
        labels: list[str] = []
        for idx, choice in available:
            lock = ""
            if choice.requires_evidence:
                ev = case.evidence.get(choice.requires_evidence)
                lock = f" [requires {ev.name if ev else choice.requires_evidence}]"
            labels.append(f"{idx}. {choice.text}{lock}")
            self.console.print(f"  {idx}. {choice.text}{lock}")
        labels.append(f"{len(available) + 1}. End interview")
        self.console.print(f"  {len(available) + 1}. End interview")

        pick = self.console.prompt_int(
            "Choose",
            min_val=1,
            max_val=len(available) + 1,
        )
        if pick > len(available):
            return None

        return available[pick - 1][1]

    def _apply_choice(
        self,
        case: Case,
        suspect: Suspect,
        state: PlayerState,
        choice: DialogueChoice,
    ) -> None:
        if not choice.next_node:
            return

        if choice.stress_delta:
            suspect.apply_pressure(choice.stress_delta)
        if choice.trust_delta:
            suspect.apply_trust(choice.trust_delta)
        if choice.topic:
            suspect.topics_discussed.add(choice.topic)

        if choice.requires_evidence:
            ev = case.evidence.get(choice.requires_evidence)
            if ev:
                self.console.player(f'You slide the {ev.name} across the table.')
                suspect.apply_pressure(15)
                event = f"Detective confronted them with evidence: {ev.name}"
                reaction = self.ai.reaction(suspect, event)
                self.console.npc(suspect.name, reaction)

        if choice.reveals_secret:
            suspect.topics_discussed.add(choice.reveals_secret)
            state.add_note(f"{suspect.name} revealed: {choice.reveals_secret}")
            self.console.highlight(f"Notebook: {choice.reveals_secret}")

        evidence = self.notebook.evidence_names(case, state)
        reply = self.ai.suspect_reply(
            case, suspect, choice.text, choice.topic, evidence
        )
        self.console.npc(suspect.name, reply)

        if suspect.stress >= 70 and suspect.is_guilty:
            self.console.dim("*Something cracks in their story.*")

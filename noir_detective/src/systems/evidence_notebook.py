from __future__ import annotations

from ..models.case import Case
from ..models.evidence import Evidence
from ..models.player_state import PlayerState
from ..ui.console import Console


class EvidenceNotebook:
    """Manages clue collection and notebook display."""

    def __init__(self, console: Console) -> None:
        self.console = console

    def collect(self, case: Case, state: PlayerState, evidence_id: str) -> Evidence | None:
        if evidence_id in state.collected_evidence:
            return None
        item = case.evidence.get(evidence_id)
        if not item:
            return None
        state.collected_evidence.add(evidence_id)
        state.add_note(f"Collected: {item.name}")
        return item

    def display(self, case: Case, state: PlayerState) -> None:
        self.console.section("DETECTIVE'S NOTEBOOK")
        if not state.collected_evidence:
            self.console.dim("Pages empty. The city offers nothing for free.")
            return

        for eid in sorted(state.collected_evidence):
            item = case.evidence[eid]
            self.console.print(item.display_entry())
            self.console.blank()

        if state.notebook_notes:
            self.console.subsection("Field Notes")
            for note in state.notebook_notes:
                self.console.dim(f"  • {note}")

        critical = case.required_evidence
        if critical:
            found = sum(1 for c in critical if c in state.collected_evidence)
            self.console.dim(
                f"\nCritical evidence: {found}/{len(critical)} "
                f"needed before a solid accusation."
            )

    def evidence_names(self, case: Case, state: PlayerState) -> list[str]:
        return [
            case.evidence[eid].name
            for eid in state.collected_evidence
            if eid in case.evidence
        ]

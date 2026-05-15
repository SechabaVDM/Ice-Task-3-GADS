from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class PlayerState:
    """Runtime progress for the active investigation."""

    case_id: str
    current_scene_id: str
    collected_evidence: set[str] = field(default_factory=set)
    examined_scenes: set[str] = field(default_factory=set)
    interviewed_suspects: set[str] = field(default_factory=set)
    wrong_accusations: int = 0
    accusations_made: list[str] = field(default_factory=list)
    notebook_notes: list[str] = field(default_factory=list)
    case_solved: bool = False
    ending_key: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "current_scene_id": self.current_scene_id,
            "collected_evidence": sorted(self.collected_evidence),
            "examined_scenes": sorted(self.examined_scenes),
            "interviewed_suspects": sorted(self.interviewed_suspects),
            "wrong_accusations": self.wrong_accusations,
            "accusations_made": self.accusations_made,
            "notebook_notes": self.notebook_notes,
            "case_solved": self.case_solved,
            "ending_key": self.ending_key,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PlayerState:
        return cls(
            case_id=data["case_id"],
            current_scene_id=data["current_scene_id"],
            collected_evidence=set(data.get("collected_evidence", [])),
            examined_scenes=set(data.get("examined_scenes", [])),
            interviewed_suspects=set(data.get("interviewed_suspects", [])),
            wrong_accusations=int(data.get("wrong_accusations", 0)),
            accusations_made=list(data.get("accusations_made", [])),
            notebook_notes=list(data.get("notebook_notes", [])),
            case_solved=bool(data.get("case_solved", False)),
            ending_key=data.get("ending_key"),
        )

    def has_evidence(self, evidence_id: str) -> bool:
        return evidence_id in self.collected_evidence

    def add_note(self, text: str) -> None:
        if text not in self.notebook_notes:
            self.notebook_notes.append(text)

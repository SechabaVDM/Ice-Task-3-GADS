from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Suspect:
    """A person of interest with personality and dynamic conversation state."""

    id: str
    name: str
    role: str
    personality: str
    alibi: str
    secrets: list[str] = field(default_factory=list)
    is_guilty: bool = False
    stress: int = 0
    trust: int = 50
    hostility: int = 20
    topics_discussed: set[str] = field(default_factory=set)
    lies_caught: int = 0

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Suspect:
        return cls(
            id=data["id"],
            name=data["name"],
            role=data["role"],
            personality=data["personality"],
            alibi=data["alibi"],
            secrets=list(data.get("secrets", [])),
            is_guilty=bool(data.get("is_guilty", False)),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "role": self.role,
            "personality": self.personality,
            "alibi": self.alibi,
            "secrets": self.secrets,
            "is_guilty": self.is_guilty,
            "stress": self.stress,
            "trust": self.trust,
            "hostility": self.hostility,
            "topics_discussed": sorted(self.topics_discussed),
            "lies_caught": self.lies_caught,
        }

    @classmethod
    def from_save_dict(cls, base: Suspect, data: dict[str, Any]) -> Suspect:
        s = cls.from_dict({**base.__dict__, **data})
        s.stress = int(data.get("stress", 0))
        s.trust = int(data.get("trust", 50))
        s.hostility = int(data.get("hostility", 20))
        s.topics_discussed = set(data.get("topics_discussed", []))
        s.lies_caught = int(data.get("lies_caught", 0))
        return s

    def mood_label(self) -> str:
        if self.stress >= 80:
            return "breaking"
        if self.hostility >= 70:
            return "hostile"
        if self.trust >= 70:
            return "cooperative"
        if self.stress >= 50:
            return "nervous"
        return "guarded"

    def apply_pressure(self, amount: int) -> None:
        self.stress = min(100, self.stress + amount)
        self.hostility = min(100, self.hostility + amount // 2)

    def apply_trust(self, amount: int) -> None:
        self.trust = min(100, max(0, self.trust + amount))
        self.hostility = max(0, self.hostility - amount // 3)

    def character_brief(self) -> str:
        return (
            f"{self.name} ({self.role}): {self.personality}. "
            f"Alibi: {self.alibi}. Mood: {self.mood_label()}."
        )

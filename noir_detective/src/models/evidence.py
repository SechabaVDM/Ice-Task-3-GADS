from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Evidence:
    """A clue or item stored in the detective's notebook."""

    id: str
    name: str
    description: str
    scene_id: str | None = None
    tags: list[str] = field(default_factory=list)
    is_critical: bool = False
    ai_detail: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Evidence:
        return cls(
            id=data["id"],
            name=data["name"],
            description=data["description"],
            scene_id=data.get("scene_id"),
            tags=list(data.get("tags", [])),
            is_critical=bool(data.get("is_critical", False)),
            ai_detail=data.get("ai_detail"),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "scene_id": self.scene_id,
            "tags": self.tags,
            "is_critical": self.is_critical,
            "ai_detail": self.ai_detail,
        }

    def display_entry(self) -> str:
        detail = self.ai_detail or self.description
        critical = " [CRITICAL]" if self.is_critical else ""
        tags = f" ({', '.join(self.tags)})" if self.tags else ""
        return f"{self.name}{critical}{tags}\n  {detail}"

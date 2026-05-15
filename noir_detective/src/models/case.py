from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .evidence import Evidence
from .suspect import Suspect


@dataclass
class DialogueChoice:
    text: str
    next_node: str
    requires_evidence: str | None = None
    stress_delta: int = 0
    trust_delta: int = 0
    reveals_secret: str | None = None
    topic: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DialogueChoice:
        return cls(
            text=data["text"],
            next_node=data["next_node"],
            requires_evidence=data.get("requires_evidence"),
            stress_delta=int(data.get("stress_delta", 0)),
            trust_delta=int(data.get("trust_delta", 0)),
            reveals_secret=data.get("reveals_secret"),
            topic=data.get("topic"),
        )


@dataclass
class DialogueNode:
    id: str
    speaker: str
    text: str
    choices: list[DialogueChoice] = field(default_factory=list)
    is_exit: bool = False

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DialogueNode:
        return cls(
            id=data["id"],
            speaker=data.get("speaker", "narrator"),
            text=data["text"],
            choices=[DialogueChoice.from_dict(c) for c in data.get("choices", [])],
            is_exit=bool(data.get("is_exit", False)),
        )


@dataclass
class Scene:
    id: str
    name: str
    base_description: str
    evidence_ids: list[str] = field(default_factory=list)
    suspect_ids: list[str] = field(default_factory=list)
    connected_scenes: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Scene:
        return cls(
            id=data["id"],
            name=data["name"],
            base_description=data["base_description"],
            evidence_ids=list(data.get("evidence_ids", [])),
            suspect_ids=list(data.get("suspect_ids", [])),
            connected_scenes=list(data.get("connected_scenes", [])),
        )


@dataclass
class Case:
    id: str
    title: str
    intro: str
    correct_suspect_id: str
    start_scene_id: str
    required_evidence: list[str]
    scenes: dict[str, Scene]
    suspects: dict[str, Suspect]
    evidence: dict[str, Evidence]
    dialogue_trees: dict[str, dict[str, DialogueNode]]
    endings: dict[str, str]

    @classmethod
    def load(cls, path: Path) -> Case:
        with path.open(encoding="utf-8") as f:
            data = json.load(f)
        return cls.from_dict(data)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Case:
        scenes = {s["id"]: Scene.from_dict(s) for s in data["scenes"]}
        suspects = {s["id"]: Suspect.from_dict(s) for s in data["suspects"]}
        evidence = {e["id"]: Evidence.from_dict(e) for e in data["evidence"]}
        trees: dict[str, dict[str, DialogueNode]] = {}
        for suspect_id, nodes in data.get("dialogue_trees", {}).items():
            trees[suspect_id] = {
                n["id"]: DialogueNode.from_dict(n) for n in nodes
            }
        return cls(
            id=data["id"],
            title=data["title"],
            intro=data["intro"],
            correct_suspect_id=data["correct_suspect_id"],
            start_scene_id=data.get("start_scene_id", data["scenes"][0]["id"]),
            required_evidence=list(data.get("required_evidence", [])),
            scenes=scenes,
            suspects=suspects,
            evidence=evidence,
            dialogue_trees=trees,
            endings=dict(data.get("endings", {})),
        )

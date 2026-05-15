from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class BodyData:
    id: str
    name: str
    grid_x: int
    grid_y: int
    zone: str
    death_canon: str
    examine_text: str
    talked: bool = False
    ghost_lines: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BodyData:
        pos = data["position"]
        return cls(
            id=data["id"],
            name=data["name"],
            grid_x=int(pos[0]),
            grid_y=int(pos[1]),
            zone=data["zone"],
            death_canon=data["death_canon"],
            examine_text=data["examine_text"],
        )


@dataclass
class WorldData:
    id: str
    title: str
    intro: str
    tile_size: int
    map_width: int
    map_height: int
    player_spawn: tuple[int, int]
    tiles: list[str]
    bodies: list[BodyData]
    ollama_model: str

    @classmethod
    def load(cls, path: Path) -> WorldData:
        with path.open(encoding="utf-8") as f:
            data = json.load(f)
        return cls.from_dict(data)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> WorldData:
        spawn = data["player_spawn"]
        return cls(
            id=data["id"],
            title=data["title"],
            intro=data["intro"],
            tile_size=int(data.get("tile_size", 32)),
            map_width=int(data["map_width"]),
            map_height=int(data["map_height"]),
            player_spawn=(int(spawn[0]), int(spawn[1])),
            tiles=list(data["tiles"]),
            bodies=[BodyData.from_dict(b) for b in data["bodies"]],
            ollama_model=data.get("ollama_model", "llama3.2"),
        )

    def is_wall(self, gx: int, gy: int) -> bool:
        if gx < 0 or gy < 0 or gy >= len(self.tiles) or gx >= len(self.tiles[gy]):
            return True
        return self.tiles[gy][gx] == "#"

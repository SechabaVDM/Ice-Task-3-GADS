from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..models.case import Case
from ..models.player_state import PlayerState
from ..models.suspect import Suspect


class SaveLoadSystem:
    """Persists game state to JSON files."""

    def __init__(self, saves_dir: Path) -> None:
        self.saves_dir = saves_dir
        self.saves_dir.mkdir(parents=True, exist_ok=True)

    def list_saves(self) -> list[Path]:
        return sorted(self.saves_dir.glob("*.json"), key=lambda p: p.stat().st_mtime)

    def save(
        self,
        slot_name: str,
        state: PlayerState,
        suspects: dict[str, Suspect],
        evidence_ai: dict[str, str],
    ) -> Path:
        payload: dict[str, Any] = {
            "version": 1,
            "saved_at": datetime.now(timezone.utc).isoformat(),
            "player": state.to_dict(),
            "suspects": {sid: s.to_dict() for sid, s in suspects.items()},
            "evidence_ai": evidence_ai,
        }
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in slot_name)
        path = self.saves_dir / f"{safe}.json"
        with path.open("w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
        return path

    def load(self, path: Path, case: Case) -> tuple[PlayerState, dict[str, Suspect], dict[str, str]]:
        with path.open(encoding="utf-8") as f:
            data = json.load(f)

        player_data = data["player"]
        if player_data["case_id"] != case.id:
            raise ValueError(
                f"Save is for case '{player_data['case_id']}', "
                f"but loaded case is '{case.id}'."
            )

        state = PlayerState.from_dict(player_data)
        suspects: dict[str, Suspect] = {}
        for sid, sdata in data.get("suspects", {}).items():
            base = case.suspects.get(sid)
            if base:
                suspects[sid] = Suspect.from_save_dict(base, sdata)

        for sid, base in case.suspects.items():
            if sid not in suspects:
                suspects[sid] = Suspect.from_dict(
                    {
                        "id": base.id,
                        "name": base.name,
                        "role": base.role,
                        "personality": base.personality,
                        "alibi": base.alibi,
                        "secrets": base.secrets,
                        "is_guilty": base.is_guilty,
                    }
                )

        evidence_ai = dict(data.get("evidence_ai", {}))
        return state, suspects, evidence_ai

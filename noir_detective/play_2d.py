#!/usr/bin/env python3
"""Retro 2D: WASD move, E talk to the dead (Ollama)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.game2d.game import PhantomGame


def main() -> None:
    world = ROOT / "data" / "worlds" / "phantom_city.json"
    if not world.is_file():
        print(f"Missing: {world}")
        sys.exit(1)

    print("=== NOIR DETECTIVE (RETRO) ===")
    print("  WASD  - move")
    print("  E     - talk to body (when close)")
    print("  1-4   - ask questions")
    print("  ESC   - close talk / quit")
    print("\n  Optional: ollama serve && ollama pull llama3.2\n")

    PhantomGame(world).run()


if __name__ == "__main__":
    main()

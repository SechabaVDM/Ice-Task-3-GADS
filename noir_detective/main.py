#!/usr/bin/env python3
"""Noir Detective — entry point."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.game_manager import GameManager


def main() -> None:
    manager = GameManager(ROOT)
    manager.run()


if __name__ == "__main__":
    main()

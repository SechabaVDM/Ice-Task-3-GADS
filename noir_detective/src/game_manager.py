from __future__ import annotations

import json
from pathlib import Path

from .ai.llama_client import LlamaClient
from .models.case import Case
from .models.player_state import PlayerState
from .models.suspect import Suspect
from .systems.dialogue import DialogueSystem
from .systems.evidence_notebook import EvidenceNotebook
from .systems.investigation import InvestigationSystem
from .systems.save_load import SaveLoadSystem
from .ui.console import Console
from .ui.noir_style import NoirStyle


class GameManager:
    """Orchestrates cases, menus, accusations, and persistence."""

    def __init__(self, project_root: Path) -> None:
        self.root = project_root
        self.console = Console()
        self.config = self._load_config()
        self.ai = LlamaClient(self.config)
        self.notebook = EvidenceNotebook(self.console)
        self.investigation = InvestigationSystem(self.console, self.ai, self.notebook)
        self.dialogue = DialogueSystem(self.console, self.ai, self.notebook)
        saves = self.root / self.config.get("saves_directory", "data/saves")
        self.save_load = SaveLoadSystem(saves)
        self.cases_dir = self.root / "data" / "cases"
        self.active_case: Case | None = None
        self.state: PlayerState | None = None
        self.suspects: dict[str, Suspect] = {}

    def _load_config(self) -> dict:
        path = self.root / "config.json"
        if path.is_file():
            with path.open(encoding="utf-8") as f:
                return json.load(f)
        return {"use_ai": False, "saves_directory": "data/saves"}

    def run(self) -> None:
        self._title_screen()
        while True:
            choice = self._main_menu()
            if choice == "quit":
                self.console.dim("The rain follows you home. Goodnight.")
                break
            if choice == "new":
                self._start_new_game()
            elif choice == "load":
                self._load_game()
            elif choice == "cases" and self.state and not self.state.case_solved:
                self._case_loop()

    def _title_screen(self) -> None:
        self.console.print(NoirStyle.TITLE)
        self.console.dim(NoirStyle.SUBTITLE)
        for line in NoirStyle.INTRO_LINES:
            self.console.narrator(line)
        self.console.blank()

    def _main_menu(self) -> str:
        self.console.section("MAIN OFFICE")
        self.console.print("  1. New investigation")
        self.console.print("  2. Load case file")
        if self.state and self.active_case and not self.state.case_solved:
            self.console.print(f"  3. Resume: {self.active_case.title}")
        self.console.print("  4. Quit")
        max_opt = 4 if self.state and self.active_case and not self.state.case_solved else 3
        pick = self.console.prompt_int("Select", 1, max_opt)
        mapping = {1: "new", 2: "load", 3: "cases", 4: "quit"}
        if max_opt == 3:
            mapping = {1: "new", 2: "load", 3: "quit"}
        return mapping[pick]

    def _list_case_files(self) -> list[Path]:
        return sorted(self.cases_dir.glob("*.json"))

    def _pick_case(self) -> Case | None:
        files = self._list_case_files()
        if not files:
            self.console.error("No cases found in data/cases/")
            return None
        self.console.section("OPEN CASE FILES")
        for i, path in enumerate(files, start=1):
            self.console.print(f"  {i}. {path.stem.replace('_', ' ').title()}")
        pick = self.console.prompt_int("Case", 1, len(files))
        return Case.load(files[pick - 1])

    def _start_new_game(self) -> None:
        case = self._pick_case()
        if not case:
            return
        self.active_case = case
        self.state = PlayerState(case_id=case.id, current_scene_id=case.start_scene_id)
        self.suspects = {
            sid: Suspect.from_dict(
                {
                    "id": s.id,
                    "name": s.name,
                    "role": s.role,
                    "personality": s.personality,
                    "alibi": s.alibi,
                    "secrets": s.secrets,
                    "is_guilty": s.is_guilty,
                }
            )
            for sid, s in case.suspects.items()
        }
        self.investigation.restore_evidence_ai({})
        self._intro_case()
        self._case_loop()

    def _intro_case(self) -> None:
        assert self.active_case and self.state
        case = self.active_case
        self.console.section(case.title.upper())
        self.console.narrator(case.intro)
        self.console.blank()

    def _case_loop(self) -> None:
        assert self.active_case and self.state
        case = self.active_case
        state = self.state

        while not state.case_solved:
            scene = case.scenes[state.current_scene_id]
            self.console.section(f"ON SITE — {scene.name}")
            self.console.dim(f"Evidence: {len(state.collected_evidence)} | "
                             f"Wrong accusations: {state.wrong_accusations}")

            self.console.print("\n  1. Examine scene")
            self.console.print("  2. Travel")
            self.console.print("  3. Interview suspect here")
            self.console.print("  4. Notebook")
            self.console.print("  5. Accuse someone")
            self.console.print("  6. Save game")
            self.console.print("  7. Leave case (main menu)")

            pick = self.console.prompt_int("Action", 1, 7)
            if pick == 1:
                self.investigation.examine_scene(case, state)
            elif pick == 2:
                self.investigation.travel_menu(case, state)
            elif pick == 3:
                self._interview_menu()
            elif pick == 4:
                self.notebook.display(case, state)
            elif pick == 5:
                self._accusation_flow()
                if state.case_solved:
                    break
            elif pick == 6:
                self._save_game()
            elif pick == 7:
                return

        self._show_ending()

    def _interview_menu(self) -> None:
        assert self.active_case and self.state
        case = self.active_case
        ids = self.investigation.list_suspects_here(case, self.state)
        if not ids:
            self.console.dim("No suspects at this location. Try elsewhere.")
            return

        self.console.print("\nWho do you lean on?")
        for i, sid in enumerate(ids, start=1):
            s = self.suspects[sid]
            self.console.print(f"  {i}. {s.name} ({s.mood_label()})")
        self.console.print(f"  {len(ids) + 1}. Back")
        pick = self.console.prompt_int("Suspect", 1, len(ids) + 1)
        if pick > len(ids):
            return

        sid = ids[pick - 1]
        tree = case.dialogue_trees.get(sid, {})
        if not tree:
            self.console.error("No dialogue for this suspect.")
            return
        self.dialogue.interrogate(case, self.suspects[sid], self.state, tree)

    def _accusation_flow(self) -> None:
        assert self.active_case and self.state
        case = self.active_case
        state = self.state

        missing = [e for e in case.required_evidence if e not in state.collected_evidence]
        if missing:
            names = [case.evidence[e].name for e in missing if e in case.evidence]
            self.console.error(
                f"Too thin to accuse. Still need: {', '.join(names) or 'more evidence'}."
            )
            return

        self.console.section("MAKE YOUR ACCUSATION")
        suspects = list(self.suspects.values())
        for i, s in enumerate(suspects, start=1):
            self.console.print(f"  {i}. {s.name} — {s.role}")
        self.console.print(f"  {len(suspects) + 1}. Not yet")
        pick = self.console.prompt_int("Accuse", 1, len(suspects) + 1)
        if pick > len(suspects):
            return

        accused = suspects[pick - 1]
        state.accusations_made.append(accused.id)

        if accused.id == case.correct_suspect_id:
            state.case_solved = True
            if state.wrong_accusations == 0:
                state.ending_key = "perfect"
            elif state.wrong_accusations == 1:
                state.ending_key = "good"
            else:
                state.ending_key = "bittersweet"
            self.console.highlight(f"You cuff {accused.name}. The city exhales.")
        else:
            state.wrong_accusations += 1
            accused.apply_pressure(30)
            state.ending_key = self._wrong_accusation_ending_key()
            reaction = self.ai.reaction(
                accused,
                "Detective accused them of murder in front of the others",
            )
            self.console.npc(accused.name, reaction)
            self.console.error(
                f"Wrong. {accused.name} lawyered up. "
                f"Strike {state.wrong_accusations}."
            )
            if state.wrong_accusations >= 3:
                state.case_solved = True
                state.ending_key = "failed"
                self.console.dim("The captain pulls your badge. Case closed — wrong.")

    def _wrong_accusation_ending_key(self) -> str | None:
        assert self.state
        if self.state.wrong_accusations >= 2:
            return "damaged"
        return None

    def _show_ending(self) -> None:
        assert self.active_case and self.state
        case = self.active_case
        key = self.state.ending_key or "unknown"
        text = case.endings.get(key, case.endings.get("default", "The file goes cold."))
        self.console.section("EPILOGUE")
        self.console.narrator(text)
        killer = case.suspects[case.correct_suspect_id]
        self.console.dim(f"Truth: {killer.name} was guilty all along.")

    def _save_game(self) -> None:
        assert self.state
        name = self.console.prompt("Save name: ")
        if not name:
            return
        path = self.save_load.save(
            name,
            self.state,
            self.suspects,
            self.investigation.evidence_ai,
        )
        self.console.dim(f"Case file sealed: {path}")

    def _load_game(self) -> None:
        saves = self.save_load.list_saves()
        if not saves:
            self.console.error("No saved cases in data/saves/")
            return

        case = self._pick_case()
        if not case:
            return

        self.console.section("LOAD CASE FILE")
        for i, path in enumerate(saves, start=1):
            self.console.print(f"  {i}. {path.stem}")
        pick = self.console.prompt_int("Save", 1, len(saves))
        try:
            state, suspects, ev_ai = self.save_load.load(saves[pick - 1], case)
        except ValueError as exc:
            self.console.error(str(exc))
            return

        self.active_case = case
        self.state = state
        self.suspects = suspects
        self.investigation.restore_evidence_ai(ev_ai)
        for eid, detail in ev_ai.items():
            if eid in case.evidence:
                case.evidence[eid].ai_detail = detail

        self.console.highlight(f"Loaded. Resume: {case.title}")
        if not state.case_solved:
            self._case_loop()
        else:
            self._show_ending()

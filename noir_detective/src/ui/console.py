from __future__ import annotations

try:
    from colorama import Fore, Style, init as colorama_init

    colorama_init(autoreset=True)
    _HAS_COLOR = True
except ImportError:
    _HAS_COLOR = False

    class _Dummy:
        RED = YELLOW = CYAN = MAGENTA = WHITE = BLUE = ""
        DIM = RESET_ALL = BRIGHT = ""

    Fore = Style = _Dummy()  # type: ignore[misc, assignment]


class Console:
    """Terminal output with noir coloring."""

    def print(self, text: str = "") -> None:
        print(text)

    def blank(self) -> None:
        print()

    def dim(self, text: str) -> None:
        print(f"{Style.DIM}{text}{Style.RESET_ALL}")

    def highlight(self, text: str) -> None:
        color = Fore.YELLOW if _HAS_COLOR else ""
        print(f"{color}{Style.BRIGHT}{text}{Style.RESET_ALL}")

    def error(self, text: str) -> None:
        color = Fore.RED if _HAS_COLOR else ""
        print(f"{color}{text}{Style.RESET_ALL}")

    def section(self, title: str) -> None:
        line = "═" * min(60, max(20, len(title) + 4))
        color = Fore.CYAN if _HAS_COLOR else ""
        self.blank()
        print(f"{color}{line}")
        print(f"  {title}")
        print(f"{line}{Style.RESET_ALL}")

    def subsection(self, title: str) -> None:
        color = Fore.MAGENTA if _HAS_COLOR else ""
        self.blank()
        print(f"{color}── {title} ──{Style.RESET_ALL}")

    def narrator(self, text: str) -> None:
        self.wrap("  ", text)

    def player(self, text: str) -> None:
        color = Fore.BLUE if _HAS_COLOR else ""
        self.wrap(f"{color}You: ", text)

    def npc(self, name: str, text: str) -> None:
        color = Fore.WHITE if _HAS_COLOR else ""
        self.wrap(f"{color}{name}: ", text)

    def wrap(self, prefix: str, text: str) -> None:
        words = text.split()
        line = prefix
        limit = 72
        for word in words:
            if len(line) + len(word) + 1 > limit and line.strip():
                print(f"{line}{Style.RESET_ALL}")
                line = " " * len(prefix) + word + " "
            else:
                line += word + " "
        print(f"{line.rstrip()}{Style.RESET_ALL}")

    def prompt(self, label: str = "> ") -> str:
        try:
            return input(f"{Fore.GREEN if _HAS_COLOR else ''}{label}{Style.RESET_ALL}").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return "quit"

    def prompt_int(self, label: str, min_val: int, max_val: int) -> int:
        while True:
            raw = self.prompt(f"{label} ({min_val}-{max_val}): ")
            if raw.lower() in ("q", "quit", "exit"):
                return max_val
            try:
                value = int(raw)
                if min_val <= value <= max_val:
                    return value
            except ValueError:
                pass
            self.error("Invalid choice. Try again.")

    def confirm(self, question: str) -> bool:
        answer = self.prompt(f"{question} [y/N]: ").lower()
        return answer in ("y", "yes")

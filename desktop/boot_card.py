from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

GUARD, PORT, BACKEND, DASHBOARD, DESKTOP = range(5)

_LABELS = (
    "Instance guard",
    "Local port",
    "Backend",
    "Dashboard",
    "Desktop window",
)

_EPILOGUE_LABELS = ("Farm", "Accounts", "Log")

_WORDMARK = (
    "█▀▀█",
    "█__█",
    "▀▀▀▀",
)
_WORDMARK_MONO = (
    " ___",
    "|  _)",
    "|___)",
)


class BootState(Enum):
    PENDING = auto()
    RUNNING = auto()
    DONE = auto()
    FAILED = auto()


@dataclass(frozen=True)
class BootStep:
    label: str
    detail: str
    state: BootState


class BootCard:
    def __init__(self) -> None:
        self._steps = [
            BootStep(label, "", BootState.PENDING) for label in _LABELS
        ]

    def start(self, index: int, detail: str = "") -> None:
        step = self._steps[index]
        if step.state is not BootState.PENDING:
            return
        self._steps[index] = BootStep(
            step.label, str(detail or step.detail), BootState.RUNNING
        )

    def done(self, index: int, detail: str = "") -> None:
        step = self._steps[index]
        if step.state in (BootState.DONE, BootState.FAILED):
            return
        self._steps[index] = BootStep(
            step.label, str(detail or step.detail), BootState.DONE
        )

    def fail(self, index: int, detail: str = "") -> None:
        step = self._steps[index]
        if step.state is BootState.FAILED:
            return
        self._steps[index] = BootStep(
            step.label, str(detail or step.detail), BootState.FAILED
        )

    def state(self, index: int) -> BootState:
        return self._steps[index].state

    def rows(self) -> list[tuple[str, str]]:
        return [(step.label, step.detail) for step in self._steps]

    def live(self) -> int | None:
        for index, step in enumerate(self._steps):
            if step.state is BootState.RUNNING:
                return index
        return None

    def completed_count(self) -> int:
        return sum(step.state is BootState.DONE for step in self._steps)

    def summary(self, elapsed_seconds: float) -> str:
        for step in self._steps:
            if step.state is BootState.FAILED:
                detail = step.detail.strip()
                if detail:
                    return f"Boot failed  {step.label}: {detail}"
                return f"Boot failed  {step.label}"
        if all(step.state is BootState.DONE for step in self._steps):
            try:
                elapsed = max(0.0, float(elapsed_seconds))
            except (TypeError, ValueError):
                elapsed = 0.0
            return f"Ready  {elapsed:.1f}s"
        return ""

    def entry_splash(self, version: str, detail: str, mono: bool) -> str:
        mark = "[O]" if mono else "▪"
        label = f"{mark} cronus"
        version_text = str(version or "").strip()
        if version_text and not version_text.lower().startswith("v"):
            version_text = f"v{version_text}"
        metadata = version_text
        detail_text = str(detail or "").strip()
        if detail_text:
            metadata += (f" - {detail_text}" if mono else f" · {detail_text}")
        return f"  {label}" + (f" {metadata}" if metadata else "")

    def epilogue(self, info: dict, mono: bool) -> str:
        wordmark = _WORDMARK_MONO if mono else _WORDMARK
        lines = [f"  {line}" for line in wordmark]
        lines.append("")
        data = info if isinstance(info, dict) else {}
        for label in _EPILOGUE_LABELS:
            raw = data.get(label, data.get(label.lower(), ""))
            value = str(raw if raw is not None else "").strip()
            lines.append(f"  {label:<10}{value}".rstrip())
        return "\n".join(lines)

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
            BootStep(label=label, detail="", state=BootState.PENDING)
            for label in _LABELS
        ]

    def start(self, index: int, detail: str = "") -> None:
        step = self._steps[index]
        if step.state in (BootState.DONE, BootState.FAILED):
            return
        self._steps[index] = BootStep(
            step.label, detail or step.detail, BootState.RUNNING
        )

    def done(self, index: int, detail: str = "") -> None:
        step = self._steps[index]
        if step.state is BootState.FAILED:
            return
        self._steps[index] = BootStep(
            step.label, detail or step.detail, BootState.DONE
        )

    def fail(self, index: int, detail: str = "") -> None:
        step = self._steps[index]
        self._steps[index] = BootStep(
            step.label, detail or step.detail, BootState.FAILED
        )

    def render(self, spin_frame: str = "") -> str:
        glyphs = {
            BootState.PENDING: " ",
            BootState.RUNNING: spin_frame or ">",
            BootState.DONE: "v",
            BootState.FAILED: "x",
        }
        lines = [f"Boot  {'-' * 44}"]
        for step in self._steps:
            glyph = glyphs[step.state]
            lines.append(f"  [{glyph}] {step.label:<16} {step.detail}".rstrip())
        return "\n".join(lines)

    def render_summary(self) -> str:
        for step in self._steps:
            if step.state is BootState.FAILED:
                return f"Boot failed - {step.label}: {step.detail}"
        if all(step.state is BootState.DONE for step in self._steps):
            return f"Ready - {self._steps[DASHBOARD].detail}"
        return ""

    @property
    def terminal(self) -> bool:
        if any(step.state is BootState.FAILED for step in self._steps):
            return True
        return all(step.state is BootState.DONE for step in self._steps)

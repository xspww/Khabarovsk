from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

BRAND = "Cronus Launcher"
SEPARATOR = "·"
GLYPHS = ("·", "•")


@dataclass(frozen=True)
class RequirementResult:
    package: str
    reason: str = ""


class BootView:
    def __init__(self, version: str = "", log_path: str = "") -> None:
        self._version = str(version or "").strip()
        self._log_path = str(log_path or "").strip()

    def _brand(self) -> str:
        return f"{BRAND} {self._version}".rstrip()

    def starting_line(self, glyph: str) -> str:
        return f"{self._brand()} {SEPARATOR} Starting {glyph}"

    def ready_line(self) -> str:
        return f"{self._brand()} {SEPARATOR} Ready"

    def failed_line(self) -> str:
        return f"{self._brand()} {SEPARATOR} Failed"

    def failed_lines(self, fields: Mapping[str, str] | None = None) -> list[str]:
        lines = [self.failed_line()]
        for name, value in (fields or {}).items():
            text = str(value).strip()
            if text:
                lines.append(f"{name}: {text}")
        if self._log_path:
            lines.append(f"Log: {self._log_path}")
        return lines

    def requirements_lines(self, results: Iterable[RequirementResult]) -> list[str]:
        items = tuple(results)
        failures = [item for item in items if item.reason]
        if not failures:
            return [f"Requirements OK ({len(items)} packages)"]
        return [f"{item.package}: {item.reason}" for item in failures]

    def shutdown_error_lines(self, reason: str) -> list[str]:
        return [f"Error: {str(reason).strip()}", f"Log: {self._log_path}"]

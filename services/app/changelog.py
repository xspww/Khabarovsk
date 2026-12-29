"""Changelog reader and first-boot marker (hermetic, no Windows APIs/network)."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from infra.app_paths import APP_DATA_DIR, resource_path

SEEN_FILENAME = "cronus_rt1_changelog_seen.json"
_HEADING_RE = re.compile(r"^##\s*\[([^\]]+)\]")
_BULLET_RE = re.compile(r"^\s*[-*]\s*(?:\[([A-Z]+)\]\s*)?(.+?)\s*$", re.IGNORECASE)
_KINDS = {"NEW", "CHANGED", "FIX", "REMOVED"}


def parse_section(text: str, version: str) -> list[dict[str, str]]:
    key = str(version or "").strip().lower()
    if not key:
        return []
    lines = str(text or "").splitlines()
    start = -1
    for index, line in enumerate(lines):
        match = _HEADING_RE.match(line.strip())
        if match and match.group(1).strip().lower() == key:
            start = index
            break
    if start < 0:
        return []
    notes: list[dict[str, str]] = []
    for line in lines[start + 1 :]:
        stripped = line.strip()
        if _HEADING_RE.match(stripped):
            break
        match = _BULLET_RE.match(stripped)
        if match:
            tag = str(match.group(1) or "").upper()
            notes.append({
                "kind": tag if tag in _KINDS else "CHANGED",
                "text": match.group(2).strip(),
            })
    return notes


def read_changelog(version: str, *, changelog_path: str | None = None) -> list[dict[str, str]]:
    path = changelog_path or resource_path("CHANGELOG.md")
    try:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
    except Exception:
        return []
    return parse_section(text, version)


def _seen_path(data_dir: str | Path | None = None) -> Path:
    return Path(APP_DATA_DIR if data_dir is None else data_dir) / SEEN_FILENAME


def get_seen_version(data_dir: str | Path | None = None) -> str:
    try:
        payload = json.loads(_seen_path(data_dir).read_text(encoding="utf-8"))
        return str(payload.get("version") or "") if isinstance(payload, dict) else ""
    except Exception:
        return ""


def set_seen_version(version: str, data_dir: str | Path | None = None) -> str:
    value = str(version or "")
    target = _seen_path(data_dir)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps({"version": value}, ensure_ascii=False), encoding="utf-8")
    except Exception:
        "intentional: ignore exception"
    return value


def changelog_payload(
    version: str,
    *,
    url: str = "",
    changelog_path: str | None = None,
    data_dir: str | Path | None = None,
) -> dict[str, Any]:
    value = str(version or "")
    return {
        "version": value,
        "notes": read_changelog(value, changelog_path=changelog_path),
        "url": str(url or ""),
        "already_seen": bool(value and get_seen_version(data_dir) == value),
    }

"""Hermetic tests for changelog parsing and first-boot seen marker."""
import unittest
from tempfile import TemporaryDirectory

from services.app.changelog import (
    changelog_payload,
    get_seen_version,
    parse_section,
    read_changelog,
    set_seen_version,
)

SAMPLE = """# Changelog

## [3.3.2] - 2026-12-29
- [CHANGED] Portable loader update.
- [NEW] Faster rejoin.
- [FIX] Console label.
- [REMOVED] Old endpoint.
- [SECURITY] Hardened token.

## [3.3.1] - 2026-12-28
- [NEW] Version pin.
"""


class TestChangelogParse(unittest.TestCase):
    def test_matching_section_only(self):
        notes = parse_section(SAMPLE, "3.3.2")
        self.assertEqual(
            notes,
            [
                {"kind": "CHANGED", "text": "Portable loader update."},
                {"kind": "NEW", "text": "Faster rejoin."},
                {"kind": "FIX", "text": "Console label."},
                {"kind": "REMOVED", "text": "Old endpoint."},
                {"kind": "CHANGED", "text": "Hardened token."},
            ],
        )

    def test_missing_version_is_empty(self):
        self.assertEqual(parse_section(SAMPLE, "9.9.9"), [])
        self.assertEqual(parse_section(SAMPLE, ""), [])

    def test_read_from_disk(self):
        with TemporaryDirectory() as tmp:
            from pathlib import Path

            path = Path(tmp) / "CHANGELOG.md"
            path.write_text(SAMPLE, encoding="utf-8")
            self.assertEqual(len(read_changelog("3.3.1", changelog_path=str(path))), 1)
            self.assertEqual(read_changelog("missing", changelog_path=str(path)), [])
            self.assertEqual(read_changelog("3.3.1", changelog_path=str(Path(tmp) / "none.md")), [])


class TestSeenVersion(unittest.TestCase):
    def test_seen_once(self):
        with TemporaryDirectory() as tmp:
            from pathlib import Path

            path = Path(tmp) / "CHANGELOG.md"
            path.write_text(SAMPLE, encoding="utf-8")
            self.assertEqual(get_seen_version(tmp), "")
            set_seen_version("3.3.2", tmp)
            self.assertEqual(get_seen_version(tmp), "3.3.2")
            payload = changelog_payload(
                "3.3.2", url="https://example.test/v3.3.2",
                changelog_path=str(path), data_dir=tmp,
            )
            self.assertEqual(payload["version"], "3.3.2")
            self.assertTrue(payload["already_seen"])
            self.assertEqual(len(payload["notes"]), 5)
            self.assertEqual(payload["url"], "https://example.test/v3.3.2")

    def test_corrupt_seen_file_is_ignored(self):
        with TemporaryDirectory() as tmp:
            from pathlib import Path

            (Path(tmp) / "cronus_rt1_changelog_seen.json").write_text("{bad", encoding="utf-8")
            self.assertEqual(get_seen_version(tmp), "")


if __name__ == "__main__":
    unittest.main()

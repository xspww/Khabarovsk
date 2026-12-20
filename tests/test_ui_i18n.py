"""Static UI text must be covered by the Thai dictionary.

Scans ui/index.html text nodes and title/aria-label/placeholder
attributes, then asserts each English string is either a TEXT_MAP key in
ui/runtime/language.js or an allowlisted proper noun, unit, format sample
or runtime placeholder. Hermetic, no browser.
"""
import re
import unittest
from html.parser import HTMLParser

LANGUAGE_JS = "ui/runtime/language.js"
INDEX_HTML = "ui/index.html"

ALLOWED = {
    # Product and domain terms that stay in English.
    "Cronus Launcher",
    "Roblox",
    "CPU",
    "RAM",
    "GB",
    "Lua",
    "LUAU",
    "VIP",
    "Discord",
    "Place ID",
    "JobId",
    "Windows",
    "Captcha",
    "Cookie",
    "Launcher",
    "EN",
    "English",
    "Language",
    # Version placeholders.
    "Cronus Launcher - __CRONUS_APP_VERSION__",
    "- __CRONUS_APP_VERSION__",
    # Runtime-owned placeholders, rewritten by JS.
    "Running: 0s",
    "-- threads",
    "-- / -- GB",
    "24 windows",
    "Up to 0 GB available on the system drive",
    # Numeric presets and format samples.
    "4 GB",
    "6 GB",
    "8 GB",
    "12 GB",
    "16 GB",
    "24 GB",
    "32 GB",
    "64 GB",
    "1x RAM",
    "1.5x RAM",
    "2x RAM",
    "3x RAM",
    "200 x 150",
    "240 x 180",
    "320 x 240",
    "480 x 360",
    "640 x 480",
    "800 x 600",
    "1024 x 768",
    "1280 x 720",
    "1600 x 900",
    "1920 x 1080",
    # Code sample.
    'loadstring(game:HttpGet("https://raw.githubusercontent.com/xspww/Khabarovsk/refs/heads/main/lua/run_in_executor.lua"))()',
}


def text_map_keys() -> set[str]:
    with open(LANGUAGE_JS, encoding="utf-8") as handle:
        source = handle.read()
    start = source.index("var TEXT_MAP = Object.freeze({")
    end = source.index("});", start)
    block = source[start:end]
    keys = set()
    for match in re.finditer(r'"((?:[^"\\]|\\.)*)"\s*:', block):
        keys.add(match.group(1).encode().decode("unicode_escape"))
    return keys


class _Collector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.texts = []
        self.attrs = []

    def handle_starttag(self, tag, attrs):
        covered = any(flag for _, flag in self.stack)
        self.stack.append(
            (tag, covered or any(name == "data-i18n" for name, _ in attrs))
        )
        for name, value in attrs:
            if name in ("title", "aria-label", "placeholder") and value:
                self.attrs.append(value)

    def handle_endtag(self, tag):
        if tag in [item[0] for item in self.stack]:
            while self.stack and self.stack.pop()[0] != tag:
                pass

    def handle_data(self, data):
        if any(flag for _, flag in self.stack):
            return
        if any(tag in ("script", "style", "svg") for tag, _ in self.stack):
            return
        text = data.strip()
        if text:
            self.texts.append(text)


class TestStaticUiThaiCoverage(unittest.TestCase):
    def test_every_static_string_is_translated(self):
        collector = _Collector()
        with open(INDEX_HTML, encoding="utf-8") as handle:
            collector.feed(handle.read())
        keys = text_map_keys() | ALLOWED
        missing = []
        for value in collector.texts + collector.attrs:
            if not re.search(r"[A-Za-z]", value):
                continue
            if re.search(r"[\u0e00-\u0e7f]", value):
                continue
            if value not in keys:
                missing.append(value)
        self.assertEqual(missing, [], "Add a TEXT_MAP entry or allowlist these")


if __name__ == "__main__":
    unittest.main()

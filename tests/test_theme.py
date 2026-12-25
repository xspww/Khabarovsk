import unittest

from domain.theme import CONSOLE_COLORS, DEFAULT_THEME, THEMES, color, current_theme, palette, set_theme, theme_ids


class ThemePaletteTests(unittest.TestCase):
    def setUp(self):
        set_theme(DEFAULT_THEME)

    def tearDown(self):
        set_theme(DEFAULT_THEME)

    def test_default_theme_present(self):
        self.assertIn(DEFAULT_THEME, THEMES)
        self.assertEqual(current_theme(), DEFAULT_THEME)
        self.assertIn(DEFAULT_THEME, theme_ids())

    def test_all_themes_have_same_tokens(self):
        expected = set(THEMES[DEFAULT_THEME])
        for name, tokens in THEMES.items():
            self.assertEqual(set(tokens), expected, f"theme {name!r} token mismatch")

    def test_status_colors_stable(self):
        self.assertEqual(color("state_idle"), "#6b7280")
        self.assertEqual(color("hold_retry"), "#f97316")
        self.assertEqual(color("waiting_lua"), "#38bdf8")
        self.assertEqual(color("shell_bg"), "#151515")

    def test_palette_returns_copy(self):
        p = palette()
        p["state_idle"] = "#000000"
        self.assertEqual(color("state_idle"), "#6b7280")

    def test_light_theme_palette(self):
        set_theme("light")
        self.assertEqual(current_theme(), "light")
        self.assertEqual(color("shell_bg"), "#f4f4f4")
        self.assertEqual(color("shell_border"), "#d6d6d6")

    def test_unknown_theme_rejected(self):
        with self.assertRaises(ValueError):
            set_theme("does-not-exist")

    def test_theme_api_normalization(self):
        from fastapi import HTTPException

        import api_routes.config_routes as routes

        updates = {"theme": "light"}
        routes._normalize_theme(updates)
        self.assertEqual(updates["theme"], "light")
        self.assertEqual(current_theme(), "light")
        with self.assertRaises(HTTPException):
            routes._normalize_theme({"theme": "does-not-exist"})

    def test_unknown_token_falls_back_to_empty(self):
        self.assertEqual(color("nonexistent_token"), "")

    def test_console_colors_defined(self):
        for key in ("dim", "white", "ok", "warn", "fail", "info"):
            self.assertTrue(CONSOLE_COLORS[key].startswith("\x1b["))


if __name__ == "__main__":
    unittest.main()

import unittest

from desktop.boot_card import (
    BACKEND,
    DASHBOARD,
    DESKTOP,
    GUARD,
    PORT,
    BootCard,
)

URL = "http://127.0.0.1:9451"
LABELS = (
    "Instance guard",
    "Local port",
    "Backend",
    "Dashboard",
    "Desktop window",
)


def _success(card: BootCard) -> None:
    card.start(GUARD, "Preparing single-instance guard")
    card.done(GUARD)
    card.done(PORT, f"Selected {URL}")
    card.start(BACKEND, "Starting FastAPI server")
    card.done(BACKEND, "Ready (uvicorn)")
    card.done(DASHBOARD, URL)
    card.done(DESKTOP, "Opening desktop window (WebView2)")


class BootCardShapeTests(unittest.TestCase):
    def test_pending_card_has_six_lines_and_aligned_labels(self) -> None:
        lines = BootCard().render().split("\n")
        self.assertEqual(len(lines), 6)
        self.assertTrue(lines[0].startswith("Boot"))
        for line, label in zip(lines[1:], LABELS):
            self.assertTrue(line.startswith("  ["))
            self.assertEqual(line[6 : 6 + len(label)], label)

    def test_pending_glyph_is_middle_dot(self) -> None:
        lines = BootCard().render().split("\n")
        for line in lines[1:]:
            self.assertEqual(line[3], "·")

    def test_render_carries_only_real_details(self) -> None:
        card = BootCard()
        _success(card)
        text = card.render()
        self.assertIn(f"Selected {URL}", text)
        self.assertIn("Ready (uvicorn)", text)
        self.assertIn(URL, text)

    def test_render_has_no_fake_progress_tokens(self) -> None:
        card = BootCard()
        _success(card)
        text = card.render()
        for token in ("%", "x/6", "/6", "█", "░"):
            self.assertNotIn(token, text)


class BootCardSummaryTests(unittest.TestCase):
    def test_success_summary_uses_real_dashboard_url(self) -> None:
        card = BootCard()
        _success(card)
        self.assertEqual(card.render_summary(), f"Ready - {URL}")
        self.assertTrue(card.terminal)

    def test_failure_summary_uses_real_failed_detail(self) -> None:
        card = BootCard()
        card.start(BACKEND, "Starting FastAPI server")
        card.fail(BACKEND, "connection refused")
        self.assertEqual(
            card.render_summary(), "Boot failed - Backend: connection refused"
        )
        self.assertTrue(card.terminal)

    def test_incomplete_summary_is_empty(self) -> None:
        card = BootCard()
        card.start(GUARD, "Preparing single-instance guard")
        self.assertEqual(card.render_summary(), "")
        self.assertFalse(card.terminal)


class BootCardReplayTests(unittest.TestCase):
    def test_replay_is_idempotent(self) -> None:
        first = BootCard()
        _success(first)
        replayed = BootCard()
        _success(replayed)
        _success(replayed)
        self.assertEqual(replayed.render(), first.render())
        self.assertEqual(replayed.render_summary(), first.render_summary())

    def test_second_start_does_not_duplicate_rows(self) -> None:
        card = BootCard()
        card.start(GUARD, "Preparing single-instance guard")
        card.start(GUARD, "Existing Cronus instance detected; requesting cleanup")
        lines = card.render().split("\n")
        self.assertEqual(len(lines), 6)
        self.assertEqual(
            sum("Instance guard" in line for line in lines), 1
        )

    def test_failure_wins_over_later_events(self) -> None:
        card = BootCard()
        _success(card)
        card.fail(BACKEND, "backend exited")
        expected = "Boot failed - Backend: backend exited"
        self.assertEqual(card.render_summary(), expected)
        card.start(BACKEND, "Starting FastAPI server")
        card.done(BACKEND, "Ready (uvicorn)")
        self.assertEqual(card.render_summary(), expected)
        self.assertEqual(card.render().split("\n")[3], "  [✗] Backend          backend exited")


if __name__ == "__main__":
    unittest.main()

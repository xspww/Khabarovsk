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


class BootCardRowsTests(unittest.TestCase):
    def test_rows_have_the_five_real_labels(self) -> None:
        rows = BootCard().rows()
        self.assertEqual([label for label, _ in rows], list(LABELS))

    def test_rows_carry_real_detail_text(self) -> None:
        card = BootCard()
        _success(card)
        details = [detail for _, detail in card.rows()]
        self.assertIn(f"Selected {URL}", details)
        self.assertIn("Ready (uvicorn)", details)
        self.assertIn(URL, details)

    def test_rows_have_no_fake_progress_tokens(self) -> None:
        card = BootCard()
        _success(card)
        text = " ".join(detail for _, detail in card.rows())
        for token in ("%", "x/5", "x/6", "/6", "█", "░"):
            self.assertNotIn(token, text)


class BootCardSummaryTests(unittest.TestCase):
    def test_ready_summary_uses_measured_elapsed(self) -> None:
        card = BootCard()
        _success(card)
        self.assertEqual(card.summary(1.4), "Ready  1.4s")

    def test_failure_summary_uses_real_failed_detail(self) -> None:
        card = BootCard()
        card.start(BACKEND, "Starting FastAPI server")
        card.fail(BACKEND, "connection refused")
        self.assertEqual(
            card.summary(0.2), "Boot failed  Backend: connection refused"
        )

    def test_incomplete_summary_is_empty(self) -> None:
        card = BootCard()
        card.start(GUARD, "Preparing single-instance guard")
        self.assertEqual(card.summary(1.0), "")


class BootCardIdempotencyTests(unittest.TestCase):
    def test_replay_is_idempotent(self) -> None:
        first = BootCard()
        _success(first)
        replayed = BootCard()
        _success(replayed)
        _success(replayed)
        self.assertEqual(replayed.rows(), first.rows())
        self.assertEqual(replayed.summary(1.4), first.summary(1.4))

    def test_failure_wins_over_later_events(self) -> None:
        card = BootCard()
        _success(card)
        card.fail(BACKEND, "backend exited")
        card.start(BACKEND, "Starting FastAPI server")
        card.done(BACKEND, "Ready (uvicorn)")
        self.assertEqual(card.summary(1.4), "Boot failed  Backend: backend exited")
        self.assertEqual(card.rows()[BACKEND][1], "backend exited")


class BootCardPresentationTests(unittest.TestCase):
    def test_entry_splash_shows_label_version_and_detail(self) -> None:
        text = BootCard().entry_splash(
            "3.2.7", "Preparing single-instance guard", False
        )
        self.assertIn("▪ cronus", text)
        self.assertIn("v3.2.7", text)
        self.assertIn(" · Preparing single-instance guard", text)

    def test_entry_splash_mono_uses_ascii(self) -> None:
        text = BootCard().entry_splash(
            "3.2.7", "Preparing single-instance guard", True
        )
        self.assertIn("[O] cronus", text)
        self.assertIn(" v3.2.7 - Preparing single-instance guard", text)
        self.assertNotIn("▪", text)

    def test_epilogue_shows_wordmark_and_aligned_rows(self) -> None:
        info = {"Farm": "running", "Accounts": "12", "Log": "/tmp/cronus.log"}
        lines = BootCard().epilogue(info, False).split("\n")
        self.assertEqual(len(lines), 7)
        self.assertEqual(lines[0], "  █▀▀█")
        self.assertEqual(lines[3], "")
        self.assertEqual(lines[4], "  Farm      running")
        self.assertEqual(lines[5], "  Accounts  12")
        self.assertEqual(lines[6], "  Log       /tmp/cronus.log")

    def test_epilogue_mono_uses_ascii_wordmark(self) -> None:
        text = BootCard().epilogue({"Farm": "idle", "Log": "log.txt"}, True)
        self.assertNotIn("█", text)
        self.assertIn(" ___", text)
        self.assertIn("  Farm      idle", text)
        self.assertIn("  Log       log.txt", text)


if __name__ == "__main__":
    unittest.main()

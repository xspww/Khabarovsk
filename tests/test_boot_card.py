import io
import threading
import unittest
from unittest import mock

from desktop import console_output
from desktop import host as boot_host
from desktop.boot_card import (
    BACKEND,
    DASHBOARD,
    DESKTOP,
    GUARD,
    PORT,
    BootCard,
)


class _AliveThread:
    def is_alive(self) -> bool:
        return True


class _HangingThread:
    def __init__(self) -> None:
        self.joined = False
        self.finished = False

    def is_alive(self) -> bool:
        return not self.finished

    def join(self, timeout: float | None = None) -> None:
        self.joined = True
        self.finished = True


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


class BootDrawTests(unittest.TestCase):
    def setUp(self) -> None:
        self.saved = (
            boot_host._BOOT_CARD,
            boot_host._BOOT_COMMITTED,
            boot_host._BOOT_SPINNER_INDEX,
            boot_host._BOOT_LIVE_WIDTH,
            boot_host._BOOT_ANIMATOR_STOP,
            boot_host._BOOT_ANIMATOR_THREAD,
            boot_host._startup_colors_enabled,
            boot_host._startup_paint,
            boot_host._console_write_inline,
            boot_host._console_write,
        )
        self.inline_writes: list[str] = []
        self.line_writes: list[str] = []

        def record_line(message: str = "") -> None:
            self.line_writes.append(message)

        boot_host._BOOT_CARD = BootCard()
        boot_host._BOOT_CARD.start(GUARD, "Preparing single-instance guard")
        boot_host._BOOT_COMMITTED = set()
        boot_host._BOOT_SPINNER_INDEX = 0
        boot_host._BOOT_LIVE_WIDTH = 0
        boot_host._BOOT_ANIMATOR_STOP = threading.Event()
        boot_host._BOOT_ANIMATOR_THREAD = None
        boot_host._startup_colors_enabled = lambda: False
        boot_host._startup_paint = lambda text, color: text
        boot_host._console_write_inline = self.inline_writes.append
        boot_host._console_write = record_line

    def tearDown(self) -> None:
        boot_host._boot_animator_stop()
        (
            boot_host._BOOT_CARD,
            boot_host._BOOT_COMMITTED,
            boot_host._BOOT_SPINNER_INDEX,
            boot_host._BOOT_LIVE_WIDTH,
            boot_host._BOOT_ANIMATOR_STOP,
            boot_host._BOOT_ANIMATOR_THREAD,
            boot_host._startup_colors_enabled,
            boot_host._startup_paint,
            boot_host._console_write_inline,
            boot_host._console_write,
        ) = self.saved

    def test_live_only_draw_advances_frame_without_touching_rows(self) -> None:
        for _ in range(5):
            boot_host._boot_draw(live_only=True)
        frames = [write.lstrip("\r ").split(" ", 1)[0] for write in self.inline_writes]
        self.assertEqual(frames, ["-", "\\", "|", "/", "-"])
        self.assertEqual(self.line_writes, [])

    def test_frame_helper_advances_and_wraps(self) -> None:
        self.assertEqual(
            [boot_host._boot_frame(("a", "b", "c"), i) for i in range(7)],
            ["a", "b", "c", "a", "b", "c", "a"],
        )

    def test_console_event_seals_live_row_before_writing(self) -> None:
        boot_host._BOOT_ANIMATOR_THREAD = _AliveThread()
        boot_host._console_event("→", "hello")
        self.assertEqual(self.line_writes[0], "")
        self.assertEqual(len(self.line_writes), 2)
        self.assertFalse(boot_host._boot_animator_active())


class BootAnimatorLifecycleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.saved_stop = boot_host._BOOT_ANIMATOR_STOP
        self.saved_thread = boot_host._BOOT_ANIMATOR_THREAD
        boot_host._BOOT_ANIMATOR_STOP = threading.Event()
        boot_host._BOOT_ANIMATOR_THREAD = None

    def tearDown(self) -> None:
        boot_host._boot_animator_stop()
        boot_host._BOOT_ANIMATOR_STOP = self.saved_stop
        boot_host._BOOT_ANIMATOR_THREAD = self.saved_thread

    def test_stop_is_idempotent(self) -> None:
        boot_host._boot_animator_stop()
        boot_host._boot_animator_stop()
        self.assertFalse(boot_host._boot_animator_active())

    def test_start_is_idempotent_while_active(self) -> None:
        fake = _AliveThread()
        boot_host._BOOT_ANIMATOR_THREAD = fake
        boot_host._boot_animator_start()
        self.assertIs(boot_host._BOOT_ANIMATOR_THREAD, fake)
        self.assertTrue(boot_host._boot_animator_active())

    def test_restart_joins_previous_thread_before_clearing_stop(self) -> None:
        previous = _HangingThread()
        boot_host._BOOT_ANIMATOR_STOP.set()
        boot_host._BOOT_ANIMATOR_THREAD = previous
        with mock.patch.object(boot_host, "_boot_draw", lambda *a, **k: None):
            boot_host._boot_animator_start()
            thread = boot_host._BOOT_ANIMATOR_THREAD
            self.assertTrue(previous.joined)
            self.assertFalse(boot_host._BOOT_ANIMATOR_STOP.is_set())
            self.assertIsNot(thread, previous)
            boot_host._boot_animator_stop()
            thread.join(timeout=1)


class ConsoleLiveRowWriteTests(unittest.TestCase):
    def test_line_write_clears_live_row_with_newline(self) -> None:
        saved = console_output.LIVE_ROW_ACTIVE
        try:
            console_output.LIVE_ROW_ACTIVE = True
            with mock.patch.object(
                console_output.sys, "stdout", new=io.StringIO()
            ) as stream:
                console_output.write_line("hello")
            self.assertEqual(stream.getvalue(), "\nhello\n")
            self.assertFalse(console_output.LIVE_ROW_ACTIVE)
        finally:
            console_output.LIVE_ROW_ACTIVE = saved


if __name__ == "__main__":
    unittest.main()

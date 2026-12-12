import unittest

from desktop.boot_view import BootView, RequirementResult

VERSION = "3.2.7"
LOG = r"C:\Users\Administrator\AppData\Local\Cronus Launcher\data\cronus.log"


class BootLineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.view = BootView(VERSION, LOG)

    def test_ready_line_keeps_only_version_and_readiness(self) -> None:
        self.assertEqual(self.view.ready_line(), "Cronus Launcher 3.2.7 · Ready")

    def test_ready_line_drops_old_card_details(self) -> None:
        line = self.view.ready_line()
        for token in ("http", "127.0.0.1", "/5", "Farm", "Accounts", "█", "Ready  1.4s"):
            self.assertNotIn(token, line)

    def test_starting_line_uses_the_current_glyph(self) -> None:
        self.assertEqual(
            self.view.starting_line("·"), "Cronus Launcher 3.2.7 · Starting ·"
        )
        self.assertEqual(
            self.view.starting_line("•"), "Cronus Launcher 3.2.7 · Starting •"
        )

    def test_failed_lines_include_failure_fields_and_log(self) -> None:
        self.assertEqual(
            self.view.failed_lines({"Backend": "connection refused"}),
            [
                "Cronus Launcher 3.2.7 · Failed",
                "Backend: connection refused",
                f"Log: {LOG}",
            ],
        )

    def test_failed_lines_skip_empty_fields(self) -> None:
        self.assertEqual(
            self.view.failed_lines({"Backend": "", "Port": "9451"}),
            [
                "Cronus Launcher 3.2.7 · Failed",
                "Port: 9451",
                f"Log: {LOG}",
            ],
        )


class RequirementsPageTests(unittest.TestCase):
    def test_pass_line_counts_every_parsed_row(self) -> None:
        results = [RequirementResult(f"package{i}") for i in range(11)]
        self.assertEqual(
            BootView().requirements_lines(results),
            ["Requirements OK (11 packages)"],
        )

    def test_failure_lines_use_the_real_reason_per_package(self) -> None:
        results = [
            RequirementResult("fastapi"),
            RequirementResult("pillow", "missing >= 10.0"),
            RequirementResult("psutil", "v5.0 below required >= 5.9"),
        ]
        self.assertEqual(
            BootView().requirements_lines(results),
            [
                "pillow: missing >= 10.0",
                "psutil: v5.0 below required >= 5.9",
            ],
        )


class ShutdownErrorTests(unittest.TestCase):
    def test_error_shutdown_is_exactly_two_lines(self) -> None:
        self.assertEqual(
            BootView(VERSION, LOG).shutdown_error_lines(
                "Another Cronus instance is running; close it first"
            ),
            [
                "Error: Another Cronus instance is running; close it first",
                f"Log: {LOG}",
            ],
        )


if __name__ == "__main__":
    unittest.main()

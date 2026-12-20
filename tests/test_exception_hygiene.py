"""Ratchet against new silently-swallowed broad exceptions.

Baseline: 597 broad handlers (``except`` / ``except Exception``) whose body
neither logs, re-raises, nor calls anything visible. The count may only go
down. Lower ``BASELINE`` when handlers are cleaned up, never raise it to make a
red test green.
"""
import ast
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {"__pycache__", "build", "dist", ".git", ".ruff_cache", "tests", "docs"}
LOG_WORDS = ("log", "print", "warn", "error", "audit", "emit", "raise", "debug", "trace", "report", "record")
BASELINE = 597


def _scan_files(root):
    for path in sorted(root.rglob("*.py")):
        rel = path.relative_to(root)
        if not (SKIP_DIRS & set(rel.parts[:-1])):
            yield path


def _has_visible_action(body):
    for node in ast.walk(ast.Module(body=body, type_ignores=[])):
        if isinstance(node, ast.Raise):
            return True
        if isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name):
                name = func.id
            elif isinstance(func, ast.Attribute):
                name = func.attr
            else:
                name = ""
            if any(word in name.lower() for word in LOG_WORDS):
                return True
    return False


def _is_annotated(body):
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
        value = body[0].value.value
        return isinstance(value, str) and "intentional" in value
    return False


def _silent_broad_handlers(root):
    found = []
    for path in _scan_files(root):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError):
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.ExceptHandler):
                continue
            broad = node.type is None or (
                isinstance(node.type, ast.Name) and node.type.id in ("Exception", "BaseException")
            )
            if broad and not _has_visible_action(node.body) and not _is_annotated(node.body):
                found.append(f"{path.relative_to(root)}:{node.lineno}")
    return found


class ExceptionHygieneTests(unittest.TestCase):
    def test_scan_covers_the_codebase(self):
        self.assertGreater(len(list(_scan_files(ROOT))), 100)

    def test_no_new_silent_broad_handlers(self):
        silent = _silent_broad_handlers(ROOT)
        self.assertLessEqual(
            len(silent),
            BASELINE,
            "new silent broad exception handler(s): " + ", ".join(silent[-10:]),
        )

    def test_scanner_flags_only_silent_broad_handlers(self):
        sample_source = (
            "try:\n    x()\nexcept Exception:\n    pass\n"
            "try:\n    y()\nexcept Exception as exc:\n    log(exc)\n"
            "try:\n    z()\nexcept ValueError:\n    pass\n"
            "try:\n    w()\nexcept Exception:\n    'intentional: ignore exception'\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "sample.py").write_text(sample_source, encoding="utf-8")
            self.assertEqual(_silent_broad_handlers(root), ["sample.py:3"])


if __name__ == "__main__":
    unittest.main()

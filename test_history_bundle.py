import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

import compare
import history_bundle


class HistoryBundleTests(unittest.TestCase):
    def test_comparison_files_unchanged_and_history_exact(self):
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            command = [sys.executable, "compare.py", str(out), "--revision", revision]
            subprocess.run(command, check=True)
            files = {p.relative_to(out).as_posix(): p.read_bytes()
                     for p in out.rglob("*") if p.is_file()}
            comparison = compare.build(revision)
            self.assertEqual({p: files[p] for p in comparison}, comparison)
            self.assertEqual({p: value for p, value in files.items() if p.startswith("history/")},
                             history_bundle.read_bundle(compare.ROOT))
            self.assertEqual(len(files), len(comparison) + 19)
            subprocess.run(command, check=True)
            (out / "history/pl-119-73/18/111/index.html").write_bytes(b"changed")
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)

    def test_changed_missing_unexpected_and_link_inputs_fail(self):
        name = Path("retained-history/history/pl-119-73/18/111/index.html")
        for change in ("manifest", "changed", "missing", "unexpected", "link"):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                shutil.copytree(compare.ROOT / "retained-history", root / "retained-history")
                pin = root / "retained-history.json"
                shutil.copyfile(compare.ROOT / pin.name, pin)
                target = root / name
                if change == "manifest":
                    pin.write_bytes(pin.read_bytes() + b" ")
                elif change == "changed":
                    target.write_bytes(target.read_bytes().replace(b"historical", b"Historical", 1) + b" ")
                elif change == "missing":
                    target.unlink()
                elif change == "unexpected":
                    (target.parent / "extra.html").write_bytes(b"extra")
                else:
                    saved = root / "same-bytes.html"
                    target.rename(saved)
                    target.symlink_to(saved)
                with self.assertRaises(ValueError):
                    history_bundle.read_bundle(root)

    def test_separate_budgets_and_reserved_namespace(self):
        with patch.object(compare, "build", return_value={"history/index.html": b"wrong"}):
            with self.assertRaisesRegex(ValueError, "reserved history"):
                compare.site_files("not-used")
        with patch.object(compare, "build", return_value={"index.html": b"x" * 65537}):
            with self.assertRaisesRegex(ValueError, "Catalog exceeds"):
                compare.site_files("not-used")
        with patch.object(history_bundle, "MAX_BYTES", 259827):
            with self.assertRaisesRegex(ValueError, "exceeds its build limit"):
                history_bundle.read_bundle(compare.ROOT)

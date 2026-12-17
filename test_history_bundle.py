import hashlib
import json
import re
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
    def test_site_preserves_comparison_bytes_and_loads_exact_history(self):
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            command = [sys.executable, "compare.py", str(out), "--revision", revision]
            subprocess.run(command, check=True)
            files = {p.relative_to(out).as_posix(): p.read_bytes()
                     for p in out.rglob("*") if p.is_file()}
            comparison = compare.build(revision)
            changed = {"index.html", "checksums.json"}
            self.assertEqual({p: files[p] for p in comparison.keys() - changed},
                             {p: comparison[p] for p in comparison.keys() - changed})
            home = files["index.html"].decode()
            aliases = re.findall(r'href="(history/[^"]+)"', home)
            self.assertEqual(set(aliases), {
                f"history/{edition}/18/{section}/"
                for edition in ("pl-119-73", "pl-119-142")
                for section in ("1001", "111", "1114")
            })
            self.assertEqual(len(aliases), 6)
            self.assertIn("These snapshots are not current law", home)
            for alias in aliases:
                self.assertIn(alias + "index.html", files)
            checksums = json.loads(files["checksums.json"])
            self.assertEqual(checksums["index.html"], hashlib.sha256(files["index.html"]).hexdigest())
            self.assertEqual({p: value for p, value in files.items() if p.startswith("history/")},
                             history_bundle.read_bundle(compare.ROOT))
            self.assertEqual(len(files), len(comparison) + 19)
            subprocess.run(command, check=True)
            (out / "history/pl-119-73/18/111/index.html").write_bytes(b"changed")
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)

    def test_changed_missing_unexpected_and_link_inputs_fail(self):
        name = Path("retained-history/history/pl-119-73/18/111/index.html")
        for change in ("manifest", "source", "changed", "missing", "unexpected", "link"):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                shutil.copytree(compare.ROOT / "retained-history", root / "retained-history")
                pin = root / "retained-history.json"
                shutil.copyfile(compare.ROOT / pin.name, pin)
                source = root / "docs/retained-history-source.json"
                source.parent.mkdir()
                shutil.copyfile(compare.ROOT / "docs/retained-history-source.json", source)
                self.assertEqual(len(history_bundle.read_bundle(root)), 19)
                target = root / name
                if change == "manifest":
                    pin.write_bytes(pin.read_bytes() + b" ")
                elif change == "source":
                    source.write_bytes(source.read_bytes() + b" ")
                elif change == "changed":
                    original = target.read_bytes()
                    self.assertEqual(original[:1], b"<")
                    target.write_bytes(b"[" + original[1:])
                elif change == "missing":
                    target.unlink()
                elif change == "unexpected":
                    (target.parent / "extra.html").write_bytes(b"extra")
                else:
                    saved = root / "same-bytes.html"
                    target.rename(saved)
                    target.symlink_to(saved)
                intended = {
                    "manifest": "digest differs",
                    "source": "digest differs",
                    "changed": "digest differs",
                    "missing": "Incomplete retained-history",
                    "unexpected": "Unexpected retained-history",
                    "link": "Expected a regular retained-history file",
                }
                with self.assertRaisesRegex(ValueError, intended[change]):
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

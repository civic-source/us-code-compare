import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import compare


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.rev = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()

    def test_full_paths_and_exact_links(self):
        pages = compare.build(self.rev)
        same_number = [p for p in pages if p.endswith("/section-1/index.html")]
        self.assertEqual(len(same_number), 2)
        for path in same_number:
            for receipt in compare.catalog(self.rev)["receipts"]:
                self.assertIn(receipt["acceptedDataCommitSha"].encode(), pages[path])
        self.assertIn(b"unavailable", pages["404.html"])

    def test_held_input_and_stale_revision(self):
        with self.assertRaises(ValueError):
            compare.catalog(self.rev, ["pl-119-142", "pl-119-149"])
        with self.assertRaises(ValueError):
            compare.catalog("0"*40)

    def test_cold_warm_and_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"site"
            cmd = [sys.executable, "compare.py", str(out), "--revision", self.rev]
            subprocess.run(cmd, check=True)
            subprocess.run(cmd, check=True)
            (out/"404.html").write_bytes(b"wrong")
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)

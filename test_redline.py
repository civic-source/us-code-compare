import json
import shutil
import tempfile
import unittest
from pathlib import Path
import redline

ROOT = Path(__file__).parent
EVIDENCE = ROOT / "evidence"
SECTION = EVIDENCE / redline.SOURCE[9:-3]
ROWS = json.loads((ROOT / "accepted.json").read_bytes())
BLOBS = [r["blobs"][redline.SOURCE] for r in ROWS]
RECEIPTS = [r["receipt"] for r in ROWS]


class RedlineTests(unittest.TestCase):
    def test_product_reconstructs_later_file(self):
        lines = redline.checked(EVIDENCE, redline.SOURCE, BLOBS, RECEIPTS)
        def substantive(name):
            return [s for s in (SECTION / name).read_text().splitlines()
                    if not s.startswith(("current_through:", "generated_at:"))]
        earlier = substantive("earlier.md")
        before = [r["content"] for r in lines if r["type"] != "add"]
        after = [r["content"] for r in lines if r["type"] != "del"]
        start = earlier.index(before[0])
        self.assertEqual(earlier[start:start + len(before)], before)
        self.assertEqual(earlier[:start] + after + earlier[start + len(before):], substantive("later.md"))
        self.assertEqual(next(s for s in earlier if s.startswith("Whoever,")),
                         next(s for s in substantive("later.md") if s.startswith("Whoever,")))

    def test_mutations_are_unavailable(self):
        for path, blobs, receipts in [(redline.SOURCE, BLOBS[::-1], RECEIPTS),
                                      ("section-1002", BLOBS, RECEIPTS),
                                      (redline.SOURCE, BLOBS, RECEIPTS[::-1])]:
            self.assertIsNone(redline.checked(EVIDENCE, path, blobs, receipts))
        for name in ["earlier.md", "later.md", "product.json"]:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)/"case"
                shutil.copytree(EVIDENCE, root)
                section = root / redline.SOURCE[9:-3]
                (section/name).unlink()
                self.assertIsNone(redline.checked(root, redline.SOURCE, BLOBS, RECEIPTS))
                (section/name).write_bytes(b"corrupt")
                self.assertIsNone(redline.checked(root, redline.SOURCE, BLOBS, RECEIPTS))

    def test_wrong_chapter_and_substituted_product(self):
        blobs = [r['blobs'][redline.CHAPTER_ONE] for r in ROWS]
        self.assertTrue(redline.checked(EVIDENCE, redline.CHAPTER_ONE, blobs, RECEIPTS))
        self.assertIsNone(redline.checked(EVIDENCE, redline.CONFLICT, blobs, RECEIPTS))
        self.assertIsNone(redline.checked(EVIDENCE, redline.CHAPTER_ONE, BLOBS, RECEIPTS))
        with tempfile.TemporaryDirectory() as tmp:
            clone = Path(tmp)/"evidence"
            shutil.copytree(EVIDENCE, clone)
            shutil.copyfile(SECTION/"product.json", clone/redline.CHAPTER_ONE[9:-3]/"product.json")
            self.assertIsNone(redline.checked(clone, redline.CHAPTER_ONE, blobs, RECEIPTS))

"""Exercise the real Compare CLI without granting a deployment."""
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import compare
import history_bundle
import private_inspector as inspector


class Links(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.hrefs = []
        self.feed(source.decode())

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.hrefs.append(dict(attrs)["href"])


def files(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


class PrivateInspectorTests(unittest.TestCase):
    def setUp(self):
        self.revision = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=compare.ROOT, text=True).strip()

    def invoke(self, out, *args, check=True):
        return subprocess.run([sys.executable, "compare.py", str(out), "--revision", self.revision, *args],
                              cwd=compare.ROOT, capture_output=True, check=check)

    def test_explicit_fixture_cli_is_separate_and_bookmark_links_are_static(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.invoke(root / "normal")
            self.assertFalse(any(path.startswith("inspector/") for path in files(root / "normal")))
            refused = self.invoke(root / "site", "--private-inspector", check=False)
            self.assertNotEqual(refused.returncode, 0)
            self.assertFalse((root / "site").exists())
            out = root / "private-inspector-rehearsal"
            self.invoke(out, "--private-inspector")
            actual = files(out)
            for route in (inspector.SOURCE, inspector.TARGET):
                path = route + "index.html"
                self.assertEqual(actual[path], files(root / "normal")[path])
            source, target = (inspector.INSPECT_SOURCE, inspector.INSPECT_TARGET)
            self.assertEqual(set(actual), {p+"index.html" for p in (source, target, inspector.SOURCE, inspector.TARGET)})
            forward = inspector.BASE+target+"#inspector-bookmark"
            self.assertEqual(Links(actual[source+"index.html"]).hrefs,
                             [forward, forward, inspector.BASE+inspector.SOURCE_BOOKMARK])
            self.assertEqual(Links(actual[target+"index.html"]).hrefs,
                             [inspector.BASE+inspector.SOURCE_BOOKMARK, inspector.BASE+inspector.TARGET_BOOKMARK])
            for route in (source, target):
                self.assertIn(b"Not current law", actual[route+"index.html"])
                self.assertNotIn(b"<script", actual[route+"index.html"])
            self.invoke(out, "--private-inspector")
            self.assertEqual(files(out), actual)
            (out / (source+"index.html")).write_bytes(b"wrong")
            stale = self.invoke(out, "--private-inspector", check=False)
            self.assertNotEqual(stale.returncode, 0)
            self.assertIn(b"Stale output", stale.stderr)

    def test_wrong_owner_missing_and_real_older_alias_fail_closed(self):
        history = history_bundle.read_bundle(compare.ROOT)
        accepted = compare.catalog(self.revision)
        path = inspector.TARGET+"index.html"
        cases = [
            ({k:v for k,v in history.items() if k != path}, "unavailable"),
            ({**history, path:history[inspector.SOURCE+"index.html"]}, "wrong sealed digest"),
            ({**history, path:history["history/pl-119-73/18/1114/index.html"]}, "wrong sealed digest"),
        ]
        for data, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                inspector.build_private_fixture(compare.ROOT, accepted, data)

"""Offline qualification against the existing Tracker generator; never rewrites evidence."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import compare
import redline


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], text=True).strip()


def main(tracker):
    pin = "b4513dabd9a87b3868ae677d4ce77e5395307ba3"
    if git(tracker, "rev-parse", "HEAD") != pin or git(tracker, "status", "--porcelain", "--untracked-files=no"):
        raise ValueError("Use a clean, trusted Tracker checkout at " + pin)
    data = compare.catalog(git(ROOT, "rev-parse", "HEAD"))
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        git(repo, "init", "--quiet")
        trees = []
        for index, name in enumerate(("earlier.md", "later.md")):
            for path in sorted(redline.PRODUCTS):
                evidence = ROOT/"evidence"/path.removeprefix("statutes/").removesuffix(".md")
                dest = repo/path
                dest.parent.mkdir(exist_ok=True, parents=True)
                dest.write_bytes((evidence/name).read_bytes())
                git(repo, "add", "--", path)
                if git(repo, "rev-parse", ":"+path) != data["paths"][path][index]:
                    raise ValueError("Wrong Git input: "+path)
            trees.append(git(repo, "write-tree"))
        raw = subprocess.check_output([tracker/"node_modules/.bin/tsx", ROOT/"tools/replay.mjs",
                                      tracker, repo, *compare.TAGS, *trees], cwd=tracker)
        seen = set()
        for line in raw.splitlines():
            result = json.loads(line)
            path = result["sourcePath"]
            if path not in redline.PRODUCTS or path in seen:
                raise ValueError("Unexpected or repeated full source path")
            seen.add(path)
            result.update(schema="compare.section/v1", pair=[r["publicationId"] for r in data["receipts"]])
            canonical = (json.dumps(result, sort_keys=True, separators=(",", ":"))+"\n").encode()
            if compare.digest(canonical) != redline.PRODUCTS[path] or not redline.checked(
                    ROOT/"evidence", path, data["paths"][path], data["receipts"]):
                raise ValueError("Regenerated or sealed product mismatch: "+path)
            print(compare.digest(canonical), path)
        if seen != redline.PRODUCTS.keys():
            raise ValueError("Incomplete output")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())

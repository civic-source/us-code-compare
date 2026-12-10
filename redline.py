"""Read one sealed generator result, with independently pinned inputs and product."""
import hashlib
import json
from html import escape
from pathlib import Path

SOURCE = "statutes/title-18/chapter-47/section-1002.md"
PRODUCT = "479978eb2b3af9575894aa354a132695de4139521744f6f5cad51afcdc86ecc0"
UNAVAILABLE = "<p>A verified text redline is unavailable.</p>"


def checked(root, path, blobs, receipts):
    if path != SOURCE:
        return None
    try:
        raw = (root / "product.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != PRODUCT:
            return None
        product = json.loads(raw)
        if (product["schema"] != "compare.section/v1" or product["sourcePath"] != path
                or product["pair"] != [r["publicationId"] for r in receipts]
                or [product["from"], product["to"]] != [r["acceptedDataTag"] for r in receipts]):
            return None
        for name, expected in zip(("earlier.md", "later.md"), blobs, strict=True):
            source = (root / name).read_bytes()
            header = f"blob {len(source)}\0".encode()
            if hashlib.sha1(header + source).hexdigest() != expected:
                return None
        return product["lines"]
    except (OSError, ValueError, KeyError):
        return None


def render(root: Path, path, blobs, receipts):
    lines = checked(root, path, blobs, receipts)
    if not lines:
        return UNAVAILABLE
    items = []
    for line in lines:
        label = {"add": "Added", "del": "Removed", "context": "Context"}[line["type"]]
        text = escape(line["content"]) or "(blank line)"
        items.append(f"<li><strong>{label}</strong> · {text}</li>")
    return ('<section aria-labelledby="redline"><h2 id="redline">Verified stored-text redline</h2>'
            '<p>The later file adds a status field and source-credit text. The operative paragraph is identical. '
            'The generator omits changing release and timestamp fields. This comparison describes the stored '
            'Markdown; it does not establish a legal amendment.</p><details><summary>Inspect changed lines and context</summary>'
            '<ol>'+''.join(items)+'</ol></details></section>')

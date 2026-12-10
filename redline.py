"""Read sealed generator results, with independently pinned inputs and product."""
import hashlib
import json
from html import escape
from pathlib import Path

SOURCE = "statutes/title-18/chapter-47/section-1002.md"
CHAPTER_ONE = "statutes/title-12/chapter-1/section-1.md"
CONFLICT = "statutes/title-12/chapter-11/section-1.md"
FOOTNOTE = "statutes/title-18/chapter-47/section-1004.md"
PRODUCTS = {
    SOURCE: "479978eb2b3af9575894aa354a132695de4139521744f6f5cad51afcdc86ecc0",
    CHAPTER_ONE: "6fbf155aced522fcd497eb6bd0b58dc72d94fb707b796a69dbb3cb85c5eb38f4",
}
UNAVAILABLE = "<p>A verified text redline is unavailable.</p>"


def checked(root, path, blobs, receipts):
    if path not in PRODUCTS:
        return None
    root = root / path.removeprefix("statutes/").removesuffix(".md")
    try:
        raw = (root / "product.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != PRODUCTS[path]:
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
    if path == CONFLICT:
        return UNAVAILABLE + "<p>The stored path says section 1, but both file headings say § 1441a–1. Provision identity is unresolved.</p>"
    if path == FOOTNOTE:
        return UNAVAILABLE + "<p>The source fidelity of this provision is unresolved.</p>"
    lines = checked(root, path, blobs, receipts)
    if not lines:
        return UNAVAILABLE
    items = []
    for line in lines:
        label = {"add": "Added", "del": "Removed", "context": "Context"}[line["type"]]
        text = escape(line["content"]) or "(blank line)"
        items.append(f"<li><strong>{label}</strong> · {text}</li>")
    return ('<section aria-labelledby="redline"><h2 id="redline">Verified stored-text redline</h2>'
            '<p>The later file adds a status field and source-credit text. Selected context lines can omit intervening unchanged text. '
            'The generator omits changing release and timestamp fields. This comparison describes the stored '
            'Markdown; it does not establish a legal amendment.</p><details><summary>Inspect changed lines and context</summary>'
            '<ol>'+''.join(items)+'</ol></details></section>')

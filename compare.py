"""Build the bounded, source-revision comparison catalog using the standard library."""
import argparse
import hashlib
import json
import re
import subprocess
from html import escape
from pathlib import Path

import history_bundle
import redline

ROOT = Path(__file__).resolve().parent
ACCEPTED = "534afc5787084bdf3d92504ce3b516e721237990ab3eca398fd6e62a2bf7bd80"
TAGS = ("pl-119-73", "pl-119-142")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def catalog(revision, pair=TAGS):
    committed = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if revision != committed or not re.fullmatch("[0-9a-f]{40}", revision):
        raise ValueError("Compare revision differs from checkout")
    for name in ("compare.py", "redline.py", "accepted.json", "history_bundle.py"):
        tracked = subprocess.check_output(["git", "show", f"{revision}:{name}"], cwd=ROOT)
        if tracked != (ROOT / name).read_bytes():
            raise ValueError("Build input differs from the pinned Compare commit")
    data = (ROOT / "accepted.json").read_bytes()
    if digest(data) != ACCEPTED or tuple(pair) != TAGS:
        raise ValueError("Unavailable release pair")
    old, new = json.loads(data)
    for release, tag in zip((old, new), TAGS):
        r = release["receipt"]
        commit = r["acceptedDataCommitSha"]
        if (r["acceptedDataTag"] != tag or r["trackerSubmodulePinSha"] != commit
                or r["publicationId"] != f"pub-{tag}-{commit[:12]}"
                or not r["validationPassed"] or not r["requiredScopesComplete"]):
            raise ValueError("Unverified source revision")
    if set(old["blobs"]) != set(new["blobs"]):
        raise ValueError("Unsupported path coverage")
    rows = {}
    for path in sorted(old["blobs"]):
        if not re.fullmatch(r"statutes/title-[0-9]+/chapter-[0-9A-Za-z-]+/section-[0-9A-Za-z-]+\.md", path):
            raise ValueError("Unsupported source path")
        rows[path] = [old["blobs"][path], new["blobs"][path]]
    return {"schema": "compare.source-pair/v1", "compareRevision": revision,
            "acceptanceSha256": ACCEPTED, "receipts": [old["receipt"], new["receipt"]], "paths": rows}


def page(title, content):
    return ('<!doctype html><html lang="en"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{escape(title)} · U.S. Code Compare</title>'
            '<style>body{max-width:52rem;margin:auto;padding:1.25rem;font:1.1rem/1.55 system-ui}'
            'code,a,details{overflow-wrap:anywhere}li{margin-block:.6rem}</style>'
            f'<main><h1>{escape(title)}</h1>{content}</main></html>').encode()


def retained_history_links(history):
    # Only link edition aliases present in the digest-verified history bundle.
    aliases = []
    for name in history:
        match = re.fullmatch(r"history/(pl-119-(?:73|142))/([0-9]+)/([0-9]+)/index\.html", name)
        if match:
            edition, title, section = match.groups()
            aliases.append((TAGS.index(edition), int(title), int(section), name[:-len("index.html")]))
    if not aliases:
        return ""
    links = "".join(f'<li><a href="{escape(route, quote=True)}">{title} U.S.C. § {section} · '
                    f'{TAGS[edition].upper().replace("PL-", "PL ")}</a></li>'
                    for edition, title, section, route in sorted(aliases))
    return ('<h2>Retained U.S. Code snapshots</h2>'
            '<p>Selected provisions from two publisher editions. These snapshots are not current law.</p>'
            f'<ul>{links}</ul>')


def build(revision, history=()):
    data = catalog(revision)
    files = {"pair.json": encode(data)}
    links = []
    for path, blobs in data["paths"].items():
        title, chapter, section = path.removeprefix("statutes/").removesuffix(".md").split("/")
        label = f'{title[6:]} U.S.C. § {section[8:]} (chapter {chapter[8:]})'
        pair = "--".join(r["publicationId"] for r in data["receipts"])
        route = f"{pair}/{title}/{chapter}/{section}/"
        if path == redline.CONFLICT:
            label = "Title 12, chapter 11 · stored section-1 file (heading § 1441a–1)"
        links.append(f'<li><a href="{route}">{label}</a></li>')
        sources = []
        for receipt, blob in zip(data["receipts"], blobs):
            url = 'https://github.com/civic-source/us-code/blob/' + receipt["acceptedDataCommitSha"] + '/' + path
            sources.append(f'<li><a href="{url}">Read {receipt["acceptedDataTag"].upper()} source</a>'
                           f'<br>Git blob <code>{blob}</code></li>')
        state = "The stored source file differs." if blobs[0] != blobs[1] else "The stored source files are identical."
        files[route + "index.html"] = page(label, f'<p>{state}</p>'
            + redline.render(ROOT / 'evidence', path, blobs, data['receipts']) + '<ul>'+''.join(sources)
            +'</ul><p><a href="../../../../">All available comparisons</a></p>')
    files["index.html"] = page("U.S. Code Compare", '<p>Compare the stored source files for four chapter-qualified '
        'provisions in PL 119-73 and PL 119-142. Other provisions and release pairs are unavailable.</p><ul>'
        + ''.join(links) + '</ul><a href="pair.json">Download the source identities and release receipts</a>'
        + retained_history_links(history))
    files["404.html"] = page("Comparison unavailable", '<p>This release pair or provision is outside the verified catalog.</p>'
        '<a href="/us-code-compare/">Browse available comparisons</a>')
    files["checksums.json"] = encode({p: digest(v) for p, v in files.items()})
    return files


def site_files(revision):
    history = history_bundle.read_bundle(ROOT)
    comparison = build(revision, history)
    if len(comparison) > 16 or sum(map(len, comparison.values())) > 65536:
        raise ValueError("Catalog exceeds the qualified build limit")
    if any(name == "history" or name.startswith("history/") for name in comparison):
        raise ValueError("Comparison output overlaps the reserved history paths")
    return comparison | history


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--private-inspector", action="store_true",
                        help="Write only the nonpublishing Inspector fixture")
    args = parser.parse_args()
    if args.private_inspector:
        if not re.fullmatch(r"private-inspector-[A-Za-z0-9-]{1,48}", args.output.name):
            parser.error("Private Inspector requires a dedicated private-inspector-* output")
        files = inspector_fixture_files(args.revision)
    else:
        files = site_files(args.revision)
    if args.output.exists():
        if args.output.is_symlink() or any(p.is_symlink() for p in args.output.rglob("*")):
            raise ValueError("Unexpected link in cached output")
        present = {p.relative_to(args.output).as_posix(): p for p in args.output.rglob("*") if p.is_file()}
        if present.keys() != files.keys() or any(p.stat().st_size != len(files[k]) or p.read_bytes() != files[k]
                                                 for k,p in present.items()):
            raise ValueError("Stale output")
        return
    for name, data in files.items():
        dest = args.output / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)


def inspector_fixture_files(revision):
    data = catalog(revision)
    for name in ("private_inspector.py", "evidence/inspector/18-111-pl-119-142.json"):
        tracked = subprocess.check_output(["git", "show", f"{revision}:{name}"], cwd=ROOT)
        if tracked != (ROOT / name).read_bytes():
            raise ValueError("Private Inspector input differs from the reviewed Compare commit")
    from private_inspector import build_private_fixture
    return build_private_fixture(ROOT, data, history_bundle.read_bundle(ROOT))


if __name__ == "__main__":
    main()

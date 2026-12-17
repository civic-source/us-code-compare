"""Opt-in, nonpublishing Inspector fixture for one retained source occurrence.

Reproduce the issuer witness from the pinned OLRC Title 18 original plus the
reviewed Compare transfer. The checked-in packet is an independently reviewed
bounded witness, not a new edition, corpus, or general relationship index.
"""
import hashlib
from html import escape
import json

from history_bundle import read_regular, verify_digest


WITNESS_FILE = "evidence/inspector/18-111-pl-119-142.json"
WITNESS_SHA256 = "3b133b48f2f4cc9743a408633ff25afd969651d097ae4795ce431e9c4189b1f6"
TRANSFER_SHA256 = "582281ed46cbf76e2feb38206744afba48a245b05aedb123deec80ce4e76963a"
EDITION = "pl-119-142"
PUBLICATION = "pub-pl-119-142-7297bf86fe00"
DATA_COMMIT = "7297bf86fe00c0f850e1da9df5af5a03383fea70"
COLLECTION = "olrc-pilot-5264964aa90d521b91e8c9f4fbe6a5e252eae8e2b7a65f091bb408bf2706c0ad"
MEMBER = "d7cee2875371e43ada68ec936bc43fe5e8be62b86fa8175cabd8c80c261232c2"
BASE = "/us-code-compare/"
SOURCE = f"history/{EDITION}/18/111/"
TARGET = f"history/{EDITION}/18/1114/"
SOURCE_BOOKMARK = SOURCE + "#subsec-a-1"
TARGET_BOOKMARK = TARGET + "#-1114-protection-of-officers-and-employees-of-the-united-states"
INSPECT_SOURCE = f"inspector/{EDITION}/title-18/chapter-7/section-111/"
INSPECT_TARGET = f"inspector/{EDITION}/title-18/chapter-51/section-1114/"
# Reviewed immutable alias leaves, not release-unqualified guesses.
LEAVES = {
    SOURCE: ("111", "7", "7c83dcb5923002cd1c57e8f2cd55f5ae2ca848550ced8114f0e6e147cf4c439e"),
    TARGET: ("1114", "51", "18db6e520f2cd3df60049cf1c9b0454845c4a4c85d44b12205e9f396bf9c09b6"),
}


def verified_aliases(root, history):
    transfer = read_regular(root / "docs/retained-history-source.json", 32768)
    verify_digest(transfer, TRANSFER_SHA256)
    source = json.loads(transfer)
    files = {}
    for alias, (number, chapter, digest) in LEAVES.items():
        member = f"history/collection/{COLLECTION}/18/{number}/"
        version = [
            (v["edition"], v["release"], v["title"], v["chapter"], v["publisherSection"], v["memberSha256"])
            for v in source["versions"] if v["route"] == member
        ]
        if (version != [("Online@119-142", EDITION, "18", chapter, f"/us/usc/t18/s{number}", MEMBER)]
                or [a["destination"] for a in source["aliases"] if a["alias"] == alias] != [member]):
            raise ValueError("Historical Inspector alias is not independently qualified")
        name = alias + "index.html"
        if name not in history:
            raise ValueError("Selected historical Inspector page is unavailable")
        if hashlib.sha256(history[name]).hexdigest() != digest:
            raise ValueError("Selected historical Inspector page has the wrong sealed digest")
        files[name] = history[name]
    return files


def page(section, heading, content):
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<meta name="robots" content="noindex,nofollow"><link rel="icon" href="data:,">'
            f'<title>Private historical Inspector · 18 U.S.C. § {section}</title></head><body>'
            f'<main><h1 id="inspector-bookmark">18 U.S.C. § {section} · {heading}</h1>'
            '<p>Private Inspector fixture. Retained publisher edition: Online@119-142. Not current law.</p>'
            f'{content}</main></body></html>').encode()


def link(path, label):
    return f'<a href="{escape(BASE + path, quote=True)}">{escape(label)}</a>'


def build_private_fixture(root, data, history):
    receipt = [r for r in data["receipts"] if r["acceptedDataTag"] == EDITION]
    if (len(receipt) != 1 or receipt[0]["publicationId"] != PUBLICATION
            or receipt[0]["acceptedDataCommitSha"] != DATA_COMMIT):
        raise ValueError("No independently qualified historical Inspector receipt")
    raw = read_regular(root / WITNESS_FILE, 4096)
    verify_digest(raw, WITNESS_SHA256)
    model = json.loads(raw)
    w = model["witness"]
    source, target = w["source"], w["target"]
    if (
        (w["edition"], w["publicationId"], w["dataCommit"], w["collection"], w["member"])
        != (EDITION, PUBLICATION, DATA_COMMIT, COLLECTION, MEMBER)
        or (source["chapter"], source["owner"], source["publisherParagraph"], source["scope"], source["href"])
        != ("7", "idd32f1380-b5bd-11f1-a405-86f9ef1fd617", "idd32f1382-b5bd-11f1-a405-86f9ef1fd617",
            "/us/usc/t18/s111/a/1", BASE + SOURCE_BOOKMARK)
        or (target["chapter"], target["owner"], target["scope"], target["href"])
        != ("51", "idd395c45b-b5bd-11f1-a405-86f9ef1fd617", "/us/usc/t18/s1114", BASE + TARGET_BOOKMARK)
    ):
        raise ValueError("Historical Inspector occurrence is not bound to the selected owners")
    files = verified_aliases(root, history)
    body = model["paragraphText"]
    start, end = source["span"]
    if not 0 <= start < end <= len(body) or body[start:end] != source["literal"]:
        raise ValueError("Historical Inspector occurrence span does not match")
    evidence = INSPECT_TARGET + "#inspector-bookmark"
    files[INSPECT_SOURCE + "index.html"] = page("111", "one outbound statutory citation",
        "<h2>Source excerpt</h2><p>" + escape(body[:start]) + link(evidence, source["literal"])
        + escape(body[end:]) + '</p><p>' + link(evidence, "Evidence: 18 U.S.C. § 1114")
        + ' · ' + link(SOURCE_BOOKMARK, "Exact retained source paragraph") + '</p>')
    files[INSPECT_TARGET + "index.html"] = page("1114", "one incoming statutory citation",
        '<p>' + link(SOURCE_BOOKMARK, "Cited by 18 U.S.C. § 111(a)(1)")
        + ' · ' + link(TARGET_BOOKMARK, "Read the retained target section") + '</p>')
    if len(files) != 4 or sum(map(len, files.values())) > 48_000:
        raise ValueError("Private Inspector fixture exceeds its independent build limits")
    return files

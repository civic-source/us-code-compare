"""Verify and load the finite, reviewed static history transfer."""
import hashlib
import json
from pathlib import Path
import re
import stat

MANIFEST_SHA256 = "b079c0545f0999d39f0d8b815c5862503349ada006efba49dec78e28c1965969"
MAX_BYTES = 300_000
FILE_COUNT = 19
ROUTE = re.compile(
    r"history/(?:pl-119-(?:73|142)|collection/olrc-pilot-[0-9a-f]{64})/"
    r"[0-9]+/[0-9]+/(?:index\.html|source-evidence\.json)"
)


def read_regular(path, max_bytes):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("Expected a regular retained-history file")
    with path.open("rb") as stream:
        data = stream.read(max_bytes + 1)
    if not data or len(data) > max_bytes:
        raise ValueError("Retained-history input exceeds its build limit")
    return data


def verify_digest(data, expected):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("Retained-history digest differs from the reviewed transfer")


def read_bundle(root: Path):
    manifest = read_regular(root / "retained-history.json", 8192)
    verify_digest(manifest, MANIFEST_SHA256)
    pin = json.loads(manifest)
    try:
        source = read_regular(root / "docs/retained-history-source.json", 32768)
        verify_digest(source, pin["sourceTransferSha256"])
        files = pin["files"]
        if (pin["schema"] != "compare.retained-history/v1" or len(files) != FILE_COUNT
                or any(not ROUTE.fullmatch(name) for name in files)):
            raise ValueError("Invalid retained-history inventory")
        return read_files(root / "retained-history", files)
    except FileNotFoundError as exc:
        raise ValueError("Missing retained-history input") from exc


def read_files(root, expected):
    parents = {p for name in expected for p in Path(name).parents}
    if not stat.S_ISDIR(root.lstat().st_mode):
        raise ValueError("Invalid retained-history directory")
    result = {}
    remaining = MAX_BYTES
    pending = [root]
    seen_dirs = {Path(".")}
    while pending:
        for entry in sorted(pending.pop().iterdir()):
            relative = entry.relative_to(root)
            name = relative.as_posix()
            if relative in parents and stat.S_ISDIR(entry.lstat().st_mode):
                seen_dirs.add(relative)
                pending.append(entry)
            elif name in expected:
                payload = read_regular(entry, remaining)
                verify_digest(payload, expected[name])
                result[name] = payload
                remaining -= len(payload)
            else:
                raise ValueError("Unexpected retained-history path")
    if result.keys() != expected.keys() or seen_dirs != parents:
        raise ValueError("Incomplete retained-history inventory")
    return result

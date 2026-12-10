"""Report on sealed preview products; writes no product files and activates no generation."""
import argparse
import gzip
import json
import platform
import subprocess
import sys

import compare
import redline

ROOT = compare.ROOT
GENERATOR = {
    "commit": "b4513dabd9a87b3868ae677d4ce77e5395307ba3",
    "lockfile": "pnpm-lock.yaml",
    "lockSha256": "e4d93112f169063ae04b625fd456ba25c3dc12f2ff3f5e5c56db916d97d76913",
}


def report(paths):
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    catalog = compare.catalog(revision)
    pages = compare.build(revision)
    recipe = {}
    for name in ("qualify.py", "compare.py", "redline.py", "tools/replay.py", "tools/replay.mjs"):
        committed = subprocess.check_output(["git", "show", f"{revision}:{name}"], cwd=ROOT)
        if committed != (ROOT/name).read_bytes():
            raise ValueError("Uncommitted recipe input")
        recipe[name] = compare.digest(committed)
    commits = [r["acceptedDataCommitSha"] for r in catalog["receipts"]]
    pair = "--".join(r["publicationId"] for r in catalog["receipts"])
    inventory = {}
    sizes = {}
    products = {}
    for path in paths:
        if path not in redline.PRODUCTS or not redline.checked(
                ROOT/"evidence", path, catalog["paths"][path], catalog["receipts"]):
            raise ValueError("Unavailable or unverified full source path")
        stem = path.removeprefix("statutes/").removesuffix(".md")
        route = f"{pair}/{stem}/index.html"
        raw = (ROOT/"evidence"/stem/"product.json").read_bytes()
        if compare.digest(raw) != redline.PRODUCTS[path]:
            raise ValueError("Stale product")
        packed = gzip.compress(raw, compresslevel=9, mtime=0)
        key = compare.digest(packed)
        inventory[path] = key
        sizes[key] = len(packed)
        products[path] = {"pair": commits, "blobs": catalog["paths"][path], "route": route,
                          "pageSha256": compare.digest(pages[route]), "payloadSha256": compare.digest(raw)}
    receipt = {"schema": "compare.sealed-recheck/v1", "compareRevision": revision,
               "acceptanceSha256": compare.ACCEPTED, "recipe": recipe, "sealedGenerator": GENERATOR,
               "runtime": [platform.python_implementation(), platform.python_version()],
               "productsSha256": compare.digest(compare.encode(products)),
               "checks": ["accepted-pair", "full-path", "both-source-blobs", "sealed-product", "rendered-page"]}
    manifest = compare.encode({"schema": "compare.storage-sample/v1", "pair": commits, "payloads": inventory})
    return {"product": products, "receipt": receipt, "storageBytes": {
        "perPathGzip": sum(sizes[key] for key in inventory.values()),
        "uniqueGzip": sum(sizes.values()), "pairInventory": len(manifest)}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", help="Exact qualified source path; defaults to both sealed products")
    args = parser.parse_args()
    try:
        print(json.dumps(report([args.path] if args.path is not None else sorted(redline.PRODUCTS)), sort_keys=True))
    except ValueError as exc:
        sys.exit(str(exc))

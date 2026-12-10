# U.S. Code Compare

Compare builds a static catalog of four chapter-qualified Git source records for PL 119-73 and PL 119-142. Each comparison links to both immutable source files. The catalog reports file identity; one provision has a verified stored-text redline. The current reader has no dependency on this build.

Run from a clean checkout with Git and Python 3.11 or later:

```sh
python3 -m unittest -v
python3 compare.py site --revision "$(git rev-parse HEAD)"
```

A second run verifies the existing output. The build reads the reviewed release receipts and Git blob IDs in `accepted.json` and performs no network requests. Reviewers can check each blob using the GitHub contents API for the full path at the recorded data commit. The receipt source URL is pinned to the Tracker ledger revision. The build records its own repository commit separately.

Pull requests run read-only build checks. A push to main builds the same bounded artifact before the dedicated GitHub Pages deployment job.

The §1002 page includes one sealed output of Tracker's [streaming diff generator](https://github.com/civic-source/us-code-tracker/blob/b4513dabd9a87b3868ae677d4ce77e5395307ba3/scripts/lib/diff-stream.ts). The two complete stored Markdown inputs under `evidence/1002` are bound to the accepted Git blobs and chapter-qualified path. The build verifies the decoded product SHA-256, schema, release pair and input identities before displaying it. Other catalog pages retain their source links.

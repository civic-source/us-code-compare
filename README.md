# U.S. Code Compare

Compare builds a static catalog of four chapter-qualified Git source records for PL 119-73 and PL 119-142. Each comparison links to both immutable source files. The catalog reports file identity; two provisions have verified stored-text redlines. The current reader has no dependency on this build.

Run from a clean checkout with Git and Python 3.11 or later:

```sh
python3 -m unittest -v
python3 compare.py site --revision "$(git rev-parse HEAD)"
```

A second run verifies the existing output. The build reads the reviewed release receipts and Git blob IDs in `accepted.json` and performs no network requests. Reviewers can check each blob using the GitHub contents API for the full path at the recorded data commit. The receipt source URL is pinned to the Tracker ledger revision. The build records its own repository commit separately.

Pull requests run read-only build checks. A push to main builds the same bounded artifact before the dedicated GitHub Pages deployment job.

The §1002 page includes one sealed output of Tracker's [streaming diff generator](https://github.com/civic-source/us-code-tracker/blob/b4513dabd9a87b3868ae677d4ce77e5395307ba3/scripts/lib/diff-stream.ts). The two complete stored Markdown inputs under the chapter-qualified evidence directory are bound to the accepted Git blobs and chapter-qualified path. The build verifies the decoded product SHA-256, schema, release pair and input identities before displaying it. Other catalog pages retain their source links.

To independently regenerate and verify the qualified products, run `python3 tools/replay.py /path/to/tracker` with a trusted, clean Tracker checkout at `b4513dabd9a87b3868ae677d4ce77e5395307ba3` and its locked dependencies installed. The verifier builds fresh bounded Git trees from the complete accepted blobs, invokes the existing generator, and checks the canonical output digests and full path set. Running it twice exercises independent cold replays. The regular build also rechecks input and product bytes on warm runs.

Chapter 1 and chapter 11 have distinct title-12/section-1 paths. Only chapter 1 qualifies. Chapter 11’s stored heading conflicts with its path; §1004’s source fidelity is unresolved. Their source links remain available.

The [pre-1.0 retention decision and glossary](docs/preview-retention.md) describe how to recheck a sealed preview and measure its storage with `python3 qualify.py`.

## Retained history

The build also carries a separate, finite set of 12 immutable historical pages,
six edition aliases and one evidence response under `history/`. These are
previously retained snapshots, not current law or general historical coverage.
The [source transfer record](docs/retained-history-source.json) records the
Tracker revision, edition, source identities and previously reviewed body digests.
See [the sealed file inventory](retained-history.json) for the exact served bytes.
The history bundle has a separate 300,000-byte limit and cannot use the
comparison catalog's paths or budget. The build does not regenerate historical
law from current-law inputs. Verify the Compare destinations after deployment
before moving any existing Tracker entry points.

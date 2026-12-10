# ADR 0001 · Pre-1.0 preview retention

Compare is in active development. Keep one active generated preview. Keep at most one prior complete, verified generation while a named rollback need exists. After a replacement passes live route and evidence checks and the rollback need ends, the prior bundle becomes eligible for expiry. Never reconstruct rollback from a mixture of generations.

## Glossary

- An **accepted edition** binds a source repository, exact data commit and acceptance evidence. A release label alone cannot identify it.
- A **comparison product** binds the ordered editions, complete chapter-qualified locator, input blobs, canonical stored result and observable page, including its route and anchors. Identical source and output at the same address can reuse the product after a successful recheck.
- A **qualification receipt** records which recipe and checks ran, their results, runtime and dependency closure, and full lockfile provenance. Preserve a new receipt when the recipe changes. A changed or suspect dependency requires fresh qualification before activation. A matching digest alone cannot authorize reuse.
- A **generation** is a complete deliverable preview. Its staging bundle is disposable. Keep acceptance records, compact result digests, qualification evidence and bounded regression fixtures independently of generated bundles.

## Operating policy

For future CI staging uploads, use a one-day expiry when no longer needed after handoff. Keep a pending deployment or explicitly designated rollback generation available through its verification window. A maintainer reviews any exception before expiry. Apply this policy only to temporary generated outputs. This decision authorizes no retrospective deletion, URL retirement, retention-setting change or change to existing release evidence.

A recipe-only recheck that reproduces both input identities, the canonical product, page and anchors needs a receipt; reuse its existing address. Preserve previously issued identities. Refuse reuse when inputs, paths, dependencies or results cannot be verified. A change to a source edition, locator or observable result requires a new qualification decision.

Before v1, maintainers must choose a supported citation/URL lifetime, evidence custody, rollback window and migration policy and test restoration before announcing those guarantees.

## Report-only experiment

Run `python3 qualify.py` in a committed checkout. It checks the two sealed comparisons in the single accepted PL 119-73 → PL 119-142 pair. The receipt attests a local standard-library recheck. Its generator commit and SHA-256 of the complete upstream lockfile describe the sealed products' provenance. A generator or dependency change requires separate generator replay with the pinned loaded code and verified locked installation. The report does not attest an installed Node dependency tree. No site route or storage layout consumes this report.

On CPython 3.12.14, per-path level-9 gzip and content-addressed unique gzip each use 1,728 logical payload bytes. The proposed pair inventory adds 412 bytes (2,140 total). The baseline counts only the two gzip objects. Common transport and filesystem overhead are excluded. There are two distinct products and one pair; cross-pair savings remain unknown. Before adopting a store, qualify a second independently accepted pair and measure its incremental payload and inventories. Do not allocate another full tree for this experiment.

# Contributing

Thank you for considering a contribution. This document covers the mechanics of opening a Pull Request. For the substantive design constraints any change must respect, see `GOVERNANCE.md` and `ARCHITECTURE.md`.

## Scope of contributions accepted

This repository accepts contributions of four kinds:

1. **New wrapper methods in `src/sophis_grpc/client.py`** that surface existing gRPC methods of the Sophis node.
2. **New or improved examples** in `examples/`.
3. **FastAPI endpoint additions** in `rest/` — subject to the read-only-default rule documented in `GOVERNANCE.md`.
4. **Documentation, tests, packaging improvements.**

Pull Requests outside this scope are out of scope and will be closed with a pointer to the right destination:

- **New Sophis protocol features** belong in [`sophis-network/Sophis`](https://github.com/sophis-network/Sophis) and follow the SIP process there.
- **Recipient address lists** belong nowhere related to Sophis core team channels — see the `green-miner-pledge` and `donation-dashboard` community repositories.
- **Categorization vocabularies** belong in [`sophis-network/community-labels`](https://github.com/sophis-network/community-labels).

## Pull Request format

1. **Branch from `main`.** Use a short descriptive branch name (e.g., `add-da-section-method`, `fix-event-stream-reconnect`).
2. **One change per PR.** Combining multiple unrelated changes makes review harder.
3. **PR description must include**:
   - What changed and why.
   - Whether existing consumers need to update their code (semver implication).
   - Whether the change touches the FastAPI wrapper (in which case read-only-default rules apply).

## Developer Certificate of Origin (DCO)

Every commit must be signed off, certifying that you have the right to contribute the change under Apache License 2.0 (this repository's license). Add `Signed-off-by:` to each commit:

```
git commit -s -m "Add getDaSection wrapper method"
```

This appends a line like `Signed-off-by: Your Name <your.email@example.com>` to the commit message. The full DCO text is at <https://developercertificate.org/>; signing certifies the points listed there.

PRs without DCO signoff will be asked to amend before review.

## Testing your change

The repository ships with example scripts in `examples/` that double as smoke tests. Before opening a PR:

1. Run `./proto/fetch_and_compile.sh` to regenerate stubs against the latest `.proto` files (or your locally-pinned version).
2. Run `pytest` if you added tests (the test suite is incrementally growing; not every method has dedicated tests).
3. Spot-check at least one example script against a real (devnet or testnet) Sophis node to confirm your change does not break end-to-end flow.

There is no CI yet; testing is on the author's honor. As maintainers stabilize, CI will be added.

## Review timing

- **Additive changes (new methods, new examples):** at least 7 calendar days from PR open.
- **Breaking changes (renames, signature changes):** discouraged; if unavoidable, 21-day window and follows the deprecation policy in `GOVERNANCE.md`.
- **FastAPI write-endpoint additions:** 28-day window + unanimous maintainer approval.
- **Documentation-only fixes:** merged as soon as approved.
- **Governance changes (`GOVERNANCE.md`, `MAINTAINERS.md`, this file):** 28-day window + unanimous maintainer approval.

If a PR sits with no maintainer activity for 60 days, the author may comment to request attention. If still no response in 30 more days, the PR is closed and the author may reopen later.

## Code style

- Python 3.9+ compatible.
- Format with `black` (line length 100).
- Lint with `ruff` (default config).
- Docstrings: short and pragmatic. No paragraph-length module docstrings; one-line summaries on functions are enough unless the method has non-obvious behavior.
- Avoid unnecessary abstractions. The wrapper is a thin layer over generated stubs; resist the urge to introduce framework-style class hierarchies.

## Backwards compatibility

The wrapper API is consumed by downstream applications. Changes that would force downstream consumers to materially rewrite their code SHOULD be flagged prominently in the PR description and SHOULD include a migration note in the docstring and changelog.

The bar for backwards-incompatible changes is high. See the deprecation policy in `GOVERNANCE.md`.

## Code of conduct

There is no formal code of conduct file in this repository. The expectation is straightforward: discuss the code on its merits. Disagree about the right way to wrap a gRPC method, expose a REST endpoint, or structure a package freely; do not attack the proposer or any operator who chose differently. Maintainers may close threads that devolve into personal attacks.

## License of your contribution

By opening a Pull Request, you agree that your contribution is licensed under Apache License 2.0, matching the repository's `LICENSE`. The DCO sign-off makes this explicit.

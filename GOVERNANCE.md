# Governance

This document describes how decisions are made about the contents of `sophis-py`. The goal is to keep the Python client small, useful, and stable, without any single party (especially the Sophis core team) having decisive authority.

## Decision-making body

Decisions are made by the maintainers listed in `MAINTAINERS.md`. The Sophis core team is **not** on that list and has **no role** in design decisions.

## Process for adding new client methods

The client wrapper (`src/sophis_grpc/client.py`) exposes a friendly Python API on top of generated Protocol Buffer stubs. Adding a new wrapper method:

1. **Open a Pull Request** that:
   - Adds the wrapper method to `client.py`.
   - Adds an example usage to one of the `examples/` scripts (or a new script if the method introduces a new pattern).
   - Updates the table in `README.md` if a new example script is added.
2. **The new method must wrap an existing gRPC method.** This client does not invent RPC; it surfaces what the Sophis node exposes. New wrapper methods become possible as the upstream gRPC schema gains new RPCs.
3. **Review period:** at least 7 calendar days from PR open, unless the change is purely additive (no rename, no behavior change on existing methods) and all maintainers approve sooner.
4. **Approval threshold:**
   - At least 2 maintainer approvals, OR if there are fewer than 2 maintainers, the sole maintainer plus 7 days with no substantive objection from any subscriber to the repository.
   - No active maintainer NACK.

## Process for breaking changes

Breaking changes — renames, signature changes, removed methods — are **strongly discouraged**. Downstream consumers depend on stability.

If a breaking change is unavoidable:

1. Add the new method or signature alongside the old one.
2. Mark the old one with a `DeprecationWarning` and a pointer to the new one.
3. Keep the deprecated path working for at least **one full minor release cycle** (≥ 6 months in calendar time, or ≥ 1 minor `vX.Y` release after the introduction of the replacement).
4. Document the deprecation timeline in the changelog and in the deprecated method's docstring.

## Process for FastAPI wrapper changes

The `rest/` directory is **optional infrastructure**. Changes there follow the same process as `client.py` changes, but with one additional constraint:

- The FastAPI wrapper is **read-only by default**. Adding any endpoint that performs a state-changing operation (transaction submission, key handling, payment processing) requires unanimous maintainer approval and a 28-day review window. The default posture is to leave write operations to consumers using the gRPC client directly, not the REST surface.

## Process for proto compilation script

`proto/fetch_and_compile.sh` is the bridge between this repository and the canonical `.proto` files in `sophis-network/Sophis`. Changes to this script — different fetch sources, different `protoc` arguments, different output paths — require:

- A PR with rationale explaining why the change is necessary.
- 14-day review window (longer than ordinary client changes because the script affects every user's setup).
- Standard 2-maintainer or 1+silence approval.

## Versioning

This repository follows [Semantic Versioning](https://semver.org):

- `v0.x.y` — pre-stable. Any release may break API. Maintainers will document breakages but make no compatibility commitments.
- `v1.0.0` — first stable release. After this, `vX.Y.Z` follows strict semver: patch for bugfixes, minor for additions, major for breaks.
- Tags are cut by maintainers, not automated.

## Process for resolving disputes

If two maintainers disagree about a PR after the review period:

1. The disagreement is documented in the PR thread.
2. The submitter may revise and re-open, or withdraw.
3. If no maintainer is willing to merge after 30 days of inactivity, the PR closes as "no consensus" and the author may reopen no sooner than 6 months later with new information.

There is no escalation path to the Sophis core team. The core team is not the tiebreaker.

## What is explicitly out of scope

Maintainers do **not**:

- Audit downstream consumers' applications, instances, or deployments.
- Maintain or curate a list of approved deployment operators, dashboard implementations, or commercial users.
- Operate any infrastructure on behalf of the community.
- Decide which features the Sophis core protocol should add. Protocol decisions live in [`sophis-network/Sophis`](https://github.com/sophis-network/Sophis) and follow the SIP process there.
- Represent or speak for the Sophis core team or the Sophis Project.

## License of contributions

By submitting a Pull Request to this repository, the contributor agrees that their contribution is licensed under the Apache License, Version 2.0 — matching the repository's license (see `LICENSE`). The DCO sign-off requirement in `CONTRIBUTING.md` makes this explicit.

## Amendments to this document

Changes to `GOVERNANCE.md` itself follow the same process as adding a client method, with the additional requirement of a **28-calendar-day review window** and unanimous maintainer approval. The intent is to make governance changes harder than ordinary code changes.

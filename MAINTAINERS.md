# Maintainers

This repository is community-maintained. Maintainers are volunteers from the Sophis community whose role is to review Pull Requests against the Python client, keep the proto-compilation script working as the upstream `.proto` files evolve, cut tagged releases, and triage Issues from users.

The Sophis core team is **not** on this list and has no merge authority. The core team is not consulted on the design of this Python client, the FastAPI wrapper, or any operational choice this repository makes.

## Current maintainers

| Name / handle | Role | Since | Public key (optional) |
|---|---|---|---|
| _(none yet — repository is in template state until the first maintainer volunteers)_ | | | |

## Becoming a maintainer

Open an Issue titled `maintainer: volunteer <your handle>` describing:

- Your prior involvement in the Sophis community or in adjacent Python / blockchain-tooling work (no minimum required).
- Why you want to maintain a Python client for Sophis.
- Whether you commit to reviewing PRs and Issues within a reasonable response time (no formal SLA; the practical expectation is "responsive enough that PRs do not rot for months").
- Whether you have experience with `grpcio` / `protobuf` / `FastAPI` (helpful but not required).

Existing maintainers, if any, will respond. If there are no existing maintainers, the first volunteer becomes maintainer by self-declaration via PR — there is no permission to grant. The Sophis core team has no role in this decision.

## Conflict-of-interest expectations

Maintainers may themselves operate dashboards, indexers, bots, or commercial services built on top of `sophis-py`. That is fine. Maintainers SHOULD recuse from PR review when a change to the client would specifically advantage their own product over alternative consumers (e.g., adding a method that only their proprietary indexer would call).

Maintainers are not paid by the Sophis core team or by any specific operator. If a future funding source for maintainer time emerges (community grant, donor-funded stipend), it MUST be disclosed in this file alongside the maintainer's row.

## Resigning

Open a PR removing your row from this file. No notice period, no explanation required. The remaining maintainers should be informed in the PR thread.

## Removing an inactive maintainer

If a maintainer becomes unresponsive (no PR review activity for 90 days, no Issue response for 30 days, no equivalent communication on a public channel), the remaining maintainers may open an Issue proposing removal. Decision is by simple majority of remaining maintainers. If there is only one other maintainer, that maintainer decides unilaterally with a 14-day community-comment window.

If **all** maintainers become inactive simultaneously, the repository falls back to community self-organization: anyone may open an Issue proposing themselves as new maintainer, and if no Sophis-community objection emerges within 30 days, the volunteer self-merges into this file. The Sophis core team will not intervene to appoint maintainers.

## What maintainers do

- Review PRs that change `src/sophis_grpc/`, `examples/`, `rest/`, or `proto/fetch_and_compile.sh`.
- Cut tagged releases (`vX.Y.Z`) when there is meaningful new functionality or bug fixes.
- Maintain `proto/fetch_and_compile.sh` so it continues to track the canonical `.proto` files in `sophis-network/Sophis` as those evolve across Sophis releases.
- Triage Issues; close stale or off-topic Issues.
- Update this file when the maintainer roster changes.
- Optionally publish releases to PyPI as `sophis-py` once a stable maintainer roster forms (the package name on PyPI is squatted preemptively-or-not at the maintainers' discretion; do not assume any PyPI presence until a release announcement says so).

## What maintainers do not do

- Operate any instance of the FastAPI wrapper, any indexer, or any other Python service on behalf of the community.
- Audit downstream consumers' applications.
- Speak for the Sophis core team or the Sophis Project.
- Solicit donations to any address.
- Provide commercial support contracts (individual maintainers may offer such contracts in a personal capacity, but those are not endorsed by this repository).
- Maintain a list of "approved" downstream consumers, "verified" applications, or any equivalent.

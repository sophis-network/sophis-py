# sophis-py (community-built Python client for Sophis)

A community-maintained Python client library and reference examples for interacting with a Sophis node over gRPC. Includes an optional FastAPI wrapper that exposes a read-only REST surface in front of the gRPC layer.

This repository is **community-operated.** It is not maintained by, hosted by, or endorsed by the Sophis core team. The Sophis project ships the protocol, the reference node, the reference miner, the Rust SDK, and the canonical Protocol Buffer schemas. Language bindings — Python, TypeScript, Go, etc. — live in independent community repositories like this one, under independent governance.

---

## What this is

The Sophis reference node exposes a gRPC service over Protocol Buffers (`protowire` package). A Python application that wants to query the chain, subscribe to block events, submit transactions, or read Sophis-specific data (events, DA carriers, commitment levels, compact filters, etc.) needs:

1. The compiled Protocol Buffer stubs (`*_pb2.py`, `*_pb2_grpc.py`) generated from the canonical `.proto` files.
2. A thin client wrapper that handles connection, streaming subscriptions, and request/response correlation.
3. Example scripts that demonstrate common operations using both Sophis-inherited methods (block fetch, transaction submission) and Sophis-original methods (event logs, DA sections, commitment levels, compact filters, Merkle proofs, pruning info).

This repository provides all three:

- `proto/fetch_and_compile.sh` — script that downloads the canonical `.proto` files from `sophis-network/Sophis` and runs `protoc` to generate Python stubs into `src/sophis_grpc/_generated/`.
- `src/sophis_grpc/client.py` — a `SophisClient` class wrapping the generated stubs with a friendlier Python API.
- `examples/` — 8 scripts covering the most common operations (see §Examples below).
- `rest/` — optional FastAPI wrapper exposing a read-only REST surface (see §FastAPI wrapper below).

## What this is not

- **Not a Sophis core team initiative.** The Sophis core team does not maintain this repository and has no merge authority. The team ships the protocol; community ships language bindings.
- **Not an officially supported SDK.** Treat this as reference code. A second Python SDK with different design choices is welcome; this is one option among potentially many.
- **Not a hosted service.** This repository contains code, not running infrastructure. Nobody operates `api.sophis.network` or any equivalent. The FastAPI wrapper in `rest/` is code that anyone can deploy on their own machine; the project does not deploy or host any instance.
- **Not a wallet.** This client reads and writes to the chain via gRPC, but it does not hold keys, sign transactions, or store secrets. Transaction signing happens upstream (in `dilithium-wallet` or any equivalent), and the signed transaction is passed to `submit_transaction(...)` as bytes.

## Installation (operator's view)

```bash
# 1. Clone this repository
git clone https://github.com/sophis-network/sophis-py
git checkout v0.1.0  # pin to a tag for stability

# 2. Install Python dependencies
pip install -e .[fastapi]   # `fastapi` extra is optional, omit for gRPC-only

# 3. Fetch and compile the canonical .proto files
./proto/fetch_and_compile.sh

# 4. Verify
python -c "from sophis_grpc import SophisClient; print(SophisClient.__doc__)"
```

The `proto/fetch_and_compile.sh` step is **mandatory before first use** — without it, `sophis_grpc` cannot import the Protocol Buffer types. The script downloads the `.proto` files from a specific tag in the main Sophis repository (default: `main`), so re-running it after a Sophis release picks up new methods.

## Quick start

```python
from sophis_grpc import SophisClient

client = SophisClient("127.0.0.1:46110")

# Query basic chain state
info = client.get_block_dag_info()
print(f"Network: {info.network_name}")
print(f"Tip blue score: {info.virtual_parent_hashes[0]}")

# Subscribe to new blocks
for block_event in client.subscribe_block_added():
    print(f"New block: {block_event.block.verbose_data.hash}")
```

## Examples

| Script | Demonstrates |
|---|---|
| `examples/01_query_block.py` | `getBlock` — fetch a specific block by hash |
| `examples/02_subscribe_blocks.py` | Streaming subscription to `notifyBlockAdded` |
| `examples/03_query_balance.py` | `getBalanceByAddress` — read address balance |
| `examples/04_submit_transaction.py` | `submitTransaction` — broadcast a signed transaction |
| `examples/05_subscribe_events.py` | **Sophis J4** — subscribe to sVM event logs (`subscribeContractEvents`) |
| `examples/06_query_da_section.py` | **Sophis Phase 6** — read a Data Availability section (`getDaSection`) |
| `examples/07_query_commitment.py` | **Sophis L3** — read commitment level of a block (`getBlockCommitment`) |
| `examples/08_compact_filter.py` | **Sophis K2** — fetch BIP-157/158-equivalent compact filter (`getCompactFilter`) |

Sophis-specific examples (05–08) use methods that **do not exist in the inherited Kaspa schema** — a Kaspa Python client cannot call them. This is a primary reason for the existence of this repository.

## FastAPI wrapper

The `rest/` subdirectory contains an optional FastAPI server that exposes a read-only REST surface in front of the gRPC client. Run it with:

```bash
cd rest/
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8080
```

The wrapper is **read-only by default** (no transaction submission, no key handling). It exposes endpoints like `GET /block/{hash}`, `GET /balance/{address}`, `GET /events?contract=...`, `GET /pruning-info` — see `rest/main.py` for the full list.

**The Sophis project does not operate any instance of this FastAPI wrapper.** Anyone may deploy it for their own use; the responsibility for that deployment, its security posture, and its uptime rests with the operator. There is no canonical `api.sophis.network`.

## Governance summary

- Maintainers are **not** members of the Sophis core team. The core team does not have merge authority on this repository.
- Maintainers are recruited by self-declaration (see [`MAINTAINERS.md`](MAINTAINERS.md)).
- Versioning follows semver. Tags `v0.x.y` are pre-stable; `v1.0.0` is the first stable release with API guarantees.
- The repository is licensed Apache 2.0 (paridade with the main Sophis repository). See [`LICENSE`](LICENSE).

## Relation to other Sophis community resources

- [`sophis-network/Sophis`](https://github.com/sophis-network/Sophis) — main Sophis repository; canonical `.proto` files live here at `rpc/grpc/core/proto/`.
- [`sophis-network/green-miner-pledge`](https://github.com/sophis-network/green-miner-pledge) — community list of miners using `--donate-to`.
- [`sophis-network/community-labels`](https://github.com/sophis-network/community-labels) — recommended category vocabulary.
- [`sophis-network/donation-dashboard`](https://github.com/sophis-network/donation-dashboard) — reference architecture for community-built donation dashboards. Anyone building a dashboard in Python could use `sophis-py` as the data layer.

## License

Apache License 2.0. See [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).

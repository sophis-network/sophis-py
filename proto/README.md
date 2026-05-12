# Protocol Buffer setup

This directory is intentionally **almost empty**. It contains:

- `fetch_and_compile.sh` — the script that downloads the canonical `.proto` files from `sophis-network/Sophis` and compiles them into Python stubs.
- This README explaining the convention.

## Why is the schema not vendored here?

The `.proto` files are the canonical Sophis API surface — they live in the [main Sophis repository](https://github.com/sophis-network/Sophis) at `rpc/grpc/core/proto/`. Pinning a copy of the schema here would couple `sophis-py` to a specific Sophis snapshot, requiring a manual sync every time the upstream RPC schema changes (new methods, new fields, deprecations).

Instead, `fetch_and_compile.sh` reads the `.proto` files from a specific Sophis tag at install time and generates Python stubs locally. Users (and CI) re-run the script when they want to upgrade to a newer schema.

## How to run

From the repository root:

```bash
# Default: pull from main branch of sophis-network/Sophis
./proto/fetch_and_compile.sh

# Pin to a specific release tag
SOPHIS_RELEASE=v1.2.0 ./proto/fetch_and_compile.sh

# Pin to a specific commit
SOPHIS_RELEASE=abc1234 ./proto/fetch_and_compile.sh
```

The script writes the generated Python stubs into `src/sophis_grpc/_generated/`. That directory is gitignored — generated artifacts do not belong in version control.

## What gets generated

| Output file | What it is |
|---|---|
| `src/sophis_grpc/_generated/messages_pb2.py` | Python classes for every `message` in `messages.proto` and `rpc.proto` |
| `src/sophis_grpc/_generated/messages_pb2_grpc.py` | gRPC stub class `RPCStub` with one method per `rpc` |
| `src/sophis_grpc/_generated/__init__.py` | Empty file marking the directory as a Python package |

These files are imported by `src/sophis_grpc/client.py`. The wrapper class never re-exports them directly to consumers — consumers see a clean Python API, not the raw Protocol Buffer types.

## Dependencies

The compile step requires:

- `grpcio-tools` (provides `python -m grpc_tools.protoc`) — installed automatically by `pip install -e .`
- `git` — to clone the upstream Sophis repository for the schema files
- Bash + `curl` (on Unix-like systems) or PowerShell-compatible equivalent (on Windows)

If your environment lacks one of these, run `protoc` manually — see the comments inside `fetch_and_compile.sh` for the equivalent commands.

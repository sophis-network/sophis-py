# REST wrapper (optional)

A FastAPI server that exposes a **read-only** REST surface in front of `sophis_grpc.client`. Designed for:

- Web2 backends that prefer JSON/HTTP over Protocol Buffers/gRPC
- Browser-side tooling
- Monitoring stacks (Grafana, Prometheus) that scrape HTTP endpoints
- Quick experiments and demos

## Read-only by default

The default endpoints do **not** include any state-changing operations:

- No `POST /submit_transaction` (use the gRPC client for that, with proper auth)
- No key handling
- No payment processing

Adding write endpoints requires unanimous maintainer approval and a 28-day review window — see `GOVERNANCE.md` in the repository root.

## Run locally

```bash
# From the repository root, install with the [fastapi] extra
pip install -e ..[fastapi]

# Generate the protobuf stubs if you haven't already
./../proto/fetch_and_compile.sh

# Launch the FastAPI app
cd rest/
uvicorn main:app --host 0.0.0.0 --port 8080 --reload

# Configure target Sophis node via environment variables
SOPHIS_RPC_HOST=127.0.0.1 SOPHIS_RPC_PORT=46110 uvicorn main:app
```

The Swagger UI is automatically available at <http://localhost:8080/docs> and ReDoc at <http://localhost:8080/redoc>.

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Liveness check — returns 200 if the gRPC channel can be opened |
| `GET` | `/info` | Node info: version, mempool size, peer count |
| `GET` | `/dag-info` | Chain state: network, virtual parents, blue score |
| `GET` | `/block/{hash}` | Fetch a block by hash |
| `GET` | `/balance/{address}` | Address balance in sompi |
| `GET` | `/balances?addresses=...` | Batch balance lookup |
| `GET` | `/events` | Sophis J4 — query sVM contract event logs |
| `GET` | `/da/section/{carrier_id}` | Sophis Phase 6 — DA section fragment |
| `GET` | `/da/bundle/{bundle_id}` | Sophis Phase 6 — reassembled bundle |
| `GET` | `/commitment/{block_hash}` | Sophis L3 — block commitment level |
| `GET` | `/compact-filter/{block_hash}` | Sophis K2 — BIP-157/158 filter |
| `GET` | `/pruning-info` | Sophis J8 — current pruning point info |

## Deployment posture

This wrapper is intended to be **deployed by the consumer** (you, your team, your service), not by the Sophis core team. There is no canonical `api.sophis.network`.

For production deployment, you should add:

- Authentication (the FastAPI app has no auth out of the box)
- Rate limiting (e.g., via `slowapi` or a reverse proxy)
- HTTPS termination (via nginx/caddy/traefik in front)
- Caching (this template makes a fresh gRPC call per request — no cache)
- Monitoring/alerting (Prometheus, Sentry, etc.)

The template intentionally stops at the bare wrapper. Adding production hardening is the operator's responsibility.

## Why not include write endpoints?

`POST /submit_transaction` would be tempting but creates two problems:

1. **Authentication surface.** Without auth, anyone can submit transactions through your endpoint. With basic auth, you become a custodial gateway by accident. Real auth (OAuth, API keys, mTLS) requires per-deployment policy decisions that don't belong in a template.

2. **Operational Boundaries.** If the Sophis project shipped an "official" REST endpoint that accepted transaction submission, that would arguably constitute "operating an intermediary" — exactly the line the project's `OPERATIONAL_BOUNDARIES.md` does not cross. Read-only endpoints stay safely on the "tool publisher" side of that line.

Consumers who need write operations should use the gRPC client (`sophis_grpc.client.SophisClient.submit_transaction`) with their own authenticated flow. This template can host that gRPC code; what we don't host is an unauthenticated HTTP endpoint into it.

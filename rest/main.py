"""FastAPI wrapper exposing a read-only REST surface in front of sophis_grpc.

Run with:
    uvicorn main:app --host 0.0.0.0 --port 8080

Configure target node via environment variables:
    SOPHIS_RPC_HOST   default 127.0.0.1
    SOPHIS_RPC_PORT   default 46110 (mainnet)

This wrapper is intentionally minimal:
- Read-only (no transaction submission, no key handling)
- Stateless (no DB, no cache)
- No authentication out of the box (add via reverse proxy in production)

See README.md for the deployment posture.
"""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

from sophis_grpc import SophisClient, SophisRpcError

# ----------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------

SOPHIS_RPC_HOST = os.getenv("SOPHIS_RPC_HOST", "127.0.0.1")
SOPHIS_RPC_PORT = int(os.getenv("SOPHIS_RPC_PORT", "46110"))
SOPHIS_RPC_ADDRESS = f"{SOPHIS_RPC_HOST}:{SOPHIS_RPC_PORT}"


# Single client reused across requests
_client: SophisClient | None = None


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global _client
    _client = SophisClient(SOPHIS_RPC_ADDRESS)
    try:
        yield
    finally:
        if _client is not None:
            _client.close()
            _client = None


app = FastAPI(
    title="sophis-py REST wrapper",
    description=(
        "Community-built read-only REST surface in front of the Sophis gRPC API. "
        "This wrapper is NOT operated by the Sophis core team."
    ),
    version="0.1.0",
    lifespan=lifespan,
)


def _client_or_500() -> SophisClient:
    if _client is None:
        raise HTTPException(status_code=503, detail="Client not initialized")
    return _client


# ----------------------------------------------------------------------
# Pydantic response models (subset; expand as needed)
# ----------------------------------------------------------------------


class HealthResponse(BaseModel):
    status: str
    target: str


class BalanceResponse(BaseModel):
    address: str
    balance_sompi: int
    balance_sphs: str


class CommitmentResponse(BaseModel):
    block_hash: str
    commitment_level: str
    blue_score: int
    depth_from_tip: int


class ContractEventResponse(BaseModel):
    block_hash: str
    tx_id: str
    contract: str
    log_index: int
    topics: list[str]
    data_hex: str


def _sompi_to_sphs(sompi: int) -> str:
    whole = sompi // 100_000_000
    frac = sompi % 100_000_000
    return f"{whole}.{frac:08d}"


# ----------------------------------------------------------------------
# Endpoints
# ----------------------------------------------------------------------


@app.get("/health", response_model=HealthResponse, tags=["meta"])
async def health() -> HealthResponse:
    """Liveness check — verifies the gRPC channel is reachable."""
    client = _client_or_500()
    try:
        client.get_info()
        return HealthResponse(status="ok", target=SOPHIS_RPC_ADDRESS)
    except SophisRpcError as e:
        raise HTTPException(status_code=503, detail=f"Sophis node unreachable: {e}")


@app.get("/info", tags=["chain"])
async def get_info() -> dict[str, Any]:
    """Return node info: version, mempool size, peer count, P2P ID."""
    client = _client_or_500()
    try:
        info = client.get_info()
        return {
            "p2p_id": info.p2pId,
            "mempool_size": info.mempoolSize,
            "server_version": info.serverVersion,
            "is_utxo_indexed": info.isUtxoIndexed,
            "is_synced": info.isSynced,
        }
    except SophisRpcError as e:
        raise HTTPException(status_code=502, detail=str(e))


@app.get("/dag-info", tags=["chain"])
async def get_dag_info() -> dict[str, Any]:
    """Return chain state: network, virtual parents, blue score."""
    client = _client_or_500()
    try:
        info = client.get_block_dag_info()
        return {
            "network_name": info.networkName,
            "block_count": info.blockCount,
            "header_count": info.headerCount,
            "virtual_parent_hashes": list(info.virtualParentHashes),
            "virtual_daa_score": info.virtualDaaScore,
            "tip_hashes": list(info.tipHashes),
        }
    except SophisRpcError as e:
        raise HTTPException(status_code=502, detail=str(e))


@app.get("/block/{block_hash}", tags=["chain"])
async def get_block(block_hash: str, include_transactions: bool = True) -> dict[str, Any]:
    """Fetch a block by hex-encoded hash."""
    client = _client_or_500()
    try:
        resp = client.get_block(block_hash, include_transactions=include_transactions)
        block = resp.block
        return {
            "hash": block.verboseData.hash,
            "blue_score": block.verboseData.blueScore,
            "daa_score": block.header.daaScore,
            "timestamp": block.header.timestamp,
            "parents_count": len(block.header.parents),
            "transactions_count": len(block.transactions),
            "is_chain_block": block.verboseData.isChainBlock,
        }
    except SophisRpcError as e:
        raise HTTPException(status_code=502, detail=str(e))


@app.get("/balance/{address}", response_model=BalanceResponse, tags=["address"])
async def get_balance(address: str) -> BalanceResponse:
    """Return the balance for a Sophis bech32 address."""
    client = _client_or_500()
    try:
        balance = client.get_balance_by_address(address)
        return BalanceResponse(
            address=address,
            balance_sompi=balance,
            balance_sphs=_sompi_to_sphs(balance),
        )
    except SophisRpcError as e:
        raise HTTPException(status_code=502, detail=str(e))


@app.get("/balances", tags=["address"])
async def get_balances(
    addresses: list[str] = Query(..., description="One or more addresses"),
) -> dict[str, dict[str, Any]]:
    """Batch balance lookup."""
    client = _client_or_500()
    try:
        balances = client.get_balances_by_addresses(addresses)
        return {
            addr: {"sompi": bal, "sphs": _sompi_to_sphs(bal)}
            for addr, bal in balances.items()
        }
    except SophisRpcError as e:
        raise HTTPException(status_code=502, detail=str(e))


@app.get("/events", tags=["sophis-specific"])
async def get_events(
    from_block: int = Query(0, ge=0),
    to_block: int = Query(0, ge=0),
    contract: str | None = None,
    topic: list[str] | None = Query(None, max_length=4),
) -> list[ContractEventResponse]:
    """**Sophis J4** — query sVM contract event logs with optional filters."""
    client = _client_or_500()
    try:
        events = client.get_contract_events(
            from_block=from_block or None,
            to_block=to_block or None,
            contract=contract,
            topics=topic,
        )
        return [
            ContractEventResponse(
                block_hash=e.blockHash,
                tx_id=e.txId,
                contract=e.contract,
                log_index=e.logIndex,
                topics=list(e.topics),
                data_hex=e.data,
            )
            for e in events
        ]
    except SophisRpcError as e:
        raise HTTPException(status_code=502, detail=str(e))


@app.get("/da/section/{carrier_id}", tags=["sophis-specific"])
async def get_da_section(carrier_id: str) -> dict[str, Any]:
    """**Sophis Phase 6** — fetch a single DA carrier section by id."""
    client = _client_or_500()
    try:
        section = client.get_da_section(carrier_id)
        return {
            "carrier_id": section.carrierId,
            "bundle_id": section.bundleId,
            "fragment_index": section.fragmentIndex,
            "total_fragments": section.totalFragments,
            "domain": section.domain,
            "block_hash": section.blockHash,
            "payload_hex": section.payload.hex(),
        }
    except SophisRpcError as e:
        raise HTTPException(status_code=502, detail=str(e))


@app.get("/da/bundle/{bundle_id}", tags=["sophis-specific"])
async def get_da_bundle(bundle_id: str) -> dict[str, Any]:
    """**Sophis Phase 6** — reassemble a full DA bundle from its fragments."""
    client = _client_or_500()
    try:
        bundle = client.get_da_bundle(bundle_id)
        return {
            "bundle_id": bundle.bundleId,
            "domain": bundle.domain,
            "fragment_count": bundle.fragmentCount,
            "anchor_block_hash": bundle.anchorBlockHash,
            "payload_hex": bundle.payload.hex(),
        }
    except SophisRpcError as e:
        raise HTTPException(status_code=502, detail=str(e))


@app.get("/commitment/{block_hash}", response_model=CommitmentResponse, tags=["sophis-specific"])
async def get_commitment(block_hash: str) -> CommitmentResponse:
    """**Sophis L3** — return the commitment level (Pending/Accepted/Confirmed/Finalized)."""
    client = _client_or_500()
    try:
        commit = client.get_block_commitment(block_hash)
        return CommitmentResponse(
            block_hash=block_hash,
            commitment_level=commit.commitmentLevel,
            blue_score=commit.blueScore,
            depth_from_tip=commit.depthFromTip,
        )
    except SophisRpcError as e:
        raise HTTPException(status_code=502, detail=str(e))


@app.get("/compact-filter/{block_hash}", tags=["sophis-specific"])
async def get_compact_filter(block_hash: str) -> dict[str, Any]:
    """**Sophis K2** — return the BIP-157/158-equivalent filter for a block (hex-encoded)."""
    client = _client_or_500()
    try:
        filter_bytes = client.get_compact_filter(block_hash)
        return {
            "block_hash": block_hash,
            "filter_hex": filter_bytes.hex(),
            "size_bytes": len(filter_bytes),
        }
    except SophisRpcError as e:
        raise HTTPException(status_code=502, detail=str(e))


@app.get("/pruning-info", tags=["sophis-specific"])
async def get_pruning_info() -> dict[str, Any]:
    """**Sophis J8** — current pruning point info."""
    client = _client_or_500()
    try:
        info = client.get_pruning_info()
        return {
            "pruning_point_hash": info.pruningPointHash,
            "lowest_block_hash": info.lowestBlockHash,
            "is_pruned": info.isPruned,
        }
    except SophisRpcError as e:
        raise HTTPException(status_code=502, detail=str(e))

"""SophisClient — thin wrapper over the generated gRPC stubs.

The wrapper provides a friendly Python API on top of the auto-generated
Protocol Buffer types. Consumers should not need to interact with the
`_generated/` package directly.

Usage:

    with SophisClient("127.0.0.1:46110") as client:
        info = client.get_block_dag_info()
        block = client.get_block(some_hash)

        for event in client.subscribe_block_added():
            handle(event.block)

The wrapper does NOT:
- manage keys, sign transactions, or hold secrets
- implement automatic reconnect or exponential backoff
- cache responses or maintain client-side state beyond the gRPC channel
- enforce business rules about fees, mempool behavior, or transaction shape

Those concerns are application-level. This wrapper is a transport layer
plus minor ergonomic affordances.
"""

from __future__ import annotations

import itertools
import threading
from collections.abc import Iterator
from typing import Any

import grpc

# Generated stubs — populated by proto/fetch_and_compile.sh
try:
    from sophis_grpc._generated import messages_pb2 as pb
    from sophis_grpc._generated import messages_pb2_grpc as pb_grpc
except ImportError as e:  # pragma: no cover
    raise ImportError(
        "Protocol Buffer stubs not generated yet. "
        "Run `./proto/fetch_and_compile.sh` from the repository root "
        "before importing sophis_grpc."
    ) from e


class SophisClientError(Exception):
    """Base class for sophis-py client errors."""


class SophisRpcError(SophisClientError):
    """Raised when the Sophis node returns an error response."""

    def __init__(self, message: str, original: grpc.RpcError | None = None) -> None:
        super().__init__(message)
        self.original = original


class SophisClient:
    """Friendly Python client for the Sophis gRPC API.

    Args:
        address: host:port of a Sophis node. Defaults to mainnet's
            127.0.0.1:46110. Use 46210 for testnet, 46610 for devnet,
            or any custom endpoint.
        channel_options: Optional list of (key, value) tuples passed to
            grpc.insecure_channel. Useful for tuning max message size,
            keepalive, etc.

    Example:
        >>> with SophisClient("127.0.0.1:46110") as client:
        ...     info = client.get_block_dag_info()
        ...     print(info.network_name)
    """

    DEFAULT_ADDRESS = "127.0.0.1:46110"  # mainnet gRPC port

    def __init__(
        self,
        address: str = DEFAULT_ADDRESS,
        channel_options: list[tuple[str, Any]] | None = None,
    ) -> None:
        self.address = address
        # Generous defaults for blockchain payloads, which can be megabytes
        default_options = [
            ("grpc.max_send_message_length", 100 * 1024 * 1024),  # 100 MB
            ("grpc.max_receive_message_length", 100 * 1024 * 1024),
            ("grpc.keepalive_time_ms", 30_000),
        ]
        if channel_options:
            default_options.extend(channel_options)
        self._channel = grpc.insecure_channel(address, options=default_options)
        self._stub = pb_grpc.RPCStub(self._channel)
        self._id_counter = itertools.count(start=1)
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # Context manager
    # ------------------------------------------------------------------

    def __enter__(self) -> "SophisClient":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def close(self) -> None:
        """Close the underlying gRPC channel."""
        self._channel.close()

    # ------------------------------------------------------------------
    # Internal: send a unary request, get the typed response payload back
    # ------------------------------------------------------------------

    def _next_id(self) -> int:
        with self._lock:
            return next(self._id_counter)

    def _unary(self, payload_field: str, request_message: Any, response_field: str) -> Any:
        """Send a unary SophisdRequest and return the typed response payload.

        Sophis's gRPC schema uses a oneof envelope pattern: every request is
        wrapped in SophisdRequest with a payload oneof set to the actual
        request message; every response is wrapped in SophisdResponse with
        a payload oneof set to the actual response message. The id field
        correlates them.

        This helper hides that boilerplate.
        """
        envelope = pb.SophisdRequest(id=self._next_id())
        setattr(envelope, payload_field, request_message)

        def _stream() -> Iterator[pb.SophisdRequest]:
            yield envelope

        try:
            for response in self._stub.MessageStream(_stream()):
                if response.HasField("error"):
                    raise SophisRpcError(response.error.message)
                if response.HasField(response_field):
                    return getattr(response, response_field)
                # Skip notifications that aren't the response we asked for
                continue
            raise SophisRpcError(f"No response received for {payload_field}")
        except grpc.RpcError as e:
            raise SophisRpcError(f"gRPC error calling {payload_field}: {e}", original=e) from e

    # ------------------------------------------------------------------
    # Chain queries (inherited shape from Kaspa schema)
    # ------------------------------------------------------------------

    def get_block_dag_info(self) -> Any:
        """Return basic info about the chain: network name, virtual parent, etc."""
        return self._unary(
            "getBlockDagInfoRequest",
            pb.GetBlockDagInfoRequestMessage(),
            "getBlockDagInfoResponse",
        )

    def get_block(self, block_hash: str, include_transactions: bool = True) -> Any:
        """Fetch a block by hex-encoded hash."""
        req = pb.GetBlockRequestMessage(hash=block_hash, includeTransactions=include_transactions)
        return self._unary("getBlockRequest", req, "getBlockResponse")

    def get_blocks(
        self,
        low_hash: str,
        include_blocks: bool = True,
        include_transactions: bool = False,
    ) -> Any:
        """Fetch a range of blocks starting from low_hash up to the virtual selected tip."""
        req = pb.GetBlocksRequestMessage(
            lowHash=low_hash,
            includeBlocks=include_blocks,
            includeTransactions=include_transactions,
        )
        return self._unary("getBlocksRequest", req, "getBlocksResponse")

    def get_balance_by_address(self, address: str) -> int:
        """Return the balance in sompi for the given bech32 address.

        Address must include the correct prefix for the network you are
        querying (e.g., `sophis:` for mainnet, `sophistest:` for testnet).
        """
        req = pb.GetBalanceByAddressRequestMessage(address=address)
        resp = self._unary("getBalanceByAddressRequest", req, "getBalanceByAddressResponse")
        return resp.balance

    def get_balances_by_addresses(self, addresses: list[str]) -> dict[str, int]:
        """Batch-fetch balances for many addresses."""
        req = pb.GetBalancesByAddressesRequestMessage(addresses=addresses)
        resp = self._unary(
            "getBalancesByAddressesRequest", req, "getBalancesByAddressesResponse"
        )
        return {entry.address: entry.balance for entry in resp.entries}

    def get_utxos_by_addresses(self, addresses: list[str]) -> list[Any]:
        """Return UTXOs for one or more addresses."""
        req = pb.GetUtxosByAddressesRequestMessage(addresses=addresses)
        resp = self._unary("getUtxosByAddressesRequest", req, "getUtxosByAddressesResponse")
        return list(resp.entries)

    def get_info(self) -> Any:
        """Return node info: version, P2P ID, mempool size, etc."""
        return self._unary("getInfoRequest", pb.GetInfoRequestMessage(), "getInfoResponse")

    def get_mempool_entries(self, include_orphan: bool = False) -> list[Any]:
        """List all mempool transactions on the connected node."""
        req = pb.GetMempoolEntriesRequestMessage(
            includeOrphanPool=include_orphan,
            filterTransactionPool=False,
        )
        resp = self._unary("getMempoolEntriesRequest", req, "getMempoolEntriesResponse")
        return list(resp.entries)

    def submit_transaction(
        self,
        signed_transaction: Any,
        allow_orphan: bool = False,
    ) -> str:
        """Submit a fully-signed transaction.

        Args:
            signed_transaction: an RpcTransaction message — typically constructed
                upstream by a wallet (dilithium-wallet or equivalent) and
                handed off here as bytes-parsed-into-RpcTransaction.
            allow_orphan: if True, the node will retain the transaction in its
                orphan pool when its inputs are not yet known.

        Returns:
            The hex-encoded transaction ID.
        """
        req = pb.SubmitTransactionRequestMessage(
            transaction=signed_transaction,
            allowOrphan=allow_orphan,
        )
        resp = self._unary("submitTransactionRequest", req, "submitTransactionResponse")
        return resp.transactionId

    # ------------------------------------------------------------------
    # Streaming subscriptions
    # ------------------------------------------------------------------

    def subscribe_block_added(self) -> Iterator[Any]:
        """Yield BlockAddedNotification events as they arrive.

        The generator runs until the channel closes or the caller breaks.
        On error, raises SophisRpcError.

        Example:
            for event in client.subscribe_block_added():
                print(event.block.verbose_data.hash)
        """
        envelope = pb.SophisdRequest(id=self._next_id())
        envelope.notifyBlockAddedRequest.CopyFrom(pb.NotifyBlockAddedRequestMessage())

        def _stream() -> Iterator[pb.SophisdRequest]:
            yield envelope
            # Keep the request stream open indefinitely
            event = threading.Event()
            event.wait()  # never set; subscription stays alive

        try:
            for response in self._stub.MessageStream(_stream()):
                if response.HasField("blockAddedNotification"):
                    yield response.blockAddedNotification
                # Other message types (e.g., the subscription ack) are skipped
        except grpc.RpcError as e:
            raise SophisRpcError(f"gRPC error in subscribe_block_added: {e}", original=e) from e

    def subscribe_virtual_chain_changed(self, include_accepted_transaction_ids: bool = False) -> Iterator[Any]:
        """Yield VirtualChainChangedNotification events (reorgs of the selected chain)."""
        envelope = pb.SophisdRequest(id=self._next_id())
        envelope.notifyVirtualChainChangedRequest.CopyFrom(
            pb.NotifyVirtualChainChangedRequestMessage(
                includeAcceptedTransactionIds=include_accepted_transaction_ids,
            )
        )

        def _stream() -> Iterator[pb.SophisdRequest]:
            yield envelope
            event = threading.Event()
            event.wait()

        try:
            for response in self._stub.MessageStream(_stream()):
                if response.HasField("virtualChainChangedNotification"):
                    yield response.virtualChainChangedNotification
        except grpc.RpcError as e:
            raise SophisRpcError(
                f"gRPC error in subscribe_virtual_chain_changed: {e}", original=e
            ) from e

    # ------------------------------------------------------------------
    # Sophis-specific RPCs (these do not exist in the inherited Kaspa schema)
    # ------------------------------------------------------------------

    # NOTE: The following methods wrap Sophis-specific RPCs added by
    # Phase 6, J4, J5, J7, J8, K2, L3 features. Their exact request/response
    # field names depend on the proto definitions in the upstream Sophis repo;
    # the names below match the conventions documented in ARCHITECTURE.md.
    # If a downstream user encounters a mismatch (e.g., the upstream schema
    # renamed a field), open an Issue with the diff so the wrapper can track.

    def get_da_section(self, carrier_id: str) -> Any:
        """Phase 6 — read a Data Availability section by carrier id."""
        req = pb.GetDaSectionRequestMessage(carrierId=carrier_id)
        return self._unary("getDaSectionRequest", req, "getDaSectionResponse")

    def get_da_bundle(self, bundle_id: str) -> Any:
        """Phase 6 — reassemble a DA bundle by bundle id."""
        req = pb.GetDaBundleRequestMessage(bundleId=bundle_id)
        return self._unary("getDaBundleRequest", req, "getDaBundleResponse")

    def get_block_commitment(self, block_hash: str) -> Any:
        """L3 — return the commitment level (Pending/Accepted/Confirmed/Finalized) of a block."""
        req = pb.GetBlockCommitmentRequestMessage(blockHash=block_hash)
        return self._unary("getBlockCommitmentRequest", req, "getBlockCommitmentResponse")

    def get_compact_filter(self, block_hash: str) -> bytes:
        """K2 — return the BIP-157/158-equivalent compact filter for a block."""
        req = pb.GetCompactFilterRequestMessage(blockHash=block_hash)
        resp = self._unary("getCompactFilterRequest", req, "getCompactFilterResponse")
        return resp.filter

    def get_tx_merkle_proof(self, transaction_id: str, block_hash: str) -> Any:
        """J5 — return a Merkle inclusion proof for a transaction in a specific block."""
        req = pb.GetTxMerkleProofRequestMessage(
            transactionId=transaction_id,
            blockHash=block_hash,
        )
        return self._unary("getTxMerkleProofRequest", req, "getTxMerkleProofResponse")

    def get_pruning_info(self) -> Any:
        """J8 — return current pruning point info: pruning point hash, lowest available block, etc."""
        return self._unary(
            "getPruningInfoRequest",
            pb.GetPruningInfoRequestMessage(),
            "getPruningInfoResponse",
        )

    def get_contract_events(
        self,
        from_block: int | None = None,
        to_block: int | None = None,
        contract: str | None = None,
        topics: list[str] | None = None,
    ) -> list[Any]:
        """J4 — query sVM contract event logs with optional filters."""
        req = pb.GetContractEventsRequestMessage(
            fromBlock=from_block if from_block is not None else 0,
            toBlock=to_block if to_block is not None else 0,
            contract=contract or "",
            topics=topics or [],
        )
        resp = self._unary("getContractEventsRequest", req, "getContractEventsResponse")
        return list(resp.events)

    def subscribe_contract_events(
        self,
        contract: str | None = None,
        topics: list[str] | None = None,
    ) -> Iterator[Any]:
        """J4 — stream sVM contract event logs as they are emitted."""
        envelope = pb.SophisdRequest(id=self._next_id())
        envelope.subscribeContractEventsRequest.CopyFrom(
            pb.SubscribeContractEventsRequestMessage(
                contract=contract or "",
                topics=topics or [],
            )
        )

        def _stream() -> Iterator[pb.SophisdRequest]:
            yield envelope
            event = threading.Event()
            event.wait()

        try:
            for response in self._stub.MessageStream(_stream()):
                if response.HasField("contractEventNotification"):
                    yield response.contractEventNotification
        except grpc.RpcError as e:
            raise SophisRpcError(
                f"gRPC error in subscribe_contract_events: {e}", original=e
            ) from e

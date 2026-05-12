"""sophis-py — community-built Python client for the Sophis blockchain.

This package provides a thin wrapper over the generated Protocol Buffer
stubs for the Sophis gRPC API. The wrapper handles connection management,
request/response correlation, and streaming subscriptions.

Quick start:

    from sophis_grpc import SophisClient

    with SophisClient("127.0.0.1:46110") as client:
        info = client.get_block_dag_info()
        print(f"Network: {info.network_name}")

        for event in client.subscribe_block_added():
            print(f"New block: {event.block.verbose_data.hash}")

See examples/ for more usage patterns. See ARCHITECTURE.md for the
design rationale and the list of Sophis-specific RPCs.
"""

from sophis_grpc.client import (
    SophisClient,
    SophisClientError,
    SophisRpcError,
)

__version__ = "0.1.0"
__all__ = [
    "SophisClient",
    "SophisClientError",
    "SophisRpcError",
]

"""Submit a fully-signed transaction to the Sophis network.

Usage:
    python 04_submit_transaction.py --node 127.0.0.1:46110 \\
        --tx-file signed_tx.bin

The transaction must already be signed (e.g., by the `dilithium-wallet`
CLI or any equivalent upstream tool). This script does NOT hold keys
and does NOT sign anything. It just broadcasts pre-signed bytes.

The --tx-file should contain a borsh-serialized RpcTransaction.
"""

from __future__ import annotations

import argparse
import sys

from sophis_grpc import SophisClient, SophisRpcError


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node", default="127.0.0.1:46110", help="HOST:PORT of a Sophis node")
    parser.add_argument(
        "--tx-file",
        required=True,
        help="Path to a file containing a borsh-serialized RpcTransaction",
    )
    parser.add_argument(
        "--allow-orphan",
        action="store_true",
        help="Allow the node to retain the tx in its orphan pool if inputs are not yet known",
    )
    args = parser.parse_args()

    # NOTE: this example loads the transaction from disk as raw bytes and
    # parses it into the RpcTransaction protobuf type. In production, the
    # signed tx will typically come from a wallet API call rather than a
    # static file. The pattern below is the simplest demonstration.

    from sophis_grpc._generated import messages_pb2 as pb

    try:
        with open(args.tx_file, "rb") as f:
            tx_bytes = f.read()
    except FileNotFoundError:
        print(f"ERROR: file not found: {args.tx_file}", file=sys.stderr)
        return 1

    tx = pb.RpcTransaction()
    try:
        tx.ParseFromString(tx_bytes)
    except Exception as e:
        print(f"ERROR: could not parse {args.tx_file} as RpcTransaction: {e}", file=sys.stderr)
        return 1

    with SophisClient(args.node) as client:
        try:
            tx_id = client.submit_transaction(tx, allow_orphan=args.allow_orphan)
            print(f"Submitted. Transaction ID: {tx_id}")
        except SophisRpcError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Fetch a single block by hash and print its summary.

Usage:
    python 01_query_block.py --node 127.0.0.1:46110 --hash <BLOCK_HASH>

If --hash is omitted, the script first queries the virtual selected tip
via getBlockDagInfo and fetches that block.
"""

from __future__ import annotations

import argparse
import sys

from sophis_grpc import SophisClient, SophisRpcError


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node", default="127.0.0.1:46110", help="HOST:PORT of a Sophis node")
    parser.add_argument("--hash", default=None, help="Block hash (hex). If omitted, uses the tip.")
    parser.add_argument(
        "--no-txs",
        action="store_true",
        help="Skip transaction list in the response (faster)",
    )
    args = parser.parse_args()

    with SophisClient(args.node) as client:
        try:
            if args.hash is None:
                dag_info = client.get_block_dag_info()
                if not dag_info.virtualParentHashes:
                    print("Node has no virtual parents yet (chain not bootstrapped?)")
                    return 1
                block_hash = dag_info.virtualParentHashes[0]
                print(f"No --hash provided; using virtual parent: {block_hash}")
            else:
                block_hash = args.hash

            response = client.get_block(block_hash, include_transactions=not args.no_txs)
            block = response.block

            print()
            print("== Block summary ==")
            print(f"Hash:           {block.verboseData.hash}")
            print(f"Blue score:     {block.verboseData.blueScore}")
            print(f"DAA score:      {block.header.daaScore}")
            print(f"Timestamp:      {block.header.timestamp}")
            print(f"Parents:        {len(block.header.parents)} levels")
            print(f"Transactions:   {len(block.transactions)}")
            if not args.no_txs and block.transactions:
                coinbase = block.transactions[0]
                outputs = coinbase.outputs
                print(f"Coinbase outputs: {len(outputs)}")
                if len(outputs) > 1:
                    print(f"  → Multi-output coinbase: miner used --donate-to")
                    for i, out in enumerate(outputs):
                        print(f"    output[{i}]: {out.amount} sompi")

        except SophisRpcError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

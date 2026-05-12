"""Fetch a BIP-157/158-equivalent compact filter for a Sophis block (K2 feature).

Usage:
    python 08_compact_filter.py --node 127.0.0.1:46110 \\
        --hash <BLOCK_HASH>

This uses a Sophis-specific RPC (`getCompactFilter`) that does NOT
exist in the inherited Kaspa schema.

Compact filters are a Golomb-Rice-coded probabilistic data structure
that allows a light client to determine — without downloading the full
block — whether the block likely contains any UTXO entries matching a
set of addresses or scripts of interest. False positives are possible
(at the configured rate); false negatives are not.

Light clients fetch the filter, test it against their watched
addresses, and only request the full block if the filter indicates a
possible match. This is the same primitive Bitcoin SPV clients use
since BIP-157.
"""

from __future__ import annotations

import argparse
import sys

from sophis_grpc import SophisClient, SophisRpcError


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node", default="127.0.0.1:46110", help="HOST:PORT of a Sophis node")
    parser.add_argument("--hash", required=True, help="Block hash (hex)")
    parser.add_argument(
        "--out",
        default=None,
        help="If provided, write the raw filter bytes to this file",
    )
    args = parser.parse_args()

    with SophisClient(args.node) as client:
        try:
            filter_bytes = client.get_compact_filter(args.hash)

            print(f"== Compact filter for block {args.hash[:16]}... ==")
            print(f"Filter size: {len(filter_bytes)} bytes")
            print(f"First 32 bytes (hex): {filter_bytes[:32].hex()}")

            if args.out:
                with open(args.out, "wb") as f:
                    f.write(filter_bytes)
                print(f"Filter written to {args.out}")

        except SophisRpcError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

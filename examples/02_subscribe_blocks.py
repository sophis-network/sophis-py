"""Stream new blocks as they are added to the Sophis DAG.

Usage:
    python 02_subscribe_blocks.py --node 127.0.0.1:46110

Press Ctrl+C to stop.

Each new block is printed with its hash, blue score, DAA score, number
of transactions, and a flag if the coinbase has multiple outputs
(indicating the miner used the `--donate-to` flag).
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone

from sophis_grpc import SophisClient, SophisRpcError


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node", default="127.0.0.1:46110", help="HOST:PORT of a Sophis node")
    args = parser.parse_args()

    print(f"Subscribing to new blocks on {args.node}. Press Ctrl+C to stop.")
    print()

    with SophisClient(args.node) as client:
        try:
            for event in client.subscribe_block_added():
                block = event.block
                ts = datetime.fromtimestamp(
                    block.header.timestamp / 1000.0, tz=timezone.utc
                ).strftime("%H:%M:%S.%f")[:-3]

                coinbase = block.transactions[0] if block.transactions else None
                donation_flag = ""
                if coinbase and len(coinbase.outputs) > 1:
                    donation_flag = f"  [donate: {len(coinbase.outputs) - 1} output(s)]"

                print(
                    f"{ts}  "
                    f"blue={block.verboseData.blueScore:>10}  "
                    f"daa={block.header.daaScore:>10}  "
                    f"hash={block.verboseData.hash[:16]}...  "
                    f"txs={len(block.transactions):>3}"
                    f"{donation_flag}"
                )
        except KeyboardInterrupt:
            print("\nStopped by user.")
            return 0
        except SophisRpcError as e:
            print(f"\nERROR: {e}", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

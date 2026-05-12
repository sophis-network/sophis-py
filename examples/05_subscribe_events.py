"""Stream sVM contract event logs (Sophis J4).

Usage:
    python 05_subscribe_events.py --node 127.0.0.1:46110 \\
        [--contract sophis:q...] [--topic 0xABCD...] [--topic ...]

Press Ctrl+C to stop.

This uses a Sophis-specific RPC (`subscribeContractEvents`) that does
NOT exist in the inherited Kaspa schema. A Kaspa Python client cannot
call this method.

Filters:
- --contract  limits the stream to events emitted by a specific contract
  address. If omitted, all contracts are streamed.
- --topic     repeatable. If provided, only events whose first N indexed
  topics match (in order) will be yielded. Up to 4 topics per event are
  supported by the protocol.
"""

from __future__ import annotations

import argparse
import sys

from sophis_grpc import SophisClient, SophisRpcError


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node", default="127.0.0.1:46110", help="HOST:PORT of a Sophis node")
    parser.add_argument(
        "--contract",
        default=None,
        help="Filter: only stream events from this contract address",
    )
    parser.add_argument(
        "--topic",
        action="append",
        default=None,
        help="Filter: event must include this topic (repeat for multiple). Max 4.",
    )
    args = parser.parse_args()

    if args.topic and len(args.topic) > 4:
        print("ERROR: max 4 topics per filter (protocol limit)", file=sys.stderr)
        return 2

    filter_desc = []
    if args.contract:
        filter_desc.append(f"contract={args.contract}")
    if args.topic:
        filter_desc.append(f"topics={args.topic}")
    filter_str = " ".join(filter_desc) if filter_desc else "(no filter — all events)"

    print(f"Subscribing to contract events on {args.node}")
    print(f"Filter: {filter_str}")
    print("Press Ctrl+C to stop.")
    print()

    with SophisClient(args.node) as client:
        try:
            for event in client.subscribe_contract_events(
                contract=args.contract, topics=args.topic
            ):
                # The event object follows the Sophis J4 schema:
                #   - blockHash:  block where the event was emitted
                #   - txId:       transaction that emitted the event
                #   - contract:   contract address
                #   - topics:     up to 4 32-byte topics (indexed args)
                #   - data:       up to 4 KB of unindexed payload (hex-encoded)
                #   - logIndex:   ordinal within the transaction
                print(f"Block: {event.blockHash[:16]}...  Tx: {event.txId[:16]}...")
                print(f"  Contract: {event.contract}")
                print(f"  Log index: {event.logIndex}")
                print(f"  Topics ({len(event.topics)}):")
                for i, topic in enumerate(event.topics):
                    print(f"    [{i}] {topic}")
                if event.data:
                    data_preview = event.data[:64]
                    suffix = "..." if len(event.data) > 64 else ""
                    print(f"  Data: {data_preview}{suffix}  ({len(event.data)} bytes hex)")
                print()
        except KeyboardInterrupt:
            print("\nStopped by user.")
            return 0
        except SophisRpcError as e:
            print(f"\nERROR: {e}", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

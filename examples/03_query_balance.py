"""Query the balance of one or more Sophis addresses.

Usage:
    python 03_query_balance.py --node 127.0.0.1:46110 \\
        --address sophis:q... [--address sophis:q...]

Balances are returned in sompi (10^-8 SPHS); the script also prints the
human-readable SPHS value.
"""

from __future__ import annotations

import argparse
import sys

from sophis_grpc import SophisClient, SophisRpcError

SOMPI_PER_SOPHIS = 100_000_000


def sompi_to_sphs(sompi: int) -> str:
    whole = sompi // SOMPI_PER_SOPHIS
    frac = sompi % SOMPI_PER_SOPHIS
    return f"{whole}.{frac:08d} SPHS"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node", default="127.0.0.1:46110", help="HOST:PORT of a Sophis node")
    parser.add_argument(
        "--address",
        action="append",
        required=True,
        help="Sophis address to query; repeat for multiple",
    )
    args = parser.parse_args()

    with SophisClient(args.node) as client:
        try:
            if len(args.address) == 1:
                balance = client.get_balance_by_address(args.address[0])
                print(f"{args.address[0]}")
                print(f"  {balance} sompi  ({sompi_to_sphs(balance)})")
            else:
                balances = client.get_balances_by_addresses(args.address)
                total = 0
                for addr in args.address:
                    bal = balances.get(addr, 0)
                    total += bal
                    print(f"{addr}")
                    print(f"  {bal} sompi  ({sompi_to_sphs(bal)})")
                print()
                print(f"Total: {total} sompi  ({sompi_to_sphs(total)})")

        except SophisRpcError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

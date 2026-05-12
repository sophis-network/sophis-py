"""Query a Sophis Phase 6 Data Availability section by carrier id.

Usage:
    python 06_query_da_section.py --node 127.0.0.1:46110 \\
        --carrier-id <CARRIER_ID_HEX>

Or, reassemble a multi-fragment bundle by bundle id:

    python 06_query_da_section.py --node 127.0.0.1:46110 \\
        --bundle-id <BUNDLE_ID_HEX>

This uses Sophis-specific RPCs (`getDaSection`, `getDaBundle`) that do
NOT exist in the inherited Kaspa schema.

Phase 6 Data Availability allows L2 protocols (rollups, oracles, etc.)
to publish payload data through V5 carrier UTXOs on the L1 chain. Each
carrier embeds a fragment of the payload; the bundle id identifies the
full reassembled payload, the carrier id identifies a specific
fragment-bearing transaction output.
"""

from __future__ import annotations

import argparse
import sys

from sophis_grpc import SophisClient, SophisRpcError


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node", default="127.0.0.1:46110", help="HOST:PORT of a Sophis node")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--carrier-id",
        help="Carrier UTXO id (hex). Returns a single fragment.",
    )
    group.add_argument(
        "--bundle-id",
        help="Bundle id (hex). Returns the reassembled full payload.",
    )
    args = parser.parse_args()

    with SophisClient(args.node) as client:
        try:
            if args.carrier_id:
                section = client.get_da_section(args.carrier_id)
                print("== DA Section ==")
                print(f"Carrier id:    {section.carrierId}")
                print(f"Bundle id:     {section.bundleId}")
                print(f"Fragment idx:  {section.fragmentIndex}")
                print(f"Total frags:   {section.totalFragments}")
                print(f"Domain:        {section.domain}")
                print(f"Block hash:    {section.blockHash}")
                print(f"Payload bytes: {len(section.payload)}")
                if section.payload:
                    preview = section.payload[:48].hex()
                    suffix = "..." if len(section.payload) > 48 else ""
                    print(f"Payload (hex): {preview}{suffix}")
            else:
                bundle = client.get_da_bundle(args.bundle_id)
                print("== DA Bundle (reassembled) ==")
                print(f"Bundle id:     {bundle.bundleId}")
                print(f"Domain:        {bundle.domain}")
                print(f"Fragments:     {bundle.fragmentCount}")
                print(f"Total bytes:   {len(bundle.payload)}")
                print(f"Anchor block:  {bundle.anchorBlockHash}")
                if bundle.payload:
                    preview = bundle.payload[:64].hex()
                    suffix = "..." if len(bundle.payload) > 64 else ""
                    print(f"Payload (hex): {preview}{suffix}")

        except SophisRpcError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

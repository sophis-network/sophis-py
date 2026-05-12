"""Query the commitment level of a Sophis block (L3 feature).

Usage:
    python 07_query_commitment.py --node 127.0.0.1:46110 \\
        --hash <BLOCK_HASH>

This uses a Sophis-specific RPC (`getBlockCommitment`) that does NOT
exist in the inherited Kaspa schema.

L3 introduces 4 commitment levels (analogous to Solana's commitment
levels but adapted for GHOSTDAG):

    Pending    The block has been received but not yet included in the
               selected chain.
    Accepted   The block is included in the selected chain by the local
               node's virtual state, but not yet considered confirmed.
    Confirmed  The block has accumulated enough blue work that ordinary
               reorgs are statistically improbable.
    Finalized  The block is deeper than the finality threshold and
               cannot be reverted without a hard chain split.

Use Pending/Accepted for low-latency UX, Confirmed for typical
transactions, and Finalized for high-value transactions or anything
that triggers off-chain settlement.
"""

from __future__ import annotations

import argparse
import sys

from sophis_grpc import SophisClient, SophisRpcError


COMMITMENT_DESCRIPTIONS = {
    "Pending": "Block seen by the node but not yet in the selected chain.",
    "Accepted": "Block included in selected chain, not yet confirmed.",
    "Confirmed": "Block has enough blue work that ordinary reorgs are improbable.",
    "Finalized": "Block is past finality depth; cannot be reverted without a chain split.",
    "Unknown": "Node does not have this block, or commitment status is undetermined.",
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node", default="127.0.0.1:46110", help="HOST:PORT of a Sophis node")
    parser.add_argument("--hash", required=True, help="Block hash (hex)")
    args = parser.parse_args()

    with SophisClient(args.node) as client:
        try:
            commit = client.get_block_commitment(args.hash)
            level = commit.commitmentLevel
            description = COMMITMENT_DESCRIPTIONS.get(
                level, "(unrecognized commitment level — schema may have evolved)"
            )

            print()
            print("== Block commitment ==")
            print(f"Block hash:       {args.hash}")
            print(f"Commitment level: {level}")
            print(f"Description:      {description}")
            print(f"Blue score:       {commit.blueScore}")
            print(f"Depth from tip:   {commit.depthFromTip}")
            if hasattr(commit, "finalizedAtBlueScore"):
                print(f"Finalized at:     blue score {commit.finalizedAtBlueScore}")

        except SophisRpcError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

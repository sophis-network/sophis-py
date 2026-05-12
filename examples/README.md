# Examples

These scripts demonstrate common uses of `sophis-py` against a running Sophis node. Each script accepts a `--node HOST:PORT` flag (default: `127.0.0.1:46110` for mainnet).

Before running any example, make sure you have:

1. Installed the package: `pip install -e ..` from the repository root, with `[fastapi]` extra if you also want the REST wrapper.
2. Generated the Protocol Buffer stubs: `../proto/fetch_and_compile.sh` from the repository root.
3. A reachable Sophis node — either a local devnet, public testnet seed, or your own mainnet node.

## Index

| Script | Demonstrates | Sophis-specific? |
|---|---|---|
| `01_query_block.py` | Fetch a single block by hash | No (inherited shape) |
| `02_subscribe_blocks.py` | Stream new blocks via `notifyBlockAdded` | No |
| `03_query_balance.py` | Read an address's balance | No |
| `04_submit_transaction.py` | Broadcast a signed transaction | No |
| `05_subscribe_events.py` | **J4** — stream sVM contract event logs | **Yes** |
| `06_query_da_section.py` | **Phase 6** — read a Data Availability section | **Yes** |
| `07_query_commitment.py` | **L3** — get commitment level of a block | **Yes** |
| `08_compact_filter.py` | **K2** — fetch BIP-157/158-equivalent filter | **Yes** |

Scripts 05–08 use Sophis-specific RPCs that **do not exist** in the inherited Kaspa schema. A Python client built against the rusty-kaspa Python bindings cannot call these.

## Typical workflow

```bash
# Connect to your local devnet on port 46610
python 01_query_block.py --node 127.0.0.1:46610 \
    --hash <SOME_BLOCK_HASH>

# Stream new blocks live (Ctrl+C to stop)
python 02_subscribe_blocks.py --node 127.0.0.1:46610

# Stream contract events for a specific contract
python 05_subscribe_events.py --node 127.0.0.1:46610 \
    --contract sophis:q...
```

# E-Coin Part 13 — Package separation

Use a new directory, not an overlay of the old project. Copy your existing ecoin.db and wallets/ directory after closing the old application; retain backups. If SQLite sidecar files exist, use a consistent SQLite backup rather than copying a live database. No format migration is required. Run only one local process against the database at a time.

## Kali Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python wallet_app.py
```

Run from the project root. Other entry points: `python main.py` (in-memory demonstration), `python persistent_demo.py --help` (persistent CLI), `python mine_genesis.py` (genesis mining), `python -m unittest discover -v` (tests).

## Packages

- common: block/header/Merkle tree, transaction encoding, config, difficulty, monetary rules and public cryptographic helpers.
- node: blockchain validation, UTXO state, mempool, SQLite storage and local mining orchestration.
- miner: CPU nonce search and genesis utility. No wallet or node dependency in CPU search.
- wallet: private keys, encrypted PEM storage, signing, local service and unchanged black/yellow GUI styling. The local service still calls the node in-process; this is not yet a remote client.
- tests: regression and package-boundary tests.

The root wallet_app.py remains the GUI launcher. The root ecoin.db and wallets/ paths remain unchanged. The GUI has not been runtime-tested here (PyQt6 unavailable). Pending transactions remain in RAM; no networking or FPGA protocol has been added. Locking does not guarantee secure key erasure.

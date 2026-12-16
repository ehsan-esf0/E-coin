# E-Coin Part 16 — Network wallet

Extract into a new directory. Back up your existing database and encrypted wallets before copying them. Only the node should open ecoin.db. The wallet needs only its encrypted PEM files.

## Run on Kali Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m node.server --db ecoin.db
```

In another terminal, activate the same environment and run `python wallet_app.py`.
Set `ECOIN_NODE_URL=http://127.0.0.1:8000` to configure the wallet endpoint (default shown). The GUI refreshes every five seconds and has a Refresh button. Offline data is cleared rather than presented as current. Network calls are synchronous with a three-second socket timeout; the GUI may pause during requests. The existing stylesheet and encrypted wallet format are unchanged. The local mining tab is removed; remote mining is not implemented.

## Testing funds

Before starting the node, use `python persistent_demo.py --db ecoin.db --wallet wallets/NAME.pem --mine` five times with an existing wallet to obtain mature funds. Stop the node before any offline database writer runs. Do not stop a node with pending transactions expecting them to survive: the mempool is volatile. Existing offline demos and legacy local service remain available for regression tests. No remote mining endpoint is provided.

## API

Part 15 endpoints remain unchanged. GET /wallet?address=ADDRESS adds a single snapshot containing confirmed, mature, immature, available, pending_net, height, mempool_count and history. GET /utxos returns spendable outputs; POST /transactions accepts signed JSON. Amounts are integer base units. Wallet signs locally, and node revalidates every submission. A timeout after submission can mean the outcome is unknown; inspect history before retrying.

## Tests and limitations

`python -m unittest discover -v` runs regression and remote wallet tests. GUI runtime not tested (PyQt6 unavailable in build environment). HTTP is unauthenticated and unencrypted by default; use loopback for development, not public internet. The wallet trusts the central node's reported state. History scans the chain on each refresh; not optimized for large chains. No background GUI network worker yet. No FPGA or remote mining changes.

## Part 17: remote mining protocol
POST /mining/jobs with {"address":"EC..."} returns job_id, 80-byte header hex, target hex, height, reward_address, reward (base units), expires_in. POST /mining/submit with {"job_id":"...","nonce":123} verifies and commits the stored candidate. HTTP 409 means unknown/expired/stale job; 400 means invalid request or proof. Jobs expire after 120 seconds, at most 128 are retained, and all are invalidated on a successful block. The nonce occupies bytes 76–79 in little-endian order; compare double SHA256 digest as a little-endian integer to the target. No remote mining application yet (Part 18); tests include a reference solver. Localhost only by default; no authentication, TLS or rate limiting. Do not run offline mining against the live database.

## Part 18: independent network miner

Start the node (`python -m node.server`), then in a separate terminal run
`python -m miner.network_miner --address YOUR_PUBLIC_ADDRESS --blocks 2`.
Omit `--blocks` for continuous mining; Ctrl+C stops it. Use `--node http://HOST:8000`
for a trusted LAN node. No wallet key or database is needed by the miner.
The miner polls the tip roughly every second, checks job expiry in batches,
and retries connection errors after three seconds. A lost submission response
may mean the block was accepted; the accepted-block counter counts only acknowledged
solutions. Hash rate includes polling time. Single-core reference implementation;
no FPGA or public-network security yet.

## Part 19
See [official protocol](docs/PROTOCOL.md), `sdk/protocol.py` and `python -m unittest tests.test_uart_protocol -v`.

## Part 20: Student SDK
Run `python -m node.server` and create a wallet. Run `python -m sdk.host --emulate --address YOUR_ADDRESS --blocks 1`. For a physical board install pyserial and replace `--emulate` with `--port /dev/ttyUSB0` (actual port varies). Run `python -m sdk.verify --emulate` or `python -m sdk.verify --port /dev/ttyUSB0` for basic deterministic checks. See docs/STUDENT_SDK.md and docs/PROTOCOL.md. No Verilog solution supplied.

## Part 21
See [competition administration and measurement policy](docs/COMPETITION.md).

## Part 22 web explorer
Run `python3 -m node.server --competition-db competition.db` and open http://127.0.0.1:8000/explorer. See [explorer guide](docs/EXPLORER.md).

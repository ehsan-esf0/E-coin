# E-Coin

**Educational blockchain · FPGA mining · Hardware engineering**

Version 1.1.0 | Python + Verilog student project

E-Coin is a centralized educational blockchain inspired by Bitcoin. Students design their own FPGA double SHA-256 miners and connect them to a shared node through a supplied Python host. It is not a production cryptocurrency or a decentralized consensus network.

## Architecture

```mermaid
flowchart LR
  W[Wallet] -->|HTTP or HTTPS| N[Central node]
  B[Browser] --> N
  N <-->|Mining API| H[Python host]
  H <-->|UART| F[Student FPGA]
  N --> D[(Blockchain SQLite)]
  I[Instructor benchmark] --> C[(Competition SQLite)]
  C --> N
```

## Quick start (Linux)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m node.server
```

In separate terminals, activate the environment and run `python wallet_app.py`. Create a wallet and copy its public address. Then run:

```bash
python -m sdk.verify --emulate
python -m sdk.host --emulate --address YOUR_ADDRESS --blocks 1
```

Open [the explorer](http://127.0.0.1:8000/explorer). For a physical board replace `--emulate` with `--port /dev/ttyUSB0` (actual device may differ). CPU reference: `python -m miner.network_miner --address YOUR_ADDRESS --blocks 1`.

## Features

- Bitcoin-style 80-byte headers, double SHA-256, difficulty adjustment and UTXO validation.
- Encrypted local wallets, signed transactions, mempool and SQLite persistence.
- HTTP mining API, binary UART SDK, emulator and correctness vectors.
- Live explorer and separate supervised hardware efficiency rankings.
- Wallet-bound miner tokens, rate limits, backup utility and deployment templates.

## Repository

| Directory   | Purpose                                                        |
|-------------|----------------------------------------------------------------|
| common/     | Shared block, transaction and crypto primitives                |
| node/       | Blockchain, storage and HTTP API                               |
| wallet/     | Desktop wallet and signing                                     |
| miner/      | CPU reference miner                                            |
| sdk/        | FPGA host, emulator, codec and test vectors                   |
| competition/| Instructor registration and benchmarks                          |
| explorer/   | Read-only web interface                                        |
| deploy/     | Security administration and deployment                          |
| tests/      | Automated regression tests                                      |

## Competition

Score = 256 × completed hashes / (elapsed seconds × implemented LUTs). Compare only identical benchmark profiles. Instructor-controlled rebuilds, instrumentation and inspection are required; reported counters alone cannot prove work. Demo results are separate.

## Verification

```bash
python -m unittest discover -v
```

## Security and operational limits

Local development is unauthenticated. Never expose port 8000 publicly. Follow the deployment PDF for HTTPS, credentials, firewall and backups. Only one node may write the blockchain database. Back up encrypted wallets separately; pending transactions and mining jobs are volatile. Physical FPGA, desktop GUI and production deployment require acceptance testing. No independent security audit has been performed.

No software license has been approved. Do not assume permission to redistribute or reuse the code beyond authorization from its owner.

## Virtual FPGA mining

Students without a board can use the experimental Icarus simulation transport. See [simulation guide](docs/Simulation_Guide.pdf) and [technical instructions](docs/SIMULATION.md). Simulation rankings are separate from physical hardware and emulator results. Icarus execution requires local acceptance testing.

### Professional portal update
Responsive sidebar, active navigation, unified search, refreshed wallet and explorer styling, and actual recent block intervals on the dashboard. No consensus or API changes. Start with `python3 -m node.server --db ecoin.db`. Restore your existing database from your own backup after stopping the old node. Browser wallet storage is origin-specific; keep the same hostname and port and export encrypted backups before migration. This package excludes the uploaded runtime database. Browser wallet remains experimental and single-wallet; PEM import is not added by this visual update.

## Student hardware protocol and simulation

See [hardware protocol](docs/PROTOCOL.md), [hardware guide](docs/HARDWARE.md) and [simulation](docs/SIMULATION.md). Both simulation modes accept `--clock-mhz` (default 10); match the RTL UART divider and synthesis constraint. Node administrators can set `--job-ttl` (default 3600 seconds). XSim functional netlist execution is pending acceptance testing.

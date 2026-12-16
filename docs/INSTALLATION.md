# Installation and quick start
## Local setup
Install Python 3 and python3-venv on Linux. From the project root run:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m node.server
```
In separate activated terminals run python wallet_app.py, create a wallet, and copy its address. Run python -m sdk.verify --emulate, then python -m sdk.host --emulate --address YOUR_ADDRESS --blocks 1. Open http://127.0.0.1:8000/explorer.
## Physical board
Use ls /dev/ttyUSB* /dev/ttyACM* to find the device. Configure serial permissions through the appropriate device group; do not run the host as root. Replace --emulate with --port DEVICE. For remote use, set ECOIN_NODE_URL for the wallet and --node https://YOUR_DOMAIN for the miner. Read the token privately using read -rs ECOIN_MINER_TOKEN; export ECOIN_MINER_TOKEN. Unset it after use.
## Data safety
Keep encrypted PEM files and passwords safe. Back up databases before migration. Never run two writers against the same chain. The wallet does not need the blockchain database. A lost submission response means outcome unknown; inspect the explorer before retrying.

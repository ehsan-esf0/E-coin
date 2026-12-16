# E-Coin desktop wallet
Use this complete project in a new directory (do not overlay the old wallet.py). Copy your existing ecoin.db and encrypted PEM files if needed. Keep backups. Run only one local node process against the database at a time.

On Kali: python3 -m venv .venv; source .venv/bin/activate; pip install -r requirements.txt; python wallet_app.py

The wallet package contains cryptographic core, local service and PyQt6 interface. Wallet files default to wallets/. The GUI uses ecoin.db beside wallet_app.py. Pending transactions are in RAM and disappear on exit. Local mining is for development; no networking or external coin support. Locking releases the Python key reference, not guaranteed secure memory erasure. GUI runtime was not tested because PyQt6 is unavailable in the build environment.

Run tests: python -m unittest discover -v

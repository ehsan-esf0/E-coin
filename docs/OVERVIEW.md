# System overview
E-Coin is a centralized educational blockchain with signed UTXO transactions, encrypted local wallets, a persistent chain and a shared mining competition. The node validates all proofs and transactions. The FPGA only searches nonces; it does not hold private keys or implement networking.
## Data flow
Wallet and browser communicate with the central node. The Python host requests a candidate header and target over HTTP(S), sends a binary job over UART, checks the returned nonce and submits it to the node. The instructor separately measures hardware efficiency and stores rankings in SQLite.
## Network explorer
# Web explorer
Run `python3 -m node.server --db ecoin.db --competition-db competition.db` from the project root. Open http://127.0.0.1:8000/explorer. Existing API routes are unchanged. The explorer reads the live in-memory chain in the same sequential HTTP server; never start another node on the same blockchain database. Competition SQLite is opened read-only per request. Use the same competition database as the instructor CLI. Names are public on rankings; register aliases if appropriate.

Overview, mempool and rankings reload every ten seconds. Block list shows 20 records per page. Search accepts height, block hash, transaction ID or valid address. Genesis message ID is its double SHA-256 displayed hash. Difficulty is initial target divided by next target; expected hashes is theoretical, not measured network hash rate. Mean interval uses up to 20 recent gaps. Rankings use best score per student within a profile and mode; demo and supervised are separate. No write endpoints added. No external frontend dependencies.

Limitations: sequential server and linear scans are suitable for small educational chains only; public deployment requires the deployment checklist. No browser automation or physical FPGA testing. Supervised results are instructor attestations, not independently proven hardware measurements. Miner authentication and TLS configuration are described in the deployment guide.

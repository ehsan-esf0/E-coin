# E-Coin v2.0.0 Web Edition — Part 1

Install existing requirements and run `python3 -m node.server --db ecoin.db`.
Open http://127.0.0.1:8000/ . Existing /explorer and JSON API routes remain.
Dashboard, recent transactions, network and mempool pages refresh every 10 seconds.
The wallet page is a public address lookup, not a browser signing wallet. Continue using the desktop wallet for keys and payments. Network hash rate is an estimate based on recent block work and timestamps, not live miner telemetry. Recent transaction view shows at most 200 transactions from the last 20 blocks.

For migration, stop the old node, back up its database and wallet files, extract into a separate directory and copy the closed database and required wallet files. Never run two nodes against the same database. For public access use the existing deploy/nginx.conf with a real domain and TLS certificate, loopback node, credentials and rate limits. Public deployment has not been tested or security audited.

Includes previous SDK shutdown and simulation polling patches. Reference miner RTL remains separate from the distribution. No consensus or wallet key format changes.

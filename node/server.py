"""Local educational HTTP API; one request at a time."""
import argparse
import json
import logging
from node.security import Security, strict_json
from pathlib import Path
from explorer.views import render, page
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from common.config import COIN
from common.crypto import is_valid_address
from common.difficulty import expected_bits
from common.transaction import Transaction
from node.blockchain import Blockchain
from common.codec import decode_transaction
from node.storage import serialize_block
from node.history import history
from node.mining_manager import MiningManager

MAX_BODY = 512 * 1024


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        logging.info("peer=%s method=%s status=%s", self.client_address[0], getattr(self, "command", "?"), args[1] if len(args)>1 else "error")

    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def respond(self, status, data):
        body = json.dumps(data, allow_nan=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if len(self.path)>4096: return self.respond(414, {"error":"URI too long"})
        chain = self.server.chain
        url = urlparse(self.path)
        if url.path in ('/', '/explorer', '/favicon.ico') or url.path.startswith('/explorer/'):
            if url.path in ('/explorer/wallet-crypto.js', '/explorer/wallet-ui.js'):
                body = (Path(__file__).resolve().parents[1] / url.path.lstrip('/')).read_bytes()
                status, content_type = 200, 'text/javascript; charset=utf-8'
            elif url.path in ('/explorer/logo.png', '/favicon.ico'):
                name, content_type = ('logo.png', 'image/png') if url.path.endswith('.png') else ('favicon.ico', 'image/x-icon')
                body = (Path(__file__).resolve().parents[1] / 'explorer' / name).read_bytes()
                status = 200
            elif url.path == '/explorer/style.css':
                body = (Path(__file__).resolve().parents[1] / 'explorer/style.css').read_bytes()
                status, content_type = 200, 'text/css; charset=utf-8'
            else:
                try:
                    status, html = render(chain, "/explorer" if url.path == "/" else url.path, url.query, self.server.competition_db)
                except (ValueError, OverflowError):
                    status, html = 400, page('Invalid search', '<p>Check your search input.</p>')
                body, content_type = html.encode('utf-8'), 'text/html; charset=utf-8'
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', "default-src 'none'; style-src 'self'; img-src 'self'; script-src 'self'; connect-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)
            return
        height = len(chain.chain) - 1
        try:
            if url.path == '/health':
                data = dict(status='ok', height=height)
            elif url.path == '/info':
                data = dict(height=height, tip=chain.get_latest_block().hash,
                            supply=chain.get_total_supply(), units_per_coin=COIN,
                            next_bits=expected_bits(chain.chain), mempool_count=len(chain.mempool))
            elif url.path in ('/balance', '/utxos', '/wallet'):
                params = parse_qs(url.query, max_num_fields=10)
                address = params.get('address', [''])[0]
                if not is_valid_address(address):
                    raise ValueError('Invalid address')
                available = chain.get_available_utxos(address)
                if url.path in ('/balance', '/wallet'):
                    confirmed = chain.get_balance(address)
                    mature = chain.get_mature_balance(address)
                    data = dict(address=address, height=height, confirmed=confirmed,
                                mature=mature, immature=confirmed-mature,
                                available=sum(u.amount for u in available))
                    if url.path == '/wallet':
                        projected = chain.mempool.projected_utxos(chain.utxo_set, height+1).get_balance(address)
                        data.update(pending_net=projected-confirmed, history=history(chain, address),
                                    mempool_count=len(chain.mempool))
                else:
                    data = dict(address=address, height=height, spending_height=height+1,
                                outputs=[vars(u) for u in available])
            elif url.path == '/mempool':
                data = dict(count=len(chain.mempool), transactions=chain.mempool.entries())
            elif url.path.startswith('/blocks/'):
                index = int(url.path.split('/')[-1])
                if not 0 <= index <= height:
                    return self.respond(404, {'error': 'Block not found'})
                block = chain.chain[index]
                data = dict(height=index, hash=block.hash, **json.loads(serialize_block(block)))
            else:
                return self.respond(404, {'error': 'Endpoint not found'})
        except (ValueError, OverflowError):
            return self.respond(400, {'error': 'Invalid query'})
        self.respond(200, data)

    def do_POST(self):
        if self.path not in ('/transactions', '/mining/jobs', '/mining/submit'):
            return self.respond(404, {'error': 'Endpoint not found'})
        if self.headers.get_content_type() != 'application/json':
            return self.respond(415, {'error': 'Expected application/json'})
        if self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length', [])) != 1:
            return self.respond(400, {'error': 'Expected one Content-Length and no Transfer-Encoding'})
        owner = None
        if self.server.security and self.path.startswith('/mining/'):
            try: owner = self.server.security.authenticate(self.headers)
            except (OSError, ValueError): return self.respond(503, {'error':'Credential registry unavailable'})
            if owner is None: return self.respond(401, {'error':'Miner authentication required'})
            if not self.server.security.allow(owner,self.path): return self.respond(429, {'error':'Rate limit exceeded'})
        try:
            if not self.headers['Content-Length'].isascii() or not self.headers['Content-Length'].isdigit(): raise ValueError('Invalid length')
            length = int(self.headers['Content-Length'])
            if length <= 0:
                raise ValueError('Invalid length')
            if length > MAX_BODY:
                return self.respond(413, {'error': 'Body too large'})
            raw = self.rfile.read(length)
            if len(raw) != length:
                raise ValueError('Incomplete body')
            data = strict_json(raw)
            if self.path.startswith('/mining/'):
                if not isinstance(data, dict):
                    raise ValueError('Expected object')
                try:
                    if self.path == '/mining/jobs':
                        if set(data) != {'address'}: raise ValueError('Invalid fields')
                        if owner is not None and owner != data['address']: return self.respond(403, {'error':'Wallet mismatch'})
                        result = self.server.mining.create(data['address'])
                    else:
                        if set(data) != {'job_id','nonce'}: raise ValueError('Invalid fields')
                        result = self.server.mining.submit(data['job_id'], data['nonce'], owner=owner)
                except LookupError as exc:
                    if isinstance(exc, KeyError):
                        raise ValueError('Missing field') from exc
                    return self.respond(409, {'error': str(exc)})
                return self.respond(201, result)
            if not isinstance(data, dict) or data.get('type') != 'normal':
                raise ValueError('Expected normal transaction')
            for key in ('inputs', 'outputs'):
                if not isinstance(data.get(key), list) or not 1 <= len(data[key]) <= 1000:
                    raise ValueError('Invalid transaction count')
            tx = decode_transaction(data)
            if type(tx) is not Transaction:
                raise ValueError('Expected normal transaction')
            tx.serialize()
            txid = self.server.chain.submit_transaction(tx)
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError, TimeoutError):
            return self.respond(400, {'error': 'Invalid or rejected mining request' if self.path.startswith('/mining/') else 'Invalid or rejected transaction'})
        self.respond(201, {'txid': txid, 'status': 'pending'})


def make_server(chain, host='127.0.0.1', port=8000, competition_db='competition.db', credentials=None, job_ttl=3600):
    security = Security(credentials) if credentials else None
    if security and host != "127.0.0.1": raise ValueError("Secure node must bind to loopback")
    server = HTTPServer((host, port), Handler)
    server.security = security
    server.competition_db = competition_db
    server.chain = chain
    server.mining = MiningManager(chain, ttl=job_ttl)
    return server


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', default='ecoin.db')
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8000)
    parser.add_argument('--competition-db', default='competition.db')
    parser.add_argument("--credentials")
    parser.add_argument("--job-ttl", type=int, default=3600)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    with make_server(Blockchain(args.db), args.host, args.port, args.competition_db, args.credentials, args.job_ttl) as server:
        print(f'E-Coin node listening on {args.host}:{args.port}', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()

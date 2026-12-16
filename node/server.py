"""Local educational HTTP API; one request at a time."""
import argparse
import json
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
        chain = self.server.chain
        url = urlparse(self.path)
        height = len(chain.chain) - 1
        try:
            if url.path == '/info':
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
        try:
            length = int(self.headers['Content-Length'])
            if length <= 0:
                raise ValueError('Invalid length')
            if length > MAX_BODY:
                return self.respond(413, {'error': 'Body too large'})
            raw = self.rfile.read(length)
            if len(raw) != length:
                raise ValueError('Incomplete body')
            data = json.loads(raw)
            if self.path.startswith('/mining/'):
                if not isinstance(data, dict):
                    raise ValueError('Expected object')
                try:
                    if self.path == '/mining/jobs':
                        result = self.server.mining.create(data['address'])
                    else:
                        result = self.server.mining.submit(data['job_id'], data['nonce'])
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


def make_server(chain, host='127.0.0.1', port=8000):
    server = HTTPServer((host, port), Handler)
    server.chain = chain
    server.mining = MiningManager(chain)
    return server


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', default='ecoin.db')
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8000)
    args = parser.parse_args()
    with make_server(Blockchain(args.db), args.host, args.port) as server:
        print(f'E-Coin node listening on {args.host}:{args.port}', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()

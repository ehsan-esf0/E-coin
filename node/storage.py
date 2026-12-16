import json
import sqlite3
from contextlib import closing
from common.block import Block, BlockHeader
from common.transaction import CoinbaseTransaction, Transaction, TransactionInput, TransactionOutput


class StorageError(RuntimeError):
    pass


def encode_transaction(tx):
    if type(tx) is str:
        return {'type': 'message', 'message': tx}
    if type(tx) is CoinbaseTransaction:
        return {'type': 'coinbase', 'height': tx.height,
                'recipient': tx.recipient, 'amount': tx.amount}
    if type(tx) is Transaction:
        return {'type': 'normal', 'version': tx.version,
                'inputs': [{'txid': i.txid, 'index': i.index,
                            'public_key': i.public_key.hex(),
                            'signature': i.signature.hex()} for i in tx.inputs],
                'outputs': [{'amount': o.amount, 'recipient': o.recipient}
                            for o in tx.outputs]}
    raise ValueError('Unknown transaction type')


def decode_transaction(data):
    kind = data['type']
    if kind == 'message':
        if type(data['message']) is not str:
            raise ValueError('Invalid message')
        return data['message']
    if kind == 'coinbase':
        return CoinbaseTransaction(data['height'], data['recipient'], data['amount'])
    if kind == 'normal':
        tx = Transaction([TransactionInput(i['txid'], i['index'],
                         bytes.fromhex(i['public_key']), bytes.fromhex(i['signature']))
                          for i in data['inputs']],
                         [TransactionOutput(o['amount'], o['recipient']) for o in data['outputs']])
        tx.version = data['version']
        return tx
    raise ValueError('Unknown transaction type')


def serialize_block(block):
    h = block.header
    return json.dumps({'header': {k: getattr(h, k) for k in
                       ('version', 'previous_hash', 'merkle_root', 'timestamp', 'bits', 'nonce')},
                       'transactions': [encode_transaction(t) for t in block.transactions]},
                      sort_keys=True, separators=(',', ':'), allow_nan=False)


def deserialize_block(data):
    obj = json.loads(data)
    header = BlockHeader(**obj['header'])
    for k in ('version', 'timestamp', 'bits', 'nonce'):
        if type(getattr(header, k)) is not int:
            raise ValueError('Invalid header integer')
    block = Block(header, [decode_transaction(t) for t in obj['transactions']])
    if serialize_block(block) != data:
        raise ValueError('Noncanonical storage record')
    return block


class BlockStorage:
    def __init__(self, path):
        self.path = str(path)
        if not self.path or self.path == ':memory:':
            raise ValueError('A persistent file path is required')
        try:
            with closing(self.connect()) as db, db:
                db.execute('CREATE TABLE IF NOT EXISTS blocks (height INTEGER PRIMARY KEY CHECK(height >= 0), hash TEXT NOT NULL UNIQUE, data TEXT NOT NULL)')
        except sqlite3.Error as exc:
            raise StorageError('Cannot initialize blockchain database') from exc

    def connect(self):
        db = sqlite3.connect(self.path)
        try:
            db.execute('PRAGMA synchronous=FULL')
        except BaseException:
            db.close()
            raise
        return db

    def load(self):
        try:
            with closing(self.connect()) as db:
                if db.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
                    raise StorageError('SQLite integrity check failed')
                rows = db.execute('SELECT height, hash, data FROM blocks ORDER BY height').fetchall()
            blocks = []
            for expected, (height, digest, data) in enumerate(rows):
                if height != expected:
                    raise ValueError('Missing block height')
                block = deserialize_block(data)
                if block.hash != digest:
                    raise ValueError('Stored hash mismatch')
                blocks.append(block)
            return blocks
        except (sqlite3.Error, ValueError, TypeError, KeyError, AttributeError, OverflowError) as exc:
            raise StorageError('Cannot load blockchain database') from exc

    def append(self, height, block):
        try:
            with closing(self.connect()) as db, db:
                db.execute('BEGIN IMMEDIATE')
                tip = db.execute('SELECT height, hash FROM blocks ORDER BY height DESC LIMIT 1').fetchone()
                if height == 0:
                    if tip is not None:
                        raise StorageError('Database already initialized')
                elif tip != (height - 1, block.header.previous_hash):
                    raise StorageError('Database tip changed; restart node')
                db.execute('INSERT INTO blocks VALUES (?, ?, ?)',
                           (height, block.hash, serialize_block(block)))
        except sqlite3.Error as exc:
            raise StorageError('Cannot commit block') from exc

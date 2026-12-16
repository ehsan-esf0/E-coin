import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from contextlib import closing
from node.blockchain import Blockchain
from node.storage import StorageError, serialize_block, deserialize_block
from wallet import Wallet
from node.local_mining import mine_block
from common.config import COIN


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'chain.db'
        self.chain = Blockchain(self.path)
        self.wallet = Wallet()

    def test_genesis_restart(self):
        self.assertEqual(Blockchain(self.path).chain[0].hash, self.chain.chain[0].hash)
        self.assertEqual(len(Blockchain(self.path).chain), 1)

    def test_signed_payment_restart(self):
        for _ in range(5):
            mine_block(self.chain, self.wallet)
        receiver = Wallet()
        tx = self.wallet.create_transaction(self.chain, receiver.get_address(), 15*COIN, COIN)
        self.chain.submit_transaction(tx)
        block = mine_block(self.chain, self.wallet)
        self.assertEqual(serialize_block(deserialize_block(serialize_block(block))), serialize_block(block))
        restored = Blockchain(self.path)
        self.assertEqual(restored.utxo_set.snapshot(), self.chain.utxo_set.snapshot())
        self.assertEqual(restored.get_balance(receiver.get_address()), 15*COIN)
        self.assertEqual(restored.get_latest_block().hash, block.hash)
        self.assertTrue(restored.is_valid())
        self.assertEqual(len(restored.mempool), 0)
        mine_block(restored, self.wallet)
        self.assertEqual(len(Blockchain(self.path).chain), 8)

    def test_corrupted_payload(self):
        mine_block(self.chain, self.wallet)
        with closing(sqlite3.connect(self.path)) as db, db:
            data = json.loads(db.execute('SELECT data FROM blocks WHERE height=1').fetchone()[0])
            data['transactions'][0]['amount'] += 1
            db.execute('UPDATE blocks SET data=? WHERE height=1', (json.dumps(data, sort_keys=True, separators=(',', ':')),))
        with self.assertRaises(StorageError):
            Blockchain(self.path)

    def test_missing_height(self):
        mine_block(self.chain, self.wallet)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('DELETE FROM blocks WHERE height=0')
        with self.assertRaises(StorageError):
            Blockchain(self.path)

    def test_atomic_failure(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("CREATE TRIGGER fail_insert AFTER INSERT ON blocks BEGIN SELECT RAISE(ABORT, 'test failure'); END")
        before = self.chain.utxo_set.snapshot()
        with self.assertRaises(StorageError):
            mine_block(self.chain, self.wallet)
        self.assertEqual(len(self.chain.chain), 1)
        self.assertEqual(self.chain.utxo_set.snapshot(), before)
        self.assertEqual(len(Blockchain(self.path).chain), 1)

    def test_stale_writer(self):
        other = Blockchain(self.path)
        mine_block(self.chain, self.wallet)
        with self.assertRaises(StorageError):
            mine_block(other, self.wallet)
        self.assertEqual(len(other.chain), 1)
        self.assertEqual(len(Blockchain(self.path).chain), 2)

    def test_pending_not_persisted(self):
        for _ in range(5):
            mine_block(self.chain, self.wallet)
        tx = self.wallet.create_transaction(self.chain, Wallet().get_address(), COIN)
        self.chain.submit_transaction(tx)
        restored = Blockchain(self.path)
        self.assertEqual(len(restored.mempool), 0)
        self.assertEqual(restored.utxo_set.snapshot(), self.chain.utxo_set.snapshot())


if __name__ == '__main__':
    unittest.main()

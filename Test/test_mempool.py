from test_transactions import TransactionTests
from copy import deepcopy
from config import COIN
from main import mine_block
import unittest

class MempoolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        TransactionTests.setUpClass()
        cls.chain = TransactionTests.chain
        cls.ali, cls.reza, cls.miner = TransactionTests.ali, TransactionTests.reza, TransactionTests.miner

    def setUp(self):
        self.node = deepcopy(self.chain)
        self.tx = self.ali.create_transaction(self.node, self.reza.get_address(), 15*COIN, COIN)

    def test_reservation(self):
        conflict = self.ali.create_transaction(self.node, self.miner.get_address(), 20*COIN, COIN)
        before = self.node.utxo_set.snapshot()
        self.node.submit_transaction(self.tx)
        with self.assertRaises(ValueError):
            self.node.submit_transaction(conflict)
        self.assertEqual(before, self.node.utxo_set.snapshot())
        self.assertEqual(self.node.get_available_balance(self.ali.get_address()), 0)

    def test_dependency(self):
        self.node.submit_transaction(self.tx)
        child = self.reza.create_transaction(self.node, self.miner.get_address(), 5*COIN, 2*COIN, include_pending=True)
        self.node.submit_transaction(child)
        block = mine_block(self.node, self.miner)
        self.assertEqual([t.calculate_hash() for t in block.transactions[1:]], [self.tx.calculate_hash(), child.calculate_hash()])
        self.assertEqual(len(self.node.mempool), 0)
        self.assertEqual(block.transactions[0].amount, 53*COIN)
        self.assertTrue(self.node.is_valid())

    def test_conflicting_block(self):
        conflict = self.ali.create_transaction(self.node, self.miner.get_address(), 20*COIN, COIN)
        self.node.submit_transaction(self.tx)
        child = self.reza.create_transaction(self.node, self.miner.get_address(), 5*COIN, COIN, include_pending=True)
        self.node.submit_transaction(child)
        mine_block(self.node, self.miner, [conflict])
        self.assertEqual(len(self.node.mempool), 0)

    def test_candidate_not_confirmation(self):
        self.node.submit_transaction(self.tx)
        self.node.create_candidate_block(self.miner.get_address())
        self.assertEqual(len(self.node.mempool), 1)
        self.assertEqual(self.node.get_balance(self.reza.get_address()), 0)

import unittest
from copy import deepcopy
from node.blockchain import Blockchain
from wallet import Wallet
from common.config import COIN
from node.local_mining import mine_block


class TransactionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chain = Blockchain()
        cls.ali, cls.reza, cls.miner = Wallet(), Wallet(), Wallet()
        mine_block(cls.chain, cls.ali)
        for _ in range(4):
            mine_block(cls.chain, cls.miner)

    def setUp(self):
        self.node = deepcopy(self.chain)
        self.tx = self.ali.create_transaction(self.node, self.reza.get_address(), 15 * COIN, COIN)

    def test_payment_and_replay(self):
        mine_block(self.node, self.miner, [self.tx])
        self.assertEqual(self.node.get_balance(self.ali.get_address()), 34 * COIN)
        self.assertEqual(self.node.get_balance(self.reza.get_address()), 15 * COIN)
        self.assertEqual(self.node.get_balance(self.miner.get_address()), 251 * COIN)
        self.assertEqual(self.node.get_total_supply(), 300 * COIN)
        self.assertTrue(self.node.is_valid())
        self.node.rebuild_utxo_set()
        self.assertTrue(self.node.is_valid())
        with self.assertRaises(ValueError):
            self.node.create_candidate_block(self.miner.get_address(), [self.tx])

    def test_conflict(self):
        before = self.node.utxo_set.snapshot()
        with self.assertRaises(ValueError):
            self.node.create_candidate_block(self.miner.get_address(), [self.tx, self.tx])
        self.assertEqual(before, self.node.utxo_set.snapshot())

    def test_tampering(self):
        self.tx.outputs[0].amount += COIN
        with self.assertRaises(ValueError):
            self.node.utxo_set.validate_transaction(self.tx, 6)

    def test_immature(self):
        with self.assertRaises(ValueError):
            self.node.utxo_set.validate_transaction(self.tx, 5)

    def test_wrong_owner(self):
        self.tx.inputs[0].public_key = self.reza.get_public_key()
        self.tx.inputs[0].signature = self.reza.sign(self.tx.signing_message(0))
        with self.assertRaises(ValueError):
            self.node.utxo_set.validate_transaction(self.tx, 6)

    def test_inflation(self):
        self.tx.outputs[0].amount = 100 * COIN
        self.tx.inputs[0].signature = self.ali.sign(self.tx.signing_message(0))
        with self.assertRaises(ValueError):
            self.node.utxo_set.validate_transaction(self.tx, 6)

    def test_duplicate_input(self):
        self.tx.inputs.append(deepcopy(self.tx.inputs[0]))
        for i, item in enumerate(self.tx.inputs):
            item.signature = self.ali.sign(self.tx.signing_message(i))
        with self.assertRaises(ValueError):
            self.node.utxo_set.validate_transaction(self.tx, 6)


if __name__ == "__main__":
    unittest.main()

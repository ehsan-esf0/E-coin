import subprocess
import sys
import unittest
from common.block import BlockHeader
from common.config import GENESIS_HASH, GENESIS_NONCE
from node.blockchain import Blockchain
from wallet import Wallet
from common.crypto import verify_signature

class ArchitectureTests(unittest.TestCase):
    def test_node_import_does_not_load_wallet(self):
        subprocess.run([sys.executable, '-c', "import node.blockchain, sys; assert 'wallet' not in sys.modules"], check=True)

    def test_miner_import_is_independent(self):
        subprocess.run([sys.executable, '-c', "import miner.cpu_miner, sys; assert 'wallet' not in sys.modules and 'node' not in sys.modules"], check=True)

    def test_genesis_unchanged(self):
        header = Blockchain().chain[0].header
        self.assertEqual(header.nonce, GENESIS_NONCE)
        self.assertEqual(header.calculate_hash(), GENESIS_HASH)
        self.assertEqual(len(header.serialize()), 80)

    def test_shared_crypto(self):
        wallet = Wallet()
        self.assertTrue(verify_signature(wallet.get_public_key(), b'test', wallet.sign(b'test')))

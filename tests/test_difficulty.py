import unittest
from types import SimpleNamespace
from unittest.mock import patch
from common.config import INITIAL_BITS, GENESIS_TIMESTAMP, MAX_FUTURE_SECONDS
from common.difficulty import bits_to_target, target_to_bits, expected_bits
from node.blockchain import Blockchain
from wallet import Wallet
from miner.cpu_miner import mine

class DifficultyTests(unittest.TestCase):
    def history(self, gap, bits=INITIAL_BITS, count=20):
        return [SimpleNamespace(header=SimpleNamespace(timestamp=i*gap, bits=bits)) for i in range(count)]

    def test_encoding(self):
        for bits in (INITIAL_BITS, 0x1e3fffc0, 0x01010000, 0x2100ffff):
            self.assertEqual(target_to_bits(bits_to_target(bits)), bits)
        for target in (1, 127, 128, 65535, 2**256-1):
            self.assertLessEqual(bits_to_target(target_to_bits(target)), target)
        for bad in (0, -1, 2**256):
            with self.assertRaises(ValueError): target_to_bits(bad)
        for bad in (0, 0x1f80ffff, 0x2300ffff):
            with self.assertRaises(ValueError): bits_to_target(bad)

    def test_retarget(self):
        old = bits_to_target(INITIAL_BITS)
        self.assertEqual(expected_bits(self.history(30)), INITIAL_BITS)
        self.assertEqual(expected_bits(self.history(15)), target_to_bits(old//2))
        self.assertEqual(expected_bits(self.history(1)), target_to_bits(old//4))
        self.assertEqual(expected_bits(self.history(300)), INITIAL_BITS)
        harder = target_to_bits(old//16)
        self.assertEqual(expected_bits(self.history(300, harder)), target_to_bits(bits_to_target(harder)*4))
        self.assertEqual(expected_bits(self.history(1, harder, 19)), harder)

    def test_real_chain_boundary(self):
        chain = Blockchain()
        address = Wallet().get_address()
        for height in range(1, 22):
            now = GENESIS_TIMESTAMP + height*15
            with patch('node.blockchain.time.time', return_value=now):
                block = chain.create_candidate_block(address)
                if height == 20:
                    self.assertEqual(block.header.bits, target_to_bits(bits_to_target(INITIAL_BITS)//2))
                    wrong = chain.create_candidate_block(address)
                    wrong.header.bits = INITIAL_BITS
                    self.assertIsNotNone(mine(wrong.header))
                    wrong.hash = wrong.calculate_hash()
                    self.assertFalse(chain.add_block(wrong))
                self.assertIsNotNone(mine(block.header))
                block.hash = block.calculate_hash()
                self.assertTrue(chain.add_block(block))
        self.assertTrue(chain.is_valid())

    def test_timestamps(self):
        chain = Blockchain()
        address = Wallet().get_address()
        now = GENESIS_TIMESTAMP + 30
        with patch('node.blockchain.time.time', return_value=now):
            for timestamp in (GENESIS_TIMESTAMP, now+MAX_FUTURE_SECONDS+1):
                block = chain.create_candidate_block(address)
                block.header.timestamp = timestamp
                self.assertIsNotNone(mine(block.header))
                block.hash = block.calculate_hash()
                self.assertFalse(chain.add_block(block))
            self.assertEqual(len(chain.chain), 1)

if __name__ == '__main__': unittest.main()

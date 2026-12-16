import tempfile
import unittest
import shutil
import stat
from pathlib import Path
from unittest.mock import patch
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from wallet import Wallet, verify_signature
from node.blockchain import Blockchain
from node.local_mining import mine_block
from common.config import COIN


class WalletStorageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / 'wallet.pem'
        self.password = 'test-only strong password'
        self.wallet = Wallet()
        self.wallet.save(self.path, self.password)

    def test_roundtrip(self):
        restored = Wallet.load(self.path, self.password)
        self.assertEqual(restored.get_address(), self.wallet.get_address())
        self.assertEqual(restored.get_public_key(), self.wallet.get_public_key())
        self.assertTrue(verify_signature(self.wallet.get_public_key(), b'message', restored.sign(b'message')))
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)

    def test_wrong_password_and_empty(self):
        for password in ('wrong', ''):
            with self.assertRaises(ValueError):
                Wallet.load(self.path, password)
        with self.assertRaises(ValueError):
            self.wallet.save(self.root / 'empty.pem', '')

    def test_no_overwrite(self):
        original = self.path.read_bytes()
        with self.assertRaises(FileExistsError):
            Wallet().save(self.path, self.password)
        self.assertEqual(self.path.read_bytes(), original)

    def test_randomized_encryption_and_backup(self):
        second = self.root / 'second.pem'
        self.wallet.save(second, self.password)
        self.assertNotEqual(second.read_bytes(), self.path.read_bytes())
        backup = self.root / 'backup.pem'
        shutil.copyfile(self.path, backup)
        self.path.unlink()
        self.assertEqual(Wallet.load(backup, self.password).get_address(), self.wallet.get_address())

    def test_invalid_files(self):
        self.path.write_bytes(b'corrupted')
        with self.assertRaises(ValueError):
            Wallet.load(self.path, self.password)
        key = ec.generate_private_key(ec.SECP256R1())
        self.path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.BestAvailableEncryption(self.password.encode())))
        with self.assertRaises(ValueError):
            Wallet.load(self.path, self.password)
        self.path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        with self.assertRaises(ValueError):
            Wallet.load(self.path, self.password)

    def test_failed_publish(self):
        target = self.root / 'failed.pem'
        with patch('wallet.core.os.link', side_effect=OSError('simulated failure')):
            with self.assertRaises(OSError):
                self.wallet.save(target, self.password)
        self.assertFalse(target.exists())
        self.assertEqual(list(self.root.glob('.wallet-*')), [])

    def test_spend_after_restart(self):
        db = self.root / 'chain.db'
        chain = Blockchain(db)
        for _ in range(5):
            mine_block(chain, self.wallet)
        restored = Wallet.load(self.path, self.password)
        chain = Blockchain(db)
        receiver = Wallet()
        tx = restored.create_transaction(chain, receiver.get_address(), 15*COIN, COIN)
        chain.submit_transaction(tx)
        mine_block(chain, restored)
        self.assertEqual(Blockchain(db).get_balance(receiver.get_address()), 15*COIN)
        self.assertTrue(chain.is_valid())


if __name__ == '__main__':
    unittest.main()

import tempfile
import unittest
from pathlib import Path
from node.legacy_wallet_service import WalletService, units
from wallet import Wallet

class ServiceTests(unittest.TestCase):
    def test_amount(self):
        self.assertEqual(units('0.00000001'),1)
        for value in ['NaN','-1','0.000000001','Infinity']:
            with self.assertRaises(ValueError): units(value)
    def test_workflow(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); s=WalletService(p/'chain.db'); password='test password long'
            s.create(p/'ali.pem',password); address=s.address()
            for _ in range(5): s.mine()
            self.assertEqual(s.balances()[1],units('50'))
            recipient=Wallet().get_address(); s.send(recipient,'15','1')
            self.assertEqual(s.balances()[1],0)
            self.assertEqual(s.history()[0][0],'Pending')
            s.mine(); s.backup(p/'backup.pem',password); s.lock()
            s=WalletService(p/'chain.db'); s.unlock(p/'backup.pem',password)
            self.assertEqual(s.address(),address)
            self.assertEqual(s.chain.get_balance(recipient),units('15'))
            self.assertTrue(s.chain.is_valid())

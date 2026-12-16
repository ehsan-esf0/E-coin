import tempfile
import threading
import unittest
import subprocess
import sys
from pathlib import Path
from node.blockchain import Blockchain
from node.local_mining import mine_block
from node.server import make_server
from wallet.service import WalletService, units
from wallet import Wallet

class RemoteWalletTests(unittest.TestCase):
    def test_independent_import(self):
        subprocess.run([sys.executable, '-c', "import wallet.service,sys; assert 'node' not in sys.modules and 'sqlite3' not in sys.modules"], check=True)

    def test_remote_workflow(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            chain = Blockchain(p/'node.db')
            server = make_server(chain, port=0)
            base = f'http://127.0.0.1:{server.server_port}'
            alice, bob = WalletService(base), WalletService(base)
            password = 'test password long'
            alice.create(p/'alice.pem', password)
            bob.create(p/'bob.pem', password)
            for _ in range(5): mine_block(chain, alice.wallet)
            thread = threading.Thread(target=server.serve_forever)
            thread.start()
            try:
                self.assertEqual(alice.balances()[1], units('50'))
                txid = alice.send(bob.address(), '10', '1')
                self.assertEqual(alice.balances()[1], 0)
                self.assertEqual(bob.balances()[3], units('10'))
                self.assertEqual(bob.history()[0][3], txid)
                with self.assertRaises(ValueError): alice.send(bob.address(), '10', '1')
                alice.backup(p/'backup.pem', password)
                alice.lock(); alice.unlock(p/'backup.pem', password)
                self.assertEqual(alice.history()[0][0], 'Pending')
            finally:
                server.shutdown(); thread.join(); server.server_close()
            with self.assertRaises(ConnectionError): alice.snapshot()
            mine_block(chain, alice.wallet)
            self.assertEqual(Blockchain(p/'node.db').get_balance(bob.address()), units('10'))
            server = make_server(Blockchain(p/'node.db'), port=0)
            thread = threading.Thread(target=server.serve_forever); thread.start()
            try:
                bob.client.base = f'http://127.0.0.1:{server.server_port}'
                self.assertEqual(bob.balances()[0], units('10'))
                self.assertEqual(bob.balances()[3], 0)
                self.assertNotEqual(bob.history()[0][0], 'Pending')
            finally:
                server.shutdown(); thread.join(); server.server_close()

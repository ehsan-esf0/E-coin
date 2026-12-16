import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from common.config import COIN, GENESIS_HASH, GENESIS_NONCE
from node.blockchain import Blockchain
from node.server import make_server
from wallet import Wallet
from miner.network_miner import solve, request

class NetworkMinerTest(unittest.TestCase):
    def test_genesis_and_cancel(self):
        header = Blockchain().chain[0].header
        from common.difficulty import bits_to_target
        job = dict(header=header.serialize().hex(), target=f'{bits_to_target(header.bits):064x}')
        nonce, digest, attempts, _ = solve(job, time.monotonic()+10)
        self.assertEqual((nonce,digest,attempts),(GENESIS_NONCE,GENESIS_HASH,GENESIS_NONCE+1))
        self.assertEqual(solve(job, time.monotonic()-1)[2],0)
        self.assertEqual(solve(job, time.monotonic()+10, lambda: False)[2],0)
        with self.assertRaises(ValueError): solve(dict(job,target='1'),time.monotonic()+10)

    def test_independent_process(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp)/'chain.db'
            chain = Blockchain(db)
            address = Wallet().get_address()
            with make_server(chain, port=0) as server:
                base = f'http://127.0.0.1:{server.server_port}'
                thread = threading.Thread(target=server.serve_forever)
                thread.start()
                try:
                    result = subprocess.run([sys.executable,'-m','miner.network_miner','--node',base,'--address',address,'--blocks','2'],capture_output=True,text=True,timeout=60)
                    self.assertEqual(result.returncode,0,result.stderr)
                    self.assertIn('Accepted block 2',result.stdout)
                    self.assertEqual(request(base,'/balance?address='+address)['confirmed'],100*COIN)
                finally:
                    server.shutdown(); thread.join()
            self.assertEqual(Blockchain(db).get_balance(address),100*COIN)

import unittest
import tempfile
import threading
import subprocess
import sys
import json
from urllib.error import HTTPError
from pathlib import Path
from api_client import request
from node.server import make_server
from node.blockchain import Blockchain
from node.local_mining import mine_block
from wallet import Wallet
from common.config import COIN
from common.codec import encode_transaction


class APITest(unittest.TestCase):
    def test_network_lifecycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp)/'chain.db'
            chain = Blockchain(db)
            alice, bob = Wallet(), Wallet()
            for _ in range(5):
                mine_block(chain, alice)
            tx = alice.create_transaction(chain, bob.get_address(), 10*COIN, COIN)
            payload = encode_transaction(tx)
            with make_server(chain, port=0) as server:
                base = 'http://127.0.0.1:'+str(server.server_port)
                thread = threading.Thread(target=server.serve_forever)
                thread.start()
                try:
                    result = subprocess.check_output([sys.executable,'api_client.py','info','--url',base], text=True)
                    self.assertEqual(json.loads(result)['height'],5)
                    address = alice.get_address()
                    self.assertEqual(request(base,'/balance?address='+address)['available'],50*COIN)
                    self.assertEqual(len(request(base,'/utxos?address='+address)['outputs']),1)
                    self.assertEqual(request(base,'/blocks/0')['height'],0)
                    bad = json.loads(json.dumps(payload)); bad['inputs'][0]['signature']='00'
                    for path, data, status in [('/transactions',bad,400),('/transactions',{'type':'coinbase'},400),('/balance?address=bad',None,400),('/missing',None,404),('/blocks/99',None,404)]:
                        with self.assertRaises(HTTPError) as err:
                            request(base,path,data)
                        self.assertEqual(err.exception.code,status)
                    self.assertEqual(request(base,'/mempool')['count'],0)
                    self.assertEqual(request(base,'/transactions',payload)['txid'],tx.calculate_hash())
                    self.assertEqual(request(base,'/mempool')['count'],1)
                    self.assertEqual(request(base,'/balance?address='+address)['available'],0)
                    with self.assertRaises(HTTPError) as err:
                        request(base,'/transactions',payload)
                    self.assertEqual(err.exception.code,400)
                finally:
                    server.shutdown(); thread.join()
            mine_block(chain, alice)
            self.assertEqual(Blockchain(db).get_balance(bob.get_address()),10*COIN)
            self.assertEqual(len(chain.mempool),0)

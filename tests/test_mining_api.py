import hashlib
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from api_client import request
from node.blockchain import Blockchain
from node.server import make_server
from wallet import Wallet
from common.config import COIN
from common.codec import encode_transaction


def solve(job):
    prefix = bytes.fromhex(job['header'])[:76]
    target = int(job['target'], 16)
    for nonce in range(2**32):
        raw = prefix + nonce.to_bytes(4, 'little')
        digest = hashlib.sha256(hashlib.sha256(raw).digest()).digest()
        if int.from_bytes(digest, 'little') <= target:
            return nonce
    raise AssertionError('Nonce exhausted')

class MiningAPITest(unittest.TestCase):
    def test_competing_jobs_and_payment(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp)/'chain.db'
            chain = Blockchain(db)
            alice, bob = Wallet(), Wallet()
            with make_server(chain, port=0) as server:
                base = f'http://127.0.0.1:{server.server_port}'
                thread = threading.Thread(target=server.serve_forever)
                thread.start()
                def job(w): return request(base, '/mining/jobs', {'address':w.get_address()})
                def submit(j,n): return request(base, '/mining/submit', {'job_id':j['job_id'],'nonce':n})
                def rejected(j,n,status):
                    with self.assertRaises(HTTPError) as err: submit(j,n)
                    self.assertEqual(err.exception.code,status)
                try:
                    a,b = job(alice),job(bob)
                    self.assertEqual(len(bytes.fromhex(a['header'])),80)
                    self.assertNotEqual(a['header'],b['header'])
                    rejected(a,-1,400); rejected(a,True,400)
                    bad=next(n for n in range(100) if int.from_bytes(hashlib.sha256(hashlib.sha256(bytes.fromhex(a['header'])[:76]+n.to_bytes(4,'little')).digest()).digest(),'little')>int(a['target'],16))
                    rejected(a,bad,400)
                    nonce=solve(a)
                    self.assertEqual(submit(a,nonce)['height'],1)
                    rejected(b,solve(b),409); rejected(a,nonce,409)
                    for _ in range(4):
                        a=job(alice); submit(a,solve(a))
                    tx=alice.create_transaction(chain,bob.get_address(),10*COIN,COIN)
                    request(base,'/transactions',encode_transaction(tx))
                    a=job(alice); self.assertEqual(a['reward'],51*COIN)
                    submit(a,solve(a))
                    self.assertEqual(request(base,'/mempool')['count'],0)
                    self.assertEqual(request(base,'/balance?address='+bob.get_address())['confirmed'],10*COIN)
                    a=job(alice); server.mining.jobs[a['job_id']]=(server.mining.jobs[a['job_id']][0],0)
                    rejected(a,0,409)
                finally:
                    server.shutdown(); thread.join()
            self.assertEqual(Blockchain(db).get_balance(bob.get_address()),10*COIN)

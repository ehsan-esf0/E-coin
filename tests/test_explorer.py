import unittest, tempfile, threading
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError
from node.server import make_server
from node.blockchain import Blockchain
from wallet.core import Wallet
from competition.store import Store
from competition.benchmark import challenge
from explorer.views import txid

class ExplorerTests(unittest.TestCase):
    def test_http(self):
        with tempfile.TemporaryDirectory() as d:
            chain=Blockchain(); db=Path(d)/'competition.db'; store=Store(db)
            a=Wallet().get_address(); sid=store.register('<script>alert(1)</script>',a); store.record(sid,'test',challenge(100),1000000000,10,'test','supervised'); store.close()
            with make_server(chain,port=0,competition_db=db) as server:
                th=threading.Thread(target=server.serve_forever); th.start()
                try:
                    base=f'http://127.0.0.1:{server.server_port}'
                    def get(p):
                        with urlopen(base+p) as r: return r.read().decode()
                    self.assertIn(chain.chain[0].hash,get('/explorer'))
                    self.assertIn('Block 0',get('/explorer/search?q=0'))
                    self.assertIn('Confirmed',get('/explorer/tx/'+txid(chain.chain[0].transactions[0])))
                    self.assertIn(a,get('/explorer/address/'+a))
                    ranking=get('/explorer/rankings')
                    self.assertIn('&lt;script&gt;',ranking)
                    self.assertIn('2,560.00',ranking)
                    self.assertNotIn('&lt;script&gt;',get('/explorer/rankings?mode=demo'))
                    for p in ['/explorer/blocks','/explorer/mempool','/explorer/rankings','/explorer/style.css','/info']: self.assertTrue(get(p))
                    with self.assertRaises(HTTPError) as err: get('/explorer/block/999')
                    self.assertEqual(err.exception.code,404)
                    with self.assertRaises(HTTPError) as err: get('/explorer/search?q=bad')
                    self.assertEqual(err.exception.code,400)
                finally: server.shutdown(); th.join()

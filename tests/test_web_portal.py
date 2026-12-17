import unittest, threading
from urllib.request import urlopen
from node.server import make_server
from node.blockchain import Blockchain

class WebPortalTests(unittest.TestCase):
    def test_public_pages(self):
        with make_server(Blockchain(), port=0) as server:
            thread=threading.Thread(target=server.serve_forever); thread.start()
            try:
                base=f'http://127.0.0.1:{server.server_port}'
                for path, phrase in [('/', 'Explore the E-Coin blockchain'),('/explorer/network','Estimated network hash rate'),('/explorer/wallet','Sending and key management remain'),('/explorer/transactions','Recent transactions')]:
                    with urlopen(base+path) as response:
                        self.assertEqual(response.status,200)
                        self.assertIn("default-src 'none'",response.headers['Content-Security-Policy'])
                        self.assertIn(phrase,response.read().decode())
            finally:
                server.shutdown(); thread.join()

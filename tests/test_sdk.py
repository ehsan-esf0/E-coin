import unittest,time,threading,json
from pathlib import Path
from node.blockchain import Blockchain
from node.server import make_server
from wallet import Wallet
from common.config import COIN
from sdk.host import Host
from sdk.transport import EmulatedTransport
from sdk.emulator import State
from sdk.protocol import Job,Command as C
from sdk.verify import verify
class SDKTests(unittest.TestCase):
    def test_vectors(self): verify(Host(EmulatedTransport()))
    def test_cancel(self):
        t=EmulatedTransport(); h=Host(t); j=Job.from_payload(bytes.fromhex(json.loads(Path('sdk/test_vectors.json').read_text())['job_payload']))
        self.assertIsNone(h.mine(j,time.monotonic()+5,lambda:False)); self.assertEqual(t.device.state,State.EMPTY)
        h.command(C.LOAD_JOB,j.payload()); h.command(C.START,j.job_id); h.command(C.STOP,j.job_id)
        self.assertEqual(t.device.state,State.STOPPED); self.assertEqual(t.device.tick(),b'')
    def test_http_workflow(self):
        chain=Blockchain(); address=Wallet().get_address()
        with make_server(chain,port=0) as server:
            thread=threading.Thread(target=server.serve_forever); thread.start()
            try:
                h=Host(EmulatedTransport()); h.reset(); self.assertTrue(h.mine_once(f'http://127.0.0.1:{server.server_port}',address)); self.assertEqual(chain.get_balance(address),50*COIN)
            finally: server.shutdown(); thread.join()

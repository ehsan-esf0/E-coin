import unittest,tempfile
from pathlib import Path
from competition.benchmark import run,verify_range,challenge
from competition.store import Store
from sdk.transport import EmulatedTransport
from sdk.emulator import Emulator
from wallet.core import Wallet

class CompetitionTests(unittest.TestCase):
    def test_run(self):
        t=EmulatedTransport(); job,ns=run(t,100); self.assertTrue(verify_range(job)); self.assertGreater(ns,0); self.assertEqual(t.device.state,0)
    def test_fake_count(self):
        class Fake(EmulatedTransport):
            def read(self):
                b=super().read()
                if self.device.state==4: self.device.attempts=0
                return b
        with self.assertRaises(ValueError): run(Fake(),10)
    def test_store(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'c.db'; s=Store(p); a=s.register('A',Wallet().get_address()); b=s.register('B',Wallet().get_address()); s.record(a,'board',challenge(100),1000000000,10,'report','supervised'); s.record(b,'board',challenge(100),1000000000,20,'report','supervised'); s.record(b,'board',challenge(100),1,1,'demo','demo'); s.close(); s=Store(p); self.assertEqual([x['student'] for x in s.rankings('board')],[a,b]); self.assertEqual(s.rankings('board')[0]['score'],2560); self.assertEqual(len(s.rankings('other')),0); s.close()

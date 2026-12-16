import unittest, shutil, tempfile
from pathlib import Path
from unittest.mock import patch
from sdk.simulation import SimulationTransport
from competition.store import Store
from competition.benchmark import challenge
from wallet.core import Wallet

class SimulationTests(unittest.TestCase):
    def test_missing_tool(self):
        with patch('sdk.simulation.shutil.which',return_value=None):
            with self.assertRaises(RuntimeError): SimulationTransport(['miner.v'])
    def test_separate_ranking(self):
        with tempfile.TemporaryDirectory() as d:
            s=Store(str(Path(d)/'db'))
            try:
                sid=s.register('Student',Wallet().get_address())
                s.record(sid,'sim',challenge(2),100,10,'report','simulation')
                self.assertEqual(len(s.rankings('sim','simulation')),1)
                self.assertEqual(s.rankings('sim','supervised'),[])
                self.assertEqual(s.rankings('sim','demo'),[])
            finally: s.close()

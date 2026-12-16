import tempfile, unittest, sqlite3
from pathlib import Path
from email.message import Message
from wallet.core import Wallet
from node.security import Security, strict_json
from deploy.admin import update, backup
class SecurityTests(unittest.TestCase):
    def test_credentials(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'miners.json'; address=Wallet().get_address(); token=update(p,address,True); s=Security(p)
            h=Message(); self.assertIsNone(s.authenticate(h)); h['Authorization']='Bearer '+token
            self.assertEqual(s.authenticate(h),address)
            self.assertNotIn(token,p.read_text())
            self.assertTrue(all(s.allow(address,'/mining/jobs') for _ in range(12))); self.assertFalse(s.allow(address,'/mining/jobs'))
            update(p,address,True); self.assertIsNone(s.authenticate(h))
    def test_json_backup(self):
        for raw in [b'{"a":1,"a":2}',b'{"a":NaN}']:
            with self.assertRaises(ValueError): strict_json(raw)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'source'; q=Path(d)/'backup'
            with sqlite3.connect(p) as c: c.execute('create table t(x)'); c.execute('insert into t values(42)')
            backup(p,q)
            with sqlite3.connect(q) as c: self.assertEqual(c.execute('select x from t').fetchone(),(42,))
            with self.assertRaises(FileExistsError): backup(p,q)

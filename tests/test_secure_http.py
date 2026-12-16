import json, tempfile, threading, unittest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from unittest.mock import patch
from wallet.core import Wallet
from node.blockchain import Blockchain
from node.server import make_server
from deploy.admin import update
from miner.network_miner import solve, request
import time

class SecureHTTPTests(unittest.TestCase):
    def test_authenticated_workflow(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'miners.json'
            a,b=Wallet().get_address(),Wallet().get_address()
            ta,tb=update(p,a,True),update(p,b,True)
            with make_server(Blockchain(str(Path(d)/'chain.db')),port=0,credentials=p) as s:
                base='http://127.0.0.1:'+str(s.server_port)
                th=threading.Thread(target=s.serve_forever,daemon=True); th.start()
                def post(path,data,token=None,status=201):
                    h={'Content-Type':'application/json'}
                    if token: h['Authorization']='Bearer '+token
                    raw=data if isinstance(data,bytes) else json.dumps(data).encode()
                    try:
                        with urlopen(Request(base+path,data=raw,headers=h),timeout=5) as r:
                            self.assertEqual(r.status,status); return json.load(r)
                    except HTTPError as e:
                        self.assertEqual(e.code,status); e.close()
                try:
                    post('/mining/jobs',{'address':a},status=401)
                    post('/mining/jobs',{'address':b},ta,403)
                    post('/mining/jobs',b'{"address":1,"address":2}',ta,400)
                    job=post('/mining/jobs',{'address':a},ta)
                    nonce,_,_,_=solve(job,time.monotonic()+30)
                    self.assertIsNotNone(nonce)
                    data={'job_id':job['job_id'],'nonce':nonce}
                    post('/mining/submit',data,tb,409)
                    post('/mining/submit',dict(data,nonce=True),ta,400)
                    with patch.dict('os.environ',{'ECOIN_MINER_TOKEN':ta}):
                        self.assertEqual(request(base,'/mining/submit',data)['status'],'accepted')
                    post('/mining/submit',data,ta,409)
                    self.assertEqual(request(base,'/health')['height'],1)
                    new=update(p,a,True)
                    post('/mining/jobs',{'address':a},ta,401)
                    for _ in range(9): post('/mining/jobs',{'address':a},new)
                    post('/mining/jobs',{'address':a},new,429)
                finally:
                    s.shutdown(); th.join()

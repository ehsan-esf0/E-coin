import json, shutil, subprocess, threading, unittest
from pathlib import Path
from urllib.request import urlopen
from cryptography.hazmat.primitives.asymmetric import ec
from common.crypto import public_key_to_address
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from node.blockchain import Blockchain
from node.local_mining import mine_block
from node.server import make_server
from wallet import Wallet

@unittest.skipUnless(shutil.which('node'), 'Node.js required for browser crypto test')
class BrowserWalletTests(unittest.TestCase):
    def test_signed_payment(self):
        alice=Wallet(); alice._private_key=ec.derive_private_key(1,ec.SECP256K1()); alice._public_key=alice._private_key.public_key()
        bob=Wallet(); chain=Blockchain()
        for _ in range(5): mine_block(chain,alice)
        with make_server(chain,port=0) as server:
            thread=threading.Thread(target=server.serve_forever); thread.start()
            try:
                base=f'http://127.0.0.1:{server.server_port}'
                script=Path('explorer/wallet-crypto.js').read_text()+f'''
(async()=>{{let a=await address(1n);if(a!=={json.dumps(alice.get_address())})throw Error('Address mismatch');let b=await seal(1n,'test password 123');if(await openWallet(b,'test password 123')!==1n)throw Error('Backup mismatch');let u=await (await fetch('{base}/utxos?address='+a)).json();let tx=await buildTx(1n,u.outputs,{json.dumps(bob.get_address())},1000000000,100000000);let r=await fetch('{base}/transactions',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify(tx)}});if(r.status!==201)throw Error(await r.text());}})().catch(e=>{{console.error(e);process.exitCode=1}});
'''
                subprocess.run(['node','-e',script],check=True,timeout=30)
                self.assertEqual(len(chain.mempool),1)
                for name in ('wallet-crypto.js','wallet-ui.js'):
                    with urlopen(base+'/explorer/'+name) as r: self.assertEqual(r.headers.get_content_type(),'text/javascript')
            finally: server.shutdown();thread.join()
        mine_block(chain,alice);self.assertEqual(chain.get_balance(bob.get_address()),1000000000)

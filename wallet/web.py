"""Local-only browser wallet companion. Never reverse proxy this service."""
import argparse
import re
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from html import escape
from wallet.service import WalletService
from explorer.views import money


def make_server(base, directory, port=8765):
    directory = Path(directory).resolve()
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args): pass
        def setup(self):
            super().setup(); self.connection.settimeout(10)
        def valid_host(self):
            return self.headers.get('Host') == f'127.0.0.1:{self.server.server_port}'
        def show(self, message='', status=200):
            if not self.valid_host(): return self.send_error(403)
            names = ', '.join(sorted(p.stem for p in directory.glob('*.pem'))) or 'None'
            body = f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>E-Coin Local Wallet</title><style>body{{background:#101010;color:#eee;font:16px system-ui;max-width:760px;margin:40px auto;padding:20px}}h1,h2{{color:#facc15}}form{{background:#202020;padding:20px;border-radius:12px;display:grid;gap:12px}}input,button,select{{font:inherit;padding:12px;border-radius:6px;min-width:0}}button{{background:#facc15;color:#111;border:0}}pre{{white-space:pre-wrap;overflow-wrap:anywhere}}a{{color:#facc15}}</style><h1>E-COIN / Local wallet</h1><p>Keys stay on this computer. Node: {escape(base)}</p><p>Saved wallets: {escape(names)}</p><pre>{escape(message)}</pre><form method="post" action="/"><label>Wallet name <input name="name" required pattern="[A-Za-z0-9_-]{{1,64}}" maxlength="64"></label><label>Password <input type="password" name="password" required autocomplete="current-password"></label><label>Action <select name="action"><option value="view">View balance and history</option><option value="create">Create wallet</option><option value="send">Send coins</option></select></label><label>Recipient (send only) <input name="recipient" maxlength="50"></label><label>Amount EC <input name="amount" inputmode="decimal"></label><label>Fee EC <input name="fee" value="0" inputmode="decimal"></label><button>Execute selected action</button></form><p>Back up your encrypted PEM files from {escape(str(directory))}. To import an existing desktop wallet, copy its encrypted PEM file here with a simple name ending in .pem. Never share the password.</p></html>'''.encode()
            self.send_response(status)
            for k,v in [('Content-Type','text/html; charset=utf-8'),('Content-Length',str(len(body))),('Cache-Control','no-store'),('X-Content-Type-Options','nosniff'),('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"),('Referrer-Policy','no-referrer')]: self.send_header(k,v)
            self.end_headers(); self.wfile.write(body)
        def do_GET(self):
            if self.path != '/': return self.send_error(404)
            self.show()
        def do_POST(self):
            if not self.valid_host() or self.headers.get('Origin') != f'http://127.0.0.1:{self.server.server_port}' or self.path != '/': return self.send_error(403)
            try:
                if self.headers.get_content_type() != 'application/x-www-form-urlencoded' or self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length',[])) != 1: raise ValueError()
                n=int(self.headers['Content-Length'])
                if not 0<n<=8192: raise ValueError()
                data=parse_qs(self.rfile.read(n).decode(),keep_blank_values=True,max_num_fields=6)
                if set(data)!={'name','password','action','recipient','amount','fee'} or any(len(v)!=1 for v in data.values()): raise ValueError()
                d={k:v[0] for k,v in data.items()}
                if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',d['name']): raise ValueError()
                path=directory/(d['name']+'.pem')
                if path.is_symlink(): raise ValueError()
                service=WalletService(base)
                if d['action']=='create':
                    service.create(path,d['password']); message='Wallet created. Receive address: '+service.address()
                elif d['action'] in ('view','send'):
                    service.unlock(path,d['password'])
                    if d['action']=='send': message='Submitted transaction: '+service.send(d['recipient'],d['amount'],d['fee'])
                    else:
                        snap=service.snapshot(); message='Receive address: '+service.address()+'\n'+'\n'.join(k+': '+money(snap[k]) for k in ('confirmed','available','immature','pending_net'))+'\nHistory:\n'+'\n'.join(f'{s} | {k} | {money(n)} | {t}' for s,k,n,t in snap['history'])
                else: raise ValueError()
                service.lock(); self.show(message)
            except ConnectionError: self.show('Node unavailable. If sending, check history before retrying.',503)
            except (ValueError,TypeError,KeyError,OSError): self.show('Operation rejected. Check wallet name, password, amount, balance and node status.',400)
    return HTTPServer(('127.0.0.1',port),Handler)


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--node',default='http://127.0.0.1:8000'); p.add_argument('--directory',default='wallets'); p.add_argument('--port',type=int,default=8765); a=p.parse_args()
    with make_server(a.node,a.directory,a.port) as server:
        print(f'Local wallet: http://127.0.0.1:{server.server_port}',flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass

if __name__=='__main__': main()

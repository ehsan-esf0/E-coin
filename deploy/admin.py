"""Run locally as administrator: issue/revoke credentials, backup SQLite."""
import argparse, hashlib, json, os, secrets, sqlite3, tempfile
from pathlib import Path
from common.crypto import is_valid_address

def update(path,address,issue):
    if not is_valid_address(address): raise ValueError('Invalid address')
    path=Path(path); records=json.loads(path.read_text()) if path.exists() else {}
    records={k:v for k,v in records.items() if v!=address}
    token=secrets.token_hex(32) if issue else None
    if token: records[hashlib.sha256(token.encode()).hexdigest()]=address
    fd,tmp=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,'w') as f: json.dump(records,f); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
    return token

def backup(source,destination):
    source=Path(source).resolve(); destination=Path(destination)
    if destination.exists(): raise FileExistsError(destination)
    fd,tmp=tempfile.mkstemp(dir=destination.parent); os.close(fd)
    try:
        with sqlite3.connect(source.as_uri()+'?mode=ro',uri=True) as src, sqlite3.connect(tmp) as dst:
            src.backup(dst)
            if dst.execute('PRAGMA integrity_check').fetchall()!=[('ok',)]: raise ValueError('Backup integrity failure')
        os.link(tmp,destination)
    finally: os.unlink(tmp)

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('action',choices=['issue','revoke','backup']); p.add_argument('first'); p.add_argument('second'); a=p.parse_args()
    if a.action=='backup': backup(a.first,a.second)
    else:
        token=update(a.first,a.second,a.action=='issue')
        if token: print(token)

"""Local administrator-managed bearer credentials and bounded rate limits."""
import hashlib
import hmac
import json
import secrets
import time
from pathlib import Path
from common.crypto import is_valid_address

class Security:
    def __init__(self, path):
        self.path = Path(path)
        self.windows = {}
        self.load()
    def load(self):
        records = json.loads(self.path.read_text())
        if not isinstance(records, dict):
            raise ValueError('Empty credential registry')
        for key, address in records.items():
            if len(key)!=64 or any(c not in '0123456789abcdef' for c in key) or not is_valid_address(address):
                raise ValueError('Invalid credential registry')
        return records
    def authenticate(self, headers):
        values = headers.get_all('Authorization', [])
        if len(values)!=1 or not values[0].startswith('Bearer '): return None
        token = values[0][7:]
        if len(token)!=64: return None
        key = hashlib.sha256(token.encode()).hexdigest()
        for stored, address in self.load().items():
            if hmac.compare_digest(stored,key): return address
        return None
    def allow(self, address, route):
        now = int(time.monotonic()//60)
        self.windows = {k:v for k,v in self.windows.items() if v[0]==now}
        key = (address,route)
        count = self.windows.get(key,(now,0))[1]
        if count >= (12 if route.endswith('jobs') else 30): return False
        self.windows[key]=(now,count+1)
        return True

def strict_json(raw):
    def pairs(items):
        result={}
        for k,v in items:
            if k in result: raise ValueError('Duplicate JSON key')
            result[k]=v
        return result
    def invalid(value): raise ValueError('Nonfinite JSON')
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)

import json
from urllib.request import Request, urlopen
from urllib.parse import urlencode, urlsplit
from urllib.error import HTTPError, URLError

class NodeClient:
    def __init__(self, base):
        url = urlsplit(base)
        if url.scheme not in ('http', 'https') or not url.hostname or url.username or url.password or url.query or url.fragment or url.path not in ('', '/'):
            raise ValueError('Enter a node URL such as http://127.0.0.1:8000')
        self.base = base.rstrip('/')

    def request(self, path, data=None):
        body = None if data is None else json.dumps(data).encode('utf-8')
        req = Request(self.base + path, data=body, headers={'Content-Type': 'application/json'})
        try:
            with urlopen(req, timeout=3) as response:
                return json.load(response)
        except HTTPError as exc:
            raise ValueError(f'Node rejected request (HTTP {exc.code})') from exc
        except (URLError, OSError, ValueError) as exc:
            message = 'Node unavailable or invalid response'
            if data is not None:
                message += '; submission outcome unknown, refresh history before retrying'
            raise ConnectionError(message) from exc

    def info(self):
        return self.request('/info')

    def wallet(self, address):
        return self.request('/wallet?' + urlencode({'address': address}))

    def utxos(self, address):
        return self.request('/utxos?' + urlencode({'address': address}))

    def submit(self, transaction):
        return self.request('/transactions', transaction)

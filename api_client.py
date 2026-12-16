"""Independent HTTP client; no blockchain or node imports."""
import argparse
import json
from urllib.request import urlopen, Request
from urllib.parse import urlencode
from urllib.error import HTTPError


def request(base, path, data=None):
    body = None if data is None else json.dumps(data).encode('utf-8')
    req = Request(base.rstrip('/') + path, data=body,
                  headers={'Content-Type': 'application/json'} if body is not None else {})
    with urlopen(req, timeout=15) as response:
        return json.load(response)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('endpoint', choices=['info','balance','utxos','mempool','blocks','transactions'])
    p.add_argument('value', nargs='?')
    p.add_argument('--url', default='http://127.0.0.1:8000')
    args = p.parse_args()
    path = '/' + args.endpoint
    data = None
    if args.endpoint in ('balance','utxos','blocks','transactions') and not args.value:
        p.error('This endpoint requires a value')
    if args.endpoint in ('balance','utxos'):
        path += '?' + urlencode({'address': args.value})
    elif args.endpoint == 'blocks':
        path += '/' + str(int(args.value))
    elif args.endpoint == 'transactions':
        with open(args.value) as f:
            data = json.load(f)
    try:
        print(json.dumps(request(args.url, path, data), indent=2))
    except HTTPError as exc:
        print(exc.code, exc.read().decode())
        raise SystemExit(1)


if __name__ == '__main__':
    main()

"""Independent, single-core HTTP mining client."""
import argparse
import os
import hashlib
import json
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from common.crypto import is_valid_address
from common.difficulty import bits_to_target


def request(base, path, data=None):
    body = None if data is None else json.dumps(data).encode('utf-8')
    req = Request(base.rstrip('/') + path, data=body,
                  headers={'Content-Type': 'application/json'})
    token = os.environ.get('ECOIN_MINER_TOKEN')
    if token and path.startswith('/mining/'):
        url = urlsplit(base)
        if url.scheme != 'https' and url.hostname not in ('127.0.0.1','localhost','::1'):
            raise ValueError('Miner token requires HTTPS')
        req.add_unredirected_header('Authorization', 'Bearer '+token)
    with urlopen(req, timeout=5) as response:
        return json.load(response)


def solve(job, deadline, current=lambda: True, batch=4096):
    header = bytes.fromhex(job['header'])
    target = int(job['target'], 16)
    if len(header) != 80 or target != bits_to_target(int.from_bytes(header[72:76], 'little')):
        raise ValueError('Invalid mining header or target')
    prefix = header[:76]
    started = time.monotonic()
    attempts = 0
    for nonce in range(2**32):
        if nonce % batch == 0 and (time.monotonic() >= deadline or not current()):
            break
        raw = prefix + nonce.to_bytes(4, 'little')
        digest = hashlib.sha256(hashlib.sha256(raw).digest()).digest()
        attempts += 1
        if int.from_bytes(digest, 'little') <= target:
            if time.monotonic() < deadline:
                return nonce, digest[::-1].hex(), attempts, time.monotonic()-started
            break
    return None, None, attempts, time.monotonic()-started


def mine_once(base, address):
    started = time.monotonic()
    job = request(base, '/mining/jobs', {'address': address})
    if job['reward_address'] != address:
        raise ValueError('Unexpected reward address')
    deadline = started + job['expires_in']
    next_poll = time.monotonic() + 1
    def current():
        nonlocal next_poll
        if time.monotonic() < next_poll:
            return True
        next_poll = time.monotonic() + 1
        info = request(base, '/info')
        return info['tip'] == bytes.fromhex(job['header'])[4:36][::-1].hex()
    nonce, digest, attempts, elapsed = solve(job, deadline, current)
    print(f"Job {job['job_id']} height {job['height']}: {attempts} hashes, {attempts/max(elapsed, 1e-9):.0f} H/s", flush=True)
    if nonce is None:
        print('Job expired, stale or exhausted; requesting fresh work.', flush=True)
        return False
    print(f'Nonce {nonce}, hash {digest}', flush=True)
    try:
        result = request(base, '/mining/submit', {'job_id': job['job_id'], 'nonce': nonce})
    except HTTPError as exc:
        if exc.code == 409:
            print('Stale or expired job rejected.', flush=True)
            return False
        raise
    except (URLError, OSError):
        print('Submission outcome unknown; check node before retrying.', flush=True)
        raise
    if result.get('status') != 'accepted' or result.get('hash') != digest:
        raise ValueError('Unexpected submission response')
    print(f"Accepted block {result['height']}", flush=True)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--node', default='http://127.0.0.1:8000')
    parser.add_argument('--address', required=True)
    parser.add_argument('--blocks', type=int, default=0, help='Stop after N accepted blocks; 0 means continuous')
    args = parser.parse_args()
    url = urlsplit(args.node)
    if url.scheme not in ('http', 'https') or not url.hostname or url.username or url.password or url.path not in ('', '/') or url.query or url.fragment:
        parser.error('Expected HTTP(S) node base URL')
    if not is_valid_address(args.address) or args.blocks < 0:
        parser.error('Invalid reward address or block count')
    accepted = 0
    try:
        while not args.blocks or accepted < args.blocks:
            try:
                accepted += int(mine_once(args.node, args.address))
            except HTTPError as exc:
                if exc.code < 500:
                    parser.exit(1, f'Node rejected request: HTTP {exc.code}\n')
                print(f'Node error: {exc}; retrying in 3 seconds', flush=True)
                time.sleep(3)
            except (URLError, OSError) as exc:
                print(f'Connection error: {exc}; retrying in 3 seconds', flush=True)
                time.sleep(3)
            except (ValueError, KeyError, TypeError) as exc:
                parser.exit(1, f'Invalid node response: {exc}\n')
    except KeyboardInterrupt:
        print('\nMining stopped.')


if __name__ == '__main__':
    main()

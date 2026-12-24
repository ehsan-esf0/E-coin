"""Bounded, in-memory mining jobs; called by the sequential HTTP server."""
import secrets
import time
from collections import OrderedDict
from copy import deepcopy
from common.config import MAX_NONCE
from common.difficulty import bits_to_target

class MiningManager:
    def __init__(self, chain, ttl=3600, capacity=128):
        if not 1 <= ttl <= 86400: raise ValueError("Job TTL must be 1..86400 seconds")
        self.chain = chain
        self.ttl = ttl
        self.capacity = capacity
        self.jobs = OrderedDict()

    def prune(self):
        now = time.monotonic()
        for key, (block, deadline) in list(self.jobs.items()):
            if deadline <= now or block.header.previous_hash != self.chain.get_latest_block().hash:
                del self.jobs[key]

    def create(self, address):
        self.prune()
        block = self.chain.create_candidate_block(address)
        job_id = secrets.token_hex(16)
        while len(self.jobs) >= self.capacity:
            self.jobs.popitem(last=False)
        self.jobs[job_id] = (block, time.monotonic() + self.ttl)
        return dict(job_id=job_id, height=len(self.chain.chain),
                    header=block.header.serialize().hex(),
                    target=f'{bits_to_target(block.header.bits):064x}',
                    reward_address=address, reward=block.transactions[0].amount,
                    expires_in=self.ttl)

    def submit(self, job_id, nonce, owner=None):
        if not isinstance(job_id, str) or type(nonce) is not int or not 0 <= nonce <= MAX_NONCE:
            raise ValueError('Invalid job ID or nonce')
        self.prune()
        if job_id not in self.jobs:
            raise LookupError('Unknown, expired or stale job')
        if owner is not None and self.jobs[job_id][0].transactions[0].recipient != owner:
            raise LookupError("Unknown, expired or stale job")
        block = deepcopy(self.jobs[job_id][0])
        block.header.nonce = nonce
        block.hash = block.calculate_hash()
        if int(block.hash, 16) > bits_to_target(block.header.bits):
            raise ValueError('Invalid proof of work')
        if not self.chain.add_block(block):
            raise ValueError('Block rejected')
        self.jobs.clear()
        return dict(status='accepted', hash=block.hash, height=len(self.chain.chain)-1)

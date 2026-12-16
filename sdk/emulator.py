"""Cooperative functional FPGA emulator; bounded work per tick."""
import hashlib
import struct
from enum import IntEnum
from .protocol import Command as C, Job, encode, StreamDecoder

class State(IntEnum):
    EMPTY=0; READY=1; RUNNING=2; FOUND=3; EXHAUSTED=4; STOPPED=5

ZERO = bytes(16)

def digest(job, nonce):
    return hashlib.sha256(hashlib.sha256(job.prefix + nonce.to_bytes(4,'little')).digest()).digest()

class Emulator:
    def __init__(self):
        self.decoder=StreamDecoder(); self.reset()
    def reset(self):
        self.job=None; self.state=State.EMPTY; self.attempts=0
    def command(self,c,p):
        jid=p[:16] if c in (C.LOAD_JOB,C.START,C.STOP) else ZERO
        def error(n): return encode(C.ERROR,bytes([c,n])+jid)
        def ack(): return encode(C.ACK,bytes([c])+jid)
        if c==C.RESET: self.reset(); return ack()
        if c==C.GET_STATUS:
            return encode(C.STATUS,(self.job.job_id if self.job else ZERO)+struct.pack('<BQ',self.state,self.attempts))
        if c==C.LOAD_JOB:
            if self.state==State.RUNNING: return error(1)
            try: job=Job.from_payload(p)
            except ValueError: return error(3)
            self.job=job; self.state=State.READY; self.attempts=0; return ack()
        if c not in (C.START,C.STOP): return b''
        if not self.job: return error(1)
        if jid!=self.job.job_id: return error(2)
        if c==C.START:
            if self.state!=State.READY: return error(1)
            self.state=State.RUNNING; self.attempts=0
        elif self.state in (State.READY,State.RUNNING): self.state=State.STOPPED
        return ack()
    def feed(self,data):
        return b''.join(self.command(c,p) for c,p in self.decoder.feed(data))
    def tick(self,budget=4096):
        if self.state!=State.RUNNING: return b''
        j=self.job
        for _ in range(budget):
            n=j.first+self.attempts; self.attempts+=1
            if int.from_bytes(digest(j,n),'little')<=j.target:
                self.state=State.FOUND; return encode(C.RESULT,j.job_id+struct.pack('<BI',1,n))
            if n==j.last:
                self.state=State.EXHAUSTED; return encode(C.RESULT,j.job_id+struct.pack('<BI',2,0))
        return b''

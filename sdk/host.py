from sdk.post_synthesis import PostSynthesisTransport
from sdk.simulation import SimulationTransport
"""HTTP-to-UART mining host. Run python -m sdk.host --help."""
import argparse
import struct
import time
import sys
from collections import deque
from urllib.error import HTTPError
from miner.network_miner import request
from common.crypto import is_valid_address
from .protocol import Command as C, Job, StreamDecoder, encode
from .emulator import digest, ZERO
from .transport import EmulatedTransport, SerialTransport

class Host:
    def __init__(self,transport):
        self.transport=transport; self.decoder=StreamDecoder(); self.frames=deque(); self.results=deque(); self.last_byte=None
    def receive(self):
        now=time.monotonic()
        if self.last_byte is not None and now-self.last_byte>=getattr(self.transport,"interbyte_timeout",.1): self.decoder.reset()
        data=self.transport.read()
        if data:
            self.last_byte=time.monotonic(); self.frames.extend(self.decoder.feed(data))
        return self.frames.popleft() if self.frames else None
    def command(self,c,p=b''):
        jid=p[:16] if p else ZERO
        self.transport.write(encode(c,p)); deadline=time.monotonic()+getattr(self.transport,"command_timeout",1)
        while time.monotonic()<deadline:
            frame=self.receive()
            if frame is None: continue
            k,v=frame
            if k==C.RESULT: self.results.append(v); continue
            if k==C.ERROR and v[0]==c and v[2:]==jid: raise RuntimeError(f'FPGA error {v[1]}')
            if c==C.GET_STATUS and k==C.STATUS: return v
            if k==C.ACK and v==bytes([c])+jid: return v
        raise TimeoutError(f'No response to {c.name}')
    def reset(self):
        self.command(C.RESET); self.results.clear()
    def mine(self,job,deadline,current):
        self.results.clear()
        try:
            self.command(C.LOAD_JOB,job.payload()); self.command(C.START,job.job_id)
            next_poll=0
            while time.monotonic()<deadline:
                now=time.monotonic()
                if now>=next_poll:
                    if not current():
                        print("Blockchain changed. Requesting new job.", flush=True)
                        return None
                    print(f"Mining... {deadline-now:.1f}s remaining", flush=True)
                    next_poll=now+1
                frame=self.receive()
                if frame and frame[0]==C.RESULT: self.results.append(frame[1])
                while self.results:
                    p=self.results.popleft()
                    if p[:16]!=job.job_id: continue
                    outcome,n=struct.unpack('<BI',p[16:])
                    if outcome==2 and n==0: return None
                    if outcome!=1 or not job.first<=n<=job.last or int.from_bytes(digest(job,n),'little')>job.target:
                        raise ValueError('Invalid FPGA result')
                    if time.monotonic()<deadline and current() and time.monotonic()<deadline: return n
                    return None
            return None
        finally:
            # RESET is safe even if LOAD or START acknowledgement was lost.
            active_error = sys.exc_info()[0] is not None
            try:
                self.reset()
            except (TimeoutError, OSError, RuntimeError) as e:
                if not active_error:
                    raise
                print(f"Reset warning: {e}", flush=True)
    def mine_once(self,base,address):
        started=time.monotonic(); data=request(base,'/mining/jobs',{'address':address})
        if data['reward_address']!=address: raise ValueError('Reward address mismatch')
        job=Job.from_http(data); deadline=started+data['expires_in']
        current=lambda: request(base,'/info')['tip']==job.prefix[4:36][::-1].hex()
        n=self.mine(job,deadline,current)
        if n is None or time.monotonic()>=deadline: return False
        try: result=request(base,'/mining/submit',{'job_id':data['job_id'],'nonce':n})
        except HTTPError as e:
            if e.code==409: return False
            raise
        if result.get('status')!='accepted' or result.get('hash')!=digest(job,n)[::-1].hex(): raise ValueError('Unexpected submission response')
        print(f"Accepted block {result['height']}: nonce {n}",flush=True); return True

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--node',default='http://127.0.0.1:8000'); p.add_argument('--address',required=True); p.add_argument('--blocks',type=int,default=0)
    g=p.add_mutually_exclusive_group(required=True); g.add_argument('--emulate',action='store_true'); g.add_argument('--port'); g.add_argument('--simulate',nargs='+',metavar='HDL'); g.add_argument('--post-synthesis',metavar='NETLIST'); p.add_argument('--sim-timeout',type=float,default=120); p.add_argument('--clock-mhz',type=float,default=10)
    a=p.parse_args()
    if not is_valid_address(a.address) or a.blocks<0: p.error('Invalid address or block count')
    t=EmulatedTransport() if a.emulate else SimulationTransport(a.simulate,a.clock_mhz,a.sim_timeout) if a.simulate else PostSynthesisTransport(a.post_synthesis,a.sim_timeout,a.clock_mhz) if a.post_synthesis else SerialTransport(a.port); h=Host(t)
    try:
        h.reset(); count=0
        while not a.blocks or count<a.blocks:
            ok=h.mine_once(a.node,a.address); count+=int(ok)
            if not ok: time.sleep(.2)
    except KeyboardInterrupt:
        print("\nMining stopped by user.", flush=True)
    finally:
        try:
            h.reset()
        except (TimeoutError, OSError, RuntimeError) as e:
            print(f"Shutdown warning: {e}", flush=True)
        finally:
            t.close()
if __name__=='__main__': main()

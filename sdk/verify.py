from sdk.post_synthesis import PostSynthesisTransport
from sdk.simulation import SimulationTransport
import argparse,json,time,struct
from pathlib import Path
from .host import Host
from .protocol import Job,Command as C
from .transport import SerialTransport,EmulatedTransport

def verify(h):
    j=Job.from_payload(bytes.fromhex(json.loads(Path(__file__).with_name('test_vectors.json').read_text())['job_payload']))
    h.reset()
    if h.mine(j,time.monotonic()+getattr(h.transport,"command_timeout",5),lambda:True)!=37557: raise AssertionError('Genesis search failed')
    h.command(C.LOAD_JOB,j.payload()); h.command(C.STOP,j.job_id)
    if h.command(C.GET_STATUS)!=j.job_id+struct.pack('<BQ',5,0): raise AssertionError('STOP status mismatch')
    h.reset(); print('Basic hardware checks passed')
def main():
    p=argparse.ArgumentParser(); g=p.add_mutually_exclusive_group(required=True); g.add_argument('--port'); g.add_argument('--simulate',nargs='+',metavar='HDL'); g.add_argument('--post-synthesis',metavar='NETLIST'); p.add_argument('--sim-timeout',type=float,default=120); p.add_argument('--clock-mhz',type=float,default=10); g.add_argument('--emulate',action='store_true'); a=p.parse_args(); t=EmulatedTransport() if a.emulate else SimulationTransport(a.simulate,a.clock_mhz,a.sim_timeout) if a.simulate else PostSynthesisTransport(a.post_synthesis,a.sim_timeout,a.clock_mhz) if a.post_synthesis else SerialTransport(a.port)
    try: verify(Host(t))
    finally: t.close()
if __name__=='__main__': main()

from sdk.simulation import SimulationTransport
import argparse,json,hashlib
from pathlib import Path
from .store import Store
from .benchmark import run,verify_range
from sdk.transport import EmulatedTransport,SerialTransport

def main():
    p=argparse.ArgumentParser(description='Instructor-only competition administration'); p.add_argument('--db',default='competition.db'); sub=p.add_subparsers(dest='cmd',required=True)
    r=sub.add_parser('register'); r.add_argument('name'); r.add_argument('address')
    r=sub.add_parser('rank'); r.add_argument('profile'); m=r.add_mutually_exclusive_group(); m.add_argument('--demo',action='store_true'); m.add_argument('--simulation',action='store_true')
    r=sub.add_parser('bench'); r.add_argument('student'); r.add_argument('profile'); r.add_argument('--count',type=int,default=100000); r.add_argument('--area',type=int,required=True); r.add_argument('--report',type=Path); r.add_argument('--supervised',action='store_true'); g=r.add_mutually_exclusive_group(required=True); g.add_argument('--emulate',action='store_true'); g.add_argument('--port'); g.add_argument('--simulate',nargs='+',metavar='HDL')
    a=p.parse_args(); s=Store(a.db)
    try:
        if a.cmd=='register': print(s.register(a.name,a.address))
        elif a.cmd=='rank': print(json.dumps(s.rankings(a.profile,'simulation' if a.simulation else 'demo' if a.demo else 'supervised'),indent=2))
        else:
            if not 1<=a.count<=1000000: p.error('Count must be 1..1000000')
            if a.port and (not a.supervised or not a.report): p.error('Physical runs require instructor supervision and report')
            if (a.emulate or a.simulate) and a.supervised: p.error('Emulator cannot be ranked as hardware')
            if a.simulate and not a.report: p.error('Simulation requires instructor-reviewed synthesis report')
            if a.area<=0: p.error('Area must be positive')
            evidence=hashlib.sha256(a.report.read_bytes()).hexdigest() if a.report else 'emulator demo'
            t=EmulatedTransport() if a.emulate else SimulationTransport(a.simulate) if a.simulate else SerialTransport(a.port)
            try: job,ns=run(t,a.count)
            finally: t.close()
            if not verify_range(job): raise ValueError('Reference workload did not exhaust')
            s.record(a.student,a.profile,job,ns,a.area,evidence,'simulation' if a.simulate else 'demo' if a.emulate else 'supervised')
            print(json.dumps(dict(attempts=a.count,elapsed_seconds=ns/1e9,score=256*a.count*1e9/(ns*a.area))))
    finally: s.close()
if __name__=='__main__': main()

"""Local Icarus UART simulation; run only trusted HDL as an unprivileged user."""
import os, select, subprocess, tempfile, shutil
from pathlib import Path
from .clock import bridge_source

class SimulationTransport:
    command_timeout = 15
    interbyte_timeout = 15
    def __init__(self, sources, clock_mhz=10, timeout=15):
        self.command_timeout = self.interbyte_timeout = timeout
        if not shutil.which('iverilog') or not shutil.which('vvp'):
            raise RuntimeError('Install iverilog and vvp first')
        self.tmp = tempfile.TemporaryDirectory()
        self.proc = None
        self.pending = bytearray()
        self.poll_pending = False
        try:
            out = Path(self.tmp.name)/'miner.vvp'
            subprocess.run(['iverilog','-g2012','-s','ecoin_bridge','-o',str(out),str(bridge_source(Path(__file__).with_name('bridge.v'), Path(self.tmp.name)/'bridge.v', clock_mhz)), *map(str,sources)],check=True,timeout=60)
            self.proc = subprocess.Popen(['vvp',str(out)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0,start_new_session=True)
        except BaseException:
            self.close(); raise
    def write(self,data):
        # One command per line, bytes encoded as hexadecimal integers.
        self.proc.stdin.write((' '.join(f'{b:02x}' for b in data)+'\n').encode())
    def read(self):
        if self.proc.poll() is not None: raise OSError('Simulator exited')
        if select.select([self.proc.stdout],[],[],.001)[0]:
            chunk=os.read(self.proc.stdout.fileno(),4096)
            if not chunk: raise OSError('Simulator closed output')
            self.pending.extend(chunk)
        result=bytearray()
        while b'\n' in self.pending:
            line,_,rest=self.pending.partition(b'\n'); self.pending=bytearray(rest)
            if line.startswith(b'RX '): result.extend(bytes.fromhex(line[3:].decode()))
            elif line == b'READY': self.poll_pending=False
        if not self.poll_pending:
            self.proc.stdin.write(b'100\n'); self.poll_pending=True
        return bytes(result)
    def close(self):
        if self.proc is not None:
            self.proc.kill(); self.proc.wait(); self.proc.stdin.close(); self.proc.stdout.close()
        self.tmp.cleanup()

"""Persistent XSim UART transport using atomic file mailboxes."""
import os
import shutil
import subprocess
import tempfile
import time
from collections import deque
from pathlib import Path
from .clock import bridge_source


class PostSynthesisTransport:
    def __init__(self, netlist, timeout=120, clock_mhz=10):
        self.command_timeout = self.interbyte_timeout = timeout
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.proc = None
        self.log = None
        self.offset = 0
        self.partial = b''
        self.queue = deque()
        self.busy = False
        self.started = 0
        self.seq = 0
        try:
            for name in ('xvlog', 'xelab', 'xsim'):
                if not shutil.which(name):
                    raise RuntimeError(f'{name} not found; source Vivado settings64.sh')
            sdk = Path(__file__).resolve().parent
            netlist = Path(netlist).resolve(strict=True)
            glbl = Path(os.environ['XILINX_VIVADO']) / 'data/verilog/src/glbl.v'
            self.log = open(self.root / 'sim.log', 'w+b')
            bridge = bridge_source(sdk / 'bridge_xsim.v', self.root / 'bridge.v', clock_mhz)
            self._run(['xvlog', str(netlist), str(bridge), str(glbl)])
            self._run(['xelab', 'ecoin_bridge', 'glbl', '-L', 'unisims_ver', '-L', 'unimacro_ver', '-L', 'secureip', '-s', 'miner_sim'])
            self.proc = subprocess.Popen(['xsim', 'miner_sim', '-tclbatch', str(sdk / 'xsim_bridge.tcl')], cwd=self.root, stdout=self.log, stderr=subprocess.STDOUT)
            deadline = time.monotonic() + timeout
            while not (self.root / 'ready.txt').exists():
                self._check()
                if time.monotonic() > deadline:
                    raise TimeoutError('XSim startup timed out')
                time.sleep(.02)
        except BaseException:
            self.close()
            raise

    def _run(self, args):
        result = subprocess.run(args, cwd=self.root, stdout=self.log, stderr=subprocess.STDOUT, timeout=300)
        if result.returncode:
            raise RuntimeError(f'{args[0]} failed: {self._tail()}')

    def _tail(self):
        return (self.root / 'sim.log').read_text(errors='replace')[-5000:]

    def _check(self):
        if self.proc.poll() is not None:
            raise RuntimeError(f'XSim exited: {self._tail()}')

    def _submit(self, data):
        (self.root / 'done.txt').unlink(missing_ok=True)
        temp = self.root / 'request.tmp'
        self.seq += 1
        temp.write_text(str(self.seq) + '\n' + ' '.join(f'{b:02x}' for b in data) + '\n')
        temp.replace(self.root / 'request.txt')
        self.busy = True
        self.started = time.monotonic()

    def write(self, data):
        if len(data) > 256:
            raise ValueError('UART request exceeds 256 bytes')
        self.queue.append(bytes(data))
        if not self.busy:
            self._submit(self.queue.popleft())

    def read(self):
        self._check()
        if self.busy and (self.root / 'done.txt').exists():
            if (self.root / 'done.txt').read_text().strip() != str(self.seq):
                raise RuntimeError('XSim acknowledgement sequence mismatch')
            self.busy = False
        elif self.busy and time.monotonic() - self.started > self.command_timeout:
            raise TimeoutError(f'XSim slot timed out: {self._tail()}')
        result = bytearray()
        path = self.root / 'response.txt'
        if path.exists():
            with path.open('rb') as f:
                f.seek(self.offset)
                self.partial += f.read()
                self.offset = f.tell()
            while b'\n' in self.partial:
                line, self.partial = self.partial.split(b'\n', 1)
                result.extend(bytes.fromhex(line.decode()))
        if not self.busy:
            self._submit(self.queue.popleft() if self.queue else b'')
        if not result:
            time.sleep(.01)
        return bytes(result)

    def close(self):
        if self.proc is not None:
            (self.root / 'stop.txt').touch()
            try:
                self.proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        if self.log is not None:
            self.log.close()
        self.tmp.cleanup()

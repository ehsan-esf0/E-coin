import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from sdk.clock import bridge_source
from sdk.post_synthesis import PostSynthesisTransport
from collections import deque

class BridgeTests(unittest.TestCase):
    def test_clock(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/'bridge.v'
            for name in ('bridge.v','bridge_xsim.v'):
                bridge_source(Path('sdk')/name,out,100)
                self.assertIn('always #5.0',out.read_text())
                self.assertIn('BIT=8700',out.read_text())
            with self.assertRaises(ValueError):
                bridge_source('sdk/bridge.v',out,0)

    def test_sequence(self):
        with tempfile.TemporaryDirectory() as d:
            t = PostSynthesisTransport.__new__(PostSynthesisTransport)
            t.root=Path(d); t.seq=0; t.busy=False; t.queue=deque()
            t._submit(b'\xa5\x5a')
            self.assertEqual((t.root/'request.txt').read_text(),'1\na5 5a\n')
            t._submit(b'')
            self.assertEqual((t.root/'request.txt').read_text(),'2\n\n')

    @unittest.skipUnless(shutil.which('tclsh'),'Tcl unavailable')
    def test_tcl_handshake(self):
        script=Path('sdk/xsim_bridge.tcl').resolve()
        for valid in (True,False):
            with tempfile.TemporaryDirectory() as d:
                root=Path(d); (root/'request.txt').write_text('1\na5\n')
                harness='''proc run {amount unit} {
 if {$amount == 3000 && $unit eq "ns"} {return}
 if {$amount != 25 || $unit ne "ms"} {error "wrong slot"}
 set f [open ack.txt w]; puts $f ACK_VALUE; close $f
 set f [open stop.txt w]; close $f
}
proc quit {} {exit 0}
source {SCRIPT}
'''.replace('ACK_VALUE','1' if valid else '9').replace('SCRIPT',str(script))
                (root/'harness.tcl').write_text(harness)
                result=subprocess.run(['tclsh','harness.tcl'],cwd=root,capture_output=True,timeout=5)
                self.assertEqual(result.returncode==0,valid)
                if valid:
                    self.assertEqual((root/'done.txt').read_text().strip(),'1')
                    self.assertFalse((root/'request.txt').exists())
                else:
                    self.assertFalse((root/'done.txt').exists())

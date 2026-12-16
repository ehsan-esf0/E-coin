import unittest
import hashlib
from sdk.protocol import *
from node.blockchain import Blockchain
from common.config import GENESIS_NONCE, GENESIS_HASH

class ProtocolTests(unittest.TestCase):
    def job(self):
        header=Blockchain().chain[0].header.serialize()
        return Job(bytes(range(16)),header[:76],bits_to_target(int.from_bytes(header[72:76],'little')),0,0xffffffff)
    def test_crc(self):
        self.assertEqual(crc16(b'123456789'),0x29b1)
    def test_job(self):
        job=self.job()
        frame=encode(Command.LOAD_JOB,job.payload())
        self.assertEqual(len(frame),139)
        self.assertEqual(Job.from_payload(decode(frame)[1]),job)
        raw=job.prefix+GENESIS_NONCE.to_bytes(4,'little')
        digest=hashlib.sha256(hashlib.sha256(raw).digest()).digest()
        self.assertEqual(digest[::-1].hex(),GENESIS_HASH)
        self.assertLessEqual(int.from_bytes(digest,'little'),job.target)
    def test_stream(self):
        frame=encode(Command.LOAD_JOB,self.job().payload())
        parser=StreamDecoder(); out=[]
        for b in b'noise'+frame+encode(Command.RESET):
            out.extend(parser.feed(bytes([b])))
        self.assertEqual(out,[decode(frame),(Command.RESET,b'')])
    def test_corruption(self):
        frame=bytearray(encode(Command.RESET)); frame[-1]^=1
        with self.assertRaises(ValueError): decode(frame)
        self.assertEqual(StreamDecoder().feed(frame+encode(Command.GET_STATUS)),[(Command.GET_STATUS,b'')])
    def test_invalid(self):
        with self.assertRaises(ValueError): encode(Command.START,b'')
        j=self.job()
        with self.assertRaises(ValueError): Job(j.job_id,j.prefix,j.target,2,1).payload()
        with self.assertRaises(ValueError): Job(j.job_id,j.prefix,1).payload()
    def test_http_conversion(self):
        j=self.job()
        self.assertEqual(Job.from_http(dict(job_id=j.job_id.hex(),header=(j.prefix+b'\0'*4).hex(),target=f'{j.target:064x}')),j)
    def test_all_commands(self):
        for cmd,n in LENGTHS.items():
            p=bytes(n)
            self.assertEqual(decode(encode(cmd,p)),(Command(cmd),p))
    def test_timeout_reset(self):
        p=StreamDecoder(); p.feed(encode(Command.LOAD_JOB,self.job().payload())[:20]); p.reset()
        self.assertEqual(p.feed(encode(Command.RESET)),[(Command.RESET,b'')])

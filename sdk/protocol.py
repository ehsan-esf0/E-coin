"""E-Coin UART v1 wire codec; no serial device dependency."""
import binascii
import struct
from enum import IntEnum
from dataclasses import dataclass
from common.difficulty import bits_to_target

SOF = b'\xa5\x5a'
MAX_PAYLOAD = 132
class Command(IntEnum):
    LOAD_JOB = 1
    START = 2
    STOP = 3
    GET_STATUS = 4
    RESET = 5
    ACK = 0x80
    RESULT = 0x81
    STATUS = 0x82
    ERROR = 0xff

# Payload lengths, including the 16-byte job ID where applicable.
LENGTHS = {1:132, 2:16, 3:16, 4:0, 5:0, 0x80:17, 0x81:21, 0x82:25, 0xff:18}

def crc16(data):
    return binascii.crc_hqx(data, 0xffff)

def encode(command, payload=b''):
    if command not in LENGTHS or len(payload) != LENGTHS[command]:
        raise ValueError('Invalid command or payload length')
    body = struct.pack('<BH', command, len(payload)) + payload
    return SOF + body + struct.pack('<H', crc16(body))

def decode(frame):
    if len(frame) < 7 or frame[:2] != SOF:
        raise ValueError('Invalid frame')
    cmd, length = struct.unpack_from('<BH', frame, 2)
    if LENGTHS.get(cmd) != length or len(frame) != length + 7:
        raise ValueError('Invalid length or command')
    if crc16(frame[2:-2]) != int.from_bytes(frame[-2:], 'little'):
        raise ValueError('CRC mismatch')
    return Command(cmd), frame[5:-2]

class StreamDecoder:
    """Feed arbitrary chunks. Call reset after an inter-byte timeout."""
    def __init__(self):
        self.buffer = bytearray()
    def reset(self):
        self.buffer.clear()
    def feed(self, data):
        self.buffer.extend(data)
        frames = []
        while True:
            pos = self.buffer.find(SOF)
            if pos < 0:
                self.buffer[:] = self.buffer[-1:] if self.buffer.endswith(SOF[:1]) else b''
                break
            del self.buffer[:pos]
            if len(self.buffer) < 5:
                break
            cmd, n = struct.unpack_from('<BH', self.buffer, 2)
            if LENGTHS.get(cmd) != n:
                del self.buffer[0]
                continue
            if len(self.buffer) < n+7:
                break
            try:
                frames.append(decode(bytes(self.buffer[:n+7])))
            except ValueError:
                del self.buffer[0]
            else:
                del self.buffer[:n+7]
        return frames

@dataclass(frozen=True)
class Job:
    job_id: bytes
    prefix: bytes
    target: int
    first: int = 0
    last: int = 0xffffffff
    def payload(self):
        if len(self.job_id)!=16 or len(self.prefix)!=76 or not 0 <= self.first <= self.last <= 0xffffffff:
            raise ValueError('Invalid job fields')
        if self.target != bits_to_target(int.from_bytes(self.prefix[72:76], 'little')):
            raise ValueError('Target does not match bits')
        return self.job_id + self.prefix + self.target.to_bytes(32,'big') + struct.pack('<II', self.first,self.last)
    @classmethod
    def from_http(cls, data, first=0, last=0xffffffff):
        header = bytes.fromhex(data['header'])
        if len(header)!=80:
            raise ValueError('Invalid header size')
        job = cls(bytes.fromhex(data['job_id']), header[:76], int(data['target'],16), first,last)
        job.payload()
        return job
    @classmethod
    def from_payload(cls, data):
        if len(data)!=132:
            raise ValueError('Invalid job length')
        job = cls(data[:16],data[16:92],int.from_bytes(data[92:124],'big'),*struct.unpack_from('<II',data,124))
        job.payload()
        return job

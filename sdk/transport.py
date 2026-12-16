"""Byte transports: real serial or cooperative in-process emulator."""
import time
from .emulator import Emulator
class EmulatedTransport:
    def __init__(self): self.device=Emulator(); self.pending=bytearray()
    def write(self,data): self.pending.extend(self.device.feed(data))
    def read(self):
        if not self.pending: self.pending.extend(self.device.tick())
        return self.pending.pop(0).to_bytes(1,'little') if self.pending else b''
    def close(self): self.device.reset()
class SerialTransport:
    def __init__(self,port):
        import serial
        self.serial=serial.Serial(port,115200,bytesize=8,parity='N',stopbits=1,timeout=.02,write_timeout=1,xonxoff=False,rtscts=False,dsrdtr=False)
        self.serial.reset_input_buffer()
    def write(self,data):
        if self.serial.write(data)!=len(data): raise OSError('Short serial write')
    def read(self): return self.serial.read(min(4096,max(1,self.serial.in_waiting)))
    def close(self): self.serial.close()

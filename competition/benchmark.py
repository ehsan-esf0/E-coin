"""Instructor-side benchmark. Never expose this runner to student HTTP clients."""
import secrets
import struct
import time
from sdk.protocol import Job, Command as C
from sdk.emulator import digest, State
from sdk.host import Host
from common.difficulty import bits_to_target

BITS = 0x01010000  # target = 1; practically all ranges exhaust

def challenge(count):
    if type(count) is not int or not 1 <= count <= 2**32:
        raise ValueError('Invalid workload')
    prefix = secrets.token_bytes(72) + BITS.to_bytes(4, 'little')
    first = secrets.randbelow(2**32-count+1)
    return Job(secrets.token_bytes(16), prefix, bits_to_target(BITS), first, first+count-1)

def run(transport, count, timeout=120):
    """Measure host-observed START-to-RESULT time, including UART overhead."""
    job = challenge(count)
    host = Host(transport)
    host.reset()
    try:
        host.command(C.LOAD_JOB, job.payload())
        start = time.monotonic_ns()
        host.command(C.START, job.job_id)
        while (time.monotonic_ns()-start)/1e9 < timeout:
            if host.results:
                payload = host.results.popleft()
            else:
                frame = host.receive()
                if not frame or frame[0] != C.RESULT:
                    continue
                payload = frame[1]
            end = time.monotonic_ns()
            if payload[:16] != job.job_id:
                raise ValueError('Wrong benchmark job')
            outcome, nonce = struct.unpack('<BI', payload[16:])
            if outcome != 2 or nonce != 0:
                raise ValueError('Unexpected benchmark outcome; retry with new challenge')
            status = host.command(C.GET_STATUS)
            if status != job.job_id + struct.pack('<BQ', State.EXHAUSTED, count):
                raise ValueError('Incorrect completion status')
            if end <= start or (end-start)/1e9 > timeout:
                raise TimeoutError('Benchmark deadline exceeded')
            return job, end-start
        raise TimeoutError('Benchmark deadline exceeded')
    finally:
        host.reset()

def verify_range(job):
    """Independent reference check; outside measured interval."""
    return all(int.from_bytes(digest(job,n),'little') > job.target
               for n in range(job.first,job.last+1))

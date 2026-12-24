"""Generate simulation-only clock settings; UART remains 115200 baud."""
import math
from pathlib import Path

def bridge_source(source, destination, clock_mhz):
    if not math.isfinite(clock_mhz) or not 1 <= clock_mhz <= 500:
        raise ValueError('Clock must be between 1 and 500 MHz')
    half_ns = round(500 / clock_mhz, 3)
    text = Path(source).read_text()
    if 'always #50 clk=~clk;' not in text:
        raise ValueError('Missing bridge clock template')
    Path(destination).write_text(text.replace('always #50 clk=~clk;', f'always #{half_ns} clk=~clk;'))
    return Path(destination)

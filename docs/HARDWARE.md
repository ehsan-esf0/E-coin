# Build your FPGA miner
## 1. Receive and transmit
Implement UART RX/TX at 115200 baud, 8N1. Synchronize RX and use compatible logic levels. Test individual bytes before packets.
## 2. Decode packets
Detect A5 5A, read command and length, collect payload and validate CRC-16/CCITT-FALSE. Discard invalid frames. Implement the six controller states and command responses in the mining protocol.
## 3. Hash the header
Latch the 76-byte prefix, append a little-endian 32-bit nonce and compute SHA-256 twice. The first hash uses two padded 64-byte blocks; the second uses one. Reuse the first block midstate across nonces. SHA words are big-endian.
## 4. Search and compare
Search the inclusive nonce range without wrapping. Compare the raw final digest as a little-endian integer against the target. Count completed unique hashes with a 64-bit counter. Return exactly one terminal RESULT.
## 5. Control and cancel
Keep UART responsive while hashing. START begins a loaded job. STOP and RESET must quiesce the engine before acknowledgment. Preserve the job ID and reject mismatches.
## 6. Verify and optimize
Use sdk/test_vectors.json, simulate each module, then run python -m sdk.verify --port DEVICE on the board. Inspect timing closure and LUT/FF/BRAM/DSP use. Demonstrate real mining with sdk.host. See the protocol for exact wire fields and suggested signal interface.

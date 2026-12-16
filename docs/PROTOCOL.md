# E-Coin protocol v1

## HTTP
GET /info returns 200 with height, tip (display hash), supply, units_per_coin, next_bits, mempool_count. POST /mining/jobs accepts {"address":"<wallet address>"}; returns 201 with job_id (32 hex digits), height, header (160 hex digits), target (64 hex digits, big-endian number), reward_address, reward (base units), expires_in (120 seconds by default). POST /mining/submit accepts {"job_id":"<id>","nonce":37557}; returns 201 with status=accepted, hash (display hex), height. Nonce integer 0..4294967295. JSON UTF-8, Content-Type application/json, one Content-Length, no Transfer-Encoding, maximum body 524288 bytes. Errors: 400 invalid request/proof, 409 stale/expired/unknown job, 404 unknown endpoint, 413 oversized, 415 wrong content type. Error object contains error string. Server stores 128 jobs, evicts oldest, clears on accepted block; expiry/restart invalidate jobs. Mempool changes alone do not invalidate. No cancellation endpoint. Host discards locally, polls /info approximately every second, compares tip to reversed header bytes 4:36. Deadline = request start monotonic time + expires_in. Stop hardware on expiry or tip change. Check reward address and target before mining. Submission connection failure means outcome unknown; inspect chain before retrying. For remote use, HTTPS and a wallet-bound bearer token are required. Set ECOIN_MINER_TOKEN in the client environment. Secured endpoints may return 401, 403, 429 or 503.

## Header
Offsets 0 version u32 LE, 4 previous hash 32 reversed from display, 36 Merkle root 32 reversed from display, 68 timestamp u32 LE, 72 bits u32 LE, 76 nonce u32 LE. Hash 80 raw bytes, not hex text. SHA256 twice, second input raw digest. Compare final raw digest interpreted little-endian unsigned <= target; displayed hash is reversed digest hex. SHA words big-endian. Compact bits exponent e=bits>>24, coefficient c=bits&0x7fffff; target=c*256^(e-3) for e>=3, otherwise right shift by 8*(3-e); reject sign bit, zero or overflow. Only nonce changes.

## UART
115200 baud, 8N1, no flow control, idle high, start low, data LSB first, stop high. Board-specific clock/pins/voltage TBD; use compatible logic levels, not RS232 voltage. Frame A5 5A | command u8 | length u16 LE | payload | CRC u16 LE. CRC-16/CCITT-FALSE: poly 1021 hex, init ffff, refin/refout false, xorout zero. Covers command, length, payload only. ASCII 123456789 -> 29b1, wire b1 29. No escaping; SOF in valid payload is data. Maximum payload 132, frame 139. Invalid CRC, command, length or UART framing: discard without mutation or response; search SOF again. After 100 ms inter-byte idle discard incomplete frame (host calls decoder.reset). All scalars LE except target big-endian; job ID opaque bytes in HTTP hex order.

|Code|Name|Bytes|Payload order|
|---|---|---:|---|
|01|LOAD_JOB|132|ID16, prefix76, target32, first u32, last u32|
|02|START|16|ID|
|03|STOP|16|ID|
|04|GET_STATUS|0|empty|
|05|RESET|0|empty|
|80|ACK|17|request code u8, ID16|
|81|RESULT|21|ID16, outcome u8, nonce u32|
|82|STATUS|25|ID16, state u8, attempts u64|
|FF|ERROR|18|request code u8, error code u8, ID16|

Host sends 01..05; FPGA sends responses only. Zero ID for RESET ACK and empty status; ERROR echoes request ID or zero if absent. Error codes 1 invalid state, 2 ID mismatch, 3 invalid range/target. RESULT outcome 1 found, 2 exhausted (nonce zero). Range inclusive, no wrap, first<=last. Target nonzero, host verifies bits consistency. Attempts count completed unique hashes, up to 2^32; reset on LOAD_JOB/START/RESET.

## State machine
0 EMPTY, 1 READY, 2 RUNNING, 3 FOUND, 4 EXHAUSTED, 5 STOPPED. Power-on -> EMPTY. LOAD_JOB accepted in non-running states, replaces job, clears count -> READY; ACK. START only READY with matching ID -> RUNNING; ACK before RESULT. STOP matching ID in READY/RUNNING -> STOPPED; matching ID in terminal state ACK unchanged; EMPTY errors. STOP ACK after quiescence, no subsequent result for stopped job. Already queued result may precede ACK; host discards during cancellation. RESET any state cancels, clears job/count -> EMPTY; ACK after quiescence. GET_STATUS any state -> STATUS only. Found/exhausted -> terminal state, exactly one RESULT. Invalid state/ID/range -> ERROR without mutation. Host sends one command at a time, waits for ACK/STATUS/ERROR, handles asynchronous RESULT. Suggested response timeout 1 second; reset/reload or reconnect rather than blindly retry START. Reject stale IDs and expired jobs. UART remains responsive while mining; output frames never interleave. Exhaustion requests fresh job; avoid identical prefix/range repetition.

## Hardware interface
Board wrapper clk, rst (active high synchronous), uart_rx, uart_tx. Suggested core: start/cancel one-cycle pulses, header_prefix[607:0], target[255:0], nonce_first[31:0], nonce_last[31:0], busy, done (one-cycle pulse), found, nonce[31:0], attempts[63:0]. Prefix byte 0 at bits 607:600; target bit 255 most significant. Latch inputs on idle start; hold result/count until next start/reset. Cancel clears busy without done and suppresses future results. Controller waits for busy low before cancellation ACK. No overlapping starts. Synchronize asynchronous RX. SHA-256 from scratch, midstate reuse mandatory, parallel/pipelined optional. Internal interface suggested, wire protocol mandatory. No student Verilog supplied. Physical host and emulator are supplied in sdk/.

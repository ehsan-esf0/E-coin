# Instructor-controlled competition (Part 21)

Registration is local, with unique wallet addresses and random student IDs. It is not authentication or proof of wallet ownership. Verify identity and wallet ownership in person. Keep the competition database and administrator machine private. No student-facing write API exists.

## Measurement policy
Use one FPGA model, clock constraint, tool version, build settings, workload count and host/serial setup per profile. Instructor rebuilds submitted RTL, checks timing closure, inspects for bypasses and programs the board. Disconnect student computers. Run sdk.verify first; inspect RTL and independently observe clock/counter activity with trusted instrumentation. Use instructor-generated random jobs with compact bits 0x01010000 (target 1), inclusive random nonce ranges. This is an offline benchmark, not a valid network job. Host times START transmission through receipt of RESULT with monotonic nanoseconds; includes UART and host overhead, excludes loading and reference verification. Use identical long workloads and repeat under identical conditions. The runner checks exhaustion, job ID, count and independently checks the reference range. A dishonest FPGA can still fake exhaustion and count: these checks alone do not prove work. Supervised RTL inspection and independent instrumentation are mandatory before recording official results. The CLI supervision flag is an instructor attestation, not automatic certification.

Area A is proposed as total post-implementation LUT count for a fixed LUT-based FPGA family, including UART and controller. Review FF, BRAM, DSP usage and timing separately; enforce identical resource limits and disallow hidden offload. Instructor reads area from their own synthesis report; CLI records its SHA-256 fingerprint, not a parsed or authenticated report. Keep original reports, bitstreams and measurement evidence separately. No cross-board ranking. Profile names must identify the exact common conditions. Rankings use best recorded run per student, exact rational comparison; demo runs are separate. Score = 256*N*1e9/(elapsed_ns*A). Use the same number of supervised runs for everyone. Network rewards remain independent.

## Commands
python -m competition register Alice WALLET_ADDRESS
python -m competition bench STUDENT_ID demo-v1 --emulate --count 10000 --area 1000
python -m competition rank demo-v1 --demo
python -m competition bench STUDENT_ID board-v1 --port /dev/ttyUSB0 --count 1000000 --area 2000 --report instructor-report.txt --supervised
python -m competition rank board-v1

The emulator area is fictional. Physical benchmark results are not automatically verified hardware measurements. Do not publish the private database; export only approved rankings. No Verilog implementation is supplied.

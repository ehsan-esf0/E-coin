
from config import (
    BLOCK_VERSION,
    ZERO_HASH,
    INITIAL_BITS,
    GENESIS_TIMESTAMP,
    GENESIS_MESSAGE
)

from block import (
    BlockHeader,
    calculate_merkle_root
)

from miner import mine


transactions = [GENESIS_MESSAGE]

header = BlockHeader(
    version=BLOCK_VERSION,
    previous_hash=ZERO_HASH,
    merkle_root=calculate_merkle_root(transactions),
    timestamp=GENESIS_TIMESTAMP,
    bits=INITIAL_BITS,
    nonce=0
)

nonce = mine(header)

if nonce is not None:

    print("\nGenesis configuration:")

    print("GENESIS_NONCE =", nonce)

    print("GENESIS_HASH =", repr(header.calculate_hash()))

    print("Header:", header.serialize().hex())

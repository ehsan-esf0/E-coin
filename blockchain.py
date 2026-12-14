
import time
from copy import deepcopy

from block import (
    Block,
    BlockHeader,
    calculate_merkle_root
)

from config import (
    BLOCK_VERSION,
    ZERO_HASH,
    INITIAL_BITS,
    GENESIS_TIMESTAMP,
    GENESIS_MESSAGE,
    GENESIS_NONCE,
    GENESIS_HASH
)


class Blockchain:

    def __init__(self):

        self.chain = [
            self.create_genesis_block()
        ]


    def create_genesis_block(self):

        transactions = [GENESIS_MESSAGE]

        header = BlockHeader(
            version=BLOCK_VERSION,
            previous_hash=ZERO_HASH,
            merkle_root=calculate_merkle_root(
                transactions
            ),
            timestamp=GENESIS_TIMESTAMP,
            bits=INITIAL_BITS,
            nonce=GENESIS_NONCE
        )

        genesis = Block(header, transactions)

        if genesis.hash != GENESIS_HASH:
            raise ValueError("Incorrect genesis hash")

        if not genesis.is_valid():
            raise ValueError("Invalid genesis block")

        return genesis


    def get_latest_block(self):

        return self.chain[-1]


    def create_candidate_block(self, transactions):

        transactions = list(transactions)

        previous_block = self.get_latest_block()

        header = BlockHeader(
            version=BLOCK_VERSION,
            previous_hash=previous_block.hash,
            merkle_root=calculate_merkle_root(
                transactions
            ),
            timestamp=max(
                int(time.time()),
                previous_block.header.timestamp + 1
            ),
            bits=INITIAL_BITS,
            nonce=0
        )

        return Block(header, transactions)


    def add_block(self, block):

        try:

            if block.header.previous_hash != self.get_latest_block().hash:
                return False

            if block.header.version != BLOCK_VERSION:
                return False

            if block.header.bits != INITIAL_BITS:
                return False

            if not block.is_valid():
                return False

            self.chain.append(deepcopy(block))

            return True

        except (
            ValueError,
            TypeError,
            OverflowError,
            AttributeError
        ):

            return False


    def is_valid(self):

        try:

            if not self.chain:
                return False

            if self.chain[0].hash != GENESIS_HASH:
                return False

            if self.chain[0].transactions != [GENESIS_MESSAGE]:
                return False

            for i, block in enumerate(self.chain):

                if not block.is_valid():
                    return False

                if block.header.version != BLOCK_VERSION:
                    return False

                if block.header.bits != INITIAL_BITS:
                    return False

                if i > 0:

                    previous_block = self.chain[i - 1]

                    if block.header.previous_hash != previous_block.hash:
                        return False

            return True

        except (
            ValueError,
            TypeError,
            OverflowError,
            AttributeError
        ):

            return False


    def display(self):

        for height, block in enumerate(self.chain):

            print("Height:", height)

            block.display()

            print("-" * 60)

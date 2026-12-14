
import time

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
    GENESIS_MESSAGE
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
            nonce=0
        )

        return Block(header, transactions)


    def get_latest_block(self):

        return self.chain[-1]


    def add_block(self, transactions):

        transactions = list(transactions)

        previous_block = self.get_latest_block()

        header = BlockHeader(
            version=BLOCK_VERSION,
            previous_hash=previous_block.hash,
            merkle_root=calculate_merkle_root(
                transactions
            ),
            timestamp=int(time.time()),
            bits=INITIAL_BITS,
            nonce=0
        )

        block = Block(header, transactions)

        self.chain.append(block)

        return block


    def is_valid(self):

        try:

            if not self.chain:
                return False

            expected_genesis = self.create_genesis_block()

            if self.chain[0].hash != expected_genesis.hash:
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


if __name__ == "__main__":

    chain = Blockchain()

    chain.add_block([
        "Ehsan sends 5 EC to Ali",
        "Ali sends 2 EC to Reza"
    ])

    chain.add_block([
        "Second block"
    ])

    chain.display()

    print("Valid:", chain.is_valid())

    chain.chain[1].transactions[0] = "Modified transaction"

    print("After modification:", chain.is_valid())

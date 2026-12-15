
import time
from copy import deepcopy

from block import (
    Block,
    BlockHeader,
    calculate_merkle_root
)

from transaction import CoinbaseTransaction

from wallet import is_valid_address

from monetary import (
    get_block_subsidy,
    format_amount
)

from config import (
    BLOCK_VERSION,
    ZERO_HASH,
    INITIAL_BITS,
    GENESIS_TIMESTAMP,
    GENESIS_MESSAGE,
    GENESIS_NONCE,
    GENESIS_HASH,
    COINBASE_MATURITY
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


    def create_candidate_block(self, miner_address):

        if not is_valid_address(miner_address):
            raise ValueError("Invalid miner address")

        height = len(self.chain)

        reward = get_block_subsidy(height)

        coinbase = CoinbaseTransaction(
            height,
            miner_address,
            reward
        )

        transactions = [coinbase]

        previous = self.get_latest_block()

        header = BlockHeader(
            version=BLOCK_VERSION,
            previous_hash=previous.hash,
            merkle_root=calculate_merkle_root(
                transactions
            ),
            timestamp=max(
                int(time.time()),
                previous.header.timestamp + 1
            ),
            bits=INITIAL_BITS,
            nonce=0
        )

        return Block(header, transactions)


    def validate_coinbase(self, block, height):

        if len(block.transactions) != 1:
            return False

        tx = block.transactions[0]

        if type(tx) is not CoinbaseTransaction:
            return False

        if tx.height != height:
            return False

        if type(tx.amount) is not int:
            return False

        if tx.amount < 0:
            return False

        if tx.amount > get_block_subsidy(height):
            return False

        if not is_valid_address(tx.recipient):
            return False

        tx.serialize()

        return True


    def add_block(self, block):

        try:

            height = len(self.chain)

            previous = self.get_latest_block()

            if block.header.previous_hash != previous.hash:
                return False

            if block.header.version != BLOCK_VERSION:
                return False

            if block.header.bits != INITIAL_BITS:
                return False

            if not self.validate_coinbase(block, height):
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


    def get_balance(self, recipient):

        balance = 0

        for block in self.chain[1:]:

            tx = block.transactions[0]

            if tx.recipient == recipient:

                balance += tx.amount

        return balance


    def get_mature_balance(self, recipient):

        balance = 0

        next_height = len(self.chain)

        for block in self.chain[1:]:

            tx = block.transactions[0]

            if tx.recipient != recipient:
                continue

            if next_height - tx.height >= COINBASE_MATURITY:

                balance += tx.amount

        return balance


    def get_total_supply(self):

        supply = 0

        for block in self.chain[1:]:

            supply += block.transactions[0].amount

        return supply


    def is_valid(self):

        try:

            if not self.chain:
                return False

            if self.chain[0].hash != GENESIS_HASH:
                return False

            if self.chain[0].transactions != [GENESIS_MESSAGE]:
                return False

            for height, block in enumerate(self.chain):

                if not block.is_valid():
                    return False

                if block.header.version != BLOCK_VERSION:
                    return False

                if block.header.bits != INITIAL_BITS:
                    return False

                if height > 0:

                    previous = self.chain[height - 1]

                    if block.header.previous_hash != previous.hash:
                        return False

                    if not self.validate_coinbase(block, height):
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


    def display_balance(self, recipient):

        balance = self.get_balance(recipient)

        mature = self.get_mature_balance(recipient)

        immature = balance - mature

        print("Owner:", recipient)

        print("Balance:", format_amount(balance), "EC")

        print("Mature:", format_amount(mature), "EC")

        print("Immature:", format_amount(immature), "EC")

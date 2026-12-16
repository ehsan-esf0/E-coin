
import time
from copy import deepcopy

from common.block import (
    Block,
    BlockHeader,
    calculate_merkle_root
)

from common.transaction import CoinbaseTransaction, Transaction

from common.crypto import is_valid_address

from node.utxo import UTXO, UTXOSet
from node.mempool import Mempool
from node.storage import BlockStorage, StorageError
from common.difficulty import expected_bits
from common.config import MAX_FUTURE_SECONDS

from common.monetary import (
    get_block_subsidy,
    format_amount
)

from common.config import (
    BLOCK_VERSION,
    ZERO_HASH,
    INITIAL_BITS,
    GENESIS_TIMESTAMP,
    GENESIS_MESSAGE,
    GENESIS_NONCE,
    GENESIS_HASH
)


class Blockchain:

    def __init__(self, db_path=None):

        self.chain = [
            self.create_genesis_block()
        ]

        self.utxo_set = UTXOSet()
        self.mempool = Mempool()
        self.storage = None
        if db_path is not None:
            self.storage = BlockStorage(db_path)
            saved = self.storage.load()
            if saved:
                self.chain = saved
                try:
                    self.utxo_set = self.build_utxo_set()
                except (ValueError, TypeError, OverflowError, AttributeError) as exc:
                    raise StorageError("Stored blockchain failed validation") from exc
            else:
                self.storage.append(0, self.chain[0])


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


    def create_candidate_block(self, miner_address, transactions=None, limit=100):

        if not is_valid_address(miner_address):
            raise ValueError("Invalid miner address")

        height = len(self.chain)

        normal_txs = (self.mempool.select(self.utxo_set, height, limit)
                      if transactions is None else deepcopy(list(transactions)))
        updated = deepcopy(self.utxo_set)
        total_fees = sum(updated.apply_transaction(tx, height) for tx in normal_txs)
        reward = get_block_subsidy(height) + total_fees

        coinbase = CoinbaseTransaction(
            height,
            miner_address,
            reward
        )

        transactions = [coinbase] + normal_txs

        previous = self.get_latest_block()

        timestamp = max(int(time.time()), previous.header.timestamp + 1)
        if timestamp > int(time.time()) + MAX_FUTURE_SECONDS:
            raise ValueError("Wait for clock to catch up")

        header = BlockHeader(
            version=BLOCK_VERSION,
            previous_hash=previous.hash,
            merkle_root=calculate_merkle_root(
                transactions
            ),
            timestamp=timestamp,
            bits=expected_bits(self.chain),
            nonce=0
        )

        return Block(header, transactions)


    def validate_coinbase(self, block, height, total_fees=0):

        if not block.transactions:
            return False

        tx = block.transactions[0]

        if type(tx) is not CoinbaseTransaction:
            return False

        if type(tx.height) is not int:
            return False

        if tx.height != height:
            return False

        if type(tx.amount) is not int:
            return False

        if tx.amount < 0:
            return False

        if tx.amount > get_block_subsidy(height) + total_fees:
            return False

        if not is_valid_address(tx.recipient):
            return False

        tx.serialize()

        return True


    def register_coinbase(
        self,
        block,
        height,
        utxo_set
    ):

        tx = block.transactions[0]

        utxo = UTXO(
            txid=tx.calculate_hash(),
            index=0,
            amount=tx.amount,
            recipient=tx.recipient,
            height=height,
            coinbase=True
        )

        utxo_set.add(utxo)


    def apply_block_transactions(self, block, height, utxo_set):
        if not block.transactions or type(block.transactions[0]) is not CoinbaseTransaction:
            raise ValueError("Missing coinbase")
        updated = deepcopy(utxo_set)
        total_fees = 0
        for tx in block.transactions[1:]:
            total_fees += updated.apply_transaction(tx, height)
        if not self.validate_coinbase(block, height, total_fees):
            raise ValueError("Invalid coinbase reward")
        self.register_coinbase(block, height, updated)
        return updated

    def validate_block(self, block, history, now=None):
        if type(block) is not Block or not history:
            return False
        previous = history[-1]
        if now is None:
            now = int(time.time())
        timestamp = block.header.timestamp
        return (type(timestamp) is int
                and previous.header.timestamp < timestamp <= now + MAX_FUTURE_SECONDS
                and block.header.previous_hash == previous.hash
                and block.header.version == BLOCK_VERSION
                and block.header.bits == expected_bits(history)
                and block.is_valid())

    def add_block(self, block):
        try:
            candidate = deepcopy(block)
            if not self.validate_block(candidate, self.chain):
                return False
            updated = self.apply_block_transactions(candidate, len(self.chain), self.utxo_set)
            included = [tx.calculate_hash() for tx in candidate.transactions[1:]]
            pending = self.mempool.reconciled(updated, len(self.chain) + 1, included)
            if self.storage is not None:
                self.storage.append(len(self.chain), candidate)
            self.chain.append(candidate)
            self.utxo_set = updated
            self.mempool = pending
            return True
        except (ValueError, TypeError, OverflowError, AttributeError):
            return False

    def submit_transaction(self, tx):
        return self.mempool.add(tx, self.utxo_set, len(self.chain))

    def get_available_utxos(self, recipient, include_pending=False):
        height = len(self.chain)
        database = (self.mempool.projected_utxos(self.utxo_set, height)
                    if include_pending else self.utxo_set)
        return [u for u in database.get_utxos(recipient)
                if u.is_mature(height) and not self.mempool.is_reserved(u.get_outpoint())]

    def get_available_balance(self, recipient, include_pending=False):
        return sum(u.amount for u in self.get_available_utxos(recipient, include_pending))

    def get_balance(self, recipient):

        return self.utxo_set.get_balance(
            recipient
        )


    def get_mature_balance(self, recipient):

        return self.utxo_set.get_mature_balance(
            recipient,
            len(self.chain)
        )


    def get_utxos(self, recipient):

        return self.utxo_set.get_utxos(
            recipient
        )


    def get_total_supply(self):
        return self.utxo_set.get_total_value()

    def build_utxo_set(self):
        if not self.chain:
            raise ValueError("Empty blockchain")
        genesis = self.chain[0]
        if genesis.hash != GENESIS_HASH or genesis.transactions != [GENESIS_MESSAGE] or not genesis.is_valid():
            raise ValueError("Invalid genesis")
        database = UTXOSet()
        for height, block in enumerate(self.chain[1:], 1):
            if not self.validate_block(block, self.chain[:height]):
                raise ValueError("Invalid block")
            database = self.apply_block_transactions(block, height, database)
        return database

    def validate_chain(self):
        try:
            self.build_utxo_set()
            return True
        except (ValueError, TypeError, OverflowError, AttributeError):
            return False

    def is_valid(self):
        try:
            return self.build_utxo_set().snapshot() == self.utxo_set.snapshot()
        except (ValueError, TypeError, OverflowError, AttributeError):
            return False

    def rebuild_utxo_set(self):
        updated = self.build_utxo_set()
        pending = self.mempool.reconciled(updated, len(self.chain))
        self.utxo_set = updated
        self.mempool = pending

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


    def display_utxos(self):

        self.utxo_set.display()

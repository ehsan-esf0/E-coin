
import hashlib

from common.config import HEADER_SIZE
from common.difficulty import check_proof_of_work
from common.transaction import CoinbaseTransaction, Transaction


def double_sha256(data):

    first_hash = hashlib.sha256(data).digest()

    return hashlib.sha256(first_hash).digest()


def serialize_transaction(tx):

    if isinstance(tx, str):

        return tx.encode("utf-8")

    if type(tx) in (CoinbaseTransaction, Transaction):

        return tx.serialize()

    raise ValueError("Unsupported transaction type")


def calculate_merkle_root(transactions):

    if not transactions:
        raise ValueError("Block must contain transactions")

    hashes = [
        double_sha256(serialize_transaction(tx))
        for tx in transactions
    ]

    while len(hashes) > 1:

        if len(hashes) % 2 != 0:

            hashes.append(hashes[-1])

        new_level = []

        for i in range(0, len(hashes), 2):

            combined = hashes[i] + hashes[i + 1]

            new_level.append(
                double_sha256(combined)
            )

        hashes = new_level

    return hashes[0][::-1].hex()


class BlockHeader:

    def __init__(
        self,
        version,
        previous_hash,
        merkle_root,
        timestamp,
        bits,
        nonce=0
    ):

        self.version = version
        self.previous_hash = previous_hash
        self.merkle_root = merkle_root
        self.timestamp = timestamp
        self.bits = bits
        self.nonce = nonce


    def serialize(self):

        previous = bytes.fromhex(self.previous_hash)

        root = bytes.fromhex(self.merkle_root)

        if len(previous) != 32 or len(root) != 32:

            raise ValueError("Invalid hash size")

        raw = (
            self.version.to_bytes(4, "little")
            + previous[::-1]
            + root[::-1]
            + self.timestamp.to_bytes(4, "little")
            + self.bits.to_bytes(4, "little")
            + self.nonce.to_bytes(4, "little")
        )

        if len(raw) != HEADER_SIZE:

            raise ValueError("Invalid header size")

        return raw


    def calculate_hash(self):

        return double_sha256(
            self.serialize()
        )[::-1].hex()


class Block:

    def __init__(self, header, transactions):

        self.header = header

        self.transactions = list(transactions)

        self.hash = header.calculate_hash()


    def calculate_hash(self):

        return self.header.calculate_hash()


    def is_valid(self):

        expected_root = calculate_merkle_root(
            self.transactions
        )

        if self.header.merkle_root != expected_root:

            return False

        if self.hash != self.calculate_hash():

            return False

        if not check_proof_of_work(
            self.hash,
            self.header.bits
        ):

            return False

        return True


    def display(self):

        print("Version:", self.header.version)

        print("Previous hash:", self.header.previous_hash)

        print("Merkle root:", self.header.merkle_root)

        print("Timestamp:", self.header.timestamp)

        print("Bits:", hex(self.header.bits))

        print("Nonce:", self.header.nonce)

        print("Hash:", self.hash)

        print("Transactions:", self.transactions)

        print("Header size:", len(self.header.serialize()))

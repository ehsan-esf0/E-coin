
import hashlib


def double_sha256(data):

    first_hash = hashlib.sha256(data).digest()

    second_hash = hashlib.sha256(first_hash).digest()

    return second_hash


class Block:

    def __init__(self, index, previous_hash, data):

        self.index = index
        self.previous_hash = previous_hash
        self.data = data

        self.hash = self.calculate_hash()

    def serialize(self):

        index_bytes = self.index.to_bytes(4, "big")

        previous_bytes = bytes.fromhex(self.previous_hash)

        data_bytes = self.data.encode()

        if len(previous_bytes) != 32:
            raise ValueError("Invalid previous hash")

        if len(data_bytes) > 32:
            raise ValueError("Data is too large")

        data_bytes = data_bytes.ljust(32, b"\x00")

        return index_bytes + previous_bytes + data_bytes

    def calculate_hash(self):

        raw_block = self.serialize()

        return double_sha256(raw_block).hex()

    def display(self):

        print("Index:", self.index)
        print("Previous hash:", self.previous_hash)
        print("Data:", self.data)
        print("Hash:", self.hash)
        print("Block size:", len(self.serialize()), "bytes")


if __name__ == "__main__":

    genesis = Block(
        0,
        "00" * 32,
        "Genesis Block"
    )

    genesis.display()

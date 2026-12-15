
import hashlib


class CoinbaseTransaction:

    def __init__(self, height, recipient, amount):

        self.height = height
        self.recipient = recipient
        self.amount = amount


    def serialize(self):

        if type(self.height) is not int:
            raise ValueError("Invalid height")

        if type(self.amount) is not int:
            raise ValueError("Amount must be an integer")

        if not 0 <= self.height <= 0xFFFFFFFF:
            raise ValueError("Invalid height")

        if not 0 <= self.amount <= 0xFFFFFFFFFFFFFFFF:
            raise ValueError("Invalid amount")

        recipient_bytes = self.recipient.encode("utf-8")

        if not 1 <= len(recipient_bytes) <= 255:
            raise ValueError("Invalid recipient")

        return (
            b"\x01"
            + self.height.to_bytes(4, "little")
            + self.amount.to_bytes(8, "little")
            + len(recipient_bytes).to_bytes(1, "little")
            + recipient_bytes
        )


    def calculate_hash(self):

        first = hashlib.sha256(
            self.serialize()
        ).digest()

        second = hashlib.sha256(first).digest()

        return second[::-1].hex()


    def __repr__(self):

        return (
            f"Coinbase(height={self.height}, "
            f"recipient={self.recipient!r}, "
            f"amount={self.amount})"
        )


if __name__ == "__main__":

    tx = CoinbaseTransaction(
        1,
        "Ali",
        5000000000
    )

    print(tx)

    print(tx.serialize().hex())

    print("Transaction ID:", tx.calculate_hash())

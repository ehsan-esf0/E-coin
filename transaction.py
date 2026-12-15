
import hashlib

from wallet import is_valid_address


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

        if not is_valid_address(self.recipient):
            raise ValueError("Invalid E-Coin address")

        recipient_bytes = self.recipient.encode("utf-8")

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

    from wallet import Wallet
    from config import COIN

    wallet = Wallet()

    tx = CoinbaseTransaction(
        height=1,
        recipient=wallet.get_address(),
        amount=50 * COIN
    )

    print(tx)

    print("Serialized:", tx.serialize().hex())

    print("Size:", len(tx.serialize()))

    print("TXID:", tx.calculate_hash())

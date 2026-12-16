import hashlib
from common.crypto import is_valid_address


class CoinbaseTransaction:
    def __init__(self, height, recipient, amount):
        self.height = height
        self.recipient = recipient
        self.amount = amount

    def serialize(self):
        if type(self.height) is not int or not 0 <= self.height <= 0xffffffff:
            raise ValueError("Invalid height")
        if type(self.amount) is not int or not 0 <= self.amount <= 0xffffffffffffffff:
            raise ValueError("Invalid amount")
        if not is_valid_address(self.recipient):
            raise ValueError("Invalid recipient")
        recipient = self.recipient.encode("ascii")
        return (b"\x01" + self.height.to_bytes(4, "little")
                + self.amount.to_bytes(8, "little")
                + len(recipient).to_bytes(1, "little") + recipient)

    def calculate_hash(self):
        return hashlib.sha256(hashlib.sha256(self.serialize()).digest()).digest()[::-1].hex()

    def __repr__(self):
        return f"Coinbase(height={self.height}, recipient={self.recipient}, amount={self.amount})"


class TransactionInput:
    def __init__(self, txid, index, public_key, signature=b""):
        self.txid = txid
        self.index = index
        self.public_key = public_key
        self.signature = signature

    def get_outpoint(self):
        return self.txid, self.index

    def serialize(self, include_signature=True):
        if not isinstance(self.txid, str):
            raise ValueError("Invalid TXID")
        raw = bytes.fromhex(self.txid)
        if len(raw) != 32 or raw.hex() != self.txid:
            raise ValueError("Invalid TXID")
        if type(self.index) is not int or not 0 <= self.index <= 0xffffffff:
            raise ValueError("Invalid index")
        if not isinstance(self.public_key, bytes) or len(self.public_key) != 33 or self.public_key[0] not in (2, 3):
            raise ValueError("Invalid public key")
        signature = self.signature if include_signature else b""
        if not isinstance(signature, bytes) or len(signature) > 72:
            raise ValueError("Invalid signature")
        return raw[::-1] + self.index.to_bytes(4, "little") + self.public_key + bytes([len(signature)]) + signature


class TransactionOutput:
    def __init__(self, amount, recipient):
        self.amount = amount
        self.recipient = recipient

    def serialize(self):
        if type(self.amount) is not int or not 0 < self.amount <= 0xffffffffffffffff:
            raise ValueError("Invalid output amount")
        if not is_valid_address(self.recipient):
            raise ValueError("Invalid recipient")
        return self.amount.to_bytes(8, "little") + self.recipient.encode("ascii")


class Transaction:

    def __init__(self, inputs, outputs):

        self.version = 1

        self.inputs = list(inputs)

        self.outputs = list(outputs)


    def serialize(self, include_signatures=True):

        if type(self.version) is not int:
            raise ValueError("Invalid version")

        if self.version != 1:
            raise ValueError("Unsupported version")

        if not 1 <= len(self.inputs) <= 1000:
            raise ValueError("Invalid input count")

        if not 1 <= len(self.outputs) <= 1000:
            raise ValueError("Invalid output count")

        raw = (
            b"\x02"
            + self.version.to_bytes(4, "little")
            + len(self.inputs).to_bytes(4, "little")
        )

        for tx_input in self.inputs:

            if type(tx_input) is not TransactionInput:
                raise ValueError("Invalid input")

            raw += tx_input.serialize(
                include_signatures
            )

        raw += len(self.outputs).to_bytes(
            4, "little"
        )

        for tx_output in self.outputs:

            if type(tx_output) is not TransactionOutput:
                raise ValueError("Invalid output")

            raw += tx_output.serialize()

        return raw


    def signing_message(self, input_index):

        if type(input_index) is not int:
            raise ValueError("Invalid input index")

        if not 0 <= input_index < len(self.inputs):
            raise ValueError("Invalid input index")

        return (
            b"ECOIN-TX-SIGN-V1\x00"
            + self.serialize(
                include_signatures=False
            )
            + input_index.to_bytes(4, "little")
        )


    def calculate_hash(self):

        first = hashlib.sha256(
            self.serialize()
        ).digest()

        second = hashlib.sha256(first).digest()

        return second[::-1].hex()


    def __repr__(self):

        return (
            f"Transaction(inputs={len(self.inputs)}, "
            f"outputs={len(self.outputs)})"
        )

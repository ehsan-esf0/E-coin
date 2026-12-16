
import hashlib
import os
import tempfile
from pathlib import Path

from cryptography.hazmat.primitives import (
    hashes,
    serialization
)

from cryptography.hazmat.primitives.asymmetric import ec

from cryptography.exceptions import InvalidSignature


from common.crypto import (double_sha256, hash160, public_key_to_address,
                           is_valid_address, verify_signature, verify_ownership)


class Wallet:

    def __init__(self):

        self._private_key = ec.generate_private_key(
            ec.SECP256K1()
        )

        self._public_key = self._private_key.public_key()


    @staticmethod
    def _password_bytes(password):
        if not isinstance(password, str) or not password:
            raise ValueError("Password must be a nonempty string")
        return password.encode("utf-8")

    def save(self, path, password):
        """Create an encrypted wallet file without overwriting an existing file."""
        password = self._password_bytes(password)
        data = self._private_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.BestAvailableEncryption(password)
        )
        path = Path(path)
        # Write privately, flush, then publish atomically without overwriting.
        fd, temporary = tempfile.mkstemp(prefix=".wallet-", dir=path.parent)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.link(temporary, path)
            directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        finally:
            os.unlink(temporary)

    @classmethod
    def load(cls, path, password):
        """Restore an encrypted secp256k1 wallet; never generate a replacement."""
        password = cls._password_bytes(password)
        data = Path(path).read_bytes()
        if not data.startswith(b"-----BEGIN ENCRYPTED PRIVATE KEY-----"):
            raise ValueError("Expected an encrypted PKCS8 PEM wallet")
        key = serialization.load_pem_private_key(data, password=password)
        if not isinstance(key, ec.EllipticCurvePrivateKey) or not isinstance(key.curve, ec.SECP256K1):
            raise ValueError("Expected a secp256k1 private key")
        wallet = cls.__new__(cls)
        wallet._private_key = key
        wallet._public_key = key.public_key()
        return wallet


    def get_public_key(self):

        return self._public_key.public_bytes(
            encoding=serialization.Encoding.X962,
            format=serialization.PublicFormat.CompressedPoint
        )


    def get_address(self):

        return public_key_to_address(
            self.get_public_key()
        )


    def sign(self, message):

        return self._private_key.sign(
            message,
            ec.ECDSA(hashes.SHA256())
        )


    def create_transaction(self, blockchain, recipient, amount, fee=0, include_pending=False):
        height = len(blockchain.chain)
        available = blockchain.get_available_utxos(self.get_address(), include_pending)
        return self.sign_from_utxos([vars(u) for u in available], height, recipient, amount, fee)

    def sign_from_utxos(self, outputs, height, recipient, amount, fee=0):
        from common.transaction import Transaction, TransactionInput, TransactionOutput
        from common.config import COINBASE_MATURITY
        if not is_valid_address(recipient):
            raise ValueError("Invalid recipient")
        if type(amount) is not int or amount <= 0 or type(fee) is not int or fee < 0:
            raise ValueError("Invalid amount or fee")
        address = self.get_address()
        available = sorted(outputs, key=lambda u: (u['height'], u['txid'], u['index']))
        inputs = []
        total = 0
        seen = set()
        for utxo in available:
            outpoint = (utxo['txid'], utxo['index'])
            if outpoint in seen or utxo['recipient'] != address:
                raise ValueError("Invalid remote output")
            seen.add(outpoint)
            if type(utxo['amount']) is not int or utxo['amount'] <= 0 or utxo['height'] > height:
                continue
            if utxo['coinbase'] and height - utxo['height'] < COINBASE_MATURITY:
                continue
            inputs.append(TransactionInput(*outpoint, self.get_public_key()))
            total += utxo['amount']
            if total >= amount + fee:
                break
        if total < amount + fee:
            raise ValueError("Insufficient mature funds")
        outputs = [TransactionOutput(amount, recipient)]
        change = total - amount - fee
        if change:
            outputs.append(TransactionOutput(change, address))
        tx = Transaction(inputs, outputs)
        for i, tx_input in enumerate(tx.inputs):
            tx_input.signature = self.sign(tx.signing_message(i))
        tx.serialize()
        return tx


    def display(self):

        print("Public key:", self.get_public_key().hex())

        print("Address:", self.get_address())


if __name__ == "__main__":

    ali = Wallet()

    reza = Wallet()

    print("Ali's wallet:")

    ali.display()

    print("\nReza's wallet:")

    reza.display()

    message = b"E-Coin: Ali sends 10 EC to Reza"

    signature = ali.sign(message)

    print("\nSignature:", signature.hex())

    print(
        "Valid address:",
        is_valid_address(ali.get_address())
    )

    print(
        "Valid signature:",
        verify_signature(
            ali.get_public_key(),
            message,
            signature
        )
    )

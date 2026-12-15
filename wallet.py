
import hashlib

from cryptography.hazmat.primitives import (
    hashes,
    serialization
)

from cryptography.hazmat.primitives.asymmetric import ec

from cryptography.exceptions import InvalidSignature


def double_sha256(data):

    first_hash = hashlib.sha256(data).digest()

    return hashlib.sha256(first_hash).digest()


def hash160(data):

    sha_hash = hashlib.sha256(data).digest()

    return hashlib.new(
        "ripemd160",
        sha_hash
    ).digest()


def public_key_to_address(public_key):

    public_key_hash = hash160(public_key)

    checksum = double_sha256(
        b"EC" + public_key_hash
    )[:4]

    return "EC" + (
        public_key_hash + checksum
    ).hex()


def is_valid_address(address):

    if not isinstance(address, str):
        return False

    if len(address) != 50:
        return False

    if not address.startswith("EC"):
        return False

    try:

        raw = bytes.fromhex(address[2:])

    except ValueError:

        return False

    if len(raw) != 24:
        return False

    if raw.hex() != address[2:]:
        return False

    public_key_hash = raw[:20]

    received_checksum = raw[20:]

    expected_checksum = double_sha256(
        b"EC" + public_key_hash
    )[:4]

    return received_checksum == expected_checksum


def verify_signature(public_key, message, signature):

    try:

        key = ec.EllipticCurvePublicKey.from_encoded_point(
            ec.SECP256K1(),
            public_key
        )

        key.verify(
            signature,
            message,
            ec.ECDSA(hashes.SHA256())
        )

        return True

    except (InvalidSignature, ValueError, TypeError):

        return False


class Wallet:

    def __init__(self):

        self._private_key = ec.generate_private_key(
            ec.SECP256K1()
        )

        self._public_key = self._private_key.public_key()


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

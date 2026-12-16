import hashlib
from cryptography.hazmat.primitives import hashes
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


def verify_ownership(owner_address, public_key, message, signature):
    return (is_valid_address(owner_address)
            and isinstance(public_key, bytes) and len(public_key) == 33
            and public_key[0] in (2, 3)
            and public_key_to_address(public_key) == owner_address
            and verify_signature(public_key, message, signature))



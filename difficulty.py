
def bits_to_target(bits):

    if not 0 <= bits <= 0xFFFFFFFF:
        raise ValueError("Invalid nBits size")

    exponent = bits >> 24

    coefficient = bits & 0x007FFFFF

    if bits & 0x00800000:
        raise ValueError("Negative target")

    if exponent <= 3:

        target = coefficient >> (8 * (3 - exponent))

    else:

        target = coefficient << (8 * (exponent - 3))

    if not 0 < target < 2**256:
        raise ValueError("Invalid target")

    return target


def check_proof_of_work(hash_value, bits):

    target = bits_to_target(bits)

    hash_number = int(hash_value, 16)

    return 0 <= hash_number <= target


if __name__ == "__main__":

    bits = 0x1F00FFFF

    target = bits_to_target(bits)

    print("nBits:", hex(bits))

    print("Target:", f"{target:064x}")

    print("Expected attempts:", 2**256 / (target + 1))

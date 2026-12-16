
def bits_to_target(bits):

    if type(bits) is not int or not 0 <= bits <= 0xFFFFFFFF:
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


def target_to_bits(target):
    if type(target) is not int or not 0 < target < 2**256:
        raise ValueError("Invalid target")
    size = (target.bit_length() + 7) // 8
    if size <= 3:
        coefficient = target << (8 * (3 - size))
    else:
        coefficient = target >> (8 * (size - 3))
    if coefficient & 0x00800000:
        coefficient >>= 8
        size += 1
    return (size << 24) | coefficient


def expected_bits(history):
    from common.config import INITIAL_BITS, BLOCK_INTERVAL, DIFFICULTY_INTERVAL, RETARGET_FACTOR
    height = len(history)
    if height == 0:
        return INITIAL_BITS
    previous = history[-1].header
    if height % DIFFICULTY_INTERVAL:
        return previous.bits
    # N blocks contain N-1 measured timestamp gaps.
    first = history[-DIFFICULTY_INTERVAL].header
    expected = (DIFFICULTY_INTERVAL - 1) * BLOCK_INTERVAL
    elapsed = previous.timestamp - first.timestamp
    old_target = bits_to_target(previous.bits)
    if elapsed * RETARGET_FACTOR < expected:
        target = old_target // RETARGET_FACTOR
    elif elapsed > expected * RETARGET_FACTOR:
        target = old_target * RETARGET_FACTOR
    else:
        target = old_target * elapsed // expected
    target = max(1, min(target, bits_to_target(INITIAL_BITS)))
    return target_to_bits(target)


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

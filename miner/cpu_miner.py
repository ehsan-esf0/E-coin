
import time

from common.config import MAX_NONCE
from common.difficulty import bits_to_target


def mine(header):

    target = bits_to_target(header.bits)

    start_time = time.perf_counter()

    attempts = 0

    for nonce in range(MAX_NONCE + 1):

        header.nonce = nonce

        hash_value = header.calculate_hash()

        attempts += 1

        if int(hash_value, 16) <= target:

            elapsed = time.perf_counter() - start_time

            print("Block mined!")
            print("Nonce:", nonce)
            print("Hash:", hash_value)
            print("Attempts:", attempts)
            print("Time:", round(elapsed, 6), "seconds")
            print("Hash rate:", round(attempts / elapsed), "H/s")

            return nonce

    return None

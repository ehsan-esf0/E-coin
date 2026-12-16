
from common.config import (
    COIN,
    INITIAL_REWARD,
    HALVING_INTERVAL
)


def get_block_subsidy(height):

    if height < 0:
        raise ValueError("Invalid block height")

    if height == 0:
        return 0

    halvings = height // HALVING_INTERVAL

    return INITIAL_REWARD >> halvings


def format_amount(amount):

    whole = amount // COIN

    fraction = amount % COIN

    return f"{whole}.{fraction:08d}"


if __name__ == "__main__":

    for height in [0, 1, 999, 1000, 2000, 3000]:

        reward = get_block_subsidy(height)

        print(
            height,
            format_amount(reward),
            "EC"
        )

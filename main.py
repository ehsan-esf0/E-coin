
from blockchain import Blockchain
from miner import mine
from monetary import format_amount


chain = Blockchain()

print("E-Coin network started")

miners = [
    "Ali",
    "Reza",
    "Ali",
    "Sara",
    "Ali",
    "Ehsan"
]


for miner_name in miners:

    print("\nMiner:", miner_name)

    candidate = chain.create_candidate_block(
        miner_name
    )

    nonce = mine(candidate.header)

    if nonce is None:

        print("Mining failed")

        break

    candidate.hash = candidate.calculate_hash()

    if chain.add_block(candidate):

        print("Block accepted")

        reward = candidate.transactions[0].amount

        print(
            "Reward:",
            format_amount(reward),
            "EC"
        )

    else:

        print("Block rejected")

        break


print("\n========== BALANCES ==========\n")

for name in ["Ehsan", "Ali", "Reza", "Sara"]:

    chain.display_balance(name)

    print("-" * 40)


print(
    "Total supply:",
    format_amount(chain.get_total_supply()),
    "EC"
)

print("Blockchain valid:", chain.is_valid())

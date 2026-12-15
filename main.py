
from blockchain import Blockchain
from wallet import Wallet
from miner import mine
from monetary import format_amount


chain = Blockchain()

wallets = {
    "Ali": Wallet(),
    "Reza": Wallet(),
    "Sara": Wallet(),
    "Ehsan": Wallet()
}


print("E-Coin network started")

print("\n========== WALLETS ==========\n")

for name, wallet in wallets.items():

    print("Name:", name)

    wallet.display()

    print("-" * 50)


miners = [
    "Ali",
    "Reza",
    "Ali",
    "Sara",
    "Ali",
    "Ehsan"
]


for name in miners:

    wallet = wallets[name]

    address = wallet.get_address()

    print("\nMiner:", name)

    print("Reward address:", address)

    candidate = chain.create_candidate_block(
        address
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

for name, wallet in wallets.items():

    address = wallet.get_address()

    print("Name:", name)

    chain.display_balance(address)

    print("-" * 50)


print(
    "Total supply:",
    format_amount(chain.get_total_supply()),
    "EC"
)

print("Blockchain valid:", chain.is_valid())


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


miners = [
    "Ali",
    "Reza",
    "Ali",
    "Sara",
    "Ali",
    "Ehsan"
]


print("E-Coin network started")


for name in miners:

    address = wallets[name].get_address()

    print("\nMiner:", name)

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

        print(
            "Reward:",
            format_amount(
                candidate.transactions[0].amount
            ),
            "EC"
        )

    else:

        print("Block rejected")

        break


print("\n========== BALANCES ==========\n")

for name, wallet in wallets.items():

    print("Name:", name)

    chain.display_balance(
        wallet.get_address()
    )

    print("-" * 50)


chain.display_utxos()


print("\n========== NETWORK ==========\n")

print("Block height:", len(chain.chain) - 1)

print(
    "Total supply:",
    format_amount(chain.get_total_supply()),
    "EC"
)

print(
    "UTXO value:",
    format_amount(
        chain.utxo_set.get_total_value()
    ),
    "EC"
)

print("Blockchain valid:", chain.is_valid())

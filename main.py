
from blockchain import Blockchain
from miner import mine


chain = Blockchain()

print("E-Coin network started!")

print("Genesis hash:", chain.get_latest_block().hash)

print("Blockchain valid:", chain.is_valid())


for i in range(1, 4):

    print("\nMining block", i)

    candidate = chain.create_candidate_block([
        f"E-Coin block number {i}"
    ])

    nonce = mine(candidate.header)

    if nonce is None:

        print("Nonce range exhausted")

        break

    candidate.hash = candidate.calculate_hash()

    if chain.add_block(candidate):

        print("Node: Block accepted")

    else:

        print("Node: Block rejected")

        break


print("\nComplete blockchain:\n")

chain.display()

print("Total blocks:", len(chain.chain))

print("Blockchain valid:", chain.is_valid())

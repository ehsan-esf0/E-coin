from blockchain import Blockchain
from wallet import Wallet
from miner import mine
from config import COIN
from monetary import format_amount


def mine_block(chain, wallet, transactions=None):
    candidate = chain.create_candidate_block(wallet.get_address(), transactions)
    if mine(candidate.header) is None:
        raise RuntimeError("Mining failed")
    candidate.hash = candidate.calculate_hash()
    if not chain.add_block(candidate):
        raise RuntimeError("Block rejected")
    return candidate


def main():
    chain = Blockchain()
    ali, reza, ehsan = Wallet(), Wallet(), Wallet()
    mine_block(chain, ali)
    for _ in range(4):
        mine_block(chain, ehsan)
    tx = ali.create_transaction(chain, reza.get_address(), 15 * COIN, COIN)
    chain.submit_transaction(tx)
    print("Pending transactions:", len(chain.mempool))
    print("Ali available:", format_amount(chain.get_available_balance(ali.get_address())))
    child = reza.create_transaction(chain, ehsan.get_address(), 5 * COIN, COIN, include_pending=True)
    chain.submit_transaction(child)
    block = mine_block(chain, ehsan)
    print("Pending after mining:", len(chain.mempool))
    print("Miner reward:", format_amount(block.transactions[0].amount), "EC")
    for name, wallet in [("Ali", ali), ("Reza", reza), ("Ehsan", ehsan)]:
        print(name)
        chain.display_balance(wallet.get_address())
    print("Total supply:", format_amount(chain.get_total_supply()), "EC")
    print("Blockchain valid:", chain.is_valid())
    chain.display_utxos()


if __name__ == "__main__":
    main()

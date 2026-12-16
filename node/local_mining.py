from miner.cpu_miner import mine


def mine_block(chain, wallet, transactions=None):
    candidate = chain.create_candidate_block(wallet.get_address(), transactions)
    if mine(candidate.header) is None:
        raise RuntimeError("Mining failed")
    candidate.hash = candidate.calculate_hash()
    if not chain.add_block(candidate):
        raise RuntimeError("Block rejected")
    return candidate



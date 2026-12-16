import argparse
from blockchain import Blockchain
from wallet import Wallet
from main import mine_block
from monetary import format_amount


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', default='ecoin.db')
    parser.add_argument('--mine', action='store_true')
    args = parser.parse_args()
    chain = Blockchain(args.db)
    print('Loaded height:', len(chain.chain) - 1)
    if args.mine:
        wallet = Wallet()
        print('WARNING: temporary demo wallet; private key is not saved.')
        print('Reward address:', wallet.get_address())
        mine_block(chain, wallet)
    print('Current height:', len(chain.chain) - 1)
    print('Supply:', format_amount(chain.get_total_supply()), 'EC')
    print('Valid:', chain.is_valid())


if __name__ == '__main__':
    main()

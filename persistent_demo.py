import argparse
from getpass import getpass
from node.blockchain import Blockchain
from wallet import Wallet
from node.local_mining import mine_block
from common.monetary import format_amount


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', default='ecoin.db')
    parser.add_argument('--wallet', default='miner.pem')
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument('--create-wallet', action='store_true')
    actions.add_argument('--mine', action='store_true')
    actions.add_argument('--show-wallet', action='store_true')
    args = parser.parse_args()
    if args.create_wallet:
        password = getpass('New wallet password: ')
        if len(password) < 12:
            parser.error('Choose a strong password of at least 12 characters')
        if password != getpass('Repeat password: '):
            parser.error('Passwords do not match')
        wallet = Wallet()
        wallet.save(args.wallet, password)
        print('Saved wallet:', args.wallet)
        print('Address:', wallet.get_address())
        return
    wallet = None
    if args.mine or args.show_wallet:
        wallet = Wallet.load(args.wallet, getpass('Wallet password: '))
    chain = Blockchain(args.db)
    print('Loaded height:', len(chain.chain) - 1)
    if args.mine:
        mine_block(chain, wallet)
    if wallet is not None:
        print('Address:', wallet.get_address())
        chain.display_balance(wallet.get_address())
    print('Current height:', len(chain.chain) - 1)
    print('Supply:', format_amount(chain.get_total_supply()), 'EC')
    print('Valid:', chain.is_valid())


if __name__ == '__main__':
    main()

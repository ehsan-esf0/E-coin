from decimal import Decimal, InvalidOperation
from pathlib import Path
from node.blockchain import Blockchain
from common.config import COIN
from common.transaction import CoinbaseTransaction, Transaction
from wallet import Wallet
from node.local_mining import mine_block


def units(text):
    try:
        value = Decimal(text)
        if not value.is_finite() or value < 0 or value > Decimal(2**64-1)/COIN:
            raise ValueError('Invalid amount')
        scaled = value * COIN
        if scaled != scaled.to_integral_value():
            raise ValueError('Use at most eight decimal places')
        return int(scaled)
    except InvalidOperation as exc:
        raise ValueError('Invalid amount') from exc


class WalletService:
    def __init__(self, db):
        self.chain = Blockchain(db)
        self.wallet = None
        self.path = None

    def create(self, path, password):
        if len(password) < 12:
            raise ValueError('Use a strong password of at least 12 characters')
        wallet = Wallet()
        wallet.save(path, password)
        self.wallet, self.path = wallet, Path(path)

    def unlock(self, path, password):
        wallet = Wallet.load(path, password)
        self.wallet, self.path = wallet, Path(path)

    def lock(self):
        self.wallet = self.path = None

    def address(self):
        if self.wallet is None:
            raise ValueError('Unlock a wallet first')
        return self.wallet.get_address()

    def balances(self):
        a = self.address()
        confirmed = self.chain.get_balance(a)
        mature = self.chain.get_mature_balance(a)
        available = self.chain.get_available_balance(a)
        projected = self.chain.mempool.projected_utxos(self.chain.utxo_set, len(self.chain.chain)).get_balance(a)
        return confirmed, available, confirmed-mature, projected-confirmed

    def send(self, recipient, amount, fee):
        self.address()
        tx = self.wallet.create_transaction(self.chain, recipient, units(amount), units(fee))
        return self.chain.submit_transaction(tx)

    def mine(self):
        self.address()
        return mine_block(self.chain, self.wallet)

    def backup(self, path, password):
        self.address()
        if len(password) < 12:
            raise ValueError('Use at least 12 characters')
        self.wallet.save(path, password)

    def history(self):
        a = self.address()
        outputs = {}
        rows = []
        def visit(tx, status):
            txid = tx.calculate_hash()
            if isinstance(tx, CoinbaseTransaction):
                outputs[(txid, 0)] = (tx.recipient, tx.amount)
                if tx.recipient == a:
                    rows.append((status, 'Mining reward', tx.amount, txid))
            elif isinstance(tx, Transaction):
                spent = sum(outputs.get(i.get_outpoint(), ('', 0))[1] for i in tx.inputs if outputs.get(i.get_outpoint(), ('', 0))[0] == a)
                received = 0
                for index, out in enumerate(tx.outputs):
                    outputs[(txid,index)] = (out.recipient,out.amount)
                    if out.recipient == a:
                        received += out.amount
                if spent or received:
                    rows.append((status, 'Sent / self' if spent else 'Received', received-spent, txid))
        for height, block in enumerate(self.chain.chain):
            for tx in block.transactions:
                if not isinstance(tx,str):
                    visit(tx, f'{len(self.chain.chain)-height} conf.')
        for tx in self.chain.mempool.select(self.chain.utxo_set, len(self.chain.chain), len(self.chain.mempool)):
            visit(tx, 'Pending')
        return list(reversed(rows))

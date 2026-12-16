from decimal import Decimal, InvalidOperation
from pathlib import Path
from common.config import COIN
from wallet import Wallet
from wallet.client import NodeClient
from common.codec import encode_transaction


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
    def __init__(self, base="http://127.0.0.1:8000"):
        self.client = NodeClient(base)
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

    def snapshot(self):
        return self.client.wallet(self.address())

    def balances(self):
        d = self.snapshot()
        return d['confirmed'], d['available'], d['immature'], d['pending_net']

    def history(self):
        return self.snapshot()['history']

    def send(self, recipient, amount, fee):
        d = self.client.utxos(self.address())
        tx = self.wallet.sign_from_utxos(d['outputs'], d['spending_height'], recipient, units(amount), units(fee))
        return self.client.submit(encode_transaction(tx))['txid']

    def backup(self, path, password):
        self.address()
        if len(password) < 12:
            raise ValueError('Use at least 12 characters')
        self.wallet.save(path, password)


from copy import deepcopy
from common.transaction import Transaction


class Mempool:
    def __init__(self):
        self._entries = {}
        self._reserved = set()

    def __len__(self):
        return len(self._entries)

    def is_reserved(self, outpoint):
        return outpoint in self._reserved

    def projected_utxos(self, confirmed, height):
        working = deepcopy(confirmed)
        for tx, fee, size in self._entries.values():
            working.apply_transaction(tx, height)
        return working

    def add(self, tx, confirmed, height):
        if type(tx) is not Transaction:
            raise ValueError('Expected normal transaction')
        tx = deepcopy(tx)
        txid = tx.calculate_hash()
        if txid in self._entries:
            raise ValueError('Transaction already pending')
        if len(self) >= 1000:
            raise ValueError('Mempool full')
        for item in tx.inputs:
            if self.is_reserved(item.get_outpoint()):
                raise ValueError('Input already reserved')
        working = self.projected_utxos(confirmed, height)
        fee = working.apply_transaction(tx, height)
        self._entries[txid] = (tx, fee, len(tx.serialize()))
        self._reserved.update(i.get_outpoint() for i in tx.inputs)
        return txid

    def select(self, confirmed, height, limit=100):
        from fractions import Fraction
        if type(limit) is not int or limit < 0:
            raise ValueError('Invalid transaction limit')
        working = deepcopy(confirmed)
        remaining = sorted(self._entries.values(),
                           key=lambda e: Fraction(e[1], e[2]), reverse=True)
        selected = []
        while remaining and len(selected) < limit:
            for i, (tx, fee, size) in enumerate(remaining):
                try:
                    working.apply_transaction(tx, height)
                except ValueError:
                    continue
                selected.append(deepcopy(tx))
                remaining.pop(i)
                break
            else:
                break
        return selected

    def reconciled(self, confirmed, height, included=()):
        fresh = Mempool()
        included = set(included)
        for txid, (tx, fee, size) in self._entries.items():
            if txid in included:
                continue
            try:
                fresh.add(tx, confirmed, height)
            except ValueError:
                continue
        return fresh

    def entries(self):
        from common.codec import encode_transaction
        return [dict(txid=txid, fee=fee, size=size, transaction=encode_transaction(tx))
                for txid, (tx, fee, size) in self._entries.items()]

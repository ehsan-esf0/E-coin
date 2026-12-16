
from copy import deepcopy

from common.config import COINBASE_MATURITY
from common.monetary import format_amount
from common.crypto import is_valid_address, verify_ownership
from common.transaction import Transaction


class UTXO:

    def __init__(
        self,
        txid,
        index,
        amount,
        recipient,
        height,
        coinbase=False
    ):

        self.txid = txid
        self.index = index
        self.amount = amount
        self.recipient = recipient
        self.height = height
        self.coinbase = coinbase


    def get_outpoint(self):

        return (self.txid, self.index)


    def is_mature(self, spending_height):

        if spending_height < self.height:
            return False

        if not self.coinbase:
            return True

        return (
            spending_height - self.height
            >= COINBASE_MATURITY
        )


    def __repr__(self):

        return (
            f"UTXO(txid={self.txid}, "
            f"index={self.index}, "
            f"amount={format_amount(self.amount)} EC, "
            f"recipient={self.recipient}, "
            f"height={self.height}, "
            f"coinbase={self.coinbase})"
        )


class UTXOSet:

    def __init__(self):

        self.utxos = {}


    def add(self, utxo):

        if type(utxo) is not UTXO:
            raise ValueError("Invalid UTXO")

        if type(utxo.amount) is not int:
            raise ValueError("Invalid amount")

        if not 0 <= utxo.amount <= 0xFFFFFFFFFFFFFFFF:
            raise ValueError("Invalid amount")

        if not is_valid_address(utxo.recipient):
            raise ValueError("Invalid recipient")

        if not isinstance(utxo.txid, str):
            raise ValueError("Invalid TXID")

        raw_txid = bytes.fromhex(utxo.txid)

        if len(raw_txid) != 32:
            raise ValueError("Invalid TXID")

        if raw_txid.hex() != utxo.txid:
            raise ValueError("Invalid TXID format")

        if type(utxo.index) is not int:
            raise ValueError("Invalid output index")

        if not 0 <= utxo.index <= 0xFFFFFFFF:
            raise ValueError("Invalid output index")

        if type(utxo.height) is not int:
            raise ValueError("Invalid height")

        if utxo.height < 0:
            raise ValueError("Invalid height")

        if type(utxo.coinbase) is not bool:
            raise ValueError("Invalid coinbase flag")

        outpoint = utxo.get_outpoint()

        if outpoint in self.utxos:
            raise ValueError("Duplicate outpoint")

        self.utxos[outpoint] = deepcopy(utxo)


    def get(self, txid, index):

        return deepcopy(
            self.utxos.get((txid, index))
        )


    def exists(self, txid, index):

        return (txid, index) in self.utxos


    def spend(self, txid, index, spending_height):

        outpoint = (txid, index)

        utxo = self.utxos.get(outpoint)

        if utxo is None:
            raise ValueError("Output does not exist")

        if not utxo.is_mature(spending_height):
            raise ValueError("Output is immature")

        return self.utxos.pop(outpoint)


    def get_utxos(self, recipient):

        return [
            deepcopy(utxo)
            for utxo in self.utxos.values()
            if utxo.recipient == recipient
        ]


    def get_balance(self, recipient):

        balance = 0

        for utxo in self.utxos.values():

            if utxo.recipient == recipient:

                balance += utxo.amount

        return balance


    def get_mature_balance(
        self,
        recipient,
        spending_height
    ):

        balance = 0

        for utxo in self.utxos.values():

            if utxo.recipient != recipient:
                continue

            if utxo.is_mature(spending_height):

                balance += utxo.amount

        return balance


    def get_total_value(self):

        return sum(
            utxo.amount
            for utxo in self.utxos.values()
        )


    def snapshot(self):

        return {
            outpoint: (
                utxo.amount,
                utxo.recipient,
                utxo.height,
                utxo.coinbase
            )
            for outpoint, utxo in self.utxos.items()
        }


    def display(self):

        print("\n========== UTXO DATABASE ==========")

        for outpoint, utxo in self.utxos.items():

            print("TXID:", outpoint[0])

            print("Output index:", outpoint[1])

            print("Recipient:", utxo.recipient)

            print("Amount:", format_amount(utxo.amount), "EC")

            print("Height:", utxo.height)

            print("Coinbase:", utxo.coinbase)

            print("-" * 50)

        print("Total UTXOs:", len(self.utxos))

        print(
            "Total value:",
            format_amount(self.get_total_value()),
            "EC"
        )

    def validate_transaction(self, tx, spending_height):
        if type(tx) is not Transaction:
            raise ValueError("Invalid transaction type")
        tx.serialize()
        seen = set()
        total_input = 0
        for i, tx_input in enumerate(tx.inputs):
            outpoint = tx_input.get_outpoint()
            if outpoint in seen:
                raise ValueError("Duplicate input")
            seen.add(outpoint)
            utxo = self.get(*outpoint)
            if utxo is None:
                raise ValueError("Input does not exist")
            if not utxo.is_mature(spending_height):
                raise ValueError("Immature input")
            if not verify_ownership(utxo.recipient, tx_input.public_key,
                                    tx.signing_message(i), tx_input.signature):
                raise ValueError("Invalid ownership or signature")
            total_input += utxo.amount
        total_output = sum(output.amount for output in tx.outputs)
        if total_output > total_input:
            raise ValueError("Outputs exceed inputs")
        return total_input - total_output

    def apply_transaction(self, tx, spending_height):
        fee = self.validate_transaction(tx, spending_height)
        txid = tx.calculate_hash()
        updated = deepcopy(self)
        for index in range(len(tx.outputs)):
            if updated.exists(txid, index):
                raise ValueError("Output already exists")
        for tx_input in tx.inputs:
            updated.spend(tx_input.txid, tx_input.index, spending_height)
        for index, output in enumerate(tx.outputs):
            updated.add(UTXO(txid, index, output.amount, output.recipient, spending_height))
        self.utxos = updated.utxos
        return fee

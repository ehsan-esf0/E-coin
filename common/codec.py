from common.transaction import CoinbaseTransaction, Transaction, TransactionInput, TransactionOutput

def encode_transaction(tx):
    if type(tx) is str:
        return {'type': 'message', 'message': tx}
    if type(tx) is CoinbaseTransaction:
        return {'type': 'coinbase', 'height': tx.height,
                'recipient': tx.recipient, 'amount': tx.amount}
    if type(tx) is Transaction:
        return {'type': 'normal', 'version': tx.version,
                'inputs': [{'txid': i.txid, 'index': i.index,
                            'public_key': i.public_key.hex(),
                            'signature': i.signature.hex()} for i in tx.inputs],
                'outputs': [{'amount': o.amount, 'recipient': o.recipient}
                            for o in tx.outputs]}
    raise ValueError('Unknown transaction type')


def decode_transaction(data):
    kind = data['type']
    if kind == 'message':
        if type(data['message']) is not str:
            raise ValueError('Invalid message')
        return data['message']
    if kind == 'coinbase':
        return CoinbaseTransaction(data['height'], data['recipient'], data['amount'])
    if kind == 'normal':
        tx = Transaction([TransactionInput(i['txid'], i['index'],
                         bytes.fromhex(i['public_key']), bytes.fromhex(i['signature']))
                          for i in data['inputs']],
                         [TransactionOutput(o['amount'], o['recipient']) for o in data['outputs']])
        tx.version = data['version']
        return tx
    raise ValueError('Unknown transaction type')



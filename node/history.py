from common.transaction import CoinbaseTransaction, Transaction

def history(chain, a):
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
    for height, block in enumerate(chain.chain):
        for tx in block.transactions:
            if not isinstance(tx,str):
                visit(tx, f'{len(chain.chain)-height} conf.')
    for tx in chain.mempool.select(chain.utxo_set, len(chain.chain), len(chain.mempool)):
        visit(tx, 'Pending')
    return list(reversed(rows))

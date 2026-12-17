"""Read-only server-rendered explorer, sharing the node's live chain."""
from html import escape
from urllib.parse import parse_qs, urlencode
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
import sqlite3
from contextlib import closing
import json
from common.config import COIN, INITIAL_BITS
from common.difficulty import bits_to_target, expected_bits
from common.crypto import is_valid_address
from common.block import double_sha256, serialize_transaction
from common.codec import encode_transaction
from node.history import history


def e(x): return escape(str(x), quote=True)
def money(n):
    whole, frac = divmod(abs(n), COIN)
    return f'{"-" if n<0 else ""}{whole:,}.{frac:08d} EC'
def link(path, label): return f'<a href="{e(path)}">{e(label)}</a>'
def txid(tx): return double_sha256(serialize_transaction(tx))[::-1].hex()
def table(headers, rows):
    return '<div class="scroll"><table><thead><tr>'+''.join(f'<th>{e(h)}</th>' for h in headers)+'</tr></thead><tbody>'+(''.join('<tr>'+''.join(f'<td>{v}</td>' for v in row)+'</tr>' for row in rows) or f'<tr><td colspan="{len(headers)}">No records</td></tr>')+'</tbody></table></div>'
def card(label,value): return f'<article><small>{e(label)}</small><strong>{e(value)}</strong></article>'
def stamp(t): return datetime.fromtimestamp(t,timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
def page(title,body,live=False):
    items=[('', 'Overview','01'),('/blocks','Blocks','02'),('/transactions','Transactions','03'),('/mempool','Mempool','04'),('/network','Network','05'),('/rankings','Leaderboard','06'),('/wallet','My wallet','07')]
    active={'Network overview':'Overview','Recent transactions':'Transactions','Network monitoring':'Network','Engineering rankings':'Leaderboard'}.get(title,title)
    nav=''.join(f'<a href="/explorer{path}"'+(' aria-current="page"' if label==active else '')+f'><span class="nav-index">{num}</span>{label}</a>' for path,label,num in items)
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} | E-Coin</title>{'<meta http-equiv="refresh" content="10">' if live else ''}<link rel="icon" type="image/x-icon" href="/favicon.ico"><link rel="stylesheet" href="/explorer/style.css"></head><body><a class="skip" href="#content">Skip to content</a><aside class="sidebar"><a class="brand" href="/"><img class="brand-mark" src="/explorer/logo.png" width="48" height="48" alt=""><span>E-COIN<small>BLOCKCHAIN PORTAL</small></span></a><p class="nav-label">WORKSPACE</p><nav aria-label="Main navigation">{nav}</nav><div class="sidebar-bottom"><span class="status">● NODE RESPONDING</span><small>Educational proof-of-work network</small></div></aside><div class="workspace"><header><span class="breadcrumb">E-Coin / {e(title)}</span><form action="/explorer/search" role="search"><input name="q" required maxlength="64" placeholder="Search block, transaction or address" aria-label="Search blockchain"><button>Search</button></form></header><main id="content"><div class="topline"><span class="eyebrow">PUBLIC LEDGER / NETWORK</span><span>{e(stamp(datetime.now(timezone.utc).timestamp()))}</span></div><h1>{e(title)}</h1>{body}</main><footer><span>E-Coin · Educational blockchain</span><span>{'Refreshes every 10 seconds' if live else 'Node snapshot at request time'} · <a href="/explorer/network">Network details</a></span></footer></div></body></html>'''

def blocks(chain, offset=0):
    end=len(chain.chain)-offset
    return table(['Height','Hash','Timestamp','Transactions','Nonce'],[(link(f'/explorer/block/{i}',i),link(f'/explorer/block/{i}',b.hash),e(stamp(b.header.timestamp)),e(len(b.transactions)),e(b.header.nonce)) for i,b in reversed(list(enumerate(chain.chain[max(0,end-20):end],max(0,end-20))))]) if end>0 else '<p>No blocks.</p>'
def txlink(t): return link('/explorer/tx/'+t,t)
def rankings(path,profile,mode):
    if not path or not Path(path).is_file(): return [],[]
    with closing(sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True,timeout=1)) as db:
        profiles=[r[0] for r in db.execute('SELECT DISTINCT profile FROM results WHERE mode=? ORDER BY profile',(mode,))]
        rows=db.execute('SELECT s.id,s.name,r.attempts,r.elapsed_ns,r.area FROM results r JOIN students s ON s.id=r.student WHERE r.profile=? AND r.mode=?',(profile,mode)).fetchall()
    best={}
    for sid,name,n,t,a in rows:
        if min(n,t,a)<=0: continue
        score=Fraction(256*n*10**9,t*a)
        if sid not in best or score>best[sid][0]: best[sid]=(score,name,n,t,a)
    return profiles,sorted(best.values(),key=lambda r:(-r[0],r[1]))
def render(chain,path,query,dbpath):
    params=parse_qs(query,max_num_fields=10)
    get=lambda k,d='':params.get(k,[d])[0]
    if path=='/explorer/wallet':
        return 200,page('My wallet', """<section class="hero"><h2>Your browser wallet</h2><p>Experimental local signing. Use test coins only. Save an encrypted backup; clearing browser storage can lose your wallet.</p><label for="wallet-password">Wallet password</label><input id="wallet-password" type="password" autocomplete="current-password"><div class="wallet-actions"><button id="wallet-create">Create wallet</button><button id="wallet-unlock">Unlock</button><button id="wallet-export">Export backup</button><button id="wallet-lock">Lock</button></div><label for="wallet-file">Import encrypted JSON backup</label><input id="wallet-file" type="file" accept=".json"><button id="wallet-import">Import</button><p id="wallet-message" role="status">Wallet locked</p></section><section id="wallet-open" hidden><h2>Receive address</h2><p class="hash" id="receive-address"></p><div class="cards"><article>Confirmed<strong id="confirmed">—</strong></article><article>Available<strong id="available">—</strong></article><article>Immature<strong id="immature">—</strong></article><article>Pending net<strong id="pending_net">—</strong></article></div><button id="wallet-refresh">Refresh balance</button><h2>Send EC</h2><div class="wallet-fields"><label>Recipient<input id="recipient" maxlength="50"></label><label>Amount EC<input id="amount" inputmode="decimal"></label><label>Fee EC<input id="fee" value="0.00010000" inputmode="decimal"></label><button id="wallet-send">Review and send</button></div><h2>History</h2><ul id="wallet-history"></ul></section><section><h2>Watch any address</h2><form action="/explorer/search"><input name="q" required maxlength="50" placeholder="EC wallet address"><button>View balance</button></form></section><script src="/explorer/wallet-crypto.js" defer></script><script src="/explorer/wallet-ui.js" defer></script>""")
    if path=='/explorer/transactions':
        rows=[(link(f'/explorer/block/{i}',i),txlink(txid(t)),e(encode_transaction(t)['type'])) for i in range(len(chain.chain)-1,max(-1,len(chain.chain)-21),-1) for t in chain.chain[i].transactions]
        return 200,page('Recent transactions','<p>Confirmed transactions in the latest 20 blocks.</p>'+table(['Block','Transaction ID','Type'],rows[:200]),True)
    if path=='/explorer/network':
        recent=chain.chain[-21:]; gaps=[b.header.timestamp-a.header.timestamp for a,b in zip(recent,recent[1:])]; bits=expected_bits(chain.chain); target=bits_to_target(bits)
        elapsed=sum(gaps); work=sum(2**256/(bits_to_target(b.header.bits)+1) for b in recent[1:]); rate=f'{work/elapsed:,.1f} H/s' if elapsed>0 else 'Not available'
        body='<section class="cards">'+''.join(card(k,v) for k,v in [('Node status','Responding'),('Height',len(chain.chain)-1),('Estimated network hash rate',rate),('Mean block interval',f'{elapsed/len(gaps):.1f} s' if gaps else 'Not available'),('Next bits',f'{bits:08x}'),('Pending transactions',len(chain.mempool))])+'</section><p class="note">Hash rate is estimated from expected work and elapsed block timestamps over up to 20 intervals. It is not measured miner telemetry.</p><h2>Next target</h2><p class="hash">'+f'{target:064x}'+'</p><h2>Recent block intervals</h2>' + table(['Height','Seconds'],[(e(len(chain.chain)-len(gaps)+i),e(g)) for i,g in enumerate(gaps)])
        return 200,page('Network monitoring',body,True)
    if path=='/explorer':
        bits=expected_bits(chain.chain); target=bits_to_target(bits); recent=chain.chain[-21:]; avg=(recent[-1].header.timestamp-recent[0].header.timestamp)/(len(recent)-1) if len(recent)>1 else None
        body='<section class="hero"><p class="eyebrow">OPEN LEDGER / LIVE NETWORK</p><h2>Explore the E-Coin blockchain.</h2><p>Track blocks, transactions and your public wallet balance directly from the node.</p><a class="cta" href="/explorer/wallet">View my wallet</a></section><section class="cards">'+''.join(card(k,v) for k,v in [('Block height',len(chain.chain)-1),('Issued supply',money(chain.get_total_supply())),('Pending transactions',len(chain.mempool)),('Next difficulty',f'{bits_to_target(INITIAL_BITS)/target:,.4g} ×'),('Mean recent block interval',f'{avg:.1f} s' if avg is not None else 'Not available'),('Expected hashes / success',f'{2**256/(target+1):,.3g}')])+'</section><h2>Next mining target</h2><p class="hash">'+f'{target:064x} · bits {bits:08x}'+'</p><h2>Latest blocks</h2>'+blocks(chain)
        gaps=[b.header.timestamp-a.header.timestamp for a,b in zip(recent,recent[1:])]
        chart='<section class="activity"><div class="section-heading"><h2>Block production</h2><a href="/explorer/network">Network details →</a></div><p class="note">Recent confirmed block intervals · seconds</p>'
        if gaps:
            ceiling=max(1,max(gaps)); chart+=''.join(f'<div class="interval"><span>#{len(chain.chain)-len(gaps)+i}</span><meter min="0" max="{ceiling}" value="{max(0,g)}">{g}</meter><span>{g} s</span></div>' for i,g in enumerate(gaps[-10:],start=max(0,len(gaps)-10)))
        else: chart+='<p class="empty">Waiting for the first mined block. Activity will appear here automatically.</p>'
        chart+='</section>'
        body=body.replace('<h2>Next mining target</h2>',chart+'<h2>Next mining target</h2>')
        return 200,page('Network overview',body,True)
    if path=='/explorer/blocks':
        offset=int(get('offset','0')); 
        if offset<0: raise ValueError('Invalid offset')
        return 200,page('Blocks',blocks(chain,offset)+link('/explorer/blocks?offset='+str(max(0,offset-20)),'Newer')+' · '+link('/explorer/blocks?offset='+str(offset+20),'Older'))
    if path=='/explorer/search':
        q=get('q').strip()
        if is_valid_address(q): return render(chain,'/explorer/address/'+q,'',dbpath)
        if q.isascii() and q.isdecimal(): return render(chain,'/explorer/block/'+q,'',dbpath)
        if len(q)==64 and all(c in '0123456789abcdefABCDEF' for c in q):
            q=q.lower()
            for i,b in enumerate(chain.chain):
                if b.hash==q: return render(chain,f'/explorer/block/{i}','',dbpath)
            return render(chain,'/explorer/tx/'+q,'',dbpath)
        raise ValueError('Enter a block height, hash, transaction ID or wallet address')
    if path.startswith('/explorer/block/'):
        i=int(path.rsplit('/',1)[1])
        if 0<=i<len(chain.chain):
            b=chain.chain[i]; h=b.header
            fields=[('Hash',b.hash),('Previous hash',h.previous_hash),('Merkle root',h.merkle_root),('Version',h.version),('Timestamp',stamp(h.timestamp)),('Bits',f'{h.bits:08x}'),('Target',f'{bits_to_target(h.bits):064x}'),('Nonce',h.nonce),('Confirmations',len(chain.chain)-i)]
            return 200,page(f'Block {i}',table(['Field','Value'],[(e(k),e(v)) for k,v in fields])+'<h2>Transactions</h2>'+table(['ID','Type'],[(txlink(txid(t)),e(encode_transaction(t)['type'])) for t in b.transactions]))
    if path.startswith('/explorer/tx/'):
        q=path.rsplit('/',1)[1]
        for i,b in enumerate(chain.chain):
            for t in b.transactions:
                if txid(t)==q: return 200,page('Transaction',f'<p class="hash">{e(q)}</p><p>Confirmed in {link(f"/explorer/block/{i}",f"block {i}")}</p><pre>{e(json.dumps(encode_transaction(t),indent=2))}</pre>')
        for r in chain.mempool.entries():
            if r['txid']==q: return 200,page('Pending transaction',f'<p class="hash">{e(q)}</p><pre>{e(json.dumps(r,indent=2))}</pre>')
    if path.startswith('/explorer/address/'):
        a=path.rsplit('/',1)[1]
        if not is_valid_address(a): raise ValueError('Invalid wallet address')
        confirmed=chain.get_balance(a); mature=chain.get_mature_balance(a); available=sum(u.amount for u in chain.get_available_utxos(a)); projected=chain.mempool.projected_utxos(chain.utxo_set,len(chain.chain)).get_balance(a)
        return 200,page('Wallet address',f'<p class="hash">{e(a)}</p><section class="cards">'+''.join(card(k,money(v)) for k,v in [('Confirmed',confirmed),('Available',available),('Immature',confirmed-mature),('Pending net',projected-confirmed)])+'</section><h2>History</h2>'+table(['Status','Type','Net amount','Transaction'],[(e(s),e(k),e(money(n)),txlink(t)) for s,k,n,t in history(chain,a)]))
    if path=='/explorer/mempool':
        return 200,page('Mempool',table(['Transaction','Fee','Bytes'],[(txlink(r['txid']),e(money(r['fee'])),e(r['size'])) for r in chain.mempool.entries()]),True)
    if path=='/explorer/rankings':
        mode=get('mode','supervised'); profile=get('profile')
        if mode not in ('demo','supervised','simulation'): raise ValueError('Invalid ranking mode')
        try: profiles,rows=rankings(dbpath,profile,mode)
        except sqlite3.Error: return 503,page('Rankings unavailable','<p>Competition database unavailable.</p>')
        if not profile and profiles: profile=profiles[0]; profiles,rows=rankings(dbpath,profile,mode)
        body='<p>Engineering efficiency: 256 × attempts / (seconds × LUTs). Supervised results rely on instructor attestation.</p>'+link('/explorer/rankings?mode=supervised','Supervised')+' · '+link('/explorer/rankings?mode=demo','Demo')+' · '+link('/explorer/rankings?mode=simulation','Simulation (host time)')+f'<h2>{e(mode)} / {e(profile or "No profile")}</h2>'+ ' · '.join(link('/explorer/rankings?'+urlencode(dict(mode=mode,profile=p)),p) for p in profiles)+table(['Rank','Student','Hashes/s','LUTs','Score'],[(e(i),e(name),e(f'{n*1e9/t:,.0f}'),e(a),e(f'{float(score):,.2f}')) for i,(score,name,n,t,a) in enumerate(rows,1)])
        return 200,page('Engineering rankings',body,True)
    return 404,page('Not found','<p>No matching record.</p>')

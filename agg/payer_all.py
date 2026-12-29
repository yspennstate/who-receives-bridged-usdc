"""Who receives a USDC bridge transfer, per day: the depositor, the signer of the burn
transaction, any account that sent a token in that transaction, or none of them."""
import gzip, json, glob, os, sys, time, collections
sys.path.insert(0, 'wk5')
import pyarrow as pa, pyarrow.compute as pc
from realflow import data
READ = ('arbitrum', 'base', 'ethereum')
s3 = data.filesystem()


def one(path):
    stamp = os.path.basename(path)[1:7]
    day = '20%s-%s-%s' % (stamp[:2], stamp[2:4], stamp[4:])
    out = 'agg/payer/%s.json' % stamp
    if os.path.exists(out):
        return
    ev = json.load(gzip.open(path, 'rt', encoding='utf-8'))['events']
    burns = [b for b in ev['burns'] if b['destination'] in READ]
    signer, paid = {}, collections.defaultdict(set)
    for chain in READ:
        want = pa.array(sorted({b['hash'].lower() for b in burns if b['source'] == chain}))
        if chain == 'ethereum':
            tables = [('v1.0/eth/transactions', 'hash', 'from_address', False),
                      ('v1.0/eth/token_transfers', 'transaction_hash', 'from_address', True)]
        else:
            tables = [('v1.1/sonarx/%s/transactions' % chain, 'TRANSACTION_HASH', 'FROM_ADDRESS', False),
                      ('v1.1/sonarx/%s/transfers' % chain, 'TRANSACTION_HASH', 'FROM_ADDRESS', True)]
        for table, h, f, is_transfer in tables:
            t = data.read(s3, table, day, [h, f], lambda t: pc.is_in(pc.utf8_lower(t[h]), value_set=want), evm=False)
            for x, y in zip(t[h].to_pylist(), t[f].to_pylist()):
                if is_transfer:
                    paid[x.lower()].add(y.lower())
                else:
                    signer[x.lower()] = y.lower()
    rows = []
    for b in burns:
        k, r = b['hash'].lower(), b['recipient'].lower()
        if k not in signer:
            continue
        rows.append([b['source'], b['destination'], b['version'], round(b['amount']), b['sender'].lower(),
                     int(b['sender'].lower() == r), int(signer[k] == r), int(r in paid[k])])
    with open(out + '.part', 'w', encoding='utf-8') as fh:
        json.dump(dict(day=day, burns=len(burns), found=len(rows), rows=rows), fh)
    os.replace(out + '.part', out)


for path in sorted(glob.glob('wk5/results/d26*_events.json.gz'), reverse=True):
    if os.path.exists('agg/payer/STOP'):
        break
    free = next(int(l.split()[1]) // 1048576 for l in open('/proc/meminfo') if l.startswith('MemAvailable'))
    if free < 30:
        time.sleep(300)
        continue
    t0 = time.time()
    try:
        one(path)
        print(os.path.basename(path), 'ok', round(time.time() - t0), flush=True)
    except Exception as e:
        print(os.path.basename(path), 'FAILED', type(e).__name__, str(e)[:160], flush=True)
print('done', flush=True)

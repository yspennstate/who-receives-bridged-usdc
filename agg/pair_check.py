"""Check the two-address shuttle two ways: from the bridge events, and from the chains'
own token-transfer tables (mints from the zero address) for one day."""
import sys, json, gzip, glob, collections
sys.path.insert(0, 'wk5')
import pyarrow as pa, pyarrow.compute as pc
from realflow import data
A = '0x2917956eff0b5eaf030abdb4ef4296df775009ca'
B = '0x1601843c5e9bc251a3272907010afa41fa18347e'
READ = ('arbitrum', 'base', 'ethereum')
done = {json.load(open(f))['day'] for f in glob.glob('agg/payer/*.json')}
S = collections.defaultdict(lambda: [0, 0.0])
tot_n = tot_v = 0
mon = collections.defaultdict(lambda: [0.0, 0.0])
day_amounts = collections.defaultdict(list)
for path in sorted(glob.glob('wk5/results/d26*_events.json.gz')):
    s = path.split('/')[-1][1:7]
    day = '20%s-%s-%s' % (s[:2], s[2:4], s[4:])
    if day not in done:
        continue
    for b in json.load(gzip.open(path, 'rt', encoding='utf-8'))['events']['burns']:
        if b['destination'] not in READ:
            continue
        d, r = b['sender'].lower(), b['recipient'].lower()
        tot_n += 1
        tot_v += b['amount']
        if {d, r} & {A, B}:
            who = {(A, B): 'A>B', (B, A): 'B>A'}.get((d, r), ('A>other' if d == A else 'B>other' if d == B else 'other>A' if r == A else 'other>B'))
            e = S[(who, b['source'], b['destination'], b['version'])]
            e[0] += 1
            e[1] += b['amount']
            if who in ('A>B', 'B>A'):
                mon[day[:7]][who == 'B>A'] += b['amount']
                if day == '2026-11-15':
                    day_amounts[(r, b['destination'])].append(round(b['amount'], 2))
print('all burns', tot_n, 'USDC millions', round(tot_v / 1e6, 1))
for k, (n, v) in sorted(S.items(), key=lambda kv: -kv[1][1]):
    print(k, n, round(v / 1e6, 1))
print('month A>B, B>A (millions)', {m: [round(x / 1e6), round(y / 1e6)] for m, (x, y) in sorted(mon.items())})
pair = sum(v for k, (n, v) in S.items() if k[0] in ('A>B', 'B>A'))
print('pair share of value', round(pair / tot_v, 3))
s3 = data.filesystem()
ZERO = '0x' + '0' * 40
for (r, chain), amounts in day_amounts.items():
    if chain == 'ethereum':
        table, F, To, V, evm = 'v1.0/eth/token_transfers', 'from_address', 'to_address', 'value', False
        tok = 'token_address'
    else:
        table, F, To, V, evm = 'v1.1/sonarx/%s/transfers' % chain, 'FROM_ADDRESS', 'TO_ADDRESS', 'SOURCE_VALUE', False
        tok = 'TOKEN_ADDRESS'
    t = data.read(s3, table, '2026-11-15', [F, To, V, tok], lambda t: pc.equal(pc.utf8_lower(t[To]), r), evm=evm)
    mints = [(str(v), k.lower()) for f, v, k in zip(t[F].to_pylist(), t[V].to_pylist(), t[tok].to_pylist()) if f.lower() in (ZERO, '0x')]
    print('15 Nov', chain, r[:10], 'events', len(amounts), 'sum', round(sum(amounts)),
          '| mints in chain table', len(mints), 'raw sum', round(sum(float(v) for v, _ in mints)), 'tokens', sorted({k[:10] for _, k in mints}))

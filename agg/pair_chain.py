"""One day, chain tables only: USDC arriving at each of the two addresses, by sender,
and how many arrivals equal an event amount."""
import sys, json, gzip, collections
sys.path.insert(0, 'wk5')
import pyarrow.compute as pc
from realflow import data
A = '0x2917956eff0b5eaf030abdb4ef4296df775009ca'
B = '0x1601843c5e9bc251a3272907010afa41fa18347e'
ev = json.load(gzip.open('wk5/results/d261115_events.json.gz', 'rt'))['events']['burns']
s3 = data.filesystem()
for me, other, table, F, To, V, Tok, usdc in (
        (A, B, 'v1.1/sonarx/base/transfers', 'FROM_ADDRESS', 'TO_ADDRESS', 'SOURCE_VALUE', 'TOKEN_ADDRESS',
         '0x833589fcd6edb6e08f4c7c32d4f71b54bda02913'),
        (B, A, 'v1.0/eth/token_transfers', 'from_address', 'to_address', 'value', 'token_address',
         '0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48')):
    t = data.read(s3, table, '2026-11-15', [F, To, V, Tok], lambda t: pc.equal(pc.utf8_lower(t[To]), me), evm=False)
    by = collections.defaultdict(lambda: [0, 0.0])
    got = collections.Counter()
    for f, v, k in zip(t[F].to_pylist(), t[V].to_pylist(), t[Tok].to_pylist()):
        if k.lower() == usdc:
            x = float(v) / 1e6
            by[f.lower()][0] += 1
            by[f.lower()][1] += x
            if set(f.lower()[2:]) <= {'0'}:
                got[round(x, 2)] += 1
    want = collections.Counter(round(b['amount'], 2) for b in ev if b['sender'].lower() == other and b['recipient'].lower() == me)
    print('to', me[:10], 'rows', t.num_rows, '| events from the other', sum(want.values()), '| mint amounts that match', sum((want & got).values()))
    for f, (n, v) in sorted(by.items(), key=lambda kv: -kv[1][1])[:5]:
        print('   from', f[:12], n, round(v))

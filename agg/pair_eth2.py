import sys, json, gzip, collections
sys.path.insert(0, 'wk5')
import pyarrow.compute as pc
from realflow import data
A = '0x2917956eff0b5eaf030abdb4ef4296df775009ca'
B = '0x1601843c5e9bc251a3272907010afa41fa18347e'
USDC = 'a0b86991c6218b36c1d19d4a2e9eb0ce3606eb48'
s3 = data.filesystem()
hit = lambda t: pc.match_substring(pc.utf8_lower(t['to_address']), B[2:])
t = data.read(s3, 'v1.0/eth/token_transfers', '2026-11-15', ['from_address', 'to_address', 'value', 'token_address'], hit, evm=False)
print('sample from/to/token', repr(t['from_address'][0].as_py()), repr(t['to_address'][0].as_py()), repr(t['token_address'][0].as_py()))
ev = json.load(gzip.open('wk5/results/d261115_events.json.gz', 'rt'))['events']['burns']
want = collections.Counter(round(b['amount'], 2) for b in ev if b['sender'].lower() == A and b['recipient'].lower() == B)
got = collections.Counter()
by = collections.defaultdict(lambda: [0, 0.0])
for f, v, k in zip(t['from_address'].to_pylist(), t['value'].to_pylist(), t['token_address'].to_pylist()):
    if k.lower().endswith(USDC):
        x = float(v) / 1e6
        s = f.lower()[-40:]
        by[s][0] += 1
        by[s][1] += x
        if set(s) <= {'0'}:
            got[round(x, 2)] += 1
print('events', sum(want.values()), '| mint amounts that match', sum((want & got).values()))
for s, (n, v) in sorted(by.items(), key=lambda kv: -kv[1][1])[:4]:
    print('   from', s[:10], n, round(v))

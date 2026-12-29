"""Split every burn by whether the depositor has contract code on the source chain.
Code is read with eth_getCode at the latest block from public nodes; an EIP-7702
delegation (0xef0100...) is a key-holding account, not a contract."""
import json, glob, time, urllib.request, collections, os
RPC = {'ethereum': 'https://ethereum-rpc.publicnode.com', 'base': 'https://base-rpc.publicnode.com',
       'arbitrum': 'https://arbitrum-one-rpc.publicnode.com'}
rows = [r for f in sorted(glob.glob('agg/payer/*.json')) for r in json.load(open(f))['rows']]
need = collections.defaultdict(set)
for r in rows:
    need[r[0]].add(r[4].lower())
print('burns', len(rows), 'distinct depositors', {c: len(s) for c, s in need.items()}, flush=True)
cache = json.load(open('agg/code.json')) if os.path.exists('agg/code.json') else {}
start = time.time()
for chain, addrs in need.items():
    todo = sorted(a for a in addrs if chain + a not in cache)
    size = 100
    i = 0
    fails = 0
    while i < len(todo) and time.time() - start < 330:
        part = todo[i:i + size]
        body = json.dumps([{'jsonrpc': '2.0', 'id': k, 'method': 'eth_getCode', 'params': [a, 'latest']} for k, a in enumerate(part)]).encode()
        try:
            req = urllib.request.Request(RPC[chain], body, {'Content-Type': 'application/json', 'User-Agent': 'research-client'})
            got = json.load(urllib.request.urlopen(req, timeout=40))
            for row in got:
                c = row.get('result')
                if c is not None:
                    cache[chain + part[row['id']]] = 0 if c == '0x' or c.startswith('0xef0100') else 1
            if sum(chain + a in cache for a in part) < len(part):
                raise IOError('partial batch')
            i += size
            fails = 0
        except Exception as e:
            fails += 1
            if fails > 6:
                print(chain, 'gave up:', str(e)[:120])
                break
            size = max(20, size // 2)
            time.sleep(2 * fails)
    json.dump(cache, open('agg/code.json', 'w'))
    print(chain, 'known', sum(chain + a in cache for a in addrs), 'of', len(addrs), flush=True)
T = collections.defaultdict(lambda: [0, 0, 0.0, 0.0])      # kind -> n, same, value, same value
for r in rows:
    k = cache.get(r[0] + r[4].lower())
    kind = {1: 'contract', 0: 'key account', None: 'unknown'}[k]
    for key in (kind, kind + ' ' + r[0]):
        e = T[key]
        e[0] += 1
        e[1] += r[5]
        e[2] += r[3]
        e[3] += r[3] * r[5]
for k, (n, s, v, sv) in sorted(T.items()):
    print('%-22s burns %6d  receiver=sender %.3f  USDC M %8.1f  by value %.3f' % (k, n, s / n, v / 1e6, sv / v if v else 0))
json.dump(T, open('agg/code_split.json', 'w'))

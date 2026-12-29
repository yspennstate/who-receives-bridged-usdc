"""For the depositors behind most transfers whose receiver differs: how many addresses receive,
and how concentrated they are. Reads the same days as payer_all.py."""
import gzip, json, glob, collections, hashlib
READ = ('arbitrum', 'base', 'ethereum')
done = {json.load(open(f))['day'] for f in glob.glob('agg/payer/*.json')}
per = collections.defaultdict(lambda: [0, 0, 0.0, collections.Counter()])   # n, differ, usdc differ, recipients
tot = differ = days = 0
rcpt_all = collections.Counter()
for path in sorted(glob.glob('wk5/results/d26*_events.json.gz')):
    s = path.split('/')[-1][1:7]
    if '20%s-%s-%s' % (s[:2], s[2:4], s[4:]) not in done:
        continue
    days += 1
    for b in json.load(gzip.open(path, 'rt', encoding='utf-8'))['events']['burns']:
        if b['destination'] not in READ:
            continue
        d, r = b['sender'].lower(), b['recipient'].lower()
        e = per[d]
        e[0] += 1
        tot += 1
        if d != r:
            e[1] += 1
            e[2] += b['amount']
            e[3][r] += 1
            differ += 1
            rcpt_all[r] += 1
top = sorted(per.items(), key=lambda kv: -kv[1][1])[:20]
out = dict(days=days, burns=tot, differ=differ, top=[])
for d, (n, k, v, c) in top:
    m = c.most_common(10)
    out['top'].append(dict(depositor=d, burns=n, differ=k, usdc_m=round(v / 1e6, 1), receivers=len(c),
                           top1=round(m[0][1] / k, 3), top10=round(sum(x for _, x in m) / k, 3)))
T = out['top']
kinds = collections.Counter()
for t in T:
    kind = 'few' if t['top10'] >= 0.9 else 'many' if t['top10'] < 0.3 else 'mixed'
    kinds[kind] += t['differ']
out['top20_differ'] = sum(t['differ'] for t in T)
out['top20_by_kind'] = dict(kinds)
out['top50_receivers_share_of_differ'] = round(sum(n for _, n in rcpt_all.most_common(50)) / differ, 3)
out['distinct_receivers'] = len(rcpt_all)
json.dump(out, open('agg/fwd_who.json', 'w'), indent=1)
print({k: v for k, v in out.items() if k != 'top'})
for t in T:
    print(t['depositor'], t['burns'], t['differ'], t['usdc_m'], t['receivers'], t['top1'], t['top10'])
print('sha256', hashlib.sha256(open('agg/fwd_who.json', 'rb').read()).hexdigest()[:16])

import json, glob, os, collections, statistics as st, hashlib
files = {}
for f in glob.glob('*/results/d2*_cross.json'):
    files.setdefault(os.path.basename(f), []).append(f)
days, clash = [], []
for name in sorted(files):
    paths = sorted(files[name], key=os.path.getmtime)
    docs = [json.load(open(p, encoding='utf-8')) for p in paths]
    key = lambda d: (d['links']['pairs'], d['rule_on_bridge_events']['found'], d['rule_on_bridge_events']['right'])
    if len({key(d) for d in docs}) > 1:
        clash.append((name, [(p.split('/')[-3], key(d)) for p, d in zip(paths, docs)]))
    days.append(docs[-1])
print('days', len(days), 'first', days[0]['meta']['first_day'], 'last', days[-1]['meta']['first_day'], 'copies_that_differ', len(clash))
for c in clash[:8]:
    print('  differ', c)
rows = []
for d in days:
    l, r = d['links'], d['rule_on_bridge_events']
    rows.append(dict(day=d['meta']['first_day'], pairs=l['pairs'], matchable=l['matchable_burns'], matched=l['matchable_burns_matched'],
                     found=r['found'], right=r['right'], exact=r['exact'],
                     same=sum(v['same_address'] for v in l['routes'].values()),
                     routes=l['routes'], tr=d['account_ledger'] if 'account_ledger' in d else None))
json.dump(rows, open('agg/days.json', 'w'))
def block(label, sel):
    P = sum(x['pairs'] for x in sel); F = sum(x['found'] for x in sel); R = sum(x['right'] for x in sel); E = sum(x['exact'] for x in sel)
    S = sum(x['same'] for x in sel); M = sum(x['matchable'] for x in sel); Mm = sum(x['matched'] for x in sel)
    rec = [x['right'] / x['exact'] for x in sel if x['exact']]
    print('%s days=%d pairs=%d same_addr=%.3f rule_found=%d precision=%.4f recall=%.3f recall_day_min=%.3f med=%.3f max=%.3f burn_matched=%.4f' % (
        label, len(sel), P, S / P, F, R / F, R / E, min(rec), st.median(rec), max(rec), Mm / M))
block('all', rows)
for m in ('2026-08', '2026-09', '2026-10', '2026-11', '2026-12'):
    sel = [x for x in rows if x['day'].startswith(m)]
    if sel:
        block(m, sel)
tot = collections.defaultdict(lambda: [0, 0, 0.0])
for x in rows:
    for k, v in x['routes'].items():
        t = tot[k]; t[0] += v['pairs']; t[1] += v['same_address']; t[2] += v['usdc']
print('route pairs same_addr_share usdc_millions mean_usdc')
for k, (p, s, u) in sorted(tot.items(), key=lambda kv: -kv[1][0]):
    print(' ', k, p, round(s / p, 3), round(u / 1e6, 1), round(u / p))
print('delay keys', {k: (list(v['delay_seconds'])[:8] if isinstance(v['delay_seconds'], dict) else v['delay_seconds']) for k, v in list(days[-1]['links']['routes'].items())[:1]})
print('sha256 days.json', hashlib.sha256(open('agg/days.json', 'rb').read()).hexdigest()[:16])

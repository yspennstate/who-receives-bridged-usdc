import json, glob, collections
D = json.load(open('agg/days.json'))
S = {k: sum(x[k] for x in D) for k in ('pairs', 'found', 'right', 'exact', 'same')}
print(S, 'right/same %.4f' % (S['right'] / S['same']))
have = {x['day'] for x in D}
print('days with no rule test:', sorted({json.load(open(f))['day'] for f in glob.glob('agg/payer/*.json')} - have))
ctl = 0
n = 0
for f in glob.glob('wk*/results/d26*_cross.json'):
    pass
seen = {}
for f in sorted(glob.glob('wk*/results/d26*_cross.json')):
    seen[f.split('/')[-1]] = f
for f in seen.values():
    r = json.load(open(f)).get('rule_on_bridge_events') or {}
    if 'found_with_arrivals_shifted_a_day' in r:
        ctl += r['found_with_arrivals_shifted_a_day']
        n += 1
print('control matches', ctl, 'over', n, 'days')
rows = [r for f in sorted(glob.glob('agg/payer/*.json')) for r in json.load(open(f))['rows']]
pair = ('0x2917956eff0b5eaf030abdb4ef4296df775009ca', '0x1601843c5e9bc251a3272907010afa41fa18347e')
C = json.load(open('agg/code.json'))
T = collections.defaultdict(lambda: [0, 0, 0.0, 0.0])
for r in rows:
    k = {1: 'contract', 0: 'key', None: 'unknown'}[C.get(r[0] + r[4].lower())]
    for key in ('all', k, k + (' pair' if r[4].lower() in pair else ' rest')):
        e = T[key]
        e[0] += 1
        e[1] += r[5]
        e[2] += r[3]
        e[3] += r[3] * r[5]
for k, (m, s, v, sv) in sorted(T.items()):
    print('%-16s %7d %.4f %9.1f %.4f' % (k, m, s / m, v / 1e6, sv / v if v else 0))

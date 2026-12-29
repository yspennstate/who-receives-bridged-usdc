import json, glob, gzip, random
picks = {0: [], 1: []}
bad = 0
rng = random.Random(29122026)
for f in sorted(glob.glob('agg/payer/*.json')):
    d = json.load(open(f))
    ev = json.load(gzip.open('wk5/results/d' + d['day'].replace('-', '')[2:] + '_events.json.gz', 'rt'))
    burns = [b for b in ev['events']['burns'] if b['destination'] in ('arbitrum', 'base', 'ethereum')]
    if len(burns) != len(d['rows']):
        bad += 1
        continue
    for b, r in zip(burns, d['rows']):
        if b['sender'].lower() != r[4]:
            bad += 1
            break
        if r[5] == 0 and rng.random() < 0.002:
            picks[r[6]].append([b['source'], b['hash'], b['recipient'].lower(), r[6]])
print('mismatched days', bad)
for k in (0, 1):
    for row in rng.sample(picks[k], min(30, len(picks[k]))):
        print('S', *row)

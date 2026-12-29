import json, glob, collections
C = json.load(open('agg/code.json'))
rows = [r for f in sorted(glob.glob('agg/payer/*.json')) for r in json.load(open(f))['rows']]
# r[4] sender, r[0] source chain, r[3] amount, r[5] receiver==sender
diff = collections.Counter(r[4].lower() for r in rows if not r[5])
top = [a for a, _ in diff.most_common(20)]
kinds = collections.defaultdict(set)
for r in rows:
    if r[4].lower() in top:
        kinds[r[4].lower()].add(C.get(r[0] + r[4].lower()))
print('top20 diff burns', sum(diff[a] for a in top), 'of', sum(diff.values()))
print('top20 kinds on source chains', collections.Counter(tuple(sorted(map(str, v))) for v in kinds.values()))
print('unknown senders', sum(1 for r in rows if C.get(r[0] + r[4].lower()) is None))
F = json.load(open('agg/fwd_who.json'))
print(type(F).__name__, list(F)[:5] if isinstance(F, dict) else len(F))
print(json.dumps(F)[:2200])

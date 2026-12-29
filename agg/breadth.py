"""Second pass (signer) split by how many different senders the signer has signed for.

Run from the top folder after agg/signer_rule.py."""
import ast, bisect, collections, gzip, json, os, sys
sys.path.insert(0, 'wk5')
os.makedirs('agg/breadth', exist_ok=True)
from realflow import bridges

src = open('agg/signer_rule.py').read()
keep = [n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == 'rule']
exec(compile(ast.Module(body=keep, type_ignores=[]), 'rule', 'exec'))

def load(day):
    stamp = day.replace('-', '')[2:]
    ev = json.load(gzip.open('wk5/results/d%s_events.json.gz' % stamp, 'rt', encoding='utf-8'))['events']
    return ev['burns'], ev['mints'], json.load(open('agg/signer/%s.json' % stamp))

def note(seen, burns, signer):
    for i, b in enumerate(burns):
        g, s = signer[i], b['sender'].lower()
        if g and g != s:
            seen[g].add(s)

bucket = lambda n: '1' if n == 1 else '2-10' if n <= 10 else '11-100' if n <= 100 else 'over 100'

days = sorted(d['day'] for d in json.load(open('agg/days.json')))
overall = collections.defaultdict(set)
for day in days:
    burns, mints, signer = load(day)
    note(overall, burns, signer)

seen = collections.defaultdict(set)
tot = collections.Counter()
for day in days:
    burns, mints, signer = load(day)
    note(seen, burns, signer)          # earlier days and this day
    truth = set(bridges.match_cctp(burns, mints))
    first, second = rule(burns, mints, signer)
    for i, b in enumerate(burns):
        g, s = signer[i], b['sender'].lower()
        if g and g != s:
            tot['offered|' + bucket(len(seen[g]))] += 1
    for p in second:
        k = bucket(len(seen[signer[p[0]]]))
        tot['found|' + k] += 1
        tot['right|' + k] += p in truth
        k = bucket(len(overall[signer[p[0]]]))
        tot['allfound|' + k] += 1
        tot['allright|' + k] += p in truth
    one = [g if g and len(seen[g]) == 1 else None for g in signer]
    f1, s1 = rule(burns, mints, one)
    m1, m2 = rule(burns, mints, one, shift=86400)
    tot.update(exact=len(truth), first=len(first), first_right=len(truth.intersection(first)),
               second=len(second), second_right=len(truth.intersection(second)),
               one=len(s1), one_right=len(truth.intersection(s1)), one_shifted=len(m2))
    print(day, len(second), len(s1), flush=True)

json.dump(dict(days=len(days), total=dict(sorted(tot.items())), signers=len(overall),
               signers_one_sender=sum(len(v) == 1 for v in overall.values())),
          open('agg/breadth/breadth.json', 'w'), indent=1)
print('done')

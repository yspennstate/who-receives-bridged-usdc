"""Run from the top folder after agg/signer_rule.py.

How often the recipient is one the same sender used on an earlier day, and what that adds to the rule."""
import ast, bisect, collections, glob, gzip, json, os, sys
sys.path.insert(0, 'wk5')
os.makedirs('agg/history', exist_ok=True)
from realflow import bridges

src = open('agg/signer_rule.py').read()
keep = [n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == 'rule']
exec(compile(ast.Module(body=keep, type_ignores=[]), 'rule', 'exec'))

def third(burns, mints, done, cand, tolerance=0.005, window=1800):
    order = sorted(range(len(mints)), key=lambda j: (mints[j]['time'], j))
    times = [mints[j]['time'] for j in order]
    who = [mints[j]['recipient'].lower() for j in order]
    used = {j for _, j in done}
    taken = {i for i, _ in done}
    out = []
    for i in sorted(range(len(burns)), key=lambda i: burns[i]['time']):
        if i in taken:
            continue
        b = burns[i]
        allowed = None if cand is None else cand(b['sender'].lower())
        if allowed is not None and not allowed:
            continue
        for k in range(bisect.bisect_left(times, b['time']), len(order)):
            if times[k] > b['time'] + window:
                break
            if allowed is not None and who[k] not in allowed:
                continue
            j = order[k]
            m = mints[j]
            if j not in used and m['destination'] != b['source'] and b['amount'] * (1 - tolerance) <= m['amount'] <= b['amount'] * (1 + 1e-9):
                used.add(j)
                out.append((i, j))
                break
    return out

days = sorted(d['day'] for d in json.load(open('agg/days.json')))
labelled = collections.defaultdict(set)   # recipients named in the burn record on earlier days
learned = collections.defaultdict(set)    # other addresses the signer pass matched on earlier days
tot = collections.Counter()
late = collections.Counter()              # the same counts after the first 30 days of history
sizes = []
for n, day in enumerate(days):
    stamp = day.replace('-', '')[2:]
    ev = json.load(gzip.open('wk5/results/d%s_events.json.gz' % stamp, 'rt', encoding='utf-8'))['events']
    burns, mints = ev['burns'], ev['mints']
    if n == 0:
        print('mint fields', sorted(mints[0]), flush=True)
    signer = json.load(open('agg/signer/%s.json' % stamp))
    truth = set(bridges.match_cctp(burns, mints))
    first, second = rule(burns, mints, signer)
    done = list(first) + list(second if not set(first) <= set(second) else [p for p in second if p not in set(first)])
    done = list(dict.fromkeys(done))
    c = collections.Counter()
    for i, b in enumerate(burns):
        s, r = b['sender'].lower(), b['recipient'].lower()
        g = (signer[i] or '')
        k = 'is_sender' if r == s else 'is_signer' if r == g else 'used_before' if r in labelled.get(s, ()) else 'new'
        c['burns'] += 1
        c[k] += 1
        if k in ('used_before', 'new') and n >= 30:
            sizes.append(len(labelled.get(s, ())))
    a = third(burns, mints, done, lambda s: labelled.get(s, ()))
    l = third(burns, mints, done, lambda s: learned.get(s, ()))
    moved = [dict(m, time=m['time'] + 86400) for m in mints]
    ca = third(burns, moved, [], lambda s: labelled.get(s, ()))
    anyr = third(burns, mints, done, None)
    c.update(exact=len(truth), two=len(done), two_right=len(truth.intersection(done)),
             lab=len(a), lab_right=len(truth.intersection(a)), lrn=len(l), lrn_right=len(truth.intersection(l)), lab_ctl=len(ca),
             any=len(anyr), any_right=len(truth.intersection(anyr)))
    tot.update(c)
    if n >= 30:
        late.update(c)
    for i, j in second:
        s = burns[i]['sender'].lower()
        acct = mints[j]['recipient'].lower()
        if acct != s:
            learned[s].add(acct)
    for b in burns:
        if b['recipient'].lower() != b['sender'].lower():
            labelled[b['sender'].lower()].add(b['recipient'].lower())
    if n % 5 == 0:
        print(day, dict(c), flush=True)
sizes.sort()
q = lambda f: sizes[int(f * (len(sizes) - 1))] if sizes else None
out = dict(days=len(days), total=tot, after30=late, prior_recipients_quantiles={str(f): q(f) for f in (0.25, 0.5, 0.75, 0.9, 0.99)})
json.dump(out, open('agg/history/history.json', 'w'), indent=1)
print(json.dumps(out))

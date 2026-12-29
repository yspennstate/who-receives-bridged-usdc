import collections
import gzip
import json

src = open('agg/signer_rule.py').read().split("days = {d['day']")[0]
exec(src)
c = collections.Counter()
for d in json.load(open('agg/days.json')):
    s = d['day'].replace('-', '')[2:]
    ev = json.load(gzip.open('wk5/results/d%s_events.json.gz' % s, 'rt'))['events']
    B, M = ev['burns'], ev['mints']
    sg = json.load(open('agg/signer/%s.json' % s))
    truth = set(bridges.match_cctp(B, M))
    first, second = rule(B, M, sg)
    keep = [i for i, b in enumerate(B) if b['destination'] in READ and b['destination'] != b['source']]
    kept = set(keep)
    c['offered'] += len(B)
    c['offered_elsewhere'] += len(B) - len(keep)
    c['first_from_elsewhere'] += sum(1 for i, j in first if i not in kept)
    c['second_from_elsewhere'] += sum(1 for i, j in second if i not in kept)
    c['truth_from_elsewhere'] += sum(1 for i, j in truth if i not in kept)
    # the same two passes when only the burns bound for the three chains are offered
    K = [B[i] for i in keep]
    f2, s2 = rule(K, M, [sg[i] for i in keep])
    T = set(bridges.match_cctp(K, M))
    for name, v in (('n', len(K)), ('found1', len(f2)), ('right1', len(T.intersection(f2))),
                    ('found2', len(s2)), ('right2', len(T.intersection(s2))), ('exact', len(T))):
        c['only_' + name] += v
print(dict(c))

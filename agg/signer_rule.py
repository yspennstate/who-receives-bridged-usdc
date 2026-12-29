"""The same-address rule, then a second try with the signer for the burns it left unmatched.

The first pass is the rule of bridges.heuristic and must give the daily figures of agg/days.json.
The second pass offers each unmatched burn the signer of its source transaction, against the
arrivals the first pass did not use.  Run from the top folder.
"""
import bisect
import collections
import gzip
import json
import os
import sys
import time

sys.path.insert(0, 'wk5')
import pyarrow as pa
import pyarrow.compute as pc
from realflow import bridges, data

READ = ('arbitrum', 'base', 'ethereum')
os.makedirs('agg/signer', exist_ok=True)


def read_signers(burns, stamp, day):
    out = 'agg/signer/%s.json' % stamp
    if os.path.exists(out):
        return json.load(open(out))
    s3 = data.filesystem()
    got = {}
    for chain in READ:
        want = pa.array(sorted({b['hash'].lower() for b in burns if b['source'] == chain}))
        if not len(want):
            continue
        if chain == 'ethereum':
            table, h, f = 'v1.0/eth/transactions', 'hash', 'from_address'
        else:
            table, h, f = 'v1.1/sonarx/%s/transactions' % chain, 'TRANSACTION_HASH', 'FROM_ADDRESS'
        t = data.read(s3, table, day, [h, f], lambda t: pc.is_in(pc.utf8_lower(t[h]), value_set=want), evm=False)
        for x, y in zip(t[h].to_pylist(), t[f].to_pylist()):
            got[x.lower()] = y.lower()
    res = [got.get(b['hash'].lower()) for b in burns]
    with open(out + '.part', 'w') as fh:
        json.dump(res, fh)
    os.replace(out + '.part', out)
    return res


def rule(burns, mints, signer, shift=0, tolerance=0.005, window=1800):
    index = {}
    for j, m in enumerate(mints):
        index.setdefault(m['recipient'].lower(), []).append((m['time'] + shift, j))
    for queue in index.values():
        queue.sort()
    order = sorted(range(len(burns)), key=lambda i: burns[i]['time'])
    used = set()

    def take(i, account):
        b = burns[i]
        queue = index.get(account, ())
        for k in range(bisect.bisect_left(queue, (b['time'], -1)), len(queue)):
            when, j = queue[k]
            if when > b['time'] + window:
                return None
            m = mints[j]
            got = m['amount'] - m['fee']
            if j not in used and m['destination'] != b['source'] and \
                    b['amount'] * (1 - tolerance) <= got <= b['amount'] * (1 + 1e-9):
                return j
        return None

    first, second = [], []
    for i in order:
        j = take(i, burns[i]['sender'].lower())
        if j is not None:
            used.add(j)
            first.append((i, j))
    done = {i for i, _ in first}
    for i in order:
        if i in done or not signer[i] or signer[i] == burns[i]['sender'].lower():
            continue
        j = take(i, signer[i])
        if j is not None:
            used.add(j)
            second.append((i, j))
    return first, second


days = {d['day']: d for d in json.load(open('agg/days.json'))}
code = json.load(open('agg/code.json'))
total = collections.Counter()
by = collections.defaultdict(collections.Counter)
mismatch = []
for day in sorted(days):
    if os.path.exists('agg/signer/STOP'):
        sys.exit('stopped')
    stamp = day.replace('-', '')[2:]
    ev = json.load(gzip.open('wk5/results/d%s_events.json.gz' % stamp, 'rt', encoding='utf-8'))['events']
    burns, mints = ev['burns'], ev['mints']
    t0 = time.time()
    signer = read_signers(burns, stamp, day)
    truth = set(bridges.match_cctp(burns, mints))
    first, second = rule(burns, mints, signer)
    moved1, moved2 = rule(burns, mints, signer, shift=86400)
    d = days[day]
    r1 = len(truth.intersection(first))
    if (len(first), r1, len(truth)) != (d['found'], d['right'], d['exact']):
        mismatch.append((day, len(first), r1, len(truth), d['found'], d['right'], d['exact']))
    c = collections.Counter(exact=len(truth), found1=len(first), right1=r1, found2=len(second),
                            right2=len(truth.intersection(second)), ctl1=len(moved1), ctl2=len(moved2),
                            burns=len(burns), nosigner=signer.count(None))
    total.update(c)
    by['month ' + day[:7]].update(c)
    for name, pairs in (('first', first), ('second', second), ('exact', truth)):
        for i, j in pairs:
            kind = {1: 'contract', 0: 'key'}.get(code.get(burns[i]['source'] + burns[i]['sender'].lower()), 'other')
            by['kind ' + kind][name] += 1
            if name != 'exact' and (i, j) in truth:
                by['kind ' + kind][name + '_right'] += 1
    print(day, len(first), r1, len(second), c['right2'], round(time.time() - t0), flush=True)
out = dict(days=len(days), total=total, by=by, mismatch=mismatch)
json.dump(out, open('agg/signer_rule.json', 'w'), indent=1)
print('TOTAL', dict(total))
for k in sorted(by):
    print(k, dict(by[k]))
print('mismatched days', len(mismatch), mismatch[:5])

import json, glob, collections
C = json.load(open('agg/code.json'))
pair = ('0x2917956eff0b5eaf030abdb4ef4296df775009ca', '0x1601843c5e9bc251a3272907010afa41fa18347e')
keys = ('n', 'sender', 'signer', 'either', 'paid', 'any')
T = collections.defaultdict(lambda: dict.fromkeys(keys, 0))
V = collections.defaultdict(lambda: dict.fromkeys(keys, 0.0))
for f in sorted(glob.glob('agg/payer/*.json')):
    d = json.load(open(f))
    for r in d['rows']:
        kind = 'contract' if C[r[0] + r[4].lower()] else 'key'
        same, sg, paid = r[5], r[6], r[7]
        hit = dict(n=1, sender=same, signer=sg, either=same | sg, paid=paid, any=same | sg | paid)
        labels = ['all', kind, 'm' + d['day'][:7], kind + ' ' + r[0]]
        if r[4].lower() not in pair:
            labels.append('rest ' + kind)
        for lab in labels:
            for k in keys:
                T[lab][k] += hit[k]
                V[lab][k] += r[3] * hit[k]
for lab in sorted(T):
    t, v = T[lab], V[lab]
    print('%-18s %7d' % (lab, t['n']), ' '.join('%s %.4f' % (k, t[k] / t['n']) for k in keys[1:]),
          '| value %.1f' % (v['n'] / 1e6), ' '.join('%.4f' % (v[k] / v['n']) for k in keys[1:]))

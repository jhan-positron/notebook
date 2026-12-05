# Independent recompute of the pair comparisons from the raw timer files (*.attnstats). Read only.
# Layer time of one engine = mean over the software-attention layers (no card passes, period > 0) of
# period_cycles_w0 / tsc_hz * 1e6 / forwards, class decode_like. Run = mean over its engines.
import glob, json, os, re, statistics as st, sys

def leaves(path):
    out, name, buf = {}, None, []
    def close():
        if name is not None:
            t = ''.join(buf).strip()
            out[name] = json.loads(t) if t else {}
    for line in open(path, errors='replace'):
        if line.startswith('== '):
            close()
            name, buf = line[3:].strip().rsplit('/', 1)[-1], []
        else:
            buf.append(line)
    close()
    return out

def engine(path):
    lv = leaves(path)
    s, fw = lv['summary'], lv['decode_like_forwards']
    hz, n = float(s['tsc_hz']), float(fw['forwards'])
    sw, cards = [], 0
    avx = amx = fpga = 0
    for k, v in lv.items():
        if re.match(r'decode_like_layer_\d+$', k):
            t4 = v.get('period_cycles_w0', 0) / hz * 1e6 / n
            if v.get('fpga_query_passes', 0) == 0 and t4 > 0:
                sw.append(t4)
            elif v.get('fpga_query_passes', 0) > 0:
                cards += 1
            fpga += v.get('fpga_k_tokens', 0)
            for kk, val in v.items():
                if kk.endswith('_avx_k_tokens'):
                    avx += val
                if kk.endswith('_amx_k_tokens'):
                    amx += val
    return {'layer_us': sum(sw) / len(sw), 'n_sw': len(sw), 'n_card_layers': cards, 'avx': avx, 'amx': amx, 'fpga': fpga,
            'forwards': n, 'workers': s.get('n_workers')}

def run(l2, name):
    es = [engine(f) for f in sorted(glob.glob(os.path.join(l2, 'logs', name + '.*.attnstats')))]
    return {'layer_us': st.fmean(e['layer_us'] for e in es), 'engines': es}

FACTOR = {4: 2.09, 8: 1.00}
def compare(l2, cell, arm, firsts, T, label):
    A, B = [], []
    for first, n in firsts:
        for i in range(n):
            A.append(run(l2, '%s__%s__p%d' % (cell, arm, first + 2 * i)))
            B.append(run(l2, '%s__%s__p%d' % (cell, arm, first + 2 * i + 1)))
    d = [100 * (a['layer_us'] - b['layer_us']) / b['layer_us'] for a, b in zip(A, B)]
    du = [a['layer_us'] - b['layer_us'] for a, b in zip(A, B)]
    n = len(d)
    m, sd = st.fmean(d), st.stdev(d)
    lo, hi = m - FACTOR[n] * sd, m + FACTOR[n] * sd
    mu, sdu = st.fmean(du), st.stdev(du)
    ma, mb = st.fmean(a['layer_us'] for a in A), st.fmean(b['layer_us'] for b in B)
    verdict = 'differs' if (lo > T or hi < -T) else ('same' if (-T < lo and hi < T) else 'open')
    print(label)
    print('  pairs %d; side A %.3f us, side B %.3f us' % (n, ma, mb))
    print('  per pair %%: %s' % ' '.join('%+.3f' % x for x in d))
    print('  A - B: %+.3f %% (sd %.3f; %+.3f %% to %+.3f %%), T %.2f %% -> %s' % (m, sd, lo, hi, T, verdict))
    print('  A - B: %+.2f us (sd %.2f; %+.2f to %+.2f us); ratio of means %+.3f %%' % (mu, sdu, mu - FACTOR[n] * sdu, mu + FACTOR[n] * sdu, 100 * (ma / mb - 1)))
    es = [e for r in A + B for e in r['engines']]
    print('  software layers per engine: %s; layers with card passes: %s; engines per run: %s' % (
        sorted(set(e['n_sw'] for e in es)), sorted(set(e['n_card_layers'] for e in es)), sorted(set(len(r['engines']) for r in A + B))))
    shares = [100 * e['avx'] / (e['avx'] + e['amx']) for e in es]
    shares_all = [100 * e['avx'] / (e['avx'] + e['amx'] + e['fpga']) for e in es]
    print('  dotter share of the CPU key tokens: %.2f %% to %.2f %% (mean %.2f %%); of all key tokens with the cards: %.2f %% to %.2f %%' % (
        min(shares), max(shares), st.fmean(shares), min(shares_all), max(shares_all)))
    return A, B

I = '/home/jhan/workspace/intel-AMX/exec/results/pr5666-intel-amd-20261201/delphi-3b35/l2'
compare(I, 'H', 'E', [(31001, 4)], 1.17, 'Intel LQ 31001: build E, AMX off, both arrays at 512 (A) against 2304 (B)')
compare(I, 'H', 'y', [(31101, 4)], 1.17, 'Intel LQ 31101: nightly y, AMX off, default (A) against glibc 1152 (B)')
compare(I, 'H', 'y', [(31201, 4)], 1.17, 'Intel LQ 31201: nightly y, AMX on, default (A) against glibc 1152 (B)')
M = '/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3/l2'
compare(M, 'G', 'E', [(9201, 4), (9217, 4)], 1.17, 'AMD V1 (andoria-b1a3): build E, both at 512 (A) against 2304 (B), pairs 1-4 of v1 and 5-8 of v1c')
compare(M, 'G', 'E', [(9201, 4), (9209, 4)], 1.17, 'AMD V1 with the noisy queue v1b in place of v1c (not the verdict of the record)')

print()
compare(I, 'H', 'y', [(31101, 8)], 1.17, 'Intel LQ 31101 with 8 pairs: nightly y, AMX off, default (A) against glibc 1152 (B)')

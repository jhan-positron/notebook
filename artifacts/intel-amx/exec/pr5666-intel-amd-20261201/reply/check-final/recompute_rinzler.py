# Own recompute of the rinzler comparisons from the raw timer files (*.attnstats) and the run records. Read only.
import glob, json, os, re, statistics as st

def leaves(path):
    out, name, buf = {}, None, []
    for line in open(path, errors='replace'):
        if line.startswith('== '):
            if name is not None:
                t = ''.join(buf).strip(); out[name] = json.loads(t) if t else {}
            name, buf = line[3:].strip().rsplit('/', 1)[-1], []
        else:
            buf.append(line)
    if name is not None:
        t = ''.join(buf).strip(); out[name] = json.loads(t) if t else {}
    return out

def engine(path):
    lv = leaves(path)
    hz = float(lv['summary']['tsc_hz']); n = float(lv['decode_like_forwards']['forwards'])
    sw = []; cards = 0; avx = amx = 0
    for k, v in lv.items():
        if re.fullmatch(r'decode_like_layer_\d+', k):
            t4 = v.get('period_cycles_w0', 0) / hz * 1e6 / n
            if v.get('fpga_query_passes', 0) == 0:
                if t4 > 0: sw.append(t4)
            else:
                cards += 1
            for kk, val in v.items():
                if kk.endswith('_avx_k_tokens'): avx += val
                if kk.endswith('_amx_k_tokens'): amx += val
    return dict(layer=sum(sw) / len(sw), nsw=len(sw), cards=cards, avx=avx, amx=amx, amx_avail=lv['summary'].get('amx_available'), workers=lv['summary'].get('n_workers'))

def run(l2, name):
    fs = sorted(glob.glob(os.path.join(l2, 'logs', name + '.*.attnstats')))
    es = [engine(f) for f in fs]
    txt = open(os.path.join(l2, name + '.txt'), errors='replace').read()
    env = sorted(set(re.findall(r'extra environment: (.*)', txt)))
    sha = sorted(set(re.findall(r'binary: sha256 (\w+)', txt)))
    head = txt.split('\n', 1)[0]
    return dict(name=name, layer=st.fmean(e['layer'] for e in es), es=es, env=env, sha=sha, head=head, ok=os.path.exists(os.path.join(l2, name + '.ok')))

F = {4: 2.09, 8: 1.00}
def compare(l2, cell, arm, passes_a, passes_b, label, T=1.17):
    A = [run(l2, '%s__%s__p%d' % (cell, arm, p)) for p in passes_a]
    B = [run(l2, '%s__%s__p%d' % (cell, arm, p)) for p in passes_b]
    d = [100 * (a['layer'] - b['layer']) / b['layer'] for a, b in zip(A, B)]
    du = [a['layer'] - b['layer'] for a, b in zip(A, B)]
    n = len(d); m, sd = st.fmean(d), st.stdev(d); lo, hi = m - F[n] * sd, m + F[n] * sd
    mu, sdu = st.fmean(du), st.stdev(du)
    ma, mb = st.fmean(a['layer'] for a in A), st.fmean(b['layer'] for b in B)
    verdict = 'differs' if (lo > T or hi < -T) else ('same' if (-T < lo and hi < T) else 'open')
    print('==', label)
    print('   pairs %d | A %.3f us  B %.3f us | per pair %%: %s' % (n, ma, mb, ' '.join('%+.3f' % x for x in d)))
    print('   A-B %+.3f %% (sd %.3f) interval %+.3f %% to %+.3f %% -> %s' % (m, sd, lo, hi, verdict))
    print('   A-B %+.2f us (sd %.2f) interval %+.2f to %+.2f us ; mean us / mean B = %+.3f %%' % (mu, sdu, mu - F[n] * sdu, mu + F[n] * sdu, 100 * mu / mb))
    print('   env A:', sorted(set(e for r in A for e in r['env'])), '| env B:', sorted(set(e for r in B for e in r['env'])))
    print('   sha A:', sorted(set(s for r in A for s in r['sha'])), 'sha B:', sorted(set(s for r in B for s in r['sha'])), '| all ok files:', all(r['ok'] for r in A + B))
    es = [e for r in A + B for e in r['es']]
    print('   engines per run:', sorted(set(len(r['es']) for r in A + B)), '| software layers:', sorted(set(e['nsw'] for e in es)), '| card layers:', sorted(set(e['cards'] for e in es)), '| amx_available:', sorted(set(str(e['amx_avail']) for e in es)))
    sh = [100 * e['avx'] / (e['avx'] + e['amx']) for e in es]
    print('   dotter share of CPU key tokens: %.3f %% to %.3f %%; avx tokens %s; amx tokens %s' % (min(sh), max(sh), sorted(set(e['avx'] for e in es)), sorted(set(e['amx'] for e in es))))
    print('   users/heads:', sorted(set(re.search(r'users=(\d+)', r['head']).group(1) + ' users, instances ' + re.search(r'instances=\[([^\]]*)\]', r['head']).group(1) for r in A + B)))
    return A, B

I = '/home/jhan/workspace/intel-AMX/exec/results/pr5666-intel-amd-20261201/delphi-3b35/l2'
compare(I, 'H', 'E', [31001, 31003, 31005, 31007], [31002, 31004, 31006, 31008], 'Intel 31001: build E, AMX off, 512/512 (A) vs 2304/2304 (B)')
compare(I, 'H', 'y', [31101, 31103, 31105, 31107], [31102, 31104, 31106, 31108], 'Intel 31101 (4 pairs): nightly y, AMX off, default (A) vs glibc 1152 (B)')
compare(I, 'H', 'y', [31101 + 2 * i for i in range(8)], [31102 + 2 * i for i in range(8)], 'Intel 31101 (8 pairs)')
compare(I, 'H', 'y', [31201, 31203, 31205, 31207], [31202, 31204, 31206, 31208], 'Intel 31201: nightly y, AMX on, default (A) vs glibc 1152 (B)')
M = '/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3/l2'
compare(M, 'G', 'E', [9201, 9203, 9205, 9207, 9217, 9219, 9221, 9223], [9202, 9204, 9206, 9208, 9218, 9220, 9222, 9224], 'AMD V1 (andoria-b1a3): build E, 512/512 (A) vs 2304/2304 (B), 8 pairs')

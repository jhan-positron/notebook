# Own recount of the Intel address readings from the raw sample tables (*.tsv, *.maps.0). Read only.
# Takes the kernel range, loop range, dot_q rule and index register from the stored positions.json, then counts by itself.
import json, glob, os, collections, re
R = '/home/jhan/workspace/intel-AMX/exec/results/pr5666-intel-amd-20261201/delphi-3b35/'
files = sorted(glob.glob(R + 'l2/sp/*.positions.json')) + sorted(glob.glob(R + 'sp/*.positions.json'))
for pj in files:
    d = json.load(open(pj))
    tsv = pj.replace('.positions.json', '.tsv'); maps = pj.replace('.positions.json', '.maps.0')
    k0 = int(d['kernel'][0], 16); ks = d['kernel'][1]
    l0, l1 = (int(x, 16) for x in d['loop'])
    m = re.match(r'(\w+) \+ (\d+)', d['dot_q_rule']); qreg, qadd = m.group(1), int(m.group(2))
    ireg = d['token_index_register']
    prog = d['program']
    bases, pid = {}, None
    for line in open(maps, errors='replace'):
        if line.startswith('# pid '):
            pid = int(line.split()[2]); continue
        f = line.split()
        if len(f) >= 6 and f[5] == prog and int(f[2], 16) == 0:
            bases.setdefault(pid, int(f[0].split('-')[0], 16))
    with open(tsv) as f:
        head = f.readline().rstrip('\n').split('\t')
        ix = {h: i for i, h in enumerate(head)}
        rsp_k = collections.Counter(); s_c = collections.Counter(); q_c = collections.Counter(); fs = {}
        kthreads = set(); lthreads = set(); nl = 0; allthreads = set(); samples = set()
        s_thr = collections.defaultdict(set)
        for line in f:
            v = line.rstrip('\n').split('\t'); nl += 1
            g = lambda n: int(v[ix[n]], 0)
            p, t = g('pid'), g('tid'); allthreads.add((p, t)); samples.add(g('sample'))
            if p not in bases: continue
            rel = g('rip') - bases[p]
            if k0 <= rel < k0 + ks:
                rsp_k[g('rsp') % 4096] += 1; kthreads.add((p, t)); fs[(p, t)] = g('fs_base') % 4096
                if l0 <= rel < l1:
                    s = (g('rdx') - 4 * g(ireg)) % 4096; q = (g(qreg) + qadd) % 4096
                    s_c[s] += 1; q_c[q] += 1; lthreads.add((p, t)); s_thr[(s, q)].add((p, t))
    print(os.path.basename(pj).replace('.positions.json', ''), '|', os.path.basename(os.path.dirname(prog.rsplit('/bin/',1)[0]+'/x')) if '/bin/' in prog else prog)
    print('   program:', prog)
    print('   lines %d samples %d threads %d | kernel lines %d of %d threads | loop lines %d of %d threads' % (nl, len(samples), len(allthreads), sum(rsp_k.values()), len(kthreads), sum(s_c.values()), len(lthreads)))
    print('   rsp mod 4096:', dict(rsp_k), '| s_pages:', dict(s_c), '| dot_q:', dict(q_c), '| fs_base:', dict(collections.Counter(fs.values())))
    same = (dict(rsp_k) == {int(k): v for k, v in d['rsp_mod_4096'].items()} and dict(s_c) == {int(k): v for k, v in d['s_pages_offset'].items()} and dict(q_c) == {int(k): v for k, v in d['dot_q_offset'].items()} and len(lthreads) == d['loop_threads'])
    print('   equals stored positions.json:', same)

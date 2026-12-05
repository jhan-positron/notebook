# Recount the Intel address readings from the sample tables (*.tsv), with the kernel and loop ranges of the stored
# positions.json. Adds what the stored JSON does not hold: thread names of the loop lines, and per-thread counts.
import collections, glob, json, os
SP = '/home/jhan/workspace/intel-AMX/exec/results/pr5666-intel-amd-20261201/delphi-3b35/l2/sp/'
for js in sorted(glob.glob(SP + '*.positions.json')):
    d = json.load(open(js))
    k0, ksize = int(d['kernel'][0], 16), d['kernel'][1]
    l0, l1 = int(d['loop'][0], 16), int(d['loop'][1], 16)
    qreg, qadd = d['dot_q_rule'].split(' + ')
    qadd = int(qadd)
    ireg = d['token_index_register']
    bases = {int(k): int(v, 16) for k, v in d['load_base'].items()}
    tsv = js.replace('.positions.json', '.tsv')
    f = open(tsv)
    head = f.readline().rstrip('\n').split('\t')
    s_off, q_off, names, per_thread, rsp_k = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    kthreads, knames = set(), collections.Counter()
    samples_loop = set()
    n = 0
    for line in f:
        v = dict(zip(head, line.rstrip('\n').split('\t')))
        n += 1
        pid = int(v['pid'])
        if pid not in bases:
            continue
        rel = int(v['rip'], 0) - bases[pid]
        if not (k0 <= rel < k0 + ksize):
            continue
        rsp = int(v['rsp'], 0)
        rsp_k[rsp % 4096] += 1
        kthreads.add(v['tid'])
        if l0 <= rel < l1:
            s = (int(v['rdx'], 0) - 4 * int(v[ireg], 0)) % 4096
            q = (int(v[qreg], 0) + qadd) % 4096
            s_off[s] += 1
            q_off[q] += 1
            nm = v['comm'].strip()
            names[nm.split('/')[-1].split('-', 1)[-1] if '-' in nm else nm] += 1
            per_thread[v['tid']] += 1
            samples_loop.add(v['sample'])
    print(os.path.basename(tsv))
    print('   lines %d; kernel lines %d of %d threads, rsp mod 4096 %s' % (n, sum(rsp_k.values()), len(kthreads), dict(rsp_k)))
    print('   loop lines %d of %d threads in %d samples; s_pages %s; dot_q %s' % (sum(s_off.values()), len(per_thread), len(samples_loop), dict(s_off), dict(q_off)))
    print('   thread name kinds of the loop lines: %s' % dict(names))
    c = sorted(per_thread.values())
    print('   loop lines per thread: min %d, median %d, max %d' % (c[0], c[len(c) // 2], c[-1]))
    same = (sum(s_off.values()) == d['loop_lines'] and len(per_thread) == d['loop_threads'] and
            {str(k): v for k, v in s_off.items()} == {str(k): v for k, v in d['s_pages_offset'].items()} and
            {str(k): v for k, v in q_off.items()} == {str(k): v for k, v in d['dot_q_offset'].items()})
    print('   equal to the stored JSON: %s' % same)

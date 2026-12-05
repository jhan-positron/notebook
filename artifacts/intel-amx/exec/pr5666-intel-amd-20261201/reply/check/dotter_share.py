# Share of the key tokens per path in the runs with AMX on (comparison 31201, reference runs of file y, run 39107),
# from the raw timer files, class decode_like. Two bases: per layer leaves and per worker leaves.
import glob, json, os, re
L = '/home/jhan/workspace/intel-AMX/exec/results/pr5666-intel-amd-20261201/delphi-3b35/l2/logs/'
def leaves(path):
    out, name, buf = {}, None, []
    def close():
        if name is not None:
            t = ''.join(buf).strip()
            out[name] = json.loads(t) if t else {}
    for line in open(path, errors='replace'):
        if line.startswith('== '):
            close(); name, buf = line[3:].strip().rsplit('/', 1)[-1], []
        else:
            buf.append(line)
    close()
    return out
runs = ['H__y__p%d' % p for p in list(range(31201, 31209)) + [31901, 31902, 31903, 39001, 39107]] + ['H__y__p31101', 'H__x__p31901']
for r in runs:
    for f in sorted(glob.glob(L + r + '.*.attnstats')):
        lv = leaves(f)
        tot = {'layer': {'avx': 0, 'amx': 0, 'fpga': 0}, 'worker': {'avx': 0, 'amx': 0}}
        for k, v in lv.items():
            m = re.match(r'decode_like_(layer|worker)_\d+$', k)
            if not m:
                continue
            for kk, val in v.items():
                if kk.endswith('_avx_k_tokens'): tot[m.group(1)]['avx'] += val
                if kk.endswith('_amx_k_tokens'): tot[m.group(1)]['amx'] += val
            if m.group(1) == 'layer':
                tot['layer']['fpga'] += v.get('fpga_k_tokens', 0)
        a = tot['layer']; w = tot['worker']
        cpu = a['avx'] + a['amx']; allk = cpu + a['fpga']
        print('%-14s layers: dotter %.2f %% of CPU key tokens; of all key tokens: dotter %.2f %%, AMX %.2f %%, cards %.2f %% | worker leaves: dotter %s' % (
            r, 100 * a['avx'] / cpu, 100 * a['avx'] / allk, 100 * a['amx'] / allk, 100 * a['fpga'] / allk,
            ('%.2f %%' % (100 * w['avx'] / (w['avx'] + w['amx']))) if (w['avx'] + w['amx']) else 'no key token counters'))

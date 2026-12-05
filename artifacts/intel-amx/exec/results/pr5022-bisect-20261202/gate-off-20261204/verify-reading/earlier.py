#!/usr/bin/env python3
"""verify-reading: print the earlier pairs and rates that bear on the reading of the gate-off test."""
import json, statistics
from pathlib import Path
R = Path('/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/andoria-07')
want = {'analysis-search.json': ['C_T','C_S','C_U','C_D','D_E','U_D'],
        'analysis-fixed.json': ['C_W','C_Z','C_V','C_K','C_T','D_E','K_D','D_W','V_K','C_D'],
        'analysis-second.json': ['C_T','D_E','C_D'],
        'analysis-same.json': ['C_Q','Q_T','C_T'],
        'analysis-revert.json': ['C_g','C_b','C_n','D_g','D_E','C_D','D_n','D_b'],
        'analysis-revert-second.json': ['D_E','D_f','C_D','C_E'],
        'analysis-revert-copies2.json': ['D_r','E_s','D_E','D_s','r_s','C_D','C_E','C_r','C_s'],
        'analysis-gateoff.json': ['C_g','C_o','C_p','C_l','g_o','g_p','o_p']}
for f, keys in want.items():
    d = json.loads((R / f).read_text())
    g = d['cells']['G']
    print('==', f, 'passes', d['passes'][0], 'to', d['passes'][-1])
    for a, v in sorted(g['rates'].items()):
        if a in 'CDEgQTWnblopsr':
            print('   arm %s: %s  mean %.3f' % (a, ' '.join('%s %.3f' % (p, x) for p, x in sorted(v.items())), statistics.fmean(v.values())))
    for k in keys:
        if k in g['pairs']:
            r = g['pairs'][k]
            print('   %-6s %+.2f (%+.2f to %+.2f) n=%d  per pass %s  %s; %s' % (k.replace('_',' to '), r['mean'], r['lo'], r['hi'], r['n'],
                  ' '.join('%+.2f' % x for x in r['diffs']), r['verdict'], r['sign']))

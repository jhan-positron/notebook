import sys, os, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from velf import Elf
D, H = Elf(sys.argv[1]), Elf(sys.argv[2])
prof = json.load(open(sys.argv[3])); tot = prof['cycles']
SA = [(v, s, n) for v, s, t, b, sh, n in D.symbols() if t == 2 and s > 0 and sh != 0]
hb = collections.defaultdict(list)
for v, s, t, b, sh, n in H.symbols():
    if t == 2 and s > 0 and sh != 0: hb[n].append(v)
def rng(a): return 1 if a < 0x1a4d400 else (2 if a < 0x2516b80 else 3)
for fname, v in sorted(prof['functions'].items(), key=lambda kv: -kv[1]['cycles']):
    pct = 100.0 * v['cycles'] / tot
    if pct < 0.5 or not (fname.startswith('_') or fname[0].isdigit() or fname.startswith('sh_')): continue
    hits = [x for x in SA if x[2].endswith(fname)]
    pick = [x for x in hits if 'Muse_Glimmer' in x[2] and 'tp4_min512_tensor' in x[2]] or [x for x in hits if 'Muse_Glimmer' in x[2]] or hits
    print('%.2f %%  name tail %s...: %d symbols of build D end with it, %d taken; ranges %s; address in h minus D modulo 64: %s' % (
        pct, fname[:50], len(hits), len(pick), sorted(set(rng(x[0]) for x in pick)),
        sorted(set((hb[x[2]][0] - x[0]) % 64 for x in pick if len(hb.get(x[2], [])) == 1))))

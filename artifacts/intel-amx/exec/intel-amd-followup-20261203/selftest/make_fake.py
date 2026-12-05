#!/usr/bin/env python3
"""TEST ONLY: a synthetic complete read-out of the queues aq, aq2p and aq2, to test the texts of the report generator.
Usage: make_fake.py OUTDIR clean|candidate|aq-only|noisy2|pos-moved|pass2|pass2-not|pass2-interim|pass2-noisy|pass2-cand
  clean      every comparison without a difference
  candidate  one placement of the scan of cell T lies 1.6 % above the base
  aq-only    the state after the queue aq: no run list of the queues aq2p and aq2
  noisy2     the second reference run of the queue aq2 lies 2 % above the others
  pos-moved  the position run of the probe build in cell T shows T at another offset
  pass2          cell T has more run noise, so one pass of the scan does not exclude; a second pass (queue aq3) is there
  pass2-not      as pass2, and placement 7 of cell T lies 1.05 % above the base in both passes
  pass2-interim  as pass2, and the second pass has 30 of its 40 placement runs
  pass2-noisy    as pass2, and the second reference run of the queue aq3 lies 2 % above the others
  pass2-cand     as pass2, and placement 9 of cell T lies 1.4 % higher in the second pass only
The values are random numbers. No file of the results folder is touched. The sample tables of the position runs come
from the case folder c-clean of cases.sh (made by rf.py from a stored table of a real run). Set CASES to the folder
that holds the case folders.
NOT TESTED by this set: the reading of a run. The line "m.one = fake_one" replaces the run reader one() of
aq-readout.py. So the marker .ok, the sha256 line, the environment line, the address report and the layer time
reader never run. Test the reading of a run with cases.sh."""
import importlib.util, os, random, shutil, subprocess, sys
X = '/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203'
HERE = os.path.dirname(os.path.abspath(__file__))
CASES = os.environ.get('CASES') or os.path.join(HERE, '..', 't16')     # the folder with the case folders of cases.sh
SP = os.path.join(CASES, 'c-clean', 'l2', 'sp')
out_dir, mode = sys.argv[1], sys.argv[2]
spec = importlib.util.spec_from_file_location('aq', X + '/aq-readout.py'); m = importlib.util.module_from_spec(spec)
sys.argv = ['aq']; spec.loader.exec_module(m)
os.makedirs(out_dir + '/l2/sp', exist_ok=True)


def run_list(*args):
    return subprocess.run([sys.executable, '-B', X + '/make-aq-spec.py'] + list(args), capture_output=True, text=True, check=True).stdout


def fake_one(l2, cell, p, placement=None, arm=None):
    arm = arm or m.ARM
    rng = random.Random(p * 7 + (1 if cell == 'T' else 2))
    sd = 0.0035 if (mode.startswith('pass2') and cell == 'T') else 0.002
    layer = {'T': 226.0, 'X': 523.5, 'H': 225.5}[cell] * (1 + rng.gauss(0, sd))
    if mode == 'pass2-not' and cell == 'T' and p in (m.PLAN['pass_place']['T'] + 7, m.PLAN['pass_place2']['T'] + 7):
        layer = 226.0 * 1.0105
    if mode == 'pass2-interim' and cell == 'T' and 0 < p - m.PLAN['pass_place2']['T'] <= 40 and m.PLAN['scan_order2']['T'].index(p - m.PLAN['pass_place2']['T']) >= 30:
        return None
    if mode == 'pass2-cand' and cell == 'T' and p == m.PLAN['pass_place2']['T'] + 9:
        layer *= 1.014
    if mode == 'pass2-noisy' and p == m.PLAN['refs_3'][1]:
        layer *= 1.02
    if mode == 'candidate' and cell == 'T' and p == m.PLAN['pass_place']['T'] + 7:
        layer *= 1.016
    if mode == 'noisy2' and p == m.PLAN['refs_c'][1]:
        layer *= 1.02
    wq = rng.choice([87, 88])
    tps = {'T': 79.4, 'X': 34.7, 'H': 79.0}[cell] * (1 + rng.gauss(0, 0.002)) * (1.0 if wq == 88 else 0.988)
    x = {'run': '%s__%s__p%d' % (cell, arm, p), 'cell': cell, 'pass': p, 'sha': m.want_sha(arm), 'layer_us': layer, 'tps': tps,
         'kernel': {'T': 158.6, 'X': 198.0, 'H': 150.0}[cell] * (1 + rng.gauss(0, 0.002)), 'amx_share': 96.31 if cell == 'X' else 96.28, 'wq_cpu': wq,
         'load': {'busy_all': 21.3, 'busy_node0': 42.5, 'busy_node1': 0.1}, 'problems': [], 'env': ''}
    if arm == m.ARM:
        x['threads_seen'] = {a: 53 for a in m.ARRAYS}
        if isinstance(placement, dict):
            x['placement'] = placement
    return m.keep(x)


m.one = fake_one
shutil.copy(X + '/i3b35/specs/aq.spec', out_dir + '/queue-extra-aq.spec')
if mode != 'aq-only':
    open(out_dir + '/queue-extra-aq2p.spec', 'w').write(run_list('positions', 'wrap=/var/tmp/jhan/intel-amd-followup-20261203/scripts-04'))
    for f in os.listdir(SP):
        shutil.copy(os.path.join(SP, f), out_dir + '/l2/sp/' + f)
    if mode == 'pos-moved':
        src = os.path.join(CASES, 'c-pos-moved', 'l2', 'sp', 'T__Y__p80923.tsv')
        shutil.copy(src, out_dir + '/l2/sp/T__Y__p80923.tsv')
    # the pick of part C: the two ends of the synthetic scan
    sys.stdout, keep_out = open(os.devnull, 'w'), sys.stdout
    m.REFS.update(m.references(out_dir + '/l2', m.PLAN['refs'], 'aq'))
    pick = ['%s:%d:%d' % (c, s['pick']['slow'], s['pick']['fast']) for c, s in ((c, m.scan(out_dir + '/l2', c)) for c in ('T', 'X'))]
    sys.stdout = keep_out
    m.RUNS.clear(); m.REFS.clear()
    open(out_dir + '/queue-extra-aq2.spec', 'w').write(run_list('part-c', *pick))
if mode.startswith('pass2'):
    open(out_dir + '/queue-extra-aq3.spec', 'w').write(run_list('scan2', 'T'))
sys.argv = ['aq', '--l2', out_dir + '/l2', '--json', out_dir + '/aq-readout.json']
m.main()

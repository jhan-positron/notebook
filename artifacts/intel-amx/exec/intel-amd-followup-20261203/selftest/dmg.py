#!/usr/bin/env python3
"""VERIFY TEST ONLY (checker verify-readout-9): one damaged run in a folder of real-format run files, read by the
unchanged read-out and by the two mutants of mk_mutant.py.

The case folder holds LINKS to the files of every complete run (marker .ok) of the source run folder, and a changed
COPY of the one damaged file. Nothing is written into the source folder.
Usage: dmg.py SOURCE_L2 CASE_DIR KIND RUN [AQ2_SPEC]
  KIND  none   no damage
        sha    the sha256 line of RUN names another program
        addr   one thread of RUN reports the array s_pages 64 bytes away from its switch
        env    the environment line of RUN lacks the switch of the array S
        ok     the marker RUN.ok is missing
Printed for each read-out (unchanged, m1, m2): exit code, the lines that name RUN or the word VOID, the last line.
"""
import os
import re
import shutil
import subprocess
import sys

W = os.path.dirname(os.path.abspath(__file__))
X = '/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203'
src, case, kind, run = sys.argv[1:5]
spec = sys.argv[5] if len(sys.argv) > 5 else None
if os.path.exists(case):
    shutil.rmtree(case)
os.makedirs(case + '/l2/logs')
os.makedirs(case + '/l2/sp')
names = sorted(os.listdir(src))
done = [f[:-3] for f in names if f.endswith('.ok')]
logs = sorted(os.listdir(src + '/logs'))
n = 0
for r in done:
    for f in (r + '.ok', r + '.txt', r + '.json'):
        if f in names:
            os.symlink(os.path.join(src, f), os.path.join(case, 'l2', f))
            n += 1
    for f in logs:
        if f.startswith(r + '.'):
            os.symlink(os.path.join(src, 'logs', f), os.path.join(case, 'l2', 'logs', f))
            n += 1
if os.path.isdir(src + '/sp'):
    for f in os.listdir(src + '/sp'):
        os.symlink(os.path.join(src, 'sp', f), os.path.join(case, 'l2', 'sp', f))
if spec:
    shutil.copy(spec, case + '/queue-extra-aq2.spec')
print("case %s: %d complete runs linked (%d files), damage %s on %s" % (os.path.basename(case), len(done), n, kind, run))


def own(rel):
    p = os.path.join(case, 'l2', rel)
    text = open(p, errors='replace').read()
    os.remove(p)
    return p, text


if kind == 'sha':
    p, text = own(run + '.txt')
    new, k = re.subn(r"binary: sha256 \w+ ", "binary: sha256 0000000000000000 ", text, count=1)
    assert k == 1
    open(p, 'w').write(new)
elif kind == 'addr':
    p, text = own('logs/%s.1-2.log' % run)
    m = re.search(r"amx_probe: tid (\d+) first use of s_pages at (0x[0-9a-f]+), offset (\d+)", text)
    addr, off = int(m.group(2), 16) + 64, int(m.group(3)) + 64
    line = "amx_probe: tid %s first use of s_pages at %#x, offset %d" % (m.group(1), addr, off)
    print("  changed log line: [%s] -> [%s]" % (m.group(0), line))
    open(p, 'w').write(text.replace(m.group(0), line, 1))
elif kind == 'env':
    p, text = own(run + '.txt')
    new, k = re.subn(r" TRON_PROBE_AMX_S_OFFSET=\d+", "", text, count=1)
    assert k == 1
    open(p, 'w').write(new)
elif kind == 'ok':
    os.remove(os.path.join(case, 'l2', run + '.ok'))
elif kind == 'json':           # the request file of the load client is missing, the marker .ok stays
    os.remove(os.path.join(case, 'l2', run + '.json'))
elif kind == 'addr2':          # one first-use line gives an offset that is not its address modulo 4096
    p, text = own('logs/%s.1-2.log' % run)
    m = re.search(r"amx_probe: tid (\d+) first use of s_pages at (0x[0-9a-f]+), offset (\d+)", text)
    line = "amx_probe: tid %s first use of s_pages at %s, offset %d" % (m.group(1), m.group(2), int(m.group(3)) + 64)
    print("  changed log line: [%s] -> [%s]" % (m.group(0), line))
    open(p, 'w').write(text.replace(m.group(0), line, 1))
elif kind != 'none':
    raise SystemExit("unknown kind " + kind)

for name, tool in (('unchanged', X + '/aq-readout.py'),
                   ('m1', W + '/mut/m1/exec/intel-amd-followup-20261203/aq-readout.py'),
                   ('m2', W + '/mut/m2/exec/intel-amd-followup-20261203/aq-readout.py')):
    r = subprocess.run([sys.executable, '-B', tool, '--l2', case + '/l2', '--json', '%s/out-%s.json' % (case, name)],
                       capture_output=True, text=True)
    open('%s/readout-%s.txt' % (case, name), 'w').write(r.stdout + r.stderr)
    lines = (r.stdout + r.stderr).rstrip('\n').split('\n')
    hits = [l for l in lines if run in l or 'VOID' in l]
    print("  read-out %-9s exit %d, %d lines, lines with the run name or VOID: %d" % (name, r.returncode, len(lines), len(hits)))
    for l in hits[:4]:
        print("      | " + l.strip()[:210])
    print("      last line: " + lines[-1].strip()[:150])

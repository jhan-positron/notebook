# Load before and after every Intel run that the draft uses (read only).
import glob, os, re
L2 = '/home/jhan/workspace/intel-AMX/exec/results/pr5666-intel-amd-20261201/delphi-3b35/l2/'
groups = {'LQ 31001': range(31001, 31009), 'LQ 31101': range(31101, 31109), 'LQ 31201': range(31201, 31209),
          'refs 3190x': range(31901, 31904), 'positions 3910x': range(39101, 39108), 'LQ2 3110x-3111x and refs 31911': list(range(31109, 31117)) + [31911]}
pat = re.compile(r'busy_all=([0-9.]+)% busy_node0=([0-9.]+)% busy_node1=([0-9.]+)%.*?cards_open=\[([^\]]*)\].*?users=\[([^\]]*)\] loadavg=([0-9.]+)')
for g, ps in groups.items():
    b0, b1, a0, a1, users, cards, n, la = [], [], [], [], set(), set(), 0, []
    for p in ps:
        for f in glob.glob(L2 + 'H__*__p%d.txt' % p):
            t = open(f, errors='replace').read()
            m = pat.search(t.split('\n')[1])
            a = re.search(r'load after the run: ' + pat.pattern, t)
            if not m:
                continue
            n += 1
            b0.append(float(m.group(2))); b1.append(float(m.group(3))); users.add(m.group(5)); cards.add(m.group(4)); la.append(float(m.group(6)))
            if a:
                a0.append(float(a.group(2))); a1.append(float(a.group(3)))
    if n:
        print('%-32s %2d runs; before: node0 %.2f-%.2f %%, node1 %.2f-%.2f %%; after: node0 %s, node1 %s; cards open %s; logged in %s; loadavg %.0f-%.0f' % (
            g, n, min(b0), max(b0), min(b1), max(b1),
            '%.2f-%.2f %%' % (min(a0), max(a0)) if a0 else '-', '%.2f-%.2f %%' % (min(a1), max(a1)) if a1 else '-', sorted(cards), sorted(users), min(la), max(la)))
# runtron blocks: load files
LD = '/home/jhan/workspace/intel-AMX/exec/results/pr5666-intel-amd-20261201/delphi-3b35/load/'
fs = sorted(glob.glob(LD + '*.txt'))
print(len(fs), 'load files of the runtron blocks; first:', os.path.basename(fs[0]))
print(open(fs[0], errors='replace').read()[:1800])

import re, sys
# Print the instructions around each group of vdpbf16ps of one objdump listing. Addresses are dropped, jump targets
# and stack offsets are replaced by N, so two builds can be compared line by line.
ins = []
for line in open(sys.argv[1]):
    m = re.match(r'^\s+([0-9a-f]+):\s+(.*)$', line)
    if m:
        ins.append((int(m.group(1), 16), re.sub(r'\s+', ' ', m.group(2).strip())))
base = ins[0][0]
def norm(t):
    t = re.sub(r'^(j[a-z]+|call) [0-9a-f]+ <([^>]*)>', lambda m: m.group(1) + ' <' + re.sub(r'\+0x[0-9a-f]+$', '+N', m.group(2))[:60] + '>', t)
    t = re.sub(r'\[(rsp|rbp)([+-])0x[0-9a-f]+\]', r'[\1\2N]', t)
    t = re.sub(r'# [0-9a-f]+ <.*$', '# <data>', t)
    return re.sub(r'\[rip\+0x[0-9a-f]+\]', '[rip+N]', t)
groups = []
for i, (a, t) in enumerate(ins):
    if t.startswith('vdpbf16ps'):
        if groups and i - groups[-1][-1] <= 40:
            groups[-1].append(i)
        else:
            groups.append([i])
for g in groups:
    lo, hi = max(0, g[0] - 30), min(len(ins), g[-1] + 30)
    print('@@ group of %d vdpbf16ps, %d instructions, function offset 0x%x, address mod 64 = %d' % (len(g), hi - lo, ins[lo][0] - base, ins[lo][0] % 64))
    for a, t in ins[lo:hi]:
        print(norm(t))

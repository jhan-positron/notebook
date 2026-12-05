#!/usr/bin/env python3
# Compares the source difference of a build (git diff output) with the patch files
# that the build is said to hold. Own tool of the verify step; uses no tool of the record.
import sys, re, hashlib
def parse(path):
    """Return {file: [(old_start, old_len, new_start, new_len, [body lines])]}."""
    out = {}; cur = None; hunk = None
    for line in open(path, encoding='utf-8').read().split('\n'):
        if line.startswith('diff --git') or line.startswith('index '):
            continue
        if line.startswith('--- '):
            continue
        if line.startswith('+++ '):
            cur = re.sub(r'^b/', '', line[4:].strip()); out.setdefault(cur, []); hunk = None; continue
        m = re.match(r'^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@', line)
        if m:
            hunk = (int(m.group(1)), int(m.group(2) or 1), int(m.group(3)), int(m.group(4) or 1), [])
            out[cur].append(hunk); continue
        if hunk is not None and (line[:1] in (' ', '+', '-')):
            hunk[4].append(line)
        elif hunk is not None and line == '':
            # an empty context line can lose its leading blank in some tools; keep it as context
            hunk[4].append(' ')
    return out
def strip_trailing_empty(h):
    b = list(h[4])
    while b and b[-1] == ' ':
        b.pop()
    return (h[0], h[1], h[2], h[3], b)
diff_path = sys.argv[1]; patch_paths = sys.argv[2:]
d = parse(diff_path)
p = {}
for pp in patch_paths:
    for f, hs in parse(pp).items():
        p.setdefault(f, []).extend(hs)
print(f"build difference: {diff_path}")
print(f"patch files     : {patch_paths}")
print(f"files in the build difference: {sorted(d)}")
print(f"files in the patches         : {sorted(p)}")
ok = sorted(d) == sorted(p)
tot_add = tot_del = 0
for f in sorted(set(d) | set(p)):
    dh = [strip_trailing_empty(h) for h in d.get(f, [])]
    ph = [strip_trailing_empty(h) for h in p.get(f, [])]
    add = sum(1 for h in dh for l in h[4] if l.startswith('+'))
    rem = sum(1 for h in dh for l in h[4] if l.startswith('-'))
    tot_add += add; tot_del += rem
    same = dh == ph
    ok = ok and same
    print(f"  {f}: hunks in build difference {len(dh)}, in patches {len(ph)}, added {add}, removed {rem}, hunks equal line by line (ranges and bodies): {same}")
    if not same:
        for a, b in zip(dh, ph):
            if a != b:
                print("    build:", a[:4]); print("    patch:", b[:4])
                for x, y in zip(a[4], b[4]):
                    if x != y: print("    -", repr(x)); print("    +", repr(y))
print(f"total added {tot_add}, removed {tot_del}, sum {tot_add + tot_del}")
print(f"sha256 of the build difference file: {hashlib.sha256(open(diff_path,'rb').read()).hexdigest()}")
print("RESULT:", "the build difference holds exactly the patches" if ok else "MISMATCH")

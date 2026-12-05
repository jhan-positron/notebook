#!/usr/bin/env python3
"""Step 2 of the Q2 check: is patches/revert-3-transpose.patch the change of build h, and does it restore the code of
the commit before PR 5022?

Checks:
 A. The hunk bodies (lines that start with ' ', '+' or '-') of revert-3-transpose.patch equal those of build/build-h.diff.
 B. Apply the patch in memory to src/tron/kernels/amx_attn.cpp of the PR commit (67a380d9c0). The result = source of build h.
 C. Compare the source of build h with the commit before the PR (1a7e0b637e), in the three places of block 3:
      the include, the constant TILE_FP32S with its check, the transpose loop.
    Print every line of block 3 that differs between "before the PR" and "build h".
 D. Print the full diff "commit before the PR" -> "source of build h" of the file, so that what is left is the PR
    without block 3 (in this file).
Read only on ~/workspace/tron (git show). Writes the source of build h into the OUT folder.
"""
import difflib, hashlib, os, re, subprocess, sys
REC = "/home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202"
RES = "/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202"
OUT = os.path.dirname(os.path.abspath(__file__))
REPO = "/home/jhan/workspace/tron"
PR, BEFORE = "67a380d9c0", "1a7e0b637e"
PATH = "src/tron/kernels/amx_attn.cpp"

def git(*a):
    return subprocess.run(["git", "-C", REPO] + list(a), check=True, stdout=subprocess.PIPE).stdout.decode()

def hunks(text):
    """list of (old_start, [body lines]) of a unified diff of one file"""
    out, cur = [], None
    for line in text.split("\n"):
        m = re.match(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", line)
        if m:
            cur = (int(m.group(1)), [])
            out.append(cur)
        elif cur is not None and line[:1] in (" ", "+", "-") and not line.startswith(("+++", "---")):
            cur[1].append(line)
        elif cur is not None and line == "":
            pass
    return out

patch = open(os.path.join(REC, "patches", "revert-3-transpose.patch")).read()
bdiff = open(os.path.join(RES, "build", "build-h.diff")).read()
hp, hb = hunks(patch), hunks(bdiff)
print("A. hunks: patch %d, build-h.diff %d" % (len(hp), len(hb)))
same = len(hp) == len(hb) and all(a == b for a, b in zip(hp, hb))
print("A. hunk bodies and old start lines equal:", same)
body = lambda hs: "\n".join("\n".join(b) for _, b in hs)
print("A. sha256 of the hunk bodies: patch %s, build-h.diff %s" % (hashlib.sha256(body(hp).encode()).hexdigest()[:16], hashlib.sha256(body(hb).encode()).hexdigest()[:16]))
print("A. files named in the patch:", sorted(set(re.findall(r"^\+\+\+ b/(\S+)", patch, re.M))))
print("A. files named in build-h.diff:", sorted(set(re.findall(r"^\+\+\+ b/(\S+)", bdiff, re.M))))
print("A. changed lines of build-h.diff: +%d -%d" % (sum(1 for _, b in hb for l in b if l[0] == "+"), sum(1 for _, b in hb for l in b if l[0] == "-")))

# B. apply in memory
src = git("show", "%s:%s" % (PR, PATH)).split("\n")
res, pos = [], 0
for start, lines in hp:
    i = start - 1
    res += src[pos:i]
    for l in lines:
        if l[0] == " ":
            assert src[i] == l[1:], ("context mismatch at line %d" % (i + 1), src[i], l[1:])
            res.append(src[i]); i += 1
        elif l[0] == "-":
            assert src[i] == l[1:], ("removed line mismatch at line %d" % (i + 1), src[i], l[1:])
            i += 1
        else:
            res.append(l[1:])
    pos = i
res += src[pos:]
hsrc = "\n".join(res)
open(os.path.join(OUT, "s2_amx_attn_build_h.cpp"), "w").write(hsrc)
print("B. patch applies to %s:%s with exact context; source of build h has %d lines (PR: %d lines)" % (PR, PATH, len(res), len(src)))

before = git("show", "%s:%s" % (BEFORE, PATH)).split("\n")

def find(lines, pat, start=0):
    for k in range(start, len(lines)):
        if re.search(pat, lines[k]):
            return k
    return -1

# C1 include
print("C1. include of amx_attn_transpose.hpp: before the PR %s, PR %s, build h %s" % (
    any("amx_attn_transpose.hpp" in l for l in before), any("amx_attn_transpose.hpp" in l for l in src), any("amx_attn_transpose.hpp" in l for l in res)))
# C2 constant
def const_block(lines):
    k = find(lines, r"TILE_FP32S\s*=")
    return k, lines[k - 2:k + 1]
kb, cb = const_block(before); kh, ch = const_block(res); kp, _ = const_block(src)
print("C2. constant TILE_FP32S defined in amx_attn.cpp: before the PR line %d, PR %s, build h line %d" % (kb + 1, "no" if kp < 0 else "line %d" % (kp + 1), kh + 1))
print("C2. the 3 lines (comment, static_assert, constant) equal:", cb == ch)
for l in cb: print("      before | " + l)
for l in ch: print("      build h| " + l)
print("C2. line above and below, before the PR: %r / %r" % (before[kb - 3], before[kb + 1]))
print("C2. line above and below, build h:       %r / %r" % (res[kh - 3], res[kh + 1]))
# C3 the loop: from the comment "// Transpose s_transposed" to the closing brace of the function
def loop(lines):
    a = find(lines, r"// Transpose s_transposed")
    b = find(lines, r"^}$", a)
    return a, b, lines[a:b + 1]
ab, bb, lb = loop(before); ah, bh, lh = loop(res)
print("C3. transpose loop: before the PR lines %d-%d (%d lines), build h lines %d-%d (%d lines)" % (ab + 1, bb + 1, len(lb), ah + 1, bh + 1, len(lh)))
print("C3. loop text equal, line by line:", lb == lh)
for l in difflib.unified_diff(lb, lh, "before the PR", "build h", lineterm="", n=0):
    print("      " + l)
print("C3. line above the loop comment: before the PR %r ; build h %r" % (before[ab - 1], res[ah - 1]))
code = lambda ls: [l for l in ls if l.strip() and not l.strip().startswith("//")]
print("C3. code lines of the loop: before the PR %d, build h %d, equal %s" % (len(code(lb)), len(code(lh)), code(lb) == code(lh)))
# function head around the loop
def head(lines, a):
    k = a
    while k > 0 and "qk_rowmajor_128x4" not in lines[k]:
        k -= 1
    j = k
    while j > 0 and lines[j - 1].strip() and not lines[j - 1].strip().startswith("//") and not lines[j-1].startswith("}"):
        j -= 1
    e = k
    while "{" not in lines[e]:
        e += 1
    return j, e, lines[j:e + 1]
print("C3. head of the function that holds the loop, before the PR:")
j, e, hl = head(before, ab)
for n, l in enumerate(hl): print("      %4d | %s" % (j + 1 + n, l))
print("C3. head of the function that holds the loop, build h:")
j, e, hl = head(res, ah)
for n, l in enumerate(hl): print("      %4d | %s" % (j + 1 + n, l))
print("C3. explicit instantiations in the source of build h:")
for n, l in enumerate(res):
    if l.startswith("template ") and "<GROUP_HEADS" in l or (n > 0 and res[n-1].startswith("template ") and "<GROUP_HEADS" in res[n-1]):
        print("      %4d | %s" % (n + 1, l))
# other uses
for name in ("transpose_scores", "store_transposed_rows", "group_heads_ok", "group_heads", "TILE_FP32S", "LANES_", "ROWS_PER_LANE_4", "unpacked_tile"):
    print("   uses of %-22s in amx_attn.cpp: before the PR %2d, PR %2d, build h %2d" % (name,
        sum(l.count(name) for l in before), sum(l.count(name) for l in src), sum(l.count(name) for l in res)))

d = list(difflib.unified_diff(before, res, "before the PR " + BEFORE, "source of build h", lineterm="", n=2))
open(os.path.join(OUT, "s2_before_to_build_h.diff"), "w").write("\n".join(d) + "\n")
print("D. diff 'commit before the PR' -> 'source of build h' of %s: +%d -%d lines, written to s2_before_to_build_h.diff" % (
    PATH, sum(1 for l in d if l.startswith("+") and not l.startswith("+++")), sum(1 for l in d if l.startswith("-") and not l.startswith("---"))))

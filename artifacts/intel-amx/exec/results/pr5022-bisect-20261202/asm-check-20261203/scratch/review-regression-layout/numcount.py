#!/usr/bin/env python3
"""Count the numbers of part 1 and of section D of the page before and after (text without tags)."""
import re, collections
D="/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/asm-check-20261203/scratch/review-regression-layout"
NUM=re.compile(r"[+−-]?\d[\d,]*(?:\.\d+)?")
def cut(lines, start, end):
    i=[k for k,l in enumerate(lines) if start(l)][0]; j=[k for k,l in enumerate(lines) if end(l) and k>i][0]
    return lines[i:j]
def nums(lines): return collections.Counter(NUM.findall("\n".join(lines)))
for name,start,end in (
    ("part 1 (page start to 'End of part 1')", lambda l: l.startswith("PR 5022 block search"), lambda l: "End of part 1" in l),
    ("section D (heading D to heading E)", lambda l: l.startswith("D. Where every number of part 1"), lambda l: l.startswith("E. The checks in the order")),
    ("section L (every pair as a figure)", lambda l: l.startswith("L. Every pair as a figure"), lambda l: l.startswith("M. What this search cannot show")),
    ("section F", lambda l: l.startswith("F. Checks behind Finding 1"), lambda l: l.startswith("G. Checks behind Finding 2")),
    ("section G", lambda l: l.startswith("G. Checks behind Finding 2"), lambda l: l.startswith("H. Checks behind Finding 3")),
    ("section H", lambda l: l.startswith("H. Checks behind Finding 3"), lambda l: l.startswith("I. Other checks")),
    ("section J", lambda l: l.startswith("J. Machine load"), lambda l: l.startswith("K. The code of the two changes")),
    ("section A+B", lambda l: l.startswith("A. The test, the decision rule"), lambda l: l.startswith("C. All product code changes")),
    ):
    a=cut(open(D+"/before.txt",encoding="utf-8").read().split("\n"),start,end)
    b=cut(open(D+"/after.txt",encoding="utf-8").read().split("\n"),start,end)
    na,nb=nums(a),nums(b)
    print("== %s: text lines %d -> %d; number tokens %d -> %d; distinct %d -> %d"%(name,len(a),len(b),sum(na.values()),sum(nb.values()),len(na),len(nb)))
    gone={k:v-nb.get(k,0) for k,v in na.items() if v>nb.get(k,0)}
    new={k:v-na.get(k,0) for k,v in nb.items() if v>na.get(k,0)}
    print("   numbers with fewer occurrences after:",gone)
    print("   numbers with more occurrences after:",new)
    import difflib
    ch=[l for l in difflib.unified_diff(a,b,lineterm="",n=0) if l[:1] in "+-" and l[:3] not in ("+++","---")]
    print("   changed text lines:",len(ch))

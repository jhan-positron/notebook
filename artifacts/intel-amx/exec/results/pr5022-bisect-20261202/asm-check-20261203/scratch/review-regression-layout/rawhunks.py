#!/usr/bin/env python3
"""List the hunks of the raw HTML diff. For each hunk: line ranges, sizes, and whether the text without tags changed."""
import difflib, re, sys, html
a=open(sys.argv[1],encoding="utf-8").read().split("\n")
b=open(sys.argv[2],encoding="utf-8").read().split("\n")
def strip(lines):
    t=re.sub(r"<[^>]+>","","\n".join(lines)); return re.sub(r"\s+"," ",html.unescape(t)).strip()
sm=difflib.SequenceMatcher(None,a,b,autojunk=False)
k=0
for tag,i1,i2,j1,j2 in sm.get_opcodes():
    if tag=="equal": continue
    k+=1
    ta,tb=strip(a[i1:i2]),strip(b[j1:j2])
    kind="markup only" if ta==tb else "text"
    print("HUNK %d %s before %d-%d (%d lines) after %d-%d (%d lines) : %s"%(k,tag,i1+1,i2,i2-i1,j1+1,j2,j2-j1,kind))
    if kind=="markup only":
        for l in a[i1:i2]: print("   < "+l[:1500])
        for l in b[j1:j2]: print("   > "+l[:1500])
print("hunks:",k, "lines before",len(a),"after",len(b))

#!/usr/bin/env python3
"""Checks of the README of the block search against its copy of before, and of the State table."""
import re, json, difflib, sys
B="/home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202/README.md"
A="/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/asm-check-20261203/page-before/README.md"
def state(path):
    lines=open(path,encoding="utf-8").read().split("\n")
    heads=[(i,l) for i,l in enumerate(lines) if l.startswith("#")]
    hits=[i for i,l in heads if l.lstrip("#").strip().startswith("State")]
    exact=[i for i,l in heads if l.strip()=="## State"]
    j=hits[0]+1
    while j<len(lines) and not lines[j].startswith("#"): j+=1
    rows=[l for l in lines[hits[0]+1:j] if l.startswith("|")]
    other=[l for l in lines[hits[0]+1:j] if l.strip() and not l.startswith("|")]
    return lines,heads,hits,exact,rows,other,j
for name,path in (("before",A),("after",B)):
    lines,heads,hits,exact,rows,other,j=state(path)
    cells=[[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    sep=[c for c in cells if all(re.fullmatch(r":?-+:?",x) for x in c)]
    data=[c for c in cells if c not in sep][1:]
    bad=[k for k,c in enumerate(data) if len(c)!=3]
    nostamp=[c[0] for c in data if not re.match(r"\d{4}-\d\d-\d\d \d\d:\d\d",c[0])]
    empty=[c[0] for c in data if any(x=="" for x in c)]
    print("== %s: lines %d, headings %d, headings that start with 'State': %d, exact '## State': %d"%(name,len(lines),len(heads),len(hits),len(exact)))
    print("   State section ends at line %d of %d (last section of the file: %s)"%(j,len(lines),j>=len(lines)-1))
    print("   header:",cells[0],"separator rows:",len(sep),"data rows:",len(data))
    print("   rows without 3 cells:",bad,"; rows without a time stamp at the start:",nostamp,"; rows with an empty cell:",empty)
    print("   first row stamp:",data[0][0],"; last row stamp:",data[-1][0])
    print("   lines of the section that are no table row:",len(other),[o[:80] for o in other[:5]])
    stamps=[c[0][:16] for c in data]
    back=[(stamps[k-1],stamps[k]) for k in range(1,len(stamps)) if stamps[k]<stamps[k-1]]
    print("   places where the start stamp goes back:",back)
    if name=="after": after_data=data
    else: before_data=data
print("old rows kept unchanged and in order:", after_data[:len(before_data)]==before_data, "; new rows:",len(after_data)-len(before_data))
# headings before/after
la=[l for l in open(A,encoding="utf-8").read().split("\n") if l.startswith("#")]
lb=[l for l in open(B,encoding="utf-8").read().split("\n") if l.startswith("#")]
print("heading diff:")
for l in difflib.unified_diff(la,lb,lineterm="",n=0):
    if l[:1] in "+-" and l[:3] not in ("+++","---"): print("  ",l[:200])

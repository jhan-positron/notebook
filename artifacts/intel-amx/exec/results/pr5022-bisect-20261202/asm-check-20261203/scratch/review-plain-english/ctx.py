#!/usr/bin/env python3
"""Print every hit of a plain phrase in a text file with the line number and N characters around it.
Usage: ctx.py file width phrase [phrase ...]"""
import sys
f, w = sys.argv[1], int(sys.argv[2])
lines = open(f, encoding="utf-8").read().split("\n")
for pat in sys.argv[3:]:
    hits = []
    for i, l in enumerate(lines, 1):
        s = 0
        while True:
            k = l.find(pat, s)
            if k < 0: break
            hits.append((i, l[max(0, k-w):k+len(pat)+w]))
            s = k + len(pat)
    print(f"=== [{pat}] {len(hits)} hits")
    for i, t in hits:
        print(f"  L{i}: ...{t}...")

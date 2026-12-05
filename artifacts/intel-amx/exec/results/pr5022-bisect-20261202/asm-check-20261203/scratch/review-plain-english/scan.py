#!/usr/bin/env python3
"""Mechanical scan of the new text lines (the '>' lines of a diff file).
Prints: sentences with more than N words, sentences with a split word (because, since, which means, so that) or a semicolon.
Usage: scan.py diff-file max-words"""
import sys, re
maxw=int(sys.argv[2])
new=[l[2:] for l in open(sys.argv[1],encoding='utf-8').read().split('\n') if l.startswith('> ')]
old=set(l[2:] for l in open(sys.argv[1],encoding='utf-8').read().split('\n') if l.startswith('< '))
text=' '.join(new) if sys.argv[1].endswith('readme.diff') else None
def sentences(t):
    t=re.sub(r'\s+',' ',t)
    return [s.strip() for s in re.split(r'(?<=[.!?:])\s+(?=[A-Z"“`\[(−0-9*])', t) if s.strip()]
oldsent=set()
for l in old:
    oldsent.update(sentences(l))
seen=set()
blocks=[text] if text else new
for b in blocks:
    for s in sentences(b):
        if s in oldsent or s in seen: continue
        seen.add(s)
        w=len(s.split())
        flags=[]
        if w>maxw: flags.append('LONG %d'%w)
        for k in (' because ',' since ','which means','so that',';'):
            if k in s: flags.append(k.strip())
        if flags and not s.startswith('|') and not re.match(r'^\d+[+ -]',s):
            print('[%s] %s'%(', '.join(flags), s[:420]))

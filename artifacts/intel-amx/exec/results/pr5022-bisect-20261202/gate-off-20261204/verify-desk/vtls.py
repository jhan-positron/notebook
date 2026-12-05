#!/usr/bin/env python3
"""Own compare of the thread-local symbol lists of two builds (from `readelf -sW`). No tool of the record."""
import sys, importlib.util, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vsyms
def short(n):
    return n if len(n) <= 110 else n[:70] + " ... " + n[-35:]
def cmp(a, b):
    A = vsyms.tls(a); B = vsyms.tls(b)
    print(f"== thread-local symbols, build {a} against build {b}: {len(A)} and {len(B)} symbols; sum of sizes {sum(s['size'] for s in A)} and {sum(s['size'] for s in B)} bytes")
    if len(A) == len(B):
        same_all = sum(1 for x, y in zip(A, B) if (x['value'], x['size'], x['name'], x['bind'], x['ndx']=='UND') == (y['value'], y['size'], y['name'], y['bind'], y['ndx']=='UND'))
        same_os = sum(1 for x, y in zip(A, B) if (x['value'], x['size']) == (y['value'], y['size']))
        print(f"   pairs in order of offset: equal in offset, size, name and binding: {same_all} of {len(A)}; equal in offset and size: {same_os} of {len(A)}")
        for x, y in zip(A, B):
            if x['name'] != y['name']:
                print(f"   name differs at offset {x['value']} (size {x['size']} / {y['size']}):\n      {a}: {short(x['name'])}\n      {b}: {short(y['name'])}")
                print(f"      equal after the .llvm number is cut: {vsyms.cut_llvm(x['name']) == vsyms.cut_llvm(y['name'])}")
    else:
        nb = {vsyms.cut_llvm(s['name']): s for s in B}; na = {vsyms.cut_llvm(s['name']): s for s in A}
        only_a = [s for s in A if vsyms.cut_llvm(s['name']) not in nb]; only_b = [s for s in B if vsyms.cut_llvm(s['name']) not in na]
        print(f"   only in {a}: {[(s['value'], s['size'], short(s['name'])) for s in only_a]}")
        print(f"   only in {b}: {[(s['value'], s['size'], short(s['name'])) for s in only_b]}")
        import collections
        d = collections.Counter(); und = 0
        for s in A:
            t = nb.get(vsyms.cut_llvm(s['name']))
            if t is None: continue
            if s['ndx'] == 'UND': und += 1; continue
            assert s['size'] == t['size']
            d[s['value'] - t['value']] += 1
        print(f"   matched by name: offset in {a} minus offset in {b} -> number of defined symbols: {dict(d)}; undefined (no offset): {und}")
        if only_a:
            p = only_a[0]['value']
            front = [s for s in A if s['ndx'] != 'UND' and s['value'] < p]; behind = [s for s in A if s['ndx'] != 'UND' and s['value'] > p]
            print(f"   defined symbols of {a} in front of offset {p}: {len(front)}; behind it: {len(behind)}")
            print(f"   of the symbols in front: difference 0 for {sum(1 for s in front if s['value'] == nb[vsyms.cut_llvm(s['name'])]['value'])}; of the symbols behind: difference 2048 for {sum(1 for s in behind if s['value'] - nb[vsyms.cut_llvm(s['name'])]['value'] == 2048)}")
for pair in sys.argv[1:]:
    a, b = pair.split("-"); cmp(a, b)

#!/usr/bin/env python3
"""Segment layout of the TLS-carrying libraries as mapped in two stored process records, against the files on the agent machine.
andoria-11: /proc/pid/maps (start-end, file offset). delphi-3b35: /proc/pid/numa_maps (start address and file name only).
For each library: the list of mapping start offsets relative to its first mapping."""
import re,subprocess,sys,collections
A='/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/andoria-11/l2/logs/G__M__p6901.0-2.maps'
I='/home/jhan/workspace/intel-AMX/exec/results/amd-regress-20261127/delphi-3b35/l2/logs/FT7__Y__p1.1-2.numa_maps'
S='/tmp/claude-0/-home-jhan-workspace-intel-AMX-muse-glimmer/bcce4ec2-7119-4cba-beb7-37dbeb925f9a/scratchpad/evidence-map'
LIBS={'libjemalloc.so.2':S+'/dl-jemalloc/x/usr/lib/x86_64-linux-gnu/libjemalloc.so.2','libc.so.6':'/usr/lib/x86_64-linux-gnu/libc.so.6','libstdc++.so.6.0.30':'/usr/lib/x86_64-linux-gnu/libstdc++.so.6.0.30','libunwind.so.8.0.1':'/usr/lib/x86_64-linux-gnu/libunwind.so.8.0.1','libuuid.so.1.3.0':'/usr/lib/x86_64-linux-gnu/libuuid.so.1.3.0','libudev.so.1.7.2':'/usr/lib/x86_64-linux-gnu/libudev.so.1.7.2','libtbb.so.12.5':S+'/dl-tbb/x/usr/lib/x86_64-linux-gnu/libtbb.so.12.5','libhwloc.so.15.5.2':'/usr/lib/x86_64-linux-gnu/libhwloc.so.15.5.2'}
am=collections.defaultdict(list)
for line in open(A):
    f=line.split()
    if len(f)>=6:
        s,e=[int(x,16) for x in f[0].split('-')]
        am[f[5].split('/')[-1]].append((s,e,f[1],int(f[2],16)))
im=collections.defaultdict(list)
for line in open(I):
    m=re.match(r'([0-9a-f]+) .*file=(\S+)',line)
    if m: im[m.group(2).split('/')[-1]].append(int(m.group(1),16))
def here(path):
    out=subprocess.run(['readelf','-lW',path],capture_output=True,text=True).stdout
    segs=[]
    for l in out.splitlines():
        q=l.split()
        if q and q[0]=='LOAD':
            off=int(q[1],16); va=int(q[2],16); fs=int(q[4],16); ms=int(q[5],16)
            segs.append((va&~0xfff, ((va+ms+0xfff)&~0xfff)))
    return segs
for lib,path in LIBS.items():
    a=sorted(am.get(lib,[])); i=sorted(im.get(lib,[]))
    arel=[(s-a[0][0],e-a[0][0],p,o) for s,e,p,o in a] if a else []
    irel=[x-i[0] for x in i] if i else []
    h=here(path)
    print(lib)
    print('   andoria-11 maps (start, end, perm, file offset):',[(hex(s),hex(e),p,hex(o)) for s,e,p,o in arel])
    print('   delphi-3b35 numa_maps starts:',[hex(x) for x in irel])
    print('   agent machine file, LOAD segments page-rounded (start,end):',[(hex(s),hex(e)) for s,e in h])
    astarts=[s for s,e,p,o in arel]
    print('   starts equal andoria-11 vs delphi-3b35:', astarts==irel, '| end of last mapping andoria-11:',hex(arel[-1][1]) if arel else None,'| agent file end:',hex(h[-1][1]) if h else None)

#!/usr/bin/env python3
"""Independent recomputation (verifier). Static TLS layout by the glibc 2.35 rule (elf/dl-tls.c:264-309), then the
stack pointer inside the kernel and the array offsets, modulo 4096. Library TLS sizes: readelf on the agent machine
(libc 144, libstdc++ 32, libunwind 16, libuuid 80, libudev 16, all align 8) and libjemalloc2 5.2.1-4ubuntu1 (6216, align 8)."""
def roundup(x,a): return (x+a-1)//a*a
def used(mods):
    offset=0; freetop=0; freebottom=0; max_align=64
    for size,align in mods:
        max_align=max(max_align,align)
        if freebottom-freetop>=size:
            off=roundup(freetop+size,align)
            if off<=freebottom:
                freetop=off; continue
        off=roundup(offset+size,align)
        if off>offset+size+(freebottom-freetop):
            freetop=offset; freebottom=off-size
        offset=off
    return offset,max_align
LIB_RINZLER=[(16,8),(80,8),(6216,8),(32,8),(144,8),(16,8)]   # libunwind, libuuid, libjemalloc, libstdc++, libc, libudev (breadth-first order of DT_NEEDED)
LIB_RUNTRON=[(16,8),(6216,8),(32,8),(144,8),(16,8)]          # libunwind, libjemalloc, libstdc++, libc, libudev
PT={'x':17809,'y':19921,'X':14449,'Y':16497,'M':16497,'S':16497,'R':16497}
SPD=2496
def place(prog_tls,libs,opt,chain,align,frame,arrs,nns=4):
    U,ma=used([(prog_tls,64)]+libs)
    surplus=(nns-1)*144+nns*144+opt+144
    area=roundup(U+surplus,ma)
    tp=(-SPD)%4096
    stacktop=tp-area                      # exact (not reduced)
    entry_run=stacktop-200
    rsp=((entry_run-chain-48)//align*align-frame)
    return U,area,stacktop%4096,rsp%4096,[(rsp+a)%4096 for a in arrs],tp-rsp
G_M=(1248,64,13824,(1472,9664)); G_X=(1248,64,9408,(576,5248)); L_M=(1072,64,10752,(2496,)); L_X=(1072,64,10688,(2432,))
G_R=(1248,4096,24576,(6400,14592))
rows=[
 ('andoria-07 G__x__p81 nightly x',      'x',LIB_RINZLER,512, G_X,'arrays 2048, 2624'),
 ('andoria-07 G__X__p81 build X',        'X',LIB_RINZLER,512, G_X,'arrays 1344, 1920'),
 ('andoria-07 G__y__p81/p84 nightly y',  'y',LIB_RINZLER,512, G_M,'arrays 512, 512'),
 ('andoria-07 G__Y__p81 build Y',        'Y',LIB_RINZLER,512, G_M,'arrays 3968, 3968'),
 ('andoria-07 G__y__p82 y at 1152',      'y',LIB_RINZLER,1152,G_M,'arrays 3968, 3968'),
 ('andoria-07 G__Y__p83 Y at 3968',      'Y',LIB_RINZLER,3968,G_M,'arrays 512, 512'),
 ('andoria-11 G__M__p6901 build M',      'M',LIB_RINZLER,512, G_M,'arrays 3968, 3968'),
 ('andoria-11 G__M__p6900 M at 3968',    'M',LIB_RINZLER,3968,G_M,'arrays 512, 512'),
 ('andoria-07 G__M__p6901 build M (missed by the report)', 'M',LIB_RINZLER,512, G_M,'arrays 3968, 3968'),
 ('andoria-07 G__M__p6900 M at 3968 (missed by the report)','M',LIB_RINZLER,3968,G_M,'arrays 512, 512'),
 ('andoria-11 L__x__p600 nightly x',     'x',LIB_RINZLER,512, L_X,'sp 384'),
 ('andoria-11 L__y__p600 nightly y',     'y',LIB_RINZLER,512, L_M,'sp 2304'),
 ('andoria-11 L__t__p1400 y at 2432',    'y',LIB_RINZLER,2432,L_M,'sp 384'),
 ('andoria-11 L__M__p7211 build M',      'M',LIB_RINZLER,512, L_M,'sp 1664'),
 ('andoria-11 L__M__p7213 M at 3840',    'M',LIB_RINZLER,3840,L_M,'sp 2432'),
 ('andoria-11 L__S__p7212 build S llama (plain locals)','S',LIB_RINZLER,512, L_M,'sp 1664'),
 ('andoria-11 L__S__p7214 S at 3840',    'S',LIB_RINZLER,3840,L_M,'sp 2432'),
 ('andoria-11 G__S__p7202 build S placed','S',LIB_RINZLER,512, G_R,'sp 0; arrays 2304, 2304 (G__S__p7201)'),
 ('andoria-11 G__S__p7204 S at 4352',    'S',LIB_RINZLER,4352,G_R,'sp 0; arrays 2304, 2304 (G__S__p7203/7206)'),
]
print('%-58s %-6s %-6s %-5s %-5s %-14s %s'%('run','U','area','top','sp','arrays','measured (stored files)'))
for name,k,libs,opt,(chain,al,frame,arrs),meas in rows:
    U,area,st,rsp,offs,d=place(PT[k],libs,opt,chain,al,frame,arrs)
    print('%-58s %-6d %-6d %-5d %-5d %-14s %s'%(name,U,area,st,rsp,', '.join(map(str,offs)),meas))
print()
print('runtron of build M (TLS 10384), Muse Glimmer kernel, and llama kernel:')
for opt in (512,1024,1536,2048,2560,3072,3584,4096):
    U,area,st,rsp,offs,d=place(10384,LIB_RUNTRON,opt,*G_M)
    U2,area2,st2,rsp2,offs2,d2=place(10384,LIB_RUNTRON,opt,*L_M)
    print('  setting %4d: U %d area %d top %4d | Muse sp %4d arrays %s fs_base-rsp %d | llama sp %4d s_pages %s'%(opt,U,area,st,rsp,offs,d,rsp2,offs2))
print('rinzler rule applied to runtron (the coordinator README line 66): sp = (64 - roundup(10384,64) - 13824) mod 4096 =',(64-roundup(10384,64)-13824)%4096,'arrays',[(((64-roundup(10384,64)-13824)%4096)+a)%4096 for a in (1472,9664)])
print('same rule at setting 2048:',(64-roundup(10384,64)-13824-1536)%4096,[(((64-roundup(10384,64)-13824-1536)%4096)+a)%4096 for a in (1472,9664)])
for nm,tls,libs in (('rinzler M',16497,LIB_RINZLER),('runtron M',10384,LIB_RUNTRON)):
    U,ma=used([(tls,64)]+libs); print(nm,'U',U,'area',roundup(U+1664,64),'area - roundup(PT_TLS,64) =',roundup(U+1664,64)-roundup(tls,64))

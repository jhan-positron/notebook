import sys, os, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from velf import Elf
builds = [('C', '/home/jhan/workspace/ai-runs/amd-regress-20261127-debs/unpacked/b35build.a-1a7e0b63/opt/positron/bin/rinzler'),
          ('D', '/home/jhan/workspace/ai-runs/amd-regress-20261127-debs/unpacked/b35build.b-67a380d9/opt/positron/bin/rinzler')]
for p in sorted(glob.glob('/home/jhan/workspace/ai-runs/pr5022-bisect-20261202-stage/unpacked/swdbuild.*/opt/positron/bin/rinzler')):
    builds.append((p.split('swdbuild.')[1].split('/')[0], p))
print('%-12s %10s %10s %10s %10s %8s %8s' % ('build', '.rodata', '.text addr', '.text size', '.tbss', 'tdata', 'file size'))
for name, p in builds:
    e = Elf(p)
    print('%-12s %10d %#10x %10d %10d %8d %10d' % (name, e.by['.rodata']['size'], e.by['.text']['addr'], e.by['.text']['size'], e.by['.tbss']['size'], e.by['.tdata']['size'], os.path.getsize(p)))

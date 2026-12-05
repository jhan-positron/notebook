import sys, os, re, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from velf import Elf
A, B = Elf(sys.argv[1]), Elf(sys.argv[2])
fa = collections.Counter(n for v, s, t, b, sh, n in A.symbols() if t == 2 and sh != 0)
fb = collections.Counter(n for v, s, t, b, sh, n in B.symbols() if t == 2 and sh != 0)
only_a = [n for n in fa if n not in fb]; only_b = [n for n in fb if n not in fa]
print('function names only in D: %d (symbols %d); only in h: %d (symbols %d)' % (len(only_a), sum(fa[n] for n in only_a), len(only_b), sum(fb[n] for n in only_b)))
def kind(n):
    if re.search(r'\.llvm\.\d+', n): return 'name with a ".llvm.<number>" suffix (local symbol renamed by the compiler)'
    if re.search(r'17h[0-9a-f]{16}E', n): return 'Rust name with a hash'
    return 'other'
print('kinds of the names only in D: %s' % dict(collections.Counter(kind(n) for n in only_a)))
print('kinds of the names only in h: %s' % dict(collections.Counter(kind(n) for n in only_b)))
strip = lambda n: re.sub(r'\.llvm\.\d+', '.llvm.N', n)
sa = collections.Counter(strip(n) for n in only_a); sb = collections.Counter(strip(n) for n in only_b)
print('after the number of the ".llvm." suffix is masked: names only in D %d, only in h %d' % (len([n for n in sa if n not in sb]), len([n for n in sb if n not in sa])))
print('examples:', only_a[:3])
samecount_diff = [n for n in fa if n in fb and fa[n] != fb[n]]
print('names in both builds with another count of symbols: %d' % len(samecount_diff))

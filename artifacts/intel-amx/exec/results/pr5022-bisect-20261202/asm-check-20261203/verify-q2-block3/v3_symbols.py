#!/usr/bin/env python3
"""Symbols of the AMX kernels and of the header's functions in the builds, read from .symtab with velf.py (no nm)."""
import sys, os, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from velf import Elf
TYPES = {0: 'NOTYPE', 1: 'OBJECT', 2: 'FUNC', 3: 'SECTION', 4: 'FILE', 6: 'TLS'}
BIND = {0: 'LOCAL', 1: 'GLOBAL', 2: 'WEAK'}
for arg in sys.argv[1:]:
    name, path = arg.split('=', 1)
    e = Elf(path)
    syms = e.symbols()
    print('== build %s: %s' % (name, path))
    print('   .symtab entries: %d; FUNC entries with size > 0: %d' % (len(syms), sum(1 for s in syms if s[2] == 2 and s[1] > 0)))
    for pat in ('transpose_scores', 'store_transposed_rows', 'amx_attn_transpose', 'TILE_FP32S', 'unpacked_tile', 't_amx_numerics', 'amx_attn_h128g4'):
        hits = [s for s in syms if pat in s[5]]
        print('   symbols whose name holds %-22s: %d' % (pat, len(hits)))
        if pat == 'amx_attn_h128g4':
            names = subprocess.run(['c++filt'], input='\n'.join(h[5] for h in hits), capture_output=True, text=True).stdout.split('\n')
            for h, dem in sorted(zip(hits, names)):
                print('      0x%08x %6d bytes %-6s %-6s %s' % (h[0], h[1], TYPES.get(h[2], h[2]), BIND.get(h[3], h[3]), dem))
                print('             %s' % h[5])

#!/usr/bin/env python3
"""Critic check 5: length of every proposed note at the right edge of a code line (limit: about 60 characters)."""
notes = [
 ("Fig 2 / K1, line 150", "compile-time helper: leaves no code in the build"),
 ("Fig 2 / K1, line 160", "compile-time test, no call: frame 9,408 → 13,824 bytes"),
 ("Fig 2, test line 154", "same build as the PR form, byte for byte (build j)"),
 ("K2, test line 154", "1 code line; same build as the PR form (build j)"),
 ("Fig 2 / K7, line 198", "buffer P: 2,048 bytes, one per compiled function"),
 ("Fig 2 / K7, line 251", "compiles the function for 4 heads, with its own P"),
 ("Fig 2 / K7, line 253", "compiles it for 16 heads, with its own P: +2,048 bytes"),
 ("K1, line 175", "compile-time use of shape_ok(): no call in the build"),
 ("K5, line 1881", "evaluated by the compiler: no call in the build"),
 ("K3, line 1540", "one call of available() per call; false without AMX"),
 ("K3, line 1550", "gate true: 128-byte zero fill on every call, any CPU"),
 ("K4, line 1633", "tested per query token and page; false on the AMD CPU"),
 ("K6, line 1757", "4,096 bytes, at the frame bytes of dot_q"),
 ("K6, line 1790", "8,192 bytes, at the frame bytes of the AVX score array"),
 ("K5, line 1886", "the AMX page code (inlined; never runs on the AMD CPU)"),
]
for where, text in notes:
    print("%2d characters  %-22s %s" % (len(text), where, text))
print("longest:", max(len(t) for _, t in notes))

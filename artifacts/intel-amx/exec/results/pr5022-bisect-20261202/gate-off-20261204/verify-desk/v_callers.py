#!/usr/bin/env python3
"""Who calls tron::amx_attn_h128g4::available()? The call sites come from the byte scan (e8 + 32-bit distance) of
.text; each is then shown by objdump, and the calling function is named. Also checks the chance matches of
v_refs.py by disassembly. Own tool of the verify step. Usage: v_callers.py TAG [0xADDR_OF_OTHER_HIT ...]"""
import sys, os, re, bisect, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vdis, vsyms
tag = sys.argv[1]
st = vdis.symtab(tag)
funcs = sorted([(s["value"], s["size"], s["name"]) for s in st if s["type"] == "FUNC" and s["ndx"] != "UND" and s["size"] > 0])
starts = [f[0] for f in funcs]
def owner(addr):
    i = bisect.bisect_right(starts, addr) - 1
    return funcs[i] if i >= 0 and funcs[i][0] <= addr < funcs[i][0] + funcs[i][1] else None
text = None
for line in open(f"{vsyms.SC}/sec-{tag}.txt"):
    m = re.match(r"^\s*\[\s*\d+\]\s+\.text\s+\S+\s+([0-9a-f]{16})\s+([0-9a-f]+)\s+([0-9a-f]+)", line)
    if m: text = (int(m.group(1), 16), int(m.group(2), 16), int(m.group(3), 16))
data = np.fromfile(vdis.path(tag), dtype=np.uint8, count=text[2], offset=text[1])
v = np.lib.stride_tricks.sliding_window_view(data, 4).copy().view("<i4").reshape(-1).astype(np.int64)
pos = np.arange(v.shape[0], dtype=np.int64) + text[0]
av = [s for s in st if s["name"] == "_ZN4tron15amx_attn_h128g49availableEv"][0]
hits = [int(h) for h in np.nonzero(pos + 4 + v == av["value"])[0] if h >= 1 and data[h - 1] == 0xE8]
print(f"build {tag}: available() at 0x{av['value']:x}; call sites (e8 + distance) in .text: {len(hits)}")
dem = lambda n: subprocess.run(["c++filt", n], capture_output=True, text=True).stdout.strip()
for h in hits:
    site = text[0] + h - 1
    o = owner(site)
    d = dem(o[2])
    model = "Muse Glimmer" if "Muse_Glimmer" in o[2] else ("llama" if "3llmI" in o[2] else "?")
    ex = "tp4_min512_tensor" if "tp4_min512_tensor" in o[2] else ("tp2_min1k_tensor" if "tp2_min1k_tensor" in o[2] else "third copy")
    tail = d[d.rfind("::state::"):][:120] if "::state::" in d else d[-120:]
    ins = vdis.disasm(tag, site, 5)
    print(f"   call at 0x{site:x} = function start 0x{o[0]:x} + 0x{site - o[0]:x} (function size {o[1]} bytes), model {model}, copy {ex}")
    print(f"      objdump: {ins[0][1][:80] if ins else '?'}")
    print(f"      mangled name: starts '{o[2][:44]}', holds '5stateC': {'5stateC' in o[2]}, ends '{o[2][-40:]}'")
    print(f"      demangled name, part from '::state::': {tail}")
for a in sys.argv[2:]:
    a = int(a, 16); o = owner(a)
    ins = vdis.disasm(tag, o[0], o[1])
    for i, (ad, t) in enumerate(ins):
        nxt = ins[i + 1][0] if i + 1 < len(ins) else o[0] + o[1]
        if ad <= a < nxt:
            print(f"   chance-match check: the 4 bytes at 0x{a:x} lie inside the instruction at 0x{ad:x} (length {nxt - ad} bytes, the 4 bytes start at byte {a - ad} of it): {t[:110]}")

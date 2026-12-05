#!/usr/bin/env python3
"""Own search for references to the functions of the namespace tron::amx_attn_h128g4 in one build.
It reads the section table (readelf -SW, saved text), the symbols (readelf -sW, saved text) and the bytes of the
build file. It does not use any tool of the record.
 (a) executable sections: every byte position p is read as a signed 32-bit distance v. A hit is
     address(p) + 4 + k + v == target for k = 0, 1, 2 or 4 (k = bytes of an immediate behind the distance).
     The byte(s) in front of p name the kind: e8 = call, e9 = jmp, 0f 8x = conditional jump, other.
 (b) every allocated section with file content that is not executable: the 8-byte value of the target address,
     at every byte position, and at 8-byte steps any value inside [target, target + size).
 (c) the same sections: a signed 32-bit value v at position p with address(p) + v == target (a distance from the
     place itself, the form of the unwind tables).
 (d) dynamic relocation entries (readelf -rW): addend or symbol value inside [target, target + size).
Usage: v_refs.py TAG"""
import sys, os, re, subprocess, bisect, collections
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vdis, vsyms
tag = sys.argv[1]
SC = vsyms.SC
secs = []
for line in open(f"{SC}/sec-{tag}.txt"):
    m = re.match(r"^\s*\[\s*(\d+)\]\s+(\S+)\s+(\S+)\s+([0-9a-f]{16})\s+([0-9a-f]+)\s+([0-9a-f]+)\s+([0-9a-f]+)\s+(\S*)\s", line)
    if m:
        secs.append(dict(name=m.group(2), type=m.group(3), addr=int(m.group(4), 16), off=int(m.group(5), 16), size=int(m.group(6), 16), flags=m.group(8)))
data = open(vdis.path(tag), "rb").read()
st = vdis.symtab(tag)
funcs = sorted([(s["value"], s["size"], s["name"]) for s in st if s["type"] == "FUNC" and s["ndx"] != "UND" and s["size"] > 0])
starts = [f[0] for f in funcs]
def owner(addr):
    i = bisect.bisect_right(starts, addr) - 1
    if i >= 0 and funcs[i][0] <= addr < funcs[i][0] + funcs[i][1]:
        return funcs[i]
    return None
targets = [s for s in st if s["type"] == "FUNC" and "amx_attn_h128g4" in s["name"]]
def short(n):
    m = re.search(r"amx_attn_h128g4(?:12_GLOBAL__N_1)?\d+([a-z_0-9]+?)(ILm(\d+)E|E)", n)
    return (m.group(1) + (f"<{m.group(3)}>" if m.group(3) else "")) if m else n[:40]
print(f"build {tag}: {vdis.path(tag)}")
exe = [s for s in secs if "X" in s["flags"] and s["type"] == "PROGBITS"]
dat = [s for s in secs if "A" in s["flags"] and "X" not in s["flags"] and s["type"] != "NOBITS" and s["size"] > 0]
print(f"executable sections searched: {[(s['name'], s['size']) for s in exe]}")
print(f"other allocated sections with file content searched: {len(dat)}: {[s['name'] for s in dat]}")
# (d) relocations
rel = subprocess.run(["readelf", "-rW", vdis.path(tag)], capture_output=True, text=True).stdout.splitlines()
relrows = []
for line in rel:
    p = line.split()
    if len(p) >= 4 and re.fullmatch(r"[0-9a-f]{16}", p[0]) and p[2].startswith("R_X86_64"):
        typ = p[2]
        if typ == "R_X86_64_RELATIVE":
            relrows.append((int(p[0], 16), typ, int(p[3], 16), ""))
        else:
            val = int(p[3], 16) if re.fullmatch(r"[0-9a-f]{16}", p[3]) else 0
            relrows.append((int(p[0], 16), typ, val, " ".join(p[4:])))
print(f"relocation entries read: {len(relrows)}; kinds: {dict(collections.Counter(r[1] for r in relrows))}")
exe_arr = []
for s in exe:
    b = np.frombuffer(data, dtype=np.uint8, count=s["size"], offset=s["off"])
    v = np.lib.stride_tricks.sliding_window_view(b, 4).copy().view("<i4").reshape(-1).astype(np.int64)
    exe_arr.append((s, b, v))
dat_arr = []
for s in dat:
    b = np.frombuffer(data, dtype=np.uint8, count=s["size"], offset=s["off"])
    if s["size"] >= 4:
        v = np.lib.stride_tricks.sliding_window_view(b, 4).copy().view("<i4").reshape(-1).astype(np.int64)
    else:
        v = np.zeros(0, dtype=np.int64)
    dat_arr.append((s, b, v))
for t in sorted(targets, key=lambda s: s["value"]):
    T, size = t["value"], t["size"]
    kinds = collections.Counter(); sites = []
    for s, b, v in exe_arr:
        pos = np.arange(v.shape[0], dtype=np.int64) + s["addr"]
        for k in (0, 1, 2, 4):
            hit = np.nonzero(pos + 4 + k + v == T)[0]
            for h in hit:
                h = int(h); p1 = int(b[h - 1]) if h >= 1 else -1; p2 = int(b[h - 2]) if h >= 2 else -1
                if k == 0 and p1 == 0xE8: kind = "call"
                elif k == 0 and p1 == 0xE9: kind = "jmp"
                elif k == 0 and p2 == 0x0F and 0x80 <= p1 <= 0x8F: kind = "conditional jump"
                else: kind = f"other (k={k}, bytes in front {p2:02x} {p1:02x})"
                kinds[kind] += 1
                o = owner(s["addr"] + h)
                sites.append((s["addr"] + h, kind, o))
    abs_hits = []; pc_hits = collections.Counter(); inside = 0
    pat = T.to_bytes(8, "little")
    for s, b, v in dat_arr:
        raw = data[s["off"]:s["off"] + s["size"]]
        i = raw.find(pat)
        while i >= 0:
            abs_hits.append((s["name"], s["addr"] + i)); i = raw.find(pat, i + 1)
        n8 = s["size"] // 8
        if n8:
            q = np.frombuffer(raw, dtype="<u8", count=n8)
            inside += int(np.count_nonzero((q >= T) & (q < T + size)))
        if v.shape[0]:
            pos = np.arange(v.shape[0], dtype=np.int64) + s["addr"]
            n = int(np.count_nonzero(pos + v == T))
            if n: pc_hits[s["name"]] += n
    rl = [r for r in relrows if T <= r[2] < T + size]
    print(f"{short(t['name']):22s} at 0x{T:x}, {size} bytes: code: {sum(kinds.values())} hits {dict(kinds)}; "
          f"8-byte address values: {len(abs_hits)} {abs_hits[:3]}, values inside the function at 8-byte steps: {inside}; "
          f"32-bit distances from the place itself in data sections: {dict(pc_hits)}; relocation entries: {len(rl)}")
    by = collections.Counter()
    for a, kind, o in sites:
        nm = o[2] if o else "?"
        if "self_attention" in nm and "5stateC" in nm: cls = "constructor of self_attention::state, " + ("Muse Glimmer" if "Muse_Glimmer" in nm else "llama" if "3llmI" in nm else "other model")
        elif "apply_page_range" in nm: cls = "apply_page_range, " + ("Muse Glimmer" if "Muse_Glimmer" in nm else "llama" if "3llmI" in nm else "other model")
        elif "amx_attn_h128g4" in nm: cls = "inside the namespace: " + short(nm)
        else: cls = nm[:90]
        by[(kind, cls)] += 1
    for (kind, cls), n in sorted(by.items()):
        print(f"      {n} x {kind} from: {cls}")
    for a, kind, o in sites:
        if kind.startswith("other"):
            print(f"      other hit at 0x{a:x} in {short(o[2]) if o and 'amx_attn' in o[2] else (o[2][:80] if o else '?')} (function start 0x{o[0]:x})" if o else f"      other hit at 0x{a:x}, no function symbol")

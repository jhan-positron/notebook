#!/usr/bin/env python3
"""Walk the direct callers of an attention kernel up to the std::function task entry, and add up the fixed stack
bytes between the entry of the pool thread's _M_run and the entry of the kernel.
Usage: chain.py <elf> <nm-file> <kernel-address-hex>
For each level: the caller function, its prologue (pushes + sub rsp), the pushes directly before the call, and a
check that no instruction of the caller sets rsp from a register (alloca, variable length array).
The levels above the task entry (thread_pool::do_work, the thread invoker, _M_run) are read by name."""
import bisect, mmap, re, struct, subprocess, sys

elf, nmf, kernel = sys.argv[1], sys.argv[2], int(sys.argv[3], 16)

def segments(path):
    with open(path, "rb") as f:
        eh = f.read(64)
        phoff = struct.unpack_from("<Q", eh, 32)[0]
        phentsize, phnum = struct.unpack_from("<HH", eh, 54)
        f.seek(phoff)
        segs = []
        for i in range(phnum):
            ph = f.read(phentsize)
            t, fl, o, v, pa, fs, ms, al = struct.unpack_from("<IIQQQQQQ", ph, 0)
            if t == 1 and (fl & 1):
                segs.append((o, v, fs))
    return segs

syms = []
for line in open(nmf):
    p = line.split()
    if len(p) == 4 and p[2] in "tTwW":
        syms.append((int(p[0], 16), int(p[1], 16), p[3]))
syms.sort()
starts = [s[0] for s in syms]

def owner(addr):
    i = bisect.bisect_right(starts, addr) - 1
    while i >= 0 and addr - syms[i][0] < 0x400000:
        a, sz, n = syms[i]
        if a <= addr < a + max(sz, 1):
            return syms[i]
        i -= 1
    return None

f = open(elf, "rb")
mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
SEGS = segments(elf)

def callers(target):
    out = []
    for o, v, fs in SEGS:
        data = mm[o:o + fs]
        for op in (0xE8, 0xE9):
            pos = data.find(bytes([op]))
            while pos != -1 and pos + 5 <= len(data):
                rel = struct.unpack_from("<i", data, pos + 1)[0]
                if v + pos + 5 + rel == target:
                    out.append((v + pos, "call" if op == 0xE8 else "jmp"))
                pos = data.find(bytes([op]), pos + 1)
    return out

def listing(start, size):
    out = subprocess.run(["objdump", "-d", "--no-show-raw-insn", "-M", "intel", "--start-address=%d" % start,
                          "--stop-address=%d" % (start + size), elf], capture_output=True, text=True).stdout
    ins = []
    for line in out.splitlines():
        m = re.match(r"\s*([0-9a-f]+):\s+(.*)", line)
        if m:
            ins.append((int(m.group(1), 16), re.sub(r"\s+", " ", m.group(2).strip())))
    return ins

def frame_info(start, size, sites):
    ins = listing(start, size)
    depth, pro, pro_end = 0, [], 0
    for k, (a, t) in enumerate(ins[:16]):
        if t.startswith("push "):
            depth += 8; pro.append(t); pro_end = k + 1
        elif re.match(r"sub rsp,0x[0-9a-f]+$", t):
            depth += int(t.split("0x")[1], 16); pro.append(t); pro_end = k + 1; break
        elif t.startswith("and rsp") or t == "mov rbp,rsp":
            pro.append(t); pro_end = k + 1
        elif t.startswith(("call", "jmp", "ret")) or not t.startswith(("endbr64",)):
            break
    dyn = sorted(set(t for _, t in ins if re.match(r"(sub|add|and|lea|mov) rsp,(?!0x)", t) and t != "mov rsp,rbp"))
    aligned = [t for t in pro if t.startswith("and rsp")]
    extra = set()
    idx = {a: i for i, (a, _) in enumerate(ins)}
    for site in sites:
        i = idx.get(site)
        if i is None:
            extra.add(None); continue
        pushes, j = 0, i - 1
        while j >= pro_end and i - j < 40:
            tj = ins[j][1]
            if tj.startswith("push "): pushes += 1
            elif tj.startswith(("call", "add rsp", "sub rsp", "pop ", "ret", "jmp")): break
            j -= 1
        extra.add(8 * pushes)
    return depth, pro, dyn, aligned, extra, len(ins)

def short(n):
    try:
        d = subprocess.run(["c++filt", n], capture_output=True, text=True).stdout.strip()
    except Exception:
        d = n
    m = re.search(r"::(apply_page_range|run_attention_job|run_sections|run_main_help|run_attention_worker|_M_invoke|do_work|_M_run|run)<|::(apply_page_range|run_attention_job|run_sections|run_main_help|run_attention_worker|_M_invoke|do_work|_M_run)\(", d)
    tag = (m.group(1) or m.group(2)) if m else "?"
    if d.startswith("std::_Function_handler"):
        lam = re.search(r"::(run|run_forward|parallel_for)<[^{]*\{lambda\(\)#(\d+)\}|::(\w+)\([^{]*\{lambda\(\)#(\d+)\}", d)
        tag = "std::_Function_handler<void(), lambda in %s>::_M_invoke" % (("%s #%s" % (lam.group(1) or lam.group(3), lam.group(2) or lam.group(4))) if lam else "?")
    return tag, d

total = 0
target = kernel
k = owner(kernel)
print("kernel 0x%x size 0x%x" % (k[0], k[1]))
level = 0
while True:
    cs = callers(target)
    owners = {}
    for site, kind in cs:
        o = owner(site)
        owners.setdefault(o, []).append((site, kind))
    if len(owners) != 1:
        print("level %d: %d calling functions for 0x%x -> stop (%s)" % (level, len(owners), target,
              "; ".join("%s x%d" % (short(o[2])[0] if o else "?", len(v)) for o, v in owners.items())))
        break
    o, sites = next(iter(owners.items()))
    kinds = sorted(set(kd for _, kd in sites))
    depth, pro, dyn, aligned, extra, n = frame_info(o[0], o[1], [s for s, _ in sites])
    tag, dem = short(o[2])
    print("level %d: %s at 0x%x (size 0x%x, %d instructions): %d %s site(s); prologue [%s] = %d bytes; pushes before the call: %s bytes; "
          "rsp set from a register: %s; frame realigned: %s" % (level, tag, o[0], o[1], n, len(sites), "/".join(kinds), "; ".join(pro), depth,
          sorted(extra, key=str), dyn if dyn else "none", aligned if aligned else "no"))
    if len(extra) != 1 or None in extra or aligned or "jmp" in kinds:
        print("   -> not a plain fixed frame at the call; stop the sum here")
        break
    total += depth + next(iter(extra)) + 8
    target = o[0]
    level += 1
    if "_Function_handler" in dem:
        print("   (the task entry: thread_pool::do_work calls it through std::function)")
        break
print("fixed bytes from the entry of the task entry function (std::function invoker) to the entry of the kernel: %d" % total)
# the three levels above, by name
for pat in ("thread_pool7do_work", "8_InvokerISt5tupleIJMN4tron11thread_poolE", "_State_implINS_8_InvokerISt5tupleIJMN4tron11thread_poolE"):
    hits = [s for s in syms if pat in s[2] and ("_M_invoke" in s[2] or "do_work" in s[2] or "_M_run" in s[2])]
    for a, sz, n in hits:
        depth, pro, dyn, aligned, extra, cnt = frame_info(a, sz, [])
        ins = listing(a, sz)
        tail = [t for _, t in ins if t.startswith("jmp") ][:1]
        print("above: %s at 0x%x size 0x%x: prologue [%s] = %d bytes; rsp set from a register: %s; first jmp: %s" % (
            short(n)[0], a, sz, "; ".join(pro), depth, dyn if dyn else "none", tail))

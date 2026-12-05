#!/usr/bin/env python3
"""Own disassembly reader of the verify step. It calls only objdump (-d -M intel --no-show-raw-insn with
--start-address and --stop-address) and reads symbols through vsyms.py (readelf -sW output).
It does not import or run any tool of the record."""
import os, re, subprocess, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vsyms
S = "/home/jhan/workspace/ai-runs/pr5022-bisect-20261202-stage/unpacked"
A = "/home/jhan/workspace/ai-runs/amd-regress-20261127-debs/unpacked"
BUILD = {"o": f"{S}/swdbuild.o-67a380d9", "l": f"{S}/swdbuild.l-67a380d9", "g": f"{S}/swdbuild.g-67a380d9",
         "n": f"{S}/swdbuild.n-67a380d9", "D": f"{A}/b35build.b-67a380d9", "C": f"{A}/b35build.a-1a7e0b63"}
def path(tag):
    return BUILD[tag] + "/opt/positron/bin/rinzler"
_cache = {}
def symtab(tag):
    if tag not in _cache:
        _cache[tag] = vsyms.load(tag)["symtab"]
    return _cache[tag]
def find(tag, must, mustnot=()):
    """Defined FUNC symbols whose name holds every string of `must` and none of `mustnot`."""
    return [s for s in symtab(tag) if s["type"] == "FUNC" and s["ndx"] != "UND"
            and all(m in s["name"] for m in must) and not any(m in s["name"] for m in mustnot)]
def attention(tag, model, executor):
    """The attention function: the member function apply_page_range itself (its mangled name starts with
    _ZN4tron14self_attention and ends with the argument list, so the lambdas and helpers inside it are left out)."""
    must = ["apply_page_range"]
    cands = [s for s in find(tag, must) if s["name"].startswith("_ZN4tron14self_attentionI") and s["name"].endswith("bbmm")]
    if model == "G":
        cands = [s for s in cands if "Muse_Glimmer" in s["name"]]
    else:
        cands = [s for s in cands if "Muse_Glimmer" not in s["name"] and "llm_confi" in s["name"]]
    if executor == "tp4":
        cands = [s for s in cands if "tp4_min512_tensor" in s["name"]]
    elif executor == "tp2":
        cands = [s for s in cands if "tp2_min1k_tensor" in s["name"]]
    else:
        cands = [s for s in cands if "tp4_min512_tensor" not in s["name"] and "tp2_min1k_tensor" not in s["name"]]
    assert len(cands) == 1, (tag, model, executor, len(cands))
    return cands[0]
LINE = re.compile(r"^\s*([0-9a-f]+):\t(.*)$")
def disasm(tag, start, size):
    out = subprocess.run(["objdump", "-d", "-M", "intel", "--no-show-raw-insn", f"--start-address={start}",
                          f"--stop-address={start + size}", path(tag)], capture_output=True, text=True).stdout
    ins = []
    for line in out.splitlines():
        m = LINE.match(line)
        if m:
            ins.append((int(m.group(1), 16), re.sub(r"\s+", " ", m.group(2).strip())))
    return ins
AMX = re.compile(r"^(tile\w*|tdp\w*|ldtilecfg|sttilecfg)\b")
BR = re.compile(r"^(call|j\w+|loop\w*|xbegin) ([0-9a-f]+) <(.*)>$")
def facts(tag, sym, ins):
    start, size = sym["value"], sym["size"]
    f = dict(address=start, mod64=start % 64, mod4096=start % 4096, bytes=size, instructions=len(ins))
    frame = align = None
    for _, t in ins[:60]:
        m = re.match(r"and rsp,0x([0-9a-f]+)$", t)
        if m and align is None:
            align = (1 << 64) - int(m.group(1), 16)
        m = re.match(r"sub rsp,0x([0-9a-f]+)$", t)
        if m and frame is None:
            frame = int(m.group(1), 16)
    f["frame"] = frame; f["frame_align"] = align
    f["sub_rsp_all"] = [t for _, t in ins if re.match(r"(sub|add) rsp,", t)]
    direct = []; indirect = []; leave = []
    for a, t in ins:
        m = BR.match(t)
        if m:
            tgt = int(m.group(2), 16)
            if m.group(1) == "call":
                direct.append((tgt, m.group(3)))
            elif not (start <= tgt < start + size):
                leave.append((tgt, m.group(3)))
        elif t.startswith("call"):
            indirect.append(t)
        elif re.match(r"jmp ", t):
            indirect.append(t)
    f["direct_calls"] = len(direct); f["direct_call_targets"] = len(set(x[0] for x in direct))
    f["indirect"] = indirect; f["jumps_out"] = leave
    ns = [x for x in direct if "amx_attn_h128g4" in x[1]]
    f["ns_calls"] = collections.Counter(re.sub(r"^_ZN4tron15amx_attn_h128g4\d+", "", x[1])[:40] for x in ns)
    f["ns_calls_n"] = len(ns)
    f["ns_jumps_n"] = sum(1 for x in leave if "amx_attn_h128g4" in x[1])
    f["amx_insn"] = sum(1 for _, t in ins if AMX.match(t))
    f["rsp_0x240"] = sum(1 for _, t in ins if re.search(r"\[rsp(\+[a-z0-9*]+)?\+0x240\]", t))
    f["rsp_0x1480"] = sum(1 for _, t in ins if re.search(r"\[rsp(\+[a-z0-9*]+)?\+0x1480\]", t))
    # loop per key token: from the target of the first unconditional backward jmp behind the last dot product
    # (vdpbf16ps with a memory operand) to that jmp, when the target lies in front of the first dot product
    dots = [i for i, (_, t) in enumerate(ins) if t.startswith("vdpbf16ps") and "[" in t]
    f["dot_products_mem"] = len(dots)
    f["loop"] = None
    if dots:
        first, last = dots[0], dots[-1]
        for j in range(last, len(ins)):
            m = re.match(r"jmp ([0-9a-f]+) <", ins[j][1])
            if m and int(m.group(1), 16) < ins[first][0]:
                head = int(m.group(1), 16)
                h = [k for k, (a, _) in enumerate(ins) if a == head][0]
                f["loop"] = dict(head=head, head_off=head - start, end_off=ins[j][0] - start, instructions=j - h + 1, head_mod64=head % 64)
                break
    return f
def mask(tag, sym, ins, level):
    """level 1: every branch target, every rip-relative operand and every symbol note removed.
    level 2: branch targets inside the function as distance from its start, targets outside by symbol name
             (the .llvm number cut), rip-relative operands masked. Every other constant stays as it is.
    level 3: as level 2, and a rip-relative operand keeps the name of the symbol that objdump prints for its target."""
    start, size = sym["value"], sym["size"]; own = sym["name"]
    out = []
    for a, t in ins:
        m = BR.match(t)
        if m:
            tgt = int(m.group(2), 16); note = m.group(3)
            if level == 1:
                t = f"{m.group(1)} T"
            elif start <= tgt < start + size:
                t = f"{m.group(1)} F+0x{tgt - start:x}"
            else:
                note = vsyms.cut_llvm(note)
                t = f"{m.group(1)} <{note}>"
        else:
            m2 = re.search(r"\s*# ([0-9a-f]+) <(.*)>$", t)
            note = None
            if m2:
                note = m2.group(2); t = t[:m2.start()]
            t = re.sub(r"\[rip[+-]0x[0-9a-f]+\]", "[rip+D]", t)
            if level == 3 and note is not None:
                t += " # <" + vsyms.cut_llvm(re.sub(r"\+0x[0-9a-f]+$", "", note)) + ">"
        out.append(t)
    return out
def rip_targets(ins):
    out = []
    for a, t in ins:
        m = re.search(r"# ([0-9a-f]+) <", t)
        if m and "[rip" in t:
            out.append(int(m.group(1), 16))
        elif "[rip" in t:
            out.append(None)
    return out

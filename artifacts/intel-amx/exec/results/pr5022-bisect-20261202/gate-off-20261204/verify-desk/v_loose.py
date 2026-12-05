#!/usr/bin/env python3
"""Own 'loosest level' compare: operation and vector registers kept; memory operands, general registers and jump
targets masked. Variant a keeps immediates, variant b masks them too. Counts the + and - lines of a unified diff
without context (difflib). Usage: v_loose.py MODEL:COPY:A-B ..."""
import sys, os, re, difflib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vdis
GR = r"\b(r(1[0-5]|[89])[dwb]?|[re]?[abcd]x|[re]?[sd]i|[re]?[sb]p|[abcd][lh]|[sd]il|[sb]pl)\b"
def loose(t, imm):
    t = re.sub(r"^(j\w+|call) [0-9a-f]+ <.*>$", r"\1 <target>", t)
    t = re.sub(r"\s*# [0-9a-f]+ <.*>$", "", t)
    if re.match(r"(data16 |cs )*nop\b|xchg ax,ax$", t):
        return "nop"
    t = re.sub(r"\[[^\]]*\]", "[M]", t)
    t = re.sub(r"\b[a-z]s:\[M\]", "[M]", t)
    t = re.sub(GR, "R", t)
    if imm:
        t = re.sub(r"\b0x[0-9a-f]+\b", "N", t)
    return t
for item in sys.argv[1:]:
    model, ex, pair = item.split(":"); a, b = pair.split("-")
    sa = vdis.attention(a, model, ex); sb = vdis.attention(b, model, ex)
    ia = vdis.disasm(a, sa["value"], sa["size"]); ib = vdis.disasm(b, sb["value"], sb["size"])
    out = []
    for imm in (False, True):
        la = [loose(t, imm) for _, t in ia]; lb = [loose(t, imm) for _, t in ib]
        d = [l for l in difflib.unified_diff(la, lb, lineterm="", n=0) if (l.startswith("+") or l.startswith("-")) and not l.startswith("+++") and not l.startswith("---")]
        sm = difflib.SequenceMatcher(None, la, lb, autojunk=False); eq = sum(x.size for x in sm.get_matching_blocks())
        out.append(f"{'immediates masked' if imm else 'immediates kept'}: {len(d)} differing lines, {eq} instructions match in order")
    print(f"{'Muse Glimmer' if model=='G' else 'llama-3.1-8b'} copy {ex}, build {a} ({len(ia)}) against build {b} ({len(ib)}): " + "; ".join(out))

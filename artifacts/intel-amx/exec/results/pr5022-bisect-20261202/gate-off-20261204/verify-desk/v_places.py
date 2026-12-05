#!/usr/bin/env python3
"""Own computation of the stack places from the rule in the task text:
   stack pointer offset = (64 - TLS rounded up to 64 - (glibc setting - 512) - frame) mod 4096
   s_pages = (stack pointer offset + frame byte of s_pages) mod 4096, the same for dot_q.
Inputs for the builds o and l are my own readings (readelf -lW: PT_TLS memory size and alignment; objdump: sub rsp
and the operands of the dot-product block). The measured arms of the record are read from andoria-07/places.json
(read only) to test the rule against measurements."""
import json
def place(tls, frame, s_byte, q_byte, setting, align=64):
    rounded = -(-tls // align) * align
    raw = 64 - rounded - (setting - 512) - frame
    sp = raw % 4096
    return rounded, raw, sp, (sp + s_byte) % 4096, (sp + q_byte) % 4096
print("predictions for the new builds (glibc setting 3968):")
for arm, tls, frame in (("o", 16497, 9408), ("p (second copy of build o)", 16497, 9408), ("l", 14449, 9408)):
    rounded, raw, sp, s, q = place(tls, frame, 576, 5248, 3968)
    print(f"   arm {arm}: TLS {tls} -> rounded {rounded}; 64 - {rounded} - (3968 - 512) - {frame} = {raw}; mod 4096 = {sp}; s_pages = ({sp} + 576) mod 4096 = {s}; dot_q = ({sp} + 5248) mod 4096 = {q}")
d = json.load(open("/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/andoria-07/places.json"))
ok = 0; rows = []
for arm, r in sorted(d.items()):
    rounded, raw, sp, s, q = place(r["tls"], r["frame"], r["s_byte"], r["q_byte"], r["setting"])
    m = r["measured"]
    same = (sp, s, q) == (m["sp"], m["s_pages"], m["dot_q"])
    ok += same
    rows.append(f"   {arm}: setting {r['setting']}, TLS {r['tls']}, frame {r['frame']}: my rule {sp}/{s}/{q}, measured {m['sp']}/{m['s_pages']}/{m['dot_q']} -> {'equal' if same else 'DIFFERENT'}")
print(f"the rule against the measured arms of andoria-07/places.json: {ok} of {len(d)} arms equal (stack pointer offset / s_pages / dot_q)")
print("\n".join(rows))

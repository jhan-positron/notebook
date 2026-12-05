#!/usr/bin/env python3
# asm-check-20261203, question 1, step 3: read the four object files of the demonstration and print one table:
# is there a symbol of ok(), is there a call of ok(), are there compare instructions for 4 and 16 in each user.
# Usage: demo-summary.py <folder with demo.O0.o, demo.O2.o, demo-oneline.O0.o, demo-oneline.O2.o>
import hashlib, re, subprocess, sys
d = sys.argv[1]
print("| object | symbol of ok() | call of ok() in user 1 | call of ok() in user 2 | cmp 4 / cmp 16 in user 1 | cmp 4 / cmp 16 in user 2 | code bytes user 1 (sha256/8) | code bytes user 2 (sha256/8) |")
print("|---|---|---|---|---|---|---|---|")
for name in ("demo.O0.o", "demo.O2.o", "demo-oneline.O0.o", "demo-oneline.O2.o"):
    o = f"{d}/{name}"
    nm = subprocess.run(["nm", "-C", o], capture_output=True, text=True, check=True).stdout
    sym = [l for l in nm.splitlines() if re.search(r"\bok\(unsigned long\)", l)]
    dis = subprocess.run(["objdump", "-d", "-r", "-C", o], capture_output=True, text=True, check=True).stdout
    funcs, cur = {}, None
    for line in dis.splitlines():
        m = re.match(r"^[0-9a-f]+ <(.*)>:$", line)
        if m: cur = m.group(1); funcs[cur] = []
        elif cur and line.strip(): funcs[cur].append(line)
    def user(key):
        body = next(v for k, v in funcs.items() if key in k)
        call_ok = any("ok(unsigned long)" in l and "R_X86_64" in l for l in body)
        c4 = sum(1 for l in body if re.search(r"\bcmpq?\s+\$0x4,", l))
        c16 = sum(1 for l in body if re.search(r"\bcmpq?\s+\$0x10,", l))
        raw = "".join(l.split("\t")[1].replace(" ", "") for l in body if l.count("\t") >= 2 and "R_X86_64" not in l)
        return call_ok, c4, c16, hashlib.sha256(bytes.fromhex(raw)).hexdigest()[:8], len(raw) // 2
    u1, u2 = user("user1_compile_time"), user("user2_run_time")
    print(f"| {name} | {'yes: ' + sym[0].split()[1] if sym else 'no'} | {'yes' if u1[0] else 'no'} | {'yes' if u2[0] else 'no'} "
          f"| {u1[1]} / {u1[2]} | {u2[1]} / {u2[2]} | {u1[3]} ({u1[4]} bytes) | {u2[3]} ({u2[4]} bytes) |")

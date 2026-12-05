#!/usr/bin/env python3
"""q1-gate-asm step 3: the attention function of Muse Glimmer (apply_page_range, symbol with "Muse_Glimmer" and
"tp4_min512_tensor", found by kernel_symbol() of the record's kernel-pair.py) in each build.

For every build it stores the listing (objdump -d -M intel --no-show-raw-insn over the address range of the symbol
only; the function's own mangled name is replaced by "kernel", nothing else is changed) and prints:
address, size, instructions, frame (sub rsp / and rsp), call targets with counts, jumps that leave the function,
AMX instructions (mnemonics tile*, tdp*, ldtilecfg, sttilecfg), calls into tron::amx_attn_h128g4.

Usage: s3-attn-function.py OUT NAME=<build> [NAME=<build> ...]      (one build after the other, no parallel work)
"""
import collections, importlib.util, json, os, re, subprocess, sys

REC = "/home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202"
spec = importlib.util.spec_from_file_location("kernel_pair", os.path.join(REC, "kernel-pair.py"))
kp = importlib.util.module_from_spec(spec)
argv, sys.argv = sys.argv, ["kernel_pair"]
spec.loader.exec_module(kp)
sys.argv = argv

AMX = re.compile(r"^(tile\w*|tdp\w*|ldtilecfg|sttilecfg)\b")


def demangle(names):
    if not names:
        return {}
    out = subprocess.run(["c++filt"], input="\n".join(names) + "\n", capture_output=True, text=True).stdout.splitlines()
    return dict(zip(names, out))


def short(d):
    """A demangled name without its argument list and with long template lists cut."""
    d = re.sub(r"\(anonymous namespace\)", "(anon)", d)
    return d if len(d) <= 150 else d[:110] + " ... " + d[-35:]


def main():
    out_dir = sys.argv[1]
    summary = {}
    for item in sys.argv[2:]:
        name, _, path = item.partition("=")
        addr, size, sym = kp.kernel_symbol(path, "G")
        raw = subprocess.run(["objdump", "-d", "--no-show-raw-insn", "-M", "intel", "--start-address=%d" % addr,
                              "--stop-address=%d" % (addr + size), path], capture_output=True, text=True).stdout
        raw = raw.replace(sym, "kernel")
        open(os.path.join(out_dir, "s3-listing-%s.txt" % name), "w").write(
            "# build %s: %s\n# attention function of Muse Glimmer at 0x%x, %d bytes; its mangled name (%d characters) is written as 'kernel'\n# mangled name: %s\n%s" % (
                name, path, addr, size, len(sym), sym, raw))
        ins = []
        for line in raw.splitlines():
            m = re.match(r"\s*([0-9a-f]+):\s+(.*)", line)
            if m:
                ins.append((int(m.group(1), 16), re.sub(r"\s+", " ", m.group(2).strip())))
        fsize = falign = None
        for _, t in ins[:40]:
            m = re.match(r"and rsp,0x([0-9a-f]+)$", t)
            if m and falign is None:
                falign = (1 << 64) - int(m.group(1), 16)
            m = re.match(r"sub rsp,0x([0-9a-f]+)$", t)
            if m and fsize is None:
                fsize = int(m.group(1), 16)
        calls = collections.Counter()
        leaves = collections.Counter()
        indirect = collections.Counter()
        for a, t in ins:
            m = re.match(r"(call|j\w+) +([0-9a-f]+) <([^>]*)>$", t)
            if m:
                op, target, label = m.group(1), int(m.group(2), 16), m.group(3)
                inside = addr <= target < addr + size
                if op == "call":
                    calls[label if not inside else "kernel (itself)"] += 1
                elif not inside:
                    leaves[(op, label)] += 1
            elif re.match(r"(call|jmp) ", t):
                indirect[re.sub(r"0x[0-9a-f]+", "N", t)] += 1
        amx = collections.Counter(t.split()[0] for _, t in ins if AMX.match(t))
        mang = sorted(set(re.sub(r"(@plt)?(\+0x[0-9a-f]+)?$", "", l) for l in list(calls) + [l for _, l in leaves]))
        dem = demangle(mang)
        def nice(label):
            base = re.sub(r"(@plt)?(\+0x[0-9a-f]+)?$", "", label)
            return short(dem.get(base, base)) + label[len(base):]
        ns_calls = {nice(l): c for l, c in calls.items() if "amx_attn_h128g4" in l}
        ns_leaves = {nice(l): c for (_, l), c in leaves.items() if "amx_attn_h128g4" in l}
        helpers = sum(c for l, c in list(calls.items()) + [(l, c) for (_, l), c in leaves.items()]
                      if "apply_dense_amx_page" in l or "is_dense_amx_page" in l)
        print("=== build %s: %s" % (name, path))
        print("address 0x%x (modulo 64: %d), size %d bytes, %d instructions, frame: sub rsp %s bytes, aligned to %s bytes" % (
            addr, addr % 64, size, len(ins), fsize, falign))
        print("direct calls: %d in all, %d different targets" % (sum(calls.values()), len(calls)))
        for l, c in sorted(calls.items(), key=lambda x: (-x[1], x[0])):
            print("   %3d x call  %s" % (c, nice(l)))
        print("indirect calls and jumps (through a register or memory): %d" % sum(indirect.values()))
        for l, c in sorted(indirect.items(), key=lambda x: -x[1]):
            print("   %3d x %s" % (c, l))
        print("direct jumps that leave the function: %d" % sum(leaves.values()))
        for (op, l), c in sorted(leaves.items(), key=lambda x: -x[1]):
            print("   %3d x %s  %s" % (c, op, nice(l)))
        print("AMX instructions (tile*, tdp*, ldtilecfg, sttilecfg): %d %s" % (sum(amx.values()), dict(amx)))
        print("direct calls into tron::amx_attn_h128g4: %d %s" % (sum(ns_calls.values()), json.dumps(ns_calls)))
        print("direct jumps into tron::amx_attn_h128g4: %d %s" % (sum(ns_leaves.values()), json.dumps(ns_leaves)))
        print("direct calls or jumps to apply_dense_amx_page or is_dense_amx_page: %d" % helpers)
        gate_names = sum(c for l, c in list(calls.items()) + [(l, c) for (_, l), c in leaves.items()]
                         if re.search(r"14group_heads_okE|8shape_okE|8eligibleI", l) and "QclL_ZNS0_14group_heads_okEmET_E" not in l)
        print("direct calls or jumps to group_heads_ok, shape_ok or eligible themselves: %d" % gate_names)
        summary[name] = {"address": addr, "size": size, "instructions": len(ins), "frame": fsize, "align": falign,
                         "calls": sum(calls.values()), "amx_instructions": sum(amx.values()),
                         "calls_into_amx_namespace": ns_calls, "sha_listing_lines": len(raw.splitlines())}
        sys.stdout.flush()
    json.dump(summary, open(os.path.join(out_dir, "s3-summary.json"), "w"), indent=1)


if __name__ == "__main__":
    main()

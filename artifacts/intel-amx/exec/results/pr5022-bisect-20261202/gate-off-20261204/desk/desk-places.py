#!/usr/bin/env python3
"""gate-off-20261204, desk read: the predicted stack places of the arms o, p and l at the glibc setting 3968.

Words: arm = one build with its environment. Build = one compiled rinzler (the tron server). glibc setting =
GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes> (512 by default). TLS block = the thread-local block of a
build. Frame = the stack memory of one call of the attention function of Muse Glimmer. s_pages = its score array.
dot_q = its copy of the query vectors. Offset = an address modulo 4,096 bytes.

The script reuses places.py of the record by import: its functions tls_bytes() and frame_of(), its constants
(PAGE, RULE_CONSTANT, DEFAULT_SETTING) and its table ARMS of the earlier arms. The rule, as in places.py:
    stack pointer offset = (RULE_CONSTANT - TLS rounded up to its alignment - (setting - DEFAULT_SETTING) - frame) mod PAGE
    array offset         = (stack pointer offset + frame byte of the array) mod PAGE
For every earlier arm the script computes the same prediction from its build, and it reads the measured place from
the file places.json of the record. Then it names the earlier arms with the same three offsets.

Usage: python3 -B desk-places.py <places.json of the record>
"""
import importlib.util
import json
import os
import sys

sys.dont_write_bytecode = True
REC = "/home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202"
ST = "/home/jhan/workspace/ai-runs/pr5022-bisect-20261202-stage/unpacked"
NEW = {"o": ("PR 5022 with return false in shape_ok", ST + "/swdbuild.o-67a380d9", 3968),
       "p": ("a second copy of the build of arm o", ST + "/swdbuild.o-67a380d9", 3968),
       "l": ("build o without the three 16-head instantiations", ST + "/swdbuild.l-67a380d9", 3968)}


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(REC, file))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


def main():
    pl = module("places", "places.py")
    kp = pl.module("kernel_pair", "kernel-pair.py")
    measured = json.load(open(sys.argv[1]))

    def place(folder, setting, sym_folder=None):
        rinzler = folder + "/opt/positron/bin/rinzler"
        mem, align = pl.tls_bytes(rinzler)
        rounded = -(-mem // align) * align
        fsize, s_byte, q_byte, n_ins = pl.frame_of(kp, (sym_folder or folder) + "/opt/positron/bin/rinzler")
        sp = (pl.RULE_CONSTANT - rounded - (setting - pl.DEFAULT_SETTING) - fsize) % pl.PAGE
        how = "(%d - %d - (%d - %d) - %d) mod %d = %d mod %d = %d; s_pages (%d + %d) mod %d = %d; dot_q (%d + %d) mod %d = %d" % (
            pl.RULE_CONSTANT, rounded, setting, pl.DEFAULT_SETTING, fsize, pl.PAGE,
            pl.RULE_CONSTANT - rounded - (setting - pl.DEFAULT_SETTING) - fsize, pl.PAGE, sp,
            sp, s_byte, pl.PAGE, (sp + s_byte) % pl.PAGE, sp, q_byte, pl.PAGE, (sp + q_byte) % pl.PAGE)
        return {"tls": mem, "tls_rounded": rounded, "frame": fsize, "s_byte": s_byte, "q_byte": q_byte, "setting": setting,
                "sp": sp, "s_pages": (sp + s_byte) % pl.PAGE, "dot_q": (sp + q_byte) % pl.PAGE, "how": how}

    old = {}
    for arm, (label, folder, setting, run, kernel, sym_folder) in pl.ARMS.items():
        if os.path.exists(folder + "/opt/positron/bin/rinzler"):
            old[arm] = place(folder, setting, sym_folder)
            old[arm]["label"] = label
            m = (measured.get(arm) or {}).get("measured") or {}
            old[arm]["measured_sp"] = m.get("sp")
            old[arm]["measured_s_pages"] = m.get("s_pages")
            old[arm]["measured_dot_q"] = m.get("dot_q")
    print("Earlier arms (prediction computed now from the build; measured = file %s):" % sys.argv[1])
    print("| Arm | Build | glibc setting | TLS block (bytes) | Frame (bytes) | Predicted stack pointer / s_pages / dot_q offset | Measured stack pointer / s_pages / dot_q offset |")
    print("|---|---|---|---|---|---|---|")
    for arm, r in old.items():
        print("| %s | %s | %d | %d | %d | %d / %d / %d | %s / %s / %s |" % (arm, r["label"], r["setting"], r["tls"], r["frame"], r["sp"], r["s_pages"], r["dot_q"],
                                                                        r["measured_sp"], r["measured_s_pages"], r["measured_dot_q"]))
    print()
    print("New arms:")
    print("| Arm | Build | glibc setting | TLS block (bytes) | Rounded up to 64 | Frame (bytes) | s_pages at frame byte | dot_q at frame byte | Stack pointer offset | s_pages offset | dot_q offset | The same three offsets as the earlier arms |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    res = {}
    for arm, (label, folder, setting) in NEW.items():
        r = place(folder, setting)
        same = [a for a, x in old.items() if (x["sp"], x["s_pages"], x["dot_q"]) == (r["sp"], r["s_pages"], r["dot_q"])]
        same_s = [a for a, x in old.items() if x["s_pages"] == r["s_pages"] and a not in same]
        r["same_place_as"] = same
        r["same_s_pages_only"] = same_s
        r["label"] = label
        res[arm] = r
        print("| %s | %s | %d | %d | %d | %d | %d | %d | %d | %d | %d | %s |" % (arm, label, setting, r["tls"], r["tls_rounded"], r["frame"], r["s_byte"], r["q_byte"],
                                                                            r["sp"], r["s_pages"], r["dot_q"], ", ".join(same) or "none"))
    print()
    for arm, r in res.items():
        print("arm %s: stack pointer offset %s" % (arm, r["how"]))
        print("   earlier arms with the same s_pages offset and another dot_q offset: %s" % (", ".join(r["same_s_pages_only"]) or "none"))
    if "--json" in sys.argv:
        with open(sys.argv[sys.argv.index("--json") + 1], "w") as f:
            json.dump({"new": res, "earlier": old}, f, indent=1)
            f.write("\n")


if __name__ == "__main__":
    main()

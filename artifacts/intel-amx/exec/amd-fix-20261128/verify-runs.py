#!/usr/bin/env python3
"""amd-fix-20261128: did every counted run of a block run the file and the glibc setting that its arm names?

Words: tron = the inference program under test. rinzler = its production server. Arm = one rinzler file under test
with its environment. Cell = one model with one load (G, L, C). Pass = every cell runs once on every arm. Run record
= the text file that l2-run.sh writes for one run (<cell>__<arm>__p<pass>.txt). glibc setting =
GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes> (512 by default, and then the run record names no setting).

The script reads the expected sha256 (L2_SHA_<arm>) and the expected environment (L2_ENV_<arm>_<cell>, or
L2_ENV_<arm>) of every arm from the settings file of the host and from the arms file, the way the queue does. For
every run record of the given passes it checks:
  - the line "binary: sha256 X (expected Y), n of m engine processes run it": X = Y = the sha256 of the arm, n = m
  - the glibc setting of every engine equals the setting of the arm in that cell (or none is set)
  - the run ended with RUN-OK, and its marker file <run>.ok exists
It prints the number of checked records and every record that fails a check. Exit code 0 when none fails.

Usage: verify-runs.py --host andoria-11 --passes 5101-5108 --arms-file specs/s5.arms [--cells "G L C"]
"""
import glob
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RES = "/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128"


def main():
    argv = sys.argv[1:]
    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    host, arms_file, cells = opt("--host"), opt("--arms-file"), opt("--cells", "G L C").split()
    first, last = (int(v) for v in opt("--passes").split("-"))
    settings = os.path.join(HERE, "settings-%s.sh" % host)
    # the variables of the settings file and of the arms file, as bash sees them
    out = subprocess.run(["bash", "-c", '. "$1"; [ -z "$2" ] || . "$2"; set | grep -E "^L2_(SHA|ENV)_"', "-", settings, arms_file or ""],
                         capture_output=True, text=True).stdout
    var = {}
    for line in out.splitlines():
        k, _, v = line.partition("=")
        var[k] = v.strip("'\"")
    l2 = os.path.join(RES, host, "l2")
    checked, bad = 0, []
    for p in range(first, last + 1):
        for rec in sorted(glob.glob(os.path.join(l2, "?__?__p%d.txt" % p))):
            run = os.path.basename(rec)[:-4]
            cell, arm, _ = run.split("__")
            if cell not in cells:
                continue
            checked += 1
            text = open(rec, errors="replace").read()
            want_sha = var.get("L2_SHA_" + arm, "")
            want_env = var.get("L2_ENV_%s_%s" % (arm, cell), var.get("L2_ENV_" + arm, ""))
            want_tls = set(re.findall(r"optional_static_tls=(\d+)", want_env))
            m = re.search(r"binary: sha256 (\w+) \(expected (\w+)\), (\d+) of (\d+) engine processes run it", text)
            got_tls = set(re.findall(r"optional_static_tls=(\d+)", " ".join(re.findall(r"extra environment: (.*)", text))))
            why = []
            if not m or not want_sha or not (m.group(1) == m.group(2) == want_sha[:len(m.group(1))]):
                why.append("file: %s, wanted %s" % (m.group(1) if m else "no line", want_sha or "no sha256 for this arm"))
            elif m.group(3) != m.group(4):
                why.append("%s of %s engines ran the file" % (m.group(3), m.group(4)))
            if got_tls != want_tls:
                why.append("glibc setting %s, wanted %s" % (sorted(got_tls) or "default", sorted(want_tls) or "default"))
            if "RUN-OK" not in text or not os.path.exists(rec[:-4] + ".ok"):
                why.append("no RUN-OK")
            if why:
                bad.append((run, why))
    print("%s, passes %d to %d, cells %s: %d run records checked, %d fail a check" % (host, first, last, " ".join(cells), checked, len(bad)))
    for run, why in bad:
        print("   %s: %s" % (run, "; ".join(why)))
    sys.exit(1 if bad or not checked else 0)


if __name__ == "__main__":
    main()

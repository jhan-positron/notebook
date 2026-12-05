#!/usr/bin/env python3
"""pr5022-bisect-20261202: the machine load and the build proof of the counted runs, from their run records.

Words: run record = the file l2/<cell>__<arm>__p<pass>.txt that l2-run.sh writes for one run. busy_all = the share
of busy CPU time over all CPUs in the load snapshot before the run (load-snapshot.py). foreign_max = the largest
CPU share of one process that is not ours, in percent of one CPU. Arm = one build with its environment.
glibc setting = GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes>.

For every arm the script prints the number of counted runs (with the marker .ok), the build (version and the
first 16 digits of the sha256 of rinzler, the production server of tron), the glibc setting that the engines got,
and the largest load values before a run. It stops with an error text when one arm has two builds or two settings.

Usage: load-summary.py <results folder of one host> <first pass>-<last pass> [--json FILE]
"""
import json
import re
import sys
from pathlib import Path


def main():
    res = Path(sys.argv[1])
    a, b = sys.argv[2].split("-")
    passes = range(int(a), int(b) + 1)
    arms, worst = {}, {"busy_all": 0.0, "foreign_max": 0.0, "foreign_name": "", "runs": 0, "users": set()}
    for ok in sorted((res / "l2").glob("*.ok")):
        m = re.match(r"^([A-Z0-9]+)__([a-zA-Z])__p(\d+)$", ok.stem)
        if not m or int(m.group(3)) not in passes:
            continue
        text = (res / "l2" / (ok.stem + ".txt")).read_text(errors="replace")
        arm = m.group(2)
        d = arms.setdefault(arm, {"runs": 0, "builds": set(), "settings": set(), "busy_all": 0.0, "foreign_max": 0.0})
        d["runs"] += 1
        worst["runs"] += 1
        pk = re.search(r"package=(\S+)", text).group(1)
        sha = re.search(r"^binary: sha256 (\w+) \(expected (\w+)\), (\d+) of (\d+) engine processes run it", text, re.M)
        d["builds"].add("%s %s%s" % (pk, sha.group(1), "" if sha.group(1) == sha.group(2) and sha.group(3) == sha.group(4) else " NOT AS EXPECTED"))
        envs = set(re.findall(r"extra environment: *(.*?) *$", text, re.M))
        d["settings"].add(" | ".join(sorted(e or "default" for e in envs)) or "default")
        ld = re.search(r"^load: busy_all=([\d.]+)%.*?foreign_max=([\d.]+)%\(([^)]*)\).*?users=\[([^\]]*)\]", text, re.M)
        d["busy_all"] = max(d["busy_all"], float(ld.group(1)))
        d["foreign_max"] = max(d["foreign_max"], float(ld.group(2)))
        if float(ld.group(1)) > worst["busy_all"]:
            worst["busy_all"] = float(ld.group(1))
        if float(ld.group(2)) > worst["foreign_max"]:
            worst["foreign_max"], worst["foreign_name"] = float(ld.group(2)), ld.group(3)
        if ld.group(4).strip():
            worst["users"].add(ld.group(4).strip())
    bad = False
    for arm, d in arms.items():
        flag = "" if len(d["builds"]) == 1 and len(d["settings"]) == 1 and "NOT AS EXPECTED" not in "".join(d["builds"]) else "   <-- NOT ONE BUILD AND ONE SETTING"
        bad = bad or bool(flag)
        print("arm %s: %d runs; build %s; setting %s; largest busy_all %.2f %%, largest foreign_max %.1f %%%s" % (
            arm, d["runs"], ", ".join(sorted(d["builds"])), ", ".join(sorted(d["settings"])), d["busy_all"], d["foreign_max"], flag))
    print("all %d runs: largest busy_all %.2f %% of all CPUs, largest foreign process %.1f %% of one CPU (%s), other logins: %s" % (
        worst["runs"], worst["busy_all"], worst["foreign_max"], worst["foreign_name"], ", ".join(sorted(worst["users"])) or "none"))
    if "--json" in sys.argv:
        out = {"runs": worst["runs"], "busy_all_max": worst["busy_all"], "foreign_max": worst["foreign_max"],
               "foreign_name": worst["foreign_name"], "other_logins": sorted(worst["users"]),
               "arms": {k: {"runs": v["runs"], "builds": sorted(v["builds"]), "settings": sorted(v["settings"]),
                            "busy_all_max": v["busy_all"], "foreign_max": v["foreign_max"]} for k, v in arms.items()}}
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(out, indent=1, sort_keys=True))
    if bad:
        raise SystemExit("one arm has more than one build or setting, or a build that was not expected")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Integrity check of the gate-off runs (passes 601 to 604, 9601, 9602): read every run record again.

Reads only. Writes runs.json beside this script.
Run record = l2/G__<arm>__p<pass>.txt (text) and .json (load tool output) of the results folder of andoria-07.
"""
import json
import re
import sys
from pathlib import Path

RES = Path("/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/andoria-07")
OUT = Path(__file__).parent / "runs.json"
EXPECT = {
    "C": ("b35build.a-1a7e0b63", "ed403f1ec3e95919"),
    "D": ("b35build.b-67a380d9", "c84f3bacabc40b83"),
    "g": ("swdbuild.g-67a380d9", "c73d6bac9be82552"),
    "o": ("swdbuild.o-67a380d9", "e977044844b727c0"),
    "p": ("swdbuild.o-67a380d9", "e977044844b727c0"),
    "l": ("swdbuild.l-67a380d9", "5aa7eda895568e5c"),
}
SETTING = "GLIBC_TUNABLES=glibc.rtld.optional_static_tls=3968"
PASSES = [9601, 9602, 601, 602, 603, 604]

runs = {}
problems = []
for txt in sorted((RES / "l2").glob("G__*__p*.txt")):
    m = re.match(r"G__([a-zA-Z])__p(\d+)$", txt.stem)
    if not m or int(m.group(2)) not in PASSES:
        continue
    arm, pas = m.group(1), int(m.group(2))
    t = txt.read_text(errors="replace")
    lines = t.splitlines()
    r = {"arm": arm, "pass": pas, "file": txt.name}
    h = re.match(r"### run=(\S+) arm=(\S+) package=(\S+) model=(\S+) layout=(\S+) instances=\[([^\]]*)\] users=(\d+) rounds=(\d+) prompt=(\d+) len=(\d+) hugepages_per_engine=(\d+) (\S+)", lines[0])
    r["header"] = lines[0]
    r["package"] = h.group(3)
    r["model"], r["layout"], r["instances"] = h.group(4), h.group(5), h.group(6)
    r["users"], r["rounds"], r["prompt"], r["len"], r["hp"] = (int(h.group(i)) for i in (7, 8, 9, 10, 11))
    r["header_time"] = h.group(12)
    r["sha_full"] = sorted(set(re.findall(r"^rinzler sha256 (\w+) version (\S+)", t, re.M)))
    b = re.search(r"^binary: sha256 (\w+) \(expected (\w+)\), (\d+) of (\d+) engine processes run it", t, re.M)
    r["binary"] = b.groups() if b else None
    r["env"] = re.findall(r"^engine (\S+) extra environment: *(.*?) *$", t, re.M)
    r["exe"] = re.findall(r"^engine (\S+) pid (\d+) exe=(\S+) cpus_allowed=(\S+)", t, re.M)
    r["load_before"] = next((x for x in lines if x.startswith("load: ")), None)
    r["load_after"] = next((x for x in lines if x.startswith("load after the run: ")), None)
    r["page_cache"] = next((x for x in lines if x.startswith("page cache before the start")), None)
    r["run_ok"] = ("RUN-OK " + txt.stem) in lines
    r["ok_marker"] = (RES / "l2" / (txt.stem + ".ok")).exists()
    c = re.search(r"^L2-LOAD COMPLETE: (\d+) of (\d+) requests, mean ([\d.]+) TPS", t, re.M)
    r["complete"] = c.groups() if c else None
    r["version_lines"] = sorted(set(re.findall(r"Version: (\S+) hash: (\w+)", t)))
    r["mem_policy"] = re.findall(r"engine (\S+): \[info \] Memory allocation policy set to (.*)$", t, re.M)
    r["hw_attn"] = sorted(set(re.findall(r"HW attention enabled.*?(max_layers=\d+ engagement=\d+ kv_slot_extent=\d+)", t)))
    r["bitfile"] = sorted(set(re.findall(r"Bitfile Release Code (\S+) Release Date (\S+)", t)))
    r["port_wait"] = re.findall(r"^port (\d+) answers after (\d+) s", t, re.M)
    r["load_wall"] = re.search(r"^load wall (\d+) s", t, re.M).group(1) if re.search(r"^load wall (\d+) s", t, re.M) else None
    r["prompt_line"] = next((x for x in lines if x.startswith("prompt: ")), None)
    r["other_lines"] = [x for x in lines if re.search(r"warn|error|fail|retry|refus|timeout|WARN|ERR", x)]
    r["n_lines"] = len(lines)
    j = json.loads((RES / "l2" / (txt.stem + ".json")).read_text())
    s = j["summary"]
    r["tps"], r["per_round"], r["per_engine"] = s["tps"], s["per_round"], s["per_engine"]
    r["requests"], r["errors"], r["json_complete"] = s["requests"], len(s["errors"]), s["complete"]
    r["ttft"], r["prompt_tokens"], r["cached"] = s["ttft"], s["prompt_tokens"], s["cached_tokens"]
    a = dict(j["args"])
    a.pop("out", None)
    r["args"] = a
    r["completion_tokens"] = sorted(set(q["completion_tokens"] for q in j["requests"]))
    runs[txt.stem] = r
    # checks
    ep, es = EXPECT[arm]
    if r["package"] != ep:
        problems.append("%s: package %s, expected %s" % (txt.stem, r["package"], ep))
    if not b or b.group(1) != es or b.group(2) != es or b.group(3) != b.group(4):
        problems.append("%s: binary line %s" % (txt.stem, r["binary"]))
    if len(r["sha_full"]) != 1 or not r["sha_full"][0][0].startswith(es) or r["sha_full"][0][1] != ep:
        problems.append("%s: rinzler sha256 lines %s" % (txt.stem, r["sha_full"]))
    if len(r["env"]) != 2 or any(e[1] != SETTING for e in r["env"]):
        if pas < 9000:
            problems.append("%s: environment %s" % (txt.stem, r["env"]))
    if not r["run_ok"] or not r["ok_marker"]:
        problems.append("%s: RUN-OK %s, marker %s" % (txt.stem, r["run_ok"], r["ok_marker"]))
    if not c or c.group(1) != c.group(2) or r["errors"] or not r["json_complete"]:
        problems.append("%s: load not complete: %s errors %d" % (txt.stem, r["complete"], r["errors"]))

OUT.write_text(json.dumps(runs, indent=1))
print("run records read: %d" % len(runs))
for k in sorted(runs, key=lambda x: (runs[x]["pass"], x)):
    r = runs[k]
    print("%-12s pkg=%-20s bin=%s/%s %s/%s env=%s ok=%s/%s req=%s tps=%.3f lines=%d" % (
        k, r["package"], r["binary"][0], r["binary"][1], r["binary"][2], r["binary"][3],
        sorted(set(e[1] for e in r["env"])), r["run_ok"], r["ok_marker"], "/".join(r["complete"][:2]), r["tps"], r["n_lines"]))
print("problems: %d" % len(problems))
for p in problems:
    print("  " + p)

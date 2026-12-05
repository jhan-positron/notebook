#!/usr/bin/env python3
"""Read-out of the counter runs of perf-kv-intel.sh: kvhello on an Intel CPU (part B of ../intel-capture.md).

Words used here
  kvhello   the small test program of this folder that imitates the attention kernel of tron (tron = the
            inference program under test).
  visit     the work on one kv block: 64 K rows of 256 bytes, and every row is read 16 times (once per result).
            So one visit holds 1,024 K-row reads. One K-row read is 4 loads of 64 bytes.
  offset    the start of the work arrays S, Q and W modulo 4096 (option -s of kvhello).
  group     the events that perf counted in one run (g1, g2, g3 of ../icap/events-gnr.txt). Every group also
            holds cycles, instructions and fp512 (retired 512-bit packed single-precision arithmetic instructions).
  L1, L2, L3  the first-level, second-level and third-level cache. TLB = the table of the CPU that translates
            addresses. Page walk = the search of the page tables after a miss in both TLB levels.

Every run counted one group for one offset, over the whole program: the set-up of the memory and the measured
loop. The set-up is the same work at every offset. The script divides every count by the K-row reads of its own
run (visits that the program reports x 1,024) and prints events per 1,000 K-row reads. The visit time comes from
the program output of the same runs (ns per visit, all threads together).

The rule (fixed before the start, see the record): every offset is compared with the reference offset.
  yardstick      visit time and cycles: 1.0 % (the limit of the kvhello rule of README.md). Events that count
                 cycles: 1.0 % of the cycles per 1,000 K-row reads. Counted events: 10 % of the value at the
                 reference offset, and at least the floor of the event (icap_readout.py, COUNT_FLOOR).
  no difference  the means differ by less than the yardstick
  differs        the means differ by at least the yardstick, and the runs of the two offsets do not overlap
  not decided    the rest

usage: perf_kv_intel_report.py DIR TAG LEVEL REF_OFFSET [--json OUT]
"""
import glob
import json
import os
import re
import sys
from collections import OrderedDict, defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "icap"))
import icap_readout as R  # noqa: E402

READS_PER_VISIT = 1024    # 64 K rows x 16 reads
KV_TIME_REL = 0.01        # yardstick of the visit time and of the cycles: 1.0 %
MAIN = ("visit time", "cycles", "l1_miss", "l2_miss", "l3_miss", "stlb_hit", "walk_done")


def read_program(path):
    """The program output of one kvhello run: the head lines and the sums of the R lines."""
    info = {"path": path, "tsc_hz": None, "visits": 0, "ticks": 0, "r_lines": 0, "lo": None, "hi": None, "kvoff": 0,
            "kv_bytes_per_thread": None, "cpus": [], "level": None, "threads": None, "head": None}
    try:
        fh = open(path, errors="replace")
    except OSError:
        return info
    with fh:
        for line in fh:
            if line.startswith("R "):
                f = line.split()
                info["visits"] += int(f[8])
                info["ticks"] += int(f[9]) + int(f[10]) + int(f[11])
                info["r_lines"] += 1
            elif line.startswith("# kvhello"):
                info["head"] = line.strip()
                for key in ("level", "threads", "kvoff"):
                    m = re.search(r"\b%s=(\d+)" % key, line)
                    if m:
                        info[key] = int(m.group(1))
            elif line.startswith("# tsc_hz="):
                info["tsc_hz"] = float(line.split("tsc_hz=")[1].split()[0])
                m = re.search(r"kv_bytes_per_thread=(\d+)", line)
                if m:
                    info["kv_bytes_per_thread"] = int(m.group(1))
            elif line.startswith("# map ") and info["lo"] is None:
                m = re.match(r"# map ([0-9a-f]+)-([0-9a-f]+) ", line)
                if m:
                    info["lo"], info["hi"] = int(m.group(1), 16), int(m.group(2), 16)
            elif line.startswith("# thread "):
                m = re.match(r"# thread \d+ cpu (\d+)", line)
                if m:
                    info["cpus"].append(int(m.group(1)))
    info["visit_ns"] = info["ticks"] * 1e9 / info["tsc_hz"] / info["visits"] if info["tsc_hz"] and info["visits"] else float("nan")
    return info


def word_b(j):
    """The word of the rule for part B: the first side of the comparison is the offset, the second the reference."""
    return j["word"].replace("differs, slow higher", "differs, higher at this offset").replace("differs, slow lower", "differs, lower at this offset")


def main():
    argv = sys.argv[1:]
    if len(argv) < 4:
        print(__doc__)
        return 2
    d, tag, level, ref = argv[0], argv[1], argv[2], int(argv[3])
    out_json = argv[argv.index("--json") + 1] if "--json" in argv else None
    R.load_event_titles()
    groups = defaultdict(list)   # group -> its events (base events are in every group)
    for ev, (grp, _, _) in R.EVENT_TITLES.items():
        groups[grp].append(ev)
    val = defaultdict(lambda: defaultdict(list))   # measure -> offset -> [value per run]
    problems, notes = [], []
    runs = 0
    for path in sorted(glob.glob(os.path.join(d, "perf-%s-L%s-o*-g*-p*.stat" % (tag, level)))):
        m = re.search(r"-o(\d+)-(g\d+)-p(\d+)\.stat$", path)
        off, grp = int(m.group(1)), m.group(2)
        name = os.path.basename(path)[:-5]
        runs += 1
        prog = read_program(path[:-5] + ".txt")
        if not prog["visits"] or prog["visit_ns"] != prog["visit_ns"]:
            problems.append("%s: the program output has no R line or no clock rate" % name)
            continue
        if str(prog["level"]) != str(level):
            problems.append("%s: the program ran level %s" % (name, prog["level"]))
        err = path[:-5] + ".err"
        if os.path.exists(err) and os.path.getsize(err):
            notes.append("%s.err: %s" % (name, open(err, errors="replace").read(160).replace("\n", " ")))
        reads = prog["visits"] * READS_PER_VISIT
        val["visit time"][off].append(prog["visit_ns"])
        val["K-row reads"][off].append(reads)
        st = R.read_stat(path)
        want = groups["base"] + groups[grp]
        missing = [e for e in want if e not in st]
        if missing:
            problems.append("%s: no count of %s" % (name, ", ".join(missing)))
        for ev, (v, running) in st.items():
            if running < 99.9:
                problems.append("%s: event %s was counted %.1f %% of the time" % (name, ev, running))
            val[ev][off].append(1000.0 * v / reads)
    offs = sorted(val["visit time"])
    print("== kvhello counters, files perf-%s-L%s-* in %s" % (tag, level, d))
    print("%d runs; offsets %s; reference offset %d" % (runs, " ".join(str(o) for o in offs), ref))
    if ref not in offs:
        print("PROBLEMS: no run of the reference offset %d" % ref)
        return 1
    print("K-row reads per run (visits x 1,024): %s" % ", ".join("%d: %.4g (%d runs)" % (
        o, R.mean(val["K-row reads"][o]), len(val["K-row reads"][o])) for o in offs))
    cyc_ref = R.mean(val["cycles"][ref]) if val["cycles"][ref] else float("nan")
    order = ["visit time", "cycles", "instructions", "fp512"] + [e for g in ("g1", "g2", "g3", "g4") for e in groups[g] if e in val]
    res = {"dir": d, "tag": tag, "level": level, "ref": ref, "offsets": offs, "measures": OrderedDict(), "problems": problems, "notes": notes}
    print()
    print("events per 1,000 K-row reads (visit time: ns per visit). One line per event: the mean of every offset, then")
    print("the ratio to the reference offset. * = the runs of the offset do not overlap the runs of the reference offset.")
    print("%-16s %-34s %s | %s" % ("event", "Intel name", " ".join("%11d" % o for o in offs), " ".join("%8d" % o for o in offs if o != ref)))
    verdicts = defaultdict(list)   # offset -> [(measure, word)] of the main measures
    lines = []
    for ev in order:
        if ev == "K-row reads" or not val[ev].get(ref):
            continue
        if ev in ("visit time", "cycles"):
            rel, floor = KV_TIME_REL, 0.0
        elif ev in ("instructions", "fp512"):
            rel, floor = 0.10, 0.0
        elif ev in R.CYCLE_EVENTS:
            rel, floor = 0.0, KV_TIME_REL * cyc_ref
        else:
            rel, floor = 0.10, R.COUNT_FLOOR.get(ev, 1.0)
        means = {o: R.mean(val[ev][o]) for o in offs if val[ev][o]}
        cells = " ".join("%11.4f" % means[o] if o in means else "%11s" % "n/a" for o in offs)
        ratios = []
        entry = {"values": {str(o): val[ev][o] for o in offs}, "against_ref": {}, "main": ev in MAIN}
        for o in offs:
            if o == ref:
                continue
            if o not in means:
                ratios.append("%8s" % "n/a")
                continue
            j = R.judge(val[ev][o], val[ev][ref], rel, floor)
            entry["against_ref"][str(o)] = j
            ratios.append("%7.3f%s" % (j["ratio"], "*" if j["separated"] else " "))
            if ev in MAIN:
                verdicts[o].append((ev, j))
            if ev in MAIN or j["word"] != "no difference":
                lines.append("%-16s offset %4d against %4d: %-12s | %-12s mean %.5g against %.5g, ratio %.3f, yardstick %.3g: %s" % (
                    ev, o, ref, " ".join("%.5g" % v for v in val[ev][o])[:60], " ".join("%.5g" % v for v in val[ev][ref])[:60],
                    j["slow_mean"], j["fast_mean"], j["ratio"], j["yardstick"], word_b(j)))
        print("%-16s %-34s %s | %s" % (ev, R.EVENT_TITLES.get(ev, ("", "", ""))[1][:34], cells, " ".join(ratios)))
        res["measures"][ev] = entry
    print()
    print("By the rule: the main measures (%s), and every other measure that is not 'no difference'." % ", ".join(MAIN))
    print("Each line: the values of the runs of the offset | the values of the runs of the reference offset.")
    for line in lines:
        print(line)
    print()
    res["verdict"] = {}
    for o in offs:
        if o == ref:
            continue
        higher = [e for e, j in verdicts[o] if j["word"] == "differs, slow higher"]
        other = [(e, word_b(j)) for e, j in verdicts[o] if j["word"] not in ("no difference", "differs, slow higher")]
        if problems:
            v = "NO VERDICT: the checks report problems"
        elif higher:
            v = "DIFFERS, higher than at the reference offset: %s" % ", ".join(higher)
            if other:
                v += "; also %s" % ", ".join("%s (%s)" % x for x in other)
        elif other:
            v = "NOT DECIDED: %s" % ", ".join("%s (%s)" % x for x in other)
        else:
            v = "NO difference in any of the %d main measures" % len(verdicts[o])
        res["verdict"][str(o)] = v
        print("VERDICT level %s, offset %d against %d: %s" % (level, o, ref, v))
    print()
    for n in notes[:12]:
        print("note: %s" % n)
    if len(notes) > 12:
        print("note: %d more files with a text on the error output" % (len(notes) - 12))
    if problems:
        print("PROBLEMS: %d" % len(problems))
        for p in problems:
            print("  %s" % p)
    else:
        print("PROBLEMS: none")
    if out_json:
        def clean(o):
            if isinstance(o, dict):
                return {str(k): clean(v) for k, v in o.items()}
            if isinstance(o, (list, tuple)):
                return [clean(v) for v in o]
            if isinstance(o, float) and o != o:
                return None
            return o
        json.dump(clean(res), open(out_json, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())

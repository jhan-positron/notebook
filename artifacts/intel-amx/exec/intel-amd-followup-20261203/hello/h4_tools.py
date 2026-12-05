#!/usr/bin/env python3
"""Tools of kvhello chain 4 (levels 4 to 6 of kvhello.c, binary kvhello.h4).

  h4_tools.py list --machine a07|3b35|test --gap GAP [--wait KIND] [--no-jobs]
      print the list of scans of chain 4 in the format of chain-list.sh:
      TAG|CPUS|THREADS|MEM|LEVELS|EXTRA|VARS. GAP is the idle time before a job for the job mode
      scans of the steps c, d, e: 0, 20us, 50us, 100us or 200us. KIND (pause or spin) is added as
      -W KIND to the job mode scans; without --wait the program takes the wait of tron for the CPU.
      --no-jobs leaves the job mode scans out.
  h4_tools.py probe-args --machine a07|3b35|test
      print the kvhello options of the gap probe (job mode on the main thread set, 2 settings).
  h4_tools.py pick FILE...
      read gap probe files (kvhello job mode output, one file per gap, name ...-g<gap>.txt) and print
      the mean time of a first and of a later visit of a job for each. The last line is "PICK <gap>".

Rule of the pick. The target is tron cell G on the AMD CPU: a later visit of a job takes 13,600 to
14,150 ticks, the first visit 24,900 to 25,400 ticks.
  1. Keep the gaps whose later visit lies inside 13,600 to 14,150 ticks.
  2. When no gap passes step 1: keep the gap whose later visit is nearest to 13,875 ticks (the middle of
     tron's band), and every gap whose later visit lies within 275 ticks of that one (half the width of the
     band).
  3. Of the kept gaps take the one whose first visit is nearest to 25,150 ticks (the middle of tron's band).
The gap sets the time of the first visit. The later visits change little with it. So step 3 decides in most
cases, and steps 1 and 2 keep out a gap that makes the later visits slow.

The ladder of chain 4 (one scan = 64 settings in steps of 64 bytes, 30 repetitions):
  a  level 4: level 3 with the softmax and V part in tron's exact form
  b  level 5: a + the per-row code of tron's row loop, the lookup calls, the dot products in tron's load order
  c  level 6: b in job mode (one call of 3 or 4 visits per job and thread, 3.33 on average, as tron's ready
     pass in cell G; the wait of tron's pool threads)
  d  c with tron's stack block (-p frame): slots, S and Q on the stack of the visit function
  e  c with 71 threads on the CPUs of tron's engine 1 (andoria-07 only)
Every step has two scans: "w" moves W alone (exp results in W, option -x; S and Q stay at 2,304), and
"all" moves S, Q and W together (exp results in place, as tron main).
"""
import sys

MEM_HUGE = "file:/dev/hugepages/jhan-kvhello"
CPUS_E71 = ("98-100,102-106,108-110,112-117,120-125,128-133,136-141,144,146-148,150-154,156-158,160-165,"
            "168-173,176-181,184-189")
MACHINES = {
    # main = the thread set of the ladder. side = more thread sets for step c: (tag, CPUs, threads, scans).
    "a07": {
        "main": ("98-99,106-107,114-115,122-123,130-131,138-139,146-147,154-155,162-163,170-171,178-179,186-187", 24),
        "side": [("e71", CPUS_E71, 71, ("w", "all")), ("t48", "96-143", 48, ("w",))],
        "mem": MEM_HUGE, "vars": "", "walk": 211, "blocks": 4096,
        "note": "andoria-07 (AMD EPYC 9654): 24 threads as 2 per third-level cache group, kv blocks on 1 GiB pages",
    },
    "3b35": {
        "main": ("96-119", 24),
        "side": [("t48", "96-143", 48, ("w", "all")), ("t16", "96-111", 16, ("w",))],
        "mem": MEM_HUGE, "vars": "", "walk": 211, "blocks": 4096,
        "note": "delphi-3b35 (Intel Xeon 6962P): our CPUs 96-143 on memory node 1, kv blocks on 1 GiB pages. The "
                "socket has one third-level cache, so the main set is the first 24 of our CPUs (as list-3b35-h3.txt). "
                "Step e (71 threads) has no row: we have 48 CPUs there. Rows with 48 and 16 threads take its place",
    },
    "test": {  # agent machine: at most 6 threads, small kv area, 4 KiB pages; functional test only
        "main": ("26-31", 6),
        "side": [("e71", "26-30", 5, ("w", "all")), ("t48", "26-29", 4, ("w",))],
        "mem": "4k", "vars": "BLOCKS=64 REPS=2", "walk": 7, "blocks": 64,
        "note": "functional test on the agent machine (6 threads, 4 settings, 2 repetitions): not a timing",
    },
}
GAPS = ["0", "20us", "50us", "100us", "200us"]
LATER_BAND = (13600.0, 14150.0)   # ticks of a later visit of a job, tron cell G on the AMD CPU
FIRST_BAND = (24900.0, 25400.0)   # ticks of the first visit of a job
LATER_MID = sum(LATER_BAND) / 2
FIRST_MID = sum(FIRST_BAND) / 2
# Visits per batch and thread in job mode (a job has 3.33 visits on average). Fewer for a longer gap, so that a
# scan of 64 settings and 30 repetitions takes about 20 to 28 s on the AMD machine (est. from 5.8 us per visit).
BATCH = {"0": 1020, "20us": 600, "50us": 360, "100us": 240, "200us": 180}


def batch_of(gap, test=False):
    return 48 if test else BATCH[gap]


def tag_of(gap):
    return "c" + gap.replace("us", "")


def make_list(machine, gap, wait=None, jobs=True):
    m = MACHINES[machine]
    test = machine == "test"
    main_cpus, main_t = m["main"]
    rows = []

    def row(tag, level, extra, scan, cpus=main_cpus, t=main_t, batch=None, walk=m["walk"]):
        ex = "-d %d %s" % (walk, extra)
        v = m["vars"]
        if scan == "w":
            ex += " -x " + " ".join("-s 2304:2304:%d" % o for o in range(0, 4096, 1024 if test else 64))
            v += " STEP=0"
        elif test:
            v += " STEP=1024"
        if batch:
            v += " BATCH=%d" % batch
        elif test:
            v += " BATCH=96"
        rows.append("h4-%s-%s|%s|%d|%s|%d|%s|%s" % (tag, scan, cpus, t, m["mem"], level, " ".join(ex.split()),
                                                    v.strip()))

    def jrow(tag, g, scan, more="", sections=1, **kw):
        if jobs:
            row(tag, 6, "-u 3 -e %d -g %s%s %s" % (sections, g, " -W " + wait if wait else "", more), scan,
                batch=batch_of(g, test), **kw)

    out = ["# list-%s-h4.txt - kvhello chain 4, made by: h4_tools.py list --machine %s --gap %s%s%s" % (
               machine, machine, gap, " --wait " + wait if wait else "", "" if jobs else " --no-jobs"),
           "# %s." % m["note"],
           "# It needs the binary kvhello.h4 (levels 4 to 6): start it with chain-h4.sh, which passes that binary to",
           "# run-ladder.sh. chain-list.sh would take the binary of chain 3, which has no level above 3.",
           "# chain-h4.sh makes this list again with the gap that its probe picks (or with FORCE_GAP) and stores it",
           "# as list-<chain name>-used.txt in the results folder. This file shows the list for one gap.",
           "# Far walk (-d %d). Settings in steps of 64 bytes, 30 repetitions." % m["walk"],
           "# Scan w: W alone (exp results in W, -x), S and Q at 2,304. Scan all: S = Q = W together, exp results in place.",
           "# a = level 4 (exact softmax and V part). b = level 5 (a + per-row code, lookup calls, tron's load order).",
           "# c<gap> = level 6 (b in job mode: one call of 3 or 4 visits per job and thread, 3.33 on average) with",
           "#   that idle gap before a job, in us.",
           "# d = c in tron's stack block. e71, t48, t16 = c with that number of threads (e71: the CPUs of tron's engine 1).",
           "# bx = a + tron's load order alone. bc = a + per-row code and lookup calls alone.",
           "# cf = c, and every second thread reads the results of its neighbour after a job. cr = c with a random walk.",
           "# c2s = c with two calls per job and thread (one per KV head: 2 + 1 or 2 + 2 visits).",
           "# Gap of d, e71, t48, t16, cf, cr, c2s: %s." % gap,
           "# Order = importance: the stop time of chain-h4.sh cuts the list from its end."]
    # the ladder at the main thread set: W alone first, then all arrays together
    for scan in ("w", "all"):
        row("a", 4, "", scan)
        row("b", 5, "", scan)
        jrow(tag_of(gap), gap, scan)
        jrow("d", gap, scan, "-p frame")
    # job mode at the two gaps of the plan (0 and 50 us), when the gap of this list is another one
    for g in ("0", "50us"):
        if g != gap:
            jrow(tag_of(g), g, "w")
    # step e and the other thread sets
    for tag, cpus, t, scans in m["side"]:
        for scan in scans:
            jrow(tag, gap, scan, cpus=cpus, t=t)
    # the two halves of step b, and variants of the job mode
    row("bx", 4, "-f 0x2ff", "w")
    row("bc", 4, "-f 0x1ff", "w")
    jrow("cf", gap, "w", "-o 2")
    jrow("cr", gap, "w", walk=0)
    jrow("c2s", gap, "w", sections=2)
    if gap != "200us":
        jrow(tag_of("200us"), "200us", "w")
    for g in ("0", "50us"):
        if g != gap:
            jrow(tag_of(g), g, "all")
    return "\n".join(out + rows) + "\n"


def job_means(path):
    """Mean ticks of a first and of a later visit of a job, from the J and Y lines of one output file."""
    gap = None
    first = nfirst = later = nlater = jobs = join = layer = yjobs = 0
    for line in open(path):
        if line.startswith("# tronlike"):
            kv = dict(x.split("=", 1) for x in line.split()[2:] if "=" in x)
            gap = (kv.get("gap_ns"), kv.get("wait"))
        elif line.startswith("J "):
            f = line.split()
            jobs += int(f[8])
            nfirst += int(f[9])
            first += int(f[10])
            nlater += int(f[11])
            later += int(f[12])
            join += int(f[15])
        elif line.startswith("Y "):
            f = line.split()
            yjobs += int(f[6])
            layer += int(f[7])
    if not nlater or not nfirst:
        return None
    return {"later": later / nlater, "first": first / nfirst, "visits": (nfirst + nlater) / jobs, "join": join / jobs,
            "layer": layer / max(1, yjobs), "gap_ns": gap[0] if gap else "?", "wait": gap[1] if gap else "?"}


def pick(files):
    rows = []
    print("gap probe: ticks of a later visit and of the first visit of a job. Target (tron cell G): later visit "
          "%.0f to %.0f ticks, first visit %.0f to %.0f ticks" % (LATER_BAND + FIRST_BAND))
    for path in files:
        name = path.rsplit("/", 1)[-1]
        gap = name.rsplit("-g", 1)[1].rsplit(".", 1)[0] if "-g" in name else name
        try:
            r = job_means(path)
        except (OSError, ValueError, IndexError):
            r = None
        if r is None:
            print("gap %-6s no job lines in %s" % (gap, path))
            continue
        inband = LATER_BAND[0] <= r["later"] <= LATER_BAND[1]
        print("gap %-6s (%s ns, wait %s): later visit %.0f ticks (%s the band), first visit %.0f ticks, %.2f visits "
              "per job, join wait %.0f ticks per job and thread, layer %.0f ticks" % (
                  gap, r["gap_ns"], r["wait"], r["later"], "inside" if inband else "outside", r["first"], r["visits"],
                  r["join"], r["layer"]))
        if gap in GAPS:
            rows.append((gap, r, inband))
    cand = [x for x in rows if x[2]]
    if cand:
        print("rule step 1: later visit inside the band at gap %s" % ", ".join(x[0] for x in cand))
    elif rows:
        near = min(rows, key=lambda x: abs(x[1]["later"] - LATER_MID))
        half = (LATER_BAND[1] - LATER_BAND[0]) / 2
        cand = [x for x in rows if abs(x[1]["later"] - near[1]["later"]) <= half]
        print("rule step 2: no gap has the later visit inside the band; nearest to %.0f ticks is gap %s with %.0f "
              "ticks; within %.0f ticks of it: gap %s" % (LATER_MID, near[0], near[1]["later"], half,
                                                          ", ".join(x[0] for x in cand)))
    if cand:
        best = min(cand, key=lambda x: abs(x[1]["first"] - FIRST_MID))[0]
        print("rule step 3: first visit nearest to %.0f ticks among these: gap %s" % (FIRST_MID, best))
    else:
        best = "50us"
        print("no probe file could be read: gap 50us is taken (the middle value of the plan)")
    print("PICK %s" % best)
    return 0


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ("list", "probe-args", "pick"):
        print(__doc__)
        return 2
    if a[0] == "pick":
        return pick(a[1:])
    machine = a[a.index("--machine") + 1] if "--machine" in a else ""
    if machine not in MACHINES:
        print("--machine must be one of " + " ".join(MACHINES), file=sys.stderr)
        return 2
    m = MACHINES[machine]
    if a[0] == "probe-args":
        cpus, t = m["main"]
        test = machine == "test"
        # two settings of W alone: 2,304 (fast in the level 3 scans) and 3,136 (slow there)
        print("-L 6 -u 3 -e 1 -t %d -c %s -m %s -b %d -d %d -x -n %d -r %d -w 2 -s 2304:2304:2304 -s 2304:2304:3136" % (
            t, cpus, m["mem"], m["blocks"], m["walk"], 48 if test else 384, 2 if test else 10))
        return 0
    gap = a[a.index("--gap") + 1] if "--gap" in a else ""
    wait = a[a.index("--wait") + 1] if "--wait" in a else None
    if gap not in GAPS or wait not in (None, "pause", "spin"):
        print("--gap must be one of %s; --wait must be pause or spin" % " ".join(GAPS), file=sys.stderr)
        return 2
    sys.stdout.write(make_list(machine, gap, wait, "--no-jobs" not in a))
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""kprefetch-pr-20261204: the run lists of the run window of 2026-12-04 on andoria-b1a3, and the plan file.

Words: tron = the inference program under test. rinzler = its production server. andoria-b1a3 = the AMD machine of
the nightly tests. Base build = our rinzler build of tron main cef015a563. Fix build = the same commit plus the
K-row prefetch request (k-row-prefetch.patch). Arm = one copy of a build on the machine: b and c are two copies of
the base build, f and g two copies of the fix build, x and y the nightly packages of 2026-11-25 and 2026-11-26.
Cell G = Muse Glimmer 30B, 2 engines of 4 FPGA cards, 8 users, prompt 1024. Cell L = llama-3.1-8b, 4 engines of 2
cards, 32 users, prompt 4096. Setting = GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes>: the C library moves
the stacks of all threads down by (setting - 512) bytes, and with them the score array s_pages of the attention
kernel. Slow place and fast place = two start bytes of s_pages inside its 4,096-byte memory page (cell G: byte 512
and byte 2,304). Pilot run = 1 round with tron's attention timers (TRON_ATTN_STATS=1); it gives the layer time.
Counted run = 4 rounds without timers; it gives the decode rate. Block pass = every kind of run once, in an order
drawn at random from a fixed seed.

Output: one run list per queue (format of b1a3/queue-extra.sh) under specs/, and specs/plan.json, which the read-out
(readout.py) uses to find the runs of every comparison. A queue that exists in plan.json is not written again
unless --force is given, so a later call cannot change the order of a queue that already ran.

Usage: make-specs.py g-first                      (queues kp1 = pilot runs and kp2 = counted runs of cell G, passes 1-4)
       make-specs.py g-second pilot|counted [<kinds>]   (queue kp4 or kp5: block passes 5-8 of cell G; <kinds>: a
                                                          part of the kinds, for example f@slow,f@fast)
       make-specs.py l-pilot <slow> <fast> 1|2 [<night>]    (queue kp3 or kp7: cell L, block passes 1-4 or 5-8)
       make-specs.py l-counted <slow> <fast> 1|2 [<night>]  (queue kp6 or kp8: cell L, counted runs)
       make-specs.py l-second <queue> <kinds> <slow> <fast> [<night>]   (pilot runs of cell L, block passes 5-8, a part
                                                          of the kinds, for example b@fast,f@fast: the second look of
                                                          single comparisons; <queue>: the name of the run list)
       <night>: the setting that gives our builds the thread-local block size of the nightly package. With it a
       block pass has two more kinds of run, b@night and f@night (both builds at the place of the nightly package).
"""
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SPECS = os.environ.get("KP_SPECS_DIR", os.path.join(HERE, "specs"))   # KP_SPECS_DIR: another folder, for a test of this script
PLAN = os.path.join(SPECS, "plan.json")
TUNABLE = "GLIBC_TUNABLES=glibc.rtld.optional_static_tls=%d"
BUILD = {"b": ("base", 1), "c": ("base", 2), "f": ("fix", 1), "g": ("fix", 2)}
# Kinds of run of one block pass: (arm, place). Cell G has two copies of each build at the slow place.
KINDS_G = [("b", "slow"), ("c", "slow"), ("f", "slow"), ("g", "slow"), ("b", "fast"), ("f", "fast")]
KINDS_L = [("b", "slow"), ("f", "slow"), ("b", "fast"), ("f", "fast")]
KINDS_L_NIGHT = [("b", "night"), ("f", "night")]   # only with the argument <night>
PLACE_WORDS = {"slow": "slow place", "fast": "fast place", "night": "place of the nightly package"}
SETTING_G = {"slow": 3968, "fast": 2176}
PLACE_L_DEFAULT = 64      # start byte of s_pages inside its page in cell L at the default setting 512, both builds (measured)
BASE = {("G", "pilot"): 81000, ("G", "counted"): 82000, ("L", "pilot"): 83000, ("L", "counted"): 84000}
ROUNDS = {"pilot": 1, "counted": 4}


def load_plan():
    return json.load(open(PLAN)) if os.path.exists(PLAN) else {"queues": {}, "runs": []}


def block(plan, queue, cell, measure, passes, kinds, settings, refs=(), ref_arms=("x", "y"), number_in=None):
    """Add one queue to the plan and return the lines of its run list. number_in: the full list of kinds that gives a
    kind its pass number, when <kinds> is a part of that list (a second look of single comparisons)."""
    lines, runs = [], []
    def ref(i):
        for arm in ref_arms:
            p = BASE[(cell, measure)] + 900 + i
            lines.append("%d|%s|%s|1|TRON_ATTN_STATS=1||reference run %d of nightly package %s, cell %s, default setting" % (p, cell, arm, i, arm, cell))
            runs.append({"queue": queue, "cell": cell, "measure": measure, "kind": "ref", "arm": arm, "ref": i, "pass": p,
                         "run": "%s__%s__p%d" % (cell, arm, p), "rounds": 1, "setting": 512})
    n = len(passes)
    if refs:
        ref(refs[0])
    for j, bp in enumerate(passes):
        order = list(kinds)
        random.Random("kprefetch-%s-%s-%d" % (cell, measure, bp)).shuffle(order)
        for arm, place in order:
            p = BASE[(cell, measure)] + 10 * bp + 1 + (number_in or kinds).index((arm, place))
            env = (("TRON_ATTN_STATS=1 " if measure == "pilot" else "") + TUNABLE % settings[place])
            build, copy = BUILD[arm]
            lines.append("%d|%s|%s|%d|%s||%s run, cell %s, block pass %d, %s build copy %d, setting %d (%s)" % (
                p, cell, arm, ROUNDS[measure], env, measure, cell, bp, build, copy, settings[place], PLACE_WORDS[place]))
            runs.append({"queue": queue, "cell": cell, "measure": measure, "kind": "%s@%s" % (arm, place), "arm": arm, "build": build,
                         "copy": copy, "place": place, "setting": settings[place], "block_pass": bp, "pass": p,
                         "run": "%s__%s__p%d" % (cell, arm, p), "rounds": ROUNDS[measure]})
        if refs and j == n // 2 - 1:
            ref(refs[1])
    if refs:
        ref(refs[2])
    plan["queues"][queue] = {"cell": cell, "measure": measure, "block_passes": list(passes), "settings": settings,
                             "kinds": ["%s@%s" % k for k in kinds], "refs": list(refs), "ref_arms": list(ref_arms) if refs else []}
    plan["runs"].extend(runs)
    return lines


def write(queue, title, lines):
    path = os.path.join(SPECS, queue + ".spec")
    head = ["# kprefetch-pr-20261204, queue %s on andoria-b1a3: %s" % (queue, title),
            "# Design and rule: README.md of exec/kprefetch-pr-20261204, section \"Run window of 2026-12-04\".",
            "# Written by make-specs.py. Format of queue-extra.sh:",
            "# <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>"]
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        f.write("\n".join(head + lines) + "\n")
    os.rename(tmp, path)      # the file appears in one piece (wait-spec.sh starts the queue when it sees the name)
    print("wrote %s: %d runs" % (path, len(lines)))


def main():
    argv = [a for a in sys.argv[1:] if a != "--force"]
    force = "--force" in sys.argv
    plan = load_plan()
    def fresh(queue):
        if queue in plan["queues"] and not force:
            raise SystemExit("queue %s is in the plan already (use --force to write it again)" % queue)
        plan["runs"] = [r for r in plan["runs"] if r["queue"] != queue]
    what = argv[0]
    if what == "g-first":
        fresh("kp1"); fresh("kp2")
        write("kp1", "pilot runs of cell G (layer time), block passes 1 to 4, and the reference runs",
              block(plan, "kp1", "G", "pilot", [1, 2, 3, 4], KINDS_G, SETTING_G, refs=(1, 2, 3)))
        write("kp2", "counted runs of cell G (decode rate), block passes 1 to 4",
              block(plan, "kp2", "G", "counted", [1, 2, 3, 4], KINDS_G, SETTING_G))
    elif what == "g-second":
        measure = argv[1]
        queue = {"pilot": "kp4", "counted": "kp5"}[measure]
        fresh(queue)
        kinds_g = KINDS_G
        if len(argv) > 2:
            # A part of the kinds, for example "f@slow,f@fast": the second look of the comparisons that need these
            # kinds only. The kinds keep the pass numbers of the full list.
            want = [tuple(k.split("@")) for k in argv[2].split(",")]
            kinds_g = [k for k in KINDS_G if k in want]
            if len(kinds_g) != len(want):
                raise SystemExit("unknown kind in %s; kinds: %s" % (argv[2], ", ".join("%s@%s" % k for k in KINDS_G)))
        write(queue, "%s runs of cell G, block passes 5 to 8 (second look%s)" % (measure, "" if kinds_g is KINDS_G else ", kinds " + argv[2]),
              block(plan, queue, "G", measure, [5, 6, 7, 8], kinds_g, SETTING_G, refs=(4, 5, 6) if measure == "pilot" else (), number_in=KINDS_G))
    elif what in ("l-pilot", "l-counted"):
        settings = {"slow": int(argv[1]), "fast": int(argv[2])}
        look = int(argv[3])
        kinds_l = list(KINDS_L)
        if len(argv) > 4:
            settings["night"] = int(argv[4])
            kinds_l += KINDS_L_NIGHT
        measure = what.split("-")[1]
        queue = {("pilot", 1): "kp3", ("pilot", 2): "kp7", ("counted", 1): "kp6", ("counted", 2): "kp8"}[(measure, look)]
        fresh(queue)
        passes = [1, 2, 3, 4] if look == 1 else [5, 6, 7, 8]
        refs = ((1, 2, 3) if look == 1 else (4, 5, 6)) if measure == "pilot" else ()
        # Reference runs in cell L: nightly package x only. Single runs of package y came out 7 to 10 us high in this
        # cell in earlier queues (cause not known), so its span is no measure of a drift of the machine.
        lines = block(plan, queue, "L", measure, passes, kinds_l, settings, refs=refs, ref_arms=("x",))
        if (measure, look) == ("pilot", 1):
            # Position runs first (stack pointer samples, no measurement): the base build at the slow setting, the
            # fix build at the fast setting and, with <night>, the fix build at that setting. Both builds have s_pages
            # at byte 64 of its page at the default setting 512 (position runs 80015 and 80016), and the C library
            # moves the stacks down by (setting - 512) bytes.
            pos = []
            plan["position_runs"] = [r for r in plan.get("position_runs", []) if r["queue"] != queue]
            wanted = [(80021, "b", "slow"), (80022, "f", "fast")] + ([(80023, "f", "night")] if "night" in settings else [])
            for p, arm, place in wanted:
                expect = (PLACE_L_DEFAULT - (settings[place] - 512)) % 4096
                pos.append("%d|L|%s|1|TRON_ATTN_STATS=1 %s|PERFSP=40:4|cell L, %s build, setting %d (expected: s_pages at byte %d), stack pointer sampler" % (
                    p, arm, TUNABLE % settings[place], BUILD[arm][0], settings[place], expect))
                plan.setdefault("position_runs", []).append({"queue": queue, "run": "L__%s__p%d" % (arm, p), "cell": "L", "arm": arm,
                                                             "setting": settings[place], "expect": expect})
            lines = pos + lines
        write(queue, "%s runs of cell L, block passes %d to %d" % (measure, passes[0], passes[-1]), lines)
    elif what == "l-second":
        # The second look of single comparisons of cell L: a part of the kinds in the block passes 5 to 8. The kinds
        # keep the pass numbers that the full list of the first look (queue kp3) gives them.
        queue = argv[1]
        want = [tuple(k.split("@")) for k in argv[2].split(",")]
        settings = {"slow": int(argv[3]), "fast": int(argv[4])}
        full = list(KINDS_L)
        if len(argv) > 5:
            settings["night"] = int(argv[5])
            full += KINDS_L_NIGHT
        first = plan["queues"].get("kp3")
        if not first or first["kinds"] != ["%s@%s" % k for k in full] or first["settings"] != settings:
            raise SystemExit("the kinds or the settings differ from the first look (queue kp3): %s" % (first and (first["kinds"], first["settings"])))
        kinds_l = [k for k in full if k in want]
        if len(kinds_l) != len(want):
            raise SystemExit("unknown kind in %s; kinds: %s" % (argv[2], ", ".join("%s@%s" % k for k in full)))
        fresh(queue)
        write(queue, "pilot runs of cell L, block passes 5 to 8 (second look, kinds %s)" % argv[2],
              block(plan, queue, "L", "pilot", [5, 6, 7, 8], kinds_l, settings, refs=(4, 5, 6), ref_arms=("x",), number_in=full))
    else:
        raise SystemExit(__doc__)
    tmp = PLAN + ".tmp"
    json.dump(plan, open(tmp, "w"), indent=1)
    os.rename(tmp, PLAN)
    print("plan: %d queues, %d runs" % (len(plan["queues"]), len(plan["runs"])))


if __name__ == "__main__":
    main()

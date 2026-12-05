#!/usr/bin/env python3
"""kprefetch-pr-20261204: run lists that hold exploring builds (other forms of the prefetch request), with their
arms file, and the plan of the exploring runs (specs/explore.json).

Words: see make-specs.py. Exploring build = a build of tron main cef015a563 with another form of the K-row
prefetch request than the fix build (the fix build asks for the K row 8 rows ahead). It is no part of the PR. Arms
file = shell lines L2_VER_<arm> and L2_SHA_<arm> for builds that the settings file on the machine does not name
(b1a3/queue-extra.sh, argument 4; b1a3/wait-spec-arms.sh starts such a queue).

  g-second   queue kq4, cell G, pilot runs, block passes 5 to 8. Per block pass:
               f@slow, f@fast   the second look of the open comparison 2 (README.md, rule)
               b@slow, b@fast   the base build at both places (comparisons 1 and 4 are decided, so these runs change
                                no verdict; they are the points of reference for the exploring builds)
               one run at the slow place for every exploring build named on the command line
             and 3 reference runs of each nightly package (start, middle, end), as in the first look.
             The four kinds of the plan go to specs/plan.json (the read-out reads them), the exploring runs to
             specs/explore.json (explore-readout.py reads them; they get no verdict).
  l-explore  queue kq6, cell L, pilot runs, <passes> block passes at the slow setting: base build, fix build and the
             exploring builds named on the command line, all at the slow place, plus the base build at the fast place.
  g-vform    queue kq5, cell G, pilot runs, block passes 9 to 12. Per block pass: every exploring build named on
             the command line at the slow place AND at the fast place, the fix build at the slow place and the base
             build at the fast place. No reference runs of a nightly package: the queue has 16 runs, so that it
             ends before the stop time of the run window. All its runs go to specs/explore.json. The read-out is
             vform-readout.py. Design: README.md, row of 2026-12-05 on the queue kq5.

Usage: make-explore.py g-second <tag:words> [<tag:words> ...]
       make-explore.py g-vform <tag:words> [<tag:words> ...]
       make-explore.py l-explore <slow setting> <fast setting> <passes> <tag:words> [...]
       <tag:words>: the tag of a staged build swdbuild.<tag>-cef015a5 and its form in words, for example
       "q:4 rows ahead". The tag is the arm name.
"""
import hashlib
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SPECS = os.environ.get("KP_SPECS_DIR", os.path.join(HERE, "specs"))   # KP_SPECS_DIR: another folder, for a test
STAGE = "/home/jhan/workspace/ai-runs/amd-fix-20261128-stage/unpacked"
TUNABLE = "GLIBC_TUNABLES=glibc.rtld.optional_static_tls=%d"
SETTING_G = {"slow": 3968, "fast": 2176}
MAIN_G = {("b", "slow"): 1, ("f", "slow"): 3, ("b", "fast"): 5, ("f", "fast"): 6}   # numbers of make-specs.py (KINDS_G)
MAIN_L = {("b", "slow"): 1, ("f", "slow"): 2, ("b", "fast"): 3}                     # numbers of make-specs.py (KINDS_L)
BUILD = {"b": "base", "f": "fix"}


def load(name, default):
    path = os.path.join(SPECS, name)
    return json.load(open(path)) if os.path.exists(path) else default


def save(name, data):
    tmp = os.path.join(SPECS, name + ".tmp")
    json.dump(data, open(tmp, "w"), indent=1)
    os.rename(tmp, os.path.join(SPECS, name))


def arm_lines(tags):
    out = []
    for tag in tags:
        version = "swdbuild.%s-cef015a5" % tag
        f = os.path.join(STAGE, version, "opt/positron/bin/rinzler")
        if not os.path.exists(f):
            raise SystemExit("build %s is not staged: %s" % (tag, f))
        sha = hashlib.sha256(open(f, "rb").read()).hexdigest()[:16]
        out += ["L2_VER_%s=%s" % (tag, version), "L2_SHA_%s=%s" % (tag, sha)]
    return out


def write(queue, title, lines, arms):
    head = ["# kprefetch-pr-20261204, queue %s on andoria-b1a3: %s" % (queue, title),
            "# Design: README.md of exec/kprefetch-pr-20261204. Written by make-explore.py. Format of queue-extra.sh:",
            "# <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>"]
    for name, text in ((queue + ".arms", arms), (queue + ".spec", head + lines)):   # the run list last: it releases the queue
        tmp = os.path.join(SPECS, name + ".tmp")
        with open(tmp, "w") as f:
            f.write("\n".join(text) + "\n")
        os.rename(tmp, os.path.join(SPECS, name))
    print("wrote %s.spec (%d runs) and %s.arms in %s" % (queue, len(lines), queue, SPECS))


def main():
    argv = [a for a in sys.argv[1:] if a != "--force"]
    force = "--force" in sys.argv
    if not argv:
        raise SystemExit(__doc__)
    what = argv[0]
    plan, explore = load("plan.json", {"queues": {}, "runs": []}), load("explore.json", {"queues": {}, "runs": []})
    if what == "g-second":
        queue, cell, passes, settings, main, base_main, base_x = "kq4", "G", [5, 6, 7, 8], SETTING_G, MAIN_G, 81000, 85000
        variants = [a.split(":", 1) for a in argv[1:]]
        refs, ref_arms, ref_base = (4, 5, 6), ("x", "y"), 81900
    elif what == "l-explore":
        slow, fast, n = int(argv[1]), int(argv[2]), int(argv[3])
        queue, cell, passes, settings, main, base_main, base_x = "kq6", "L", list(range(1, n + 1)), {"slow": slow, "fast": fast}, MAIN_L, 86500, 86000
        variants = [a.split(":", 1) for a in argv[4:]]
        refs, ref_arms, ref_base = (), (), 0
    elif what == "g-vform":
        queue, cell, passes, settings, base_main, base_x = "kq5", "G", [9, 10, 11, 12], SETTING_G, 81000, 85000
        main = {("f", "slow"): 3, ("b", "fast"): 5}   # numbers of make-specs.py (KINDS_G)
        variants = [a.split(":", 1) for a in argv[1:]]
        refs, ref_arms, ref_base = (), (), 0
    else:
        raise SystemExit(__doc__)
    places = ("slow", "fast") if what == "g-vform" else ("slow",)   # places of the exploring builds
    if not variants:
        raise SystemExit("name at least one exploring build as <tag>:<words>")
    arms = arm_lines([t for t, _ in variants])   # first: a build that is not staged ends the call before anything is written
    for store in (plan, explore):
        if queue in store["queues"] and not force:
            raise SystemExit("queue %s is in the plan already (use --force to write it again)" % queue)
        store["runs"] = [r for r in store["runs"] if r["queue"] != queue]
    lines, plan_runs, x_runs = [], [], []

    def ref(i):
        for arm in ref_arms:
            p = ref_base + i
            lines.append("%d|%s|%s|1|TRON_ATTN_STATS=1||reference run %d of nightly package %s, cell %s, default setting" % (p, cell, arm, i, arm, cell))
            plan_runs.append({"queue": queue, "cell": cell, "measure": "pilot", "kind": "ref", "arm": arm, "ref": i, "pass": p,
                              "run": "%s__%s__p%d" % (cell, arm, p), "rounds": 1, "setting": 512})

    if refs:
        ref(refs[0])
    for j, bp in enumerate(passes):
        kinds = [(arm, place, None) for (arm, place) in main] + [(tag, place, words) for tag, words in variants for place in places]
        random.Random("kprefetch-%s-pilot-explore-%d" % (cell, bp)).shuffle(kinds)
        for arm, place, words in kinds:
            env = "TRON_ATTN_STATS=1 " + TUNABLE % settings[place]
            if words is None:
                p = base_main + 10 * bp + main[(arm, place)]
                r = {"queue": queue, "cell": cell, "measure": "pilot", "kind": "%s@%s" % (arm, place), "arm": arm, "build": BUILD[arm],
                     "copy": 1, "place": place, "setting": settings[place], "block_pass": bp, "pass": p,
                     "run": "%s__%s__p%d" % (cell, arm, p), "rounds": 1}
                label = "pilot run, cell %s, block pass %d, %s build copy 1, setting %d (%s place)" % (cell, bp, BUILD[arm], settings[place], place)
                (plan_runs if what == "g-second" else x_runs).append(r)
            else:
                p = base_x + 10 * bp + 1 + [t for t, _ in variants].index(arm) + (5 if place == "fast" else 0)
                r = {"queue": queue, "cell": cell, "measure": "pilot", "kind": "%s@%s" % (arm, place), "arm": arm, "build": "exploring",
                     "words": words, "place": place, "setting": settings[place], "block_pass": bp, "pass": p,
                     "run": "%s__%s__p%d" % (cell, arm, p), "rounds": 1}
                label = "exploring run, cell %s, block pass %d, exploring build %s (%s), setting %d (%s place)" % (cell, bp, arm, words, settings[place], place)
                x_runs.append(r)
            lines.append("%d|%s|%s|1|%s||%s" % (p, cell, arm, env, label))
        if refs and j == len(passes) // 2 - 1:
            ref(refs[1])
    if refs:
        ref(refs[2])
    names = [ln.split("|")[1] + "__" + ln.split("|")[2] + "__p" + ln.split("|")[0] for ln in lines]
    assert len(names) == len(set(names)), "a run name is used twice"
    known = {r["run"] for r in plan["runs"]} | {r["run"] for r in explore["runs"]}
    assert not known & set(names), "a run name of this queue is in a plan already: %s" % sorted(known & set(names))
    info = {"cell": cell, "measure": "pilot", "block_passes": passes, "settings": settings,
            "variants": {t: w for t, w in variants}, "main_kinds": ["%s@%s" % k for k in main]}
    explore["queues"][queue] = info
    explore["runs"].extend(x_runs)
    if what == "g-second":
        plan["queues"][queue] = {"cell": cell, "measure": "pilot", "block_passes": passes, "settings": settings,
                                 "kinds": ["%s@%s" % k for k in main], "refs": list(refs), "ref_arms": list(ref_arms)}
        plan["runs"].extend(plan_runs)
    title = {"g-second": "cell G, pilot runs, block passes 5 to 8: second look of comparison 2, and exploring builds at the slow place",
             "g-vform": "cell G, pilot runs, block passes 9 to 12: exploring builds at the slow and at the fast place",
             "l-explore": "cell L, pilot runs: exploring builds at the slow place"}[what]
    save("explore.json", explore)
    if what == "g-second":
        save("plan.json", plan)
    write(queue, title, lines, ["# kprefetch-pr-20261204, arms of the queue %s: exploring builds (no part of the PR)" % queue] + arms)
    print("plan: %d runs; exploring plan: %d runs" % (len(plan["runs"]), len(explore["runs"])))


if __name__ == "__main__":
    main()

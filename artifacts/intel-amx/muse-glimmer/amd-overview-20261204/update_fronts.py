#!/usr/bin/env python3
"""amd-overview-20261204: bring the entry of the work of 2026-12-04/05 in data/fronts.json up to date.

The fact file data/fronts.json was written at 22:35 UTC on 2026-12-04, before the first measured result of that
work. This script replaces the stale items of that entry with the measured results. Every number comes from the
read-out files data/tonight.json and data/explore-readout.json (copies of the outputs of readout.py and
explore-readout.py of exec/kprefetch-pr-20261204). Texts without a number are fixed here.

Words: front = one line of work in the fact file. Comparison numbers 1 to 9 and the kinds of run (b@slow ...):
see exec/kprefetch-pr-20261204/README.md. Cell G = Muse Glimmer 30B with 8 users. Cell L = llama-3.1-8b with 32
users. Pilot run = a run with the attention timers (layer time). Counted run = a run without timers (decode rate).

Usage: update_fronts.py [--pr NUMBER URL] [--window-end HH:MM] [--intel TEXT] [--identity TEXT] [--check]
       --check prints the new items and writes nothing. --window-end: end of the run window on andoria-b1a3 (UTC).
       --intel: a short text on the use of delphi-3b35 for the fresh Intel check (it stands in the machine list).
       --identity: any text when the token identity check ran. With an option, its item leaves the list of missing
       things. Without them the texts say that the check did not run.
       When data/intel-fresh.json exists (the facts of the Intel check, written by intel-texts.py of
       exec/kprefetch-pr-20261204), the entry gets one result item on the decode rate and one on the token identity.
       When data/n-unit-test-intel.txt exists (output of unit-tests-3b35.sh), it gets one item on the unit tests on
       the Intel CPU. Test only: the environment variable INTEL_FRESH_FILE names another facts file.
The script is safe to run twice: it finds its own items by the marker "source" text and replaces them.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FRONTS = os.environ.get("FRONTS_FILE", os.path.join(HERE, "data", "fronts.json"))   # FRONTS_FILE: another file, for a test of this script
SRC = "exec/results/kprefetch-pr-20261204/andoria-b1a3/readout-final.txt"
SRC_X = "exec/results/kprefetch-pr-20261204/andoria-b1a3/explore-readout-kq4.txt"
REC = "exec/kprefetch-pr-20261204/README.md#State"
SRC_I = "exec/results/kprefetch-pr-20261204/delphi-3b35/intel-fresh.json"
SRC_U = "exec/results/kprefetch-pr-20261204/delphi-3b35/n-unit-test-intel.txt"
DAY = "2026-12-05"


def load(name):
    p = os.path.join(HERE, "data", name)
    return json.load(open(p)) if os.path.exists(p) else None


def intel_results():
    """Result items of the Intel check of 2026-12-05 (decode rate, token identity, unit tests), from the facts files."""
    out = []
    pf = os.environ.get("INTEL_FRESH_FILE", os.path.join(HERE, "data", "intel-fresh.json"))
    if os.path.exists(pf):
        fresh = json.load(open(pf))
        cs = sorted(fresh["cases"], key=lambda c: (c["cell"], c["amx"] != "on"))
        ok = [c for c in cs if c["word"] == "no loss"]
        rest = sorted({c["word"] for c in cs if c["word"] != "no loss"})
        ld = fresh["load"]
        out.append(result(
            "On the Intel CPU the fix build shows no loss of the nightly size in decode rate in %d of %d cases." % (len(ok), len(cs)),
            "runtron on delphi-3b35 with 4 cards, fix build minus base build, paired inside a pass. " + " ".join(
                "%s, AMX %s: %+.2f %% (%+.2f to %+.2f) in %d passes, limit %.2f %%, '%s'." % (
                    c["model"], c["amx"], c["diff"], c["lo"], c["hi"], c["n"], c["limit"], c["verdict"]) for c in cs)
            + " Load before each of the %d runs: our CPUs %.1f to %.1f %% busy, the other CPU socket %.1f to %.1f %% busy (another account)." % (
                ld["runs"], ld["ours"][0], ld["ours"][1], ld["socket0"][0], ld["socket0"][1]),
            "no loss of the nightly size" if not rest else "no loss of the nightly size / " + " / ".join(rest), SRC_I))
        ids = sorted(fresh["identity"], key=lambda i: (i["cell"], i["amx"] != "on"))
        same = [i for i in ids if i["fix"].startswith("identical, ") and i["repeat"].startswith("identical, ")]
        out.append(result(
            "On the Intel CPU the fix build generates the same tokens as the base build in %d of %d cases." % (len(same), len(ids)),
            "One user, temperature 0, prompt 1024, 256 generated tokens. " + " ".join(
                "%s, AMX %s: fix build against base build %s, repeat of the base build %s." % (i["model"], i["amx"], i["fix"], i["repeat"]) for i in ids),
            "identical" if len(same) == len(ids) else "NOT identical in %d cases" % (len(ids) - len(same)), SRC_I))
    pu = os.path.join(HERE, "data", "n-unit-test-intel.txt")
    if os.path.exists(pu):
        lines = open(pu).read().splitlines()
        runs = [l for l in lines if l.startswith("OK  ") or l.startswith("BAD ")]
        last = lines[-1] if lines else ""
        out.append(result(
            "The unit tests of the code text of the PR on the Intel CPU, where the AMX code runs: %s." % (
                "all pass" if last.startswith("UNIT-TEST-INTEL: ok") else "NOT all pass"),
            " ".join("%s." % l.split(", sha256 of the test program")[0].strip().replace("OK   ", "").replace("BAD  ", "FAILED: ")
                     + " " + l.split(": ")[-1].strip() + "." for l in runs),
            "ok" if last.startswith("UNIT-TEST-INTEL: ok") else "FAILED", SRC_U))
    return out


def comp(t, cell, measure, no):
    for g in (t or {}).get("groups", []):
        if g["cell"] == cell and g["measure"] == measure:
            for c in g["comparisons"]:
                if c["no"] == no and c.get("pairs"):
                    return c
    return None


def iv(c, unit):
    return "%+.2f %s (%+.2f to %+.2f %s), '%s', %d block passes" % (c["mean"], unit, c["lo"], c["hi"], unit, c["plain"], c["pairs"])


def result(claim, numbers, verdict_word, source=SRC, kind="measured"):
    return {"claim": claim, "numbers": numbers, "kind": kind, "verdict_word": verdict_word, "source": source, "date": DAY}


def measured_results(t, x):
    """The result items of the measured queues. An item is left out when its runs are not complete."""
    out = []
    g = {(m, n): comp(t, "G", m, n) for m in ("pilot", "counted") for n in range(1, 7)}
    l = {n: comp(t, "L", "pilot", n) for n in range(1, 10)}
    if g[("pilot", 1)] and g[("counted", 1)]:
        out.append(result("Muse Glimmer 30B: the slow place costs the base build time on the machine of the nightly tests.",
                          "Base build, slow place (byte 512) against fast place (byte 2,304). Layer time: %s. Decode rate: %s." % (
                              iv(g[("pilot", 1)], "us"), iv(g[("counted", 1)], "%")), "differs"))
    if g[("pilot", 3)] and g[("counted", 3)]:
        out.append(result("Muse Glimmer 30B: at the slow place the fix build is faster than the base build.",
                          "Fix build against base build, both copies of each. Layer time: %s. Decode rate: %s." % (
                              iv(g[("pilot", 3)], "us"), iv(g[("counted", 3)], "%")), "differs"))
    if g[("pilot", 4)] and g[("counted", 4)]:
        out.append(result("Muse Glimmer 30B: at the fast place the request costs nothing that the test can measure.",
                          "Fix build against base build. Layer time: %s. Decode rate: %s." % (
                              iv(g[("pilot", 4)], "us"), iv(g[("counted", 4)], "%")), g[("pilot", 4)]["plain"]))
    if g[("pilot", 2)] and g[("counted", 2)]:
        out.append(result("Muse Glimmer 30B: what stays between the two places with the request.",
                          "Fix build, slow place against fast place. Layer time: %s. Decode rate: %s." % (
                              iv(g[("pilot", 2)], "us"), iv(g[("counted", 2)], "%")),
                          g[("pilot", 2)]["plain"] if g[("pilot", 2)]["plain"] == g[("counted", 2)]["plain"] else "%s / %s" % (
                              g[("pilot", 2)]["plain"], g[("counted", 2)]["plain"])))
    if g[("pilot", 5)] and g[("counted", 5)] and g[("pilot", 6)] and g[("counted", 6)]:
        out.append(result("Two copies of one build at the slow place.",
                          "Base build, copy 2 against copy 1. Layer time: %s. Decode rate: %s. Fix build. Layer time: %s. Decode rate: %s." % (
                              iv(g[("pilot", 5)], "us"), iv(g[("counted", 5)], "%"), iv(g[("pilot", 6)], "us"), iv(g[("counted", 6)], "%")), ""))
    if l[1]:
        text = "Base build, slow place (byte 1,280) against fast place (byte 3,072): %s." % iv(l[1], "us")
        for n, name in ((3, "Slow place, fix build against base build"), (4, "Fast place, fix build against base build"),
                        (2, "Fix build, slow place against fast place"), (7, "Place of the nightly package (byte 704), fix build against base build"),
                        (8, "Base build, place of the nightly package against fast place"), (9, "Fix build, place of the nightly package against fast place")):
            if l[n]:
                text += " %s: %s." % (name, iv(l[n], "us"))
        out.append(result("llama-3.1-8b with 32 users: layer time of the fix build and the base build at three places.", text, ""))
    for q in (x or {}).get("queues", []):
        left = {d["kind"]: d for d in q["differences"] if d["against"] == "b@fast"}
        names = (("b@slow", "no request"), ("q@slow", "4 rows ahead"), ("f@slow", "8 rows ahead (the PR)"), ("t@slow", "16 rows ahead"),
                 ("p@slow", "8 rows ahead plus rows 1 to 7 at the start of a visit"), ("s@slow", "8 rows ahead plus the V data"))
        parts = ["%s %+.2f us" % (name, left[k]["mean"]) for k, name in names if k in left]
        if parts:
            out.append(result("Exploring: other forms of the request, Muse Glimmer 30B at the slow place (4 block passes, no rule, no verdict).",
                              "Layer time left of the place loss, against the base build at the fast place: %s." % ", ".join(parts), "", SRC_X, "exploring"))
    return out


SRC_V = "exec/results/kprefetch-pr-20261204/andoria-b1a3/vform-readout.txt"
MARK = "[2026-12-05] "     # every prose item of this script starts with this mark, so that a second run replaces it


def vdiff(v, name, scope):
    for e in (v or {}).get("differences", []):
        if e["name"] == name and e["scope"] == scope:
            return e
    return None


def vtext(e):
    return "%+.2f us (%+.2f to %+.2f us, %d block passes)" % (e["mean"], e["lo"], e["hi"], e["pairs"])


def prose(d, front, t, x, v, pr, window_end, intel, identity):
    """The texts of the fact file that no result item holds: machines, open points, candidate B, one contradiction
    note, the list of missing things and one open question. Every number comes from the read-out files."""
    g = {(m, n): comp(t, "G", m, n) for m in ("pilot", "counted") for n in range(1, 7)}
    l = {n: comp(t, "L", "pilot", n) for n in range(1, 10)}
    pr_text = ("draft PR %s (%s)" % pr) if pr else "the PR (not opened at the write time)"
    front["machines"] = [
        "andoria-b1a3 (run window from 2026-12-04 22:02 UTC to 2026-12-05 %s UTC, between two nightly tests; the nightly engines were stopped with jhan's yes for this task and were not started again)" % (window_end or "?"),
        "sw-dev-01 (builds and unit tests)",
        "delphi-3b35 (%s)" % (intel or "not used: the slot request of 22:37 UTC stands in the slot file, and no release line followed it")]
    front["method"] = ("Base build and fix build of tron main cef015a563, two copies of each. The C library setting puts the score array at a slow and at a fast place. Pilot runs give the layer time "
                       "(limits 2.6 us in cell G and 5.3 us in cell L), counted runs give the decode rate (limit 0.85 % in cell G). Six comparisons in cell G and seven in cell L, paired inside a block pass, "
                       "4 block passes and once 4 more. Exploring builds with other forms of the request ran in the pilot block passes 5 to 12 of cell G.")
    op = []
    if g[("counted", 2)] and g[("counted", 2)]["plain"] == "open":
        op.append("Decode rate of Muse Glimmer 30B, fix build, slow place against fast place: %s. The second look of 4 block passes did not run." % iv(g[("counted", 2)], "%"))
    if g[("counted", 5)] and g[("counted", 5)]["plain"] == "open":
        op.append("Decode rate of two copies of the base build at the slow place: %s. The second look did not run." % iv(g[("counted", 5)], "%"))
    op.append("The decode rate of llama-3.1-8b with the request has no counted run on the AMD machine. Its layer time is measured. The pilot runs record a decode rate for information only.")
    for n, name in ((7, "place of the nightly package, fix build against base build"), (9, "fix build, place of the nightly package against fast place"),
                    (4, "fast place, fix build against base build")):
        if l[n] and l[n]["plain"] == "open":
            op.append("Layer time of llama-3.1-8b, %s: %s.%s" % (
                name, iv(l[n], "us"), " The second look of 4 block passes did not run." if l[n]["pairs"] == 4 else ""))
    if l[2] and l[2]["plain"] != "same":
        op.append("llama-3.1-8b keeps a rest at the slow place with the request: %s. The rule for a confirmed fix asks for the verdict same in this comparison, so it is not met for this model." % iv(l[2], "us"))
    e1, e2 = vdiff(v, "E1", "new block passes"), vdiff(v, "E2", "new block passes")
    if e1 and e2:
        op.append("Exploring: the form of the request that also asks for the V data of the page. Against the form of the PR at the slow place: %s. Against the base build at the fast place: %s. "
                  "No test by the rule, no counted run, no llama-3.1-8b run and no Intel run exist for it." % (vtext(e1), vtext(e2)))
    if not intel:
        op.append("The fix build of this work on the Intel CPU (delphi-3b35): not run. The stored Intel runs of 2026-12-03/04 hold the same kernel code for Muse Glimmer 30B.")
    if not identity:
        op.append("Token identity of the fix build against the base build: not measured.")
    pf = os.environ.get("INTEL_FRESH_FILE", os.path.join(HERE, "data", "intel-fresh.json"))
    fresh = json.load(open(pf)) if (intel and os.path.exists(pf)) else None
    gains = [c for c in (fresh or {}).get("cases", []) if c["lo"] > 1.0]       # a clear gain: the whole interval above +1 %
    for c in gains:
        op.append("Intel CPU, %s with AMX %s: the fix build decodes %.2f %% faster than the base build (%+.2f to %+.2f %%, %.2f against %.2f tokens per second per user). "
                  "What the request changes for the reads of this case is not measured." % (c["model"], c["amx"], c["diff"], c["lo"], c["hi"], c["fix_mean"], c["base_mean"]))
    op.append("The test does not answer why only the AMD CPU shows the loss.")
    front["open"] = op
    front["waits_for_jhan"] = ["The label Run CI, the manual run of the legacy CI workflow and the step to ready for review of %s." % pr_text,
                               "Whether draft PR 5666 stays open beside the new PR.",
                               "Whether the request stays in the kernel of llama-3.1-8b: it is faster at the two slow places of the test and slower at the fast place.",
                               "A run window for the follow-up tests: the second look of the decode-rate comparisons, counted runs of llama-3.1-8b, and a test by the rule of the form with the V data."]
    if gains:
        front["waits_for_jhan"].append("Whether the gain on the Intel CPU with AMX off (%s) gets a follow-up: cache-miss counters of the K-row reads, base build against fix build." % ", ".join(c["model"] for c in gains))
    if pr:
        front["pages"] = front.get("pages", [])
    # Candidate B.
    b = [c for c in d["candidate_fixes"] if c["name"].startswith("B.")][0]
    b["state"] = ("Open %s: commit dc44a3823f on tron main cef015a563, label Skip benchmarks. Measured on andoria-b1a3 on 2026-12-04/05 (entry of this work). "
                  "The label Run CI, the legacy CI run and the step to ready for review wait for jhan." % pr_text)
    new_for, new_against = [], []
    if g[("pilot", 3)] and g[("counted", 3)]:
        new_for.append({"text": MARK + "Fix build of tron main against its base build, Muse Glimmer 30B in the nightly cell at the slow place: layer time %s, decode rate %s." % (
            iv(g[("pilot", 3)], "us"), iv(g[("counted", 3)], "%")), "source": SRC})
    if g[("pilot", 4)] and g[("counted", 4)]:
        new_for.append({"text": MARK + "No cost at the fast place: layer time %s, decode rate %s." % (iv(g[("pilot", 4)], "us"), iv(g[("counted", 4)], "%")), "source": SRC})
    for n, name in ((3, "llama-3.1-8b, slow place, fix build against base build"), (7, "llama-3.1-8b, place of the nightly package, fix build against base build"),
                    (4, "llama-3.1-8b, fast place, fix build against base build")):
        if l[n]:
            item = {"text": MARK + "%s: layer time %s." % (name, iv(l[n], "us")), "source": SRC}
            faster = l[n]["hi"] < 0
            slower = l[n]["lo"] > 0
            (new_for if (faster or (n == 4 and not slower)) else new_against).append(item)
    if fresh:
        cs = sorted(fresh["cases"], key=lambda c: (c["cell"], c["amx"] != "on"))
        noloss = [c for c in cs if c["word"] == "no loss"]
        same = [i for i in fresh["identity"] if i["fix"].startswith("identical, ") and i["repeat"].startswith("identical, ")]
        new_for.append({"text": MARK + "Intel CPU (delphi-3b35, runtron), fix build against base build: no loss of the nightly size in decode rate in %d of %d cases (%s). The same tokens in %d of %d cases." % (
            len(noloss), len(cs), ", ".join("%s AMX %s %+.2f %%" % (c["model"], c["amx"], c["diff"]) for c in cs), len(same), len(fresh["identity"])), "source": SRC_I})
    if g[("pilot", 2)]:
        new_against.append({"text": MARK + "A rest stays at the slow place: fix build, slow against fast place, layer time %s. Decode rate %s." % (
            iv(g[("pilot", 2)], "us"), iv(g[("counted", 2)], "%") if g[("counted", 2)] else "not measured"), "source": SRC})
    if l[2]:
        new_against.append({"text": MARK + "llama-3.1-8b, fix build, slow place against fast place: layer time %s." % iv(l[2], "us"), "source": SRC})
    if e1:
        new_against.append({"text": MARK + "Exploring: a form that also asks for the V data of the page needs less time at the slow place than the form of the PR: %s." % vtext(e1), "source": SRC_V})
    b["evidence_for"] = new_for + [e for e in b["evidence_for"] if not e["text"].startswith(MARK)]
    # One older item is about a sentence of the tested patch that the code text of the PR no longer holds.
    gone = "The comment in the patch says that with the request the time of the loop does not depend on the place."
    b["evidence_against"] = [e for e in b["evidence_against"] if not e["text"].startswith(MARK) and not e["text"].startswith(gone)] + new_against
    # The contradiction on the comment text of the patch.
    for c in d["contradictions"]:
        if c.get("a_source", "").startswith("exec/kprefetch-pr-20261204/k-row-prefetch.patch"):
            c["note"] = ("The code text of the PR says 'The request removes most of that dependence', so the sentence of the tested patch is gone. "
                         "The runs of this work measured the fix build itself: %s" % (
                             ("llama-3.1-8b, fix build, slow place against fast place: %s." % iv(l[2], "us")) if l[2] else "the llama-3.1-8b runs are not complete."))
    # Missing things.
    nf = []
    for n in d["not_found"]:
        if n.startswith("A check that a prefetch build generates the same tokens"):
            if identity:
                continue                      # measured: the entry of this work holds it as a result item
        elif n.startswith("llama-3.1-8b with a prefetch build on the Intel CPU"):
            if intel:
                continue                      # measured: the entry of this work holds it as a result item
            n = "llama-3.1-8b with a prefetch build on the Intel CPU. Queue fq did not run it, and the Intel check of this work did not run."
        elif n.startswith("Measured results of tonight's queues on andoria-b1a3") or n.startswith(MARK):
            continue
        nf.append(n)
    nf.append(MARK + "Counted runs (no timers) of llama-3.1-8b with the request on an AMD machine.")
    nf.append(MARK + "A second look of the decode-rate comparisons 2 and 5 of Muse Glimmer 30B. The run window ended before it.")
    nf.append(MARK + "A test by the rule of the form of the request that also asks for the V data.")
    d["not_found"] = nf
    for q in d["open_questions"]:
        if q["text"].startswith("Does the prefetch fix give back the decode rate of the nightly test"):
            q["text"] = ("Does the prefetch fix give back the decode rate of the nightly test on the AMD machine, for both models? Muse Glimmer 30B, measured on 2026-12-04/05 with builds of 2 models: "
                         "at the slow place the fix build is %s faster in decode rate, and the place costs the base build %s. llama-3.1-8b: the decode rate is not measured. "
                         "The nightly test with the package of all models is the last check." % (
                             mag_text(g[("counted", 3)], "%"), mag_text(g[("counted", 1)], "%")))
            q["source"] = SRC
    QGAIN = "Why does the fix build decode faster on the Intel CPU with AMX off"
    d["open_questions"] = [q for q in d["open_questions"] if not q["text"].startswith(QGAIN)]
    for c in gains:
        d["open_questions"].append({"text": QGAIN + " (%s: %+.2f %%, %.2f against %.2f tokens per second per user)? Not measured. Hypothesis: without the request many reads of the K rows miss the cache "
                                    "of this CPU in that case. Test: cache-miss counters of the K-row reads, base build against fix build." % (c["model"], c["diff"], c["fix_mean"], c["base_mean"]),
                                    "source": SRC_I})
    d["notes"] = [n for n in d["notes"] if not n.startswith(MARK)] + [
        MARK + "The entry of the work of 2026-12-04/05 (id kprefetch-pr), candidate B, one contradiction note, the list of missing things and one open question were brought up to date at the end of that work, from its read-out files."]


def mag_text(c, unit):
    return "%.2f %s" % (abs(c["mean"]), unit) if c else "?"


def main():
    argv = sys.argv[1:]
    check = "--check" in argv
    pr = (argv[argv.index("--pr") + 1], argv[argv.index("--pr") + 2]) if "--pr" in argv else None
    window_end = argv[argv.index("--window-end") + 1] if "--window-end" in argv else None
    intel = argv[argv.index("--intel") + 1] if "--intel" in argv else None
    identity = argv[argv.index("--identity") + 1] if "--identity" in argv else None
    d = json.load(open(FRONTS))
    t, x, v = load("tonight.json"), load("explore-readout.json"), load("vform-readout.json")
    front = [f for f in d["fronts"] if f["id"] == "kprefetch-pr"][0]
    new = measured_results(t, x)
    new.append(result("The code text of the PR compiles to the code of the tested fix build.",
                      "Build n (final text) against build k (tested text): the sections .text (36,529,616 bytes), .rodata (4,207,367 bytes) and .data (31,256 bytes) of rinzler "
                      "are equal byte for byte. Both kernels hold 4 prefetcht0 instructions.", "equal",
                      "exec/results/kprefetch-pr-20261204/build/sections-k-n.txt", "desk check"))
    new.append(result("The unit tests pass at the code text of the PR.",
                      "t_llama_unit: 265,808 assertions in 83 test cases, with the default environment and with TRON_AMX_DISABLE=1. t_amx_dispatch_dtype: 30,747 assertions in 1 case. "
                      "t_amx_numerics: 3 of 5 cases passed, and 2 were skipped because the build host has no AMX.", "ok",
                      "exec/results/kprefetch-pr-20261204/build/n-unit-test.txt"))
    new += intel_results()
    if check:
        for r in new:
            print("-", r["claim"], "|", r["numbers"], "|", r["verdict_word"])
        return
    # Results: drop the stale item and earlier items of this script, then add the new ones.
    mine = {SRC, SRC_X, SRC_I, SRC_U, "exec/results/kprefetch-pr-20261204/build/sections-k-n.txt", "exec/results/kprefetch-pr-20261204/build/n-unit-test.txt"}
    front["results"] = [r for r in front["results"] if r["source"] not in mine and "no measured result existed" not in r["claim"]] + new
    front["title"] = "2026-12-04/05: test of the K-row prefetch fix on a build of tron main, and its PR"
    front["last_day"] = DAY
    front["active_days"] = ["2026-12-04", "2026-12-05"]
    if pr:
        front["prs"] = ["PR %s (open draft: prefetch request for the K rows in the dot-product loop) %s" % pr]
    prose(d, front, t, x, v, pr, window_end, intel, identity)
    json.dump(d, open(FRONTS, "w"), indent=1, ensure_ascii=False)
    print("fronts.json: %d result items in the entry kprefetch-pr, %d in all" % (len(front["results"]), sum(len(f["results"]) for f in d["fronts"])))


if __name__ == "__main__":
    main()

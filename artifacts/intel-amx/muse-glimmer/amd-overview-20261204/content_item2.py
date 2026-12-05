#!/usr/bin/env python3
"""amd-overview-20261204: texts of prompt item 2 of the result page (content.py imports this module).

The numbers of the test of 2026-12-04 are not typed by hand. The functions below read them from the read-out files
that exec/kprefetch-pr-20261204/readout.py and explore-readout.py wrote (copies in data/).
"""
import datetime
import html
import json
import os

import svgkit as K   # same folder: build_page.py puts it on the module path

esc = html.escape
HERE = os.path.dirname(os.path.abspath(__file__))

def result_count():
    """Number of result items in the fact file, counted at build time."""
    d = json.load(open(os.path.join(HERE, "data", "fronts.json")))
    return sum(len(f["results"]) for f in d["fronts"])


# Reference list of the hand-written texts: (key, text). The source files of the work fronts follow behind them.
REF_ITEMS = [
    ("fronts", "<code>muse-glimmer/amd-overview-20261204/data/fronts.json</code>: the facts of all work fronts, collected on 2026-12-04 from the records of the sessions. "
               "Each fact names its source file and line. A sample of 10 of the 111 results of that day was compared with the source lines: 10 of 10 agree. "
               "On 2026-12-05 the script <code>update_fronts.py</code> rewrote the entry of the work of 2026-12-04/05 from the read-out files. The script <code>update_followup_front.py</code> added the 5 final results "
               "of the follow-up work on the Intel machine, which ended after the read time (copied from the note of that session). The file holds %d results now. The source files follow below." % result_count()),
    ("nightly", "<code>muse-glimmer/amd-overview-20261204/data/nightly_table.json</code>: the nightly sessions of both CI machines, read from the Talos service on 2026-12-04 (script <code>nightly_table.py</code>)."),
    ("record", "<code>exec/kprefetch-pr-20261204/README.md</code>: the record of the work of 2026-12-04 (design and rule written before the runs, every step with its clock time)."),
    ("patch", "<code>exec/kprefetch-pr-20261204/k-row-prefetch-final.patch</code>: the code change of the PR. <code>k-row-prefetch.patch</code> beside it is the text of the tested fix build. "
              "<code>k-row-prefetch-upper.patch</code> is an earlier wording of the PR text (build h)."),
    ("builds", "<code>exec/results/kprefetch-pr-20261204/build/</code>: one record per build (<code>build-&lt;tag&gt;.txt</code>), the comparisons of the compiled kernels (<code>kernel-pair-*.txt</code>), "
               "the count of prefetch instructions (<code>prefetch-count.txt</code>, <code>prefetch-count-variants.txt</code>) and the section hashes of the tested build and the build of the final text (<code>sections-k-n.txt</code>)."),
    ("unit", "<code>exec/results/kprefetch-pr-20261204/build/k-unit-test.txt</code>: the unit tests of the fix build."),
    ("readout", "<code>exec/results/kprefetch-pr-20261204/andoria-b1a3/readout-*.txt</code> and <code>.json</code>: the read-outs of the queues by the rule (script <code>exec/kprefetch-pr-20261204/readout.py</code>). "
                "The run files are in <code>exec/results/amd-mech-20261130/andoria-b1a3/l2/</code>, passes 80001 to 85999."),
    ("explore", "<code>exec/results/kprefetch-pr-20261204/andoria-b1a3/explore-readout-kq4.txt</code> and <code>.json</code>: the read-out of the exploring builds (script <code>explore-readout.py</code>)."),
    ("positions", "<code>exec/results/kprefetch-pr-20261204/andoria-b1a3/positions-G.txt</code> and <code>positions-L.txt</code>: the measured place of <code>s_pages</code> per build and setting (stack pointer samples, script <code>sp-place.py</code>)."),
    ("load", "<code>exec/results/kprefetch-pr-20261204/andoria-b1a3/load-summary.txt</code>: the machine load before and after every run (script <code>load-summary.py</code>), "
             "and the state of the machine before and after the run window (<code>exec/results/kprefetch-pr-20261204/andoria-b1a3-state-*.txt</code>)."),
    ("intelq", "<code>exec/intel-amd-followup-20261203/intel-queue.md</code>: the Intel runs of 2026-12-03/04 with the draft of the request (queue fq on delphi-3b35), lines 206 to 262."),
    ("handoff", "<code>muse-glimmer/status/12-1-handoff.md</code>, section 4: the draft of the prefetch fix of 2026-12-02 with its list \"missing before this can be a PR\"."),
    ("tron", "tron main at commit <code>cef015a563</code>: <code>h/tron/models/self_attention.hpp</code> (function <code>apply_page_tok</code>) and <code>h/tron/models/kv_cache.hpp</code> (struct <code>kv_block</code>)."),
    ("intelman", "Intel 64 and IA-32 Architectures Optimization Reference Manual, Volume 1, document 248966-051 (October 2026), sections 9.3.1 \"Software Data Prefetch\" and 9.3.3 \"Prefetch and Load Instructions\". "
                 "Local copy: <code>~/workspace/ai-runs/intel-prefetch-docs-20261202/</code>."),
    ("vform", "<code>exec/results/kprefetch-pr-20261204/andoria-b1a3/kq5-vform-not-run.spec</code>: the run list of the check of the form with the V data at both places. "
              "The check did not run in this window (record, row of 2026-12-05 01:19). Its read-out script is <code>exec/kprefetch-pr-20261204/vform-readout.py</code>."),
    ("amdman", "AMD64 Architecture Programmer's Manual, Volume 1: Application Programming, publication 24592, revision 3.25 (May 2026), section 3.9.6.1 \"Cache Prefetching\". "
               "Local copy: <code>~/workspace/ai-runs/amd-mech-20261130-docs/apm/</code>."),
    ("pilottps", "<code>exec/results/kprefetch-pr-20261204/andoria-b1a3/pilot-tps-L.txt</code> and <code>.json</code>: the decode rates that the llama-3.1-8b pilot runs record "
                 "(script <code>exec/kprefetch-pr-20261204/pilot-tps.py</code>). They are for information and carry no verdict."),
    ("choice", "<code>exec/results/kprefetch-pr-20261204/andoria-b1a3/last-queue-choice.txt</code>: the first look of the llama-3.1-8b comparison at the fast place and the choice of the last queue "
               "(script <code>exec/kprefetch-pr-20261204/last-queue-choice.py</code>, rule in the record, row of 2026-12-05 00:59)."),
    ("intelfresh", "<code>exec/results/kprefetch-pr-20261204/delphi-3b35/</code>: the Intel check of 2026-12-05 with the builds of this work. Read-outs <code>readout-intel-amxon.txt</code> and "
                   "<code>readout-intel-amxoff.txt</code> (script <code>exec/amd-fix-20261128/rt-pairs.py</code>), token files and <code>identity-amxon.txt</code>, <code>identity-amxoff.txt</code>, "
                   "one load snapshot per run in <code>load/</code>, and the facts file <code>intel-fresh.json</code> (script <code>exec/kprefetch-pr-20261204/intel-texts.py</code>). "
                   "Unit tests on this machine: <code>n-unit-test-intel.txt</code> (script <code>exec/kprefetch-pr-20261204/unit-tests-3b35.sh</code>). "
                   "Rule and plan: the record, row of 2026-12-05 03:04. The use of the machine: the slot file <code>exec/results/intel-amd-followup-20261203/delphi-3b35/icap-slot.txt</code>, "
                   "lines of 03:02:25 UTC (release by the other session), 03:04:05 UTC (taken) and 04:26:11 UTC (release by this session)."),
    ("amxoffab", "<code>exec/pr5022-amxoff-ab-20261126/README.md</code>, lines 76 to 82: decode rates of 2026-11-27 on delphi-3b35 with AMX off, four builds around PR 5022, mean of 4 runs each. "
                 "Muse Glimmer 30B with 8 users at prompt 1024: 51.76 to 51.89 tokens/s per user. llama-3.1-8b with 32 users at prompt 4096 and CPU attention: 13.53 to 13.63 tokens/s per user."),
]
REFS = [t for _, t in REF_ITEMS]


def r(key):
    n = [k for k, _ in REF_ITEMS].index(key) + 1
    return '<a href="#ref%d">[Ref%d]</a>' % (n, n)


def load(name):
    p = os.path.join(HERE, "data", name)
    return json.load(open(p)) if os.path.exists(p) else None


def group(t, cell, measure):
    for g in (t or {}).get("groups", []):
        if g["cell"] == cell and g["measure"] == measure:
            return g
    return None


def comp(t, cell, measure, no):
    """Comparison <no> of one cell and measure, or None when its runs are not complete."""
    g = group(t, cell, measure)
    for c in (g or {}).get("comparisons", []):
        if c["no"] == no and c.get("pairs"):
            return c
    return None


def iv(c, unit, digits=2):
    """'+1.32 us (-0.21 to +2.85)' of one comparison."""
    f = "%+." + str(digits) + "f"
    return (f + " %s (" + f + " to " + f + ")") % (c["mean"], unit, c["lo"], c["hi"])


def mag(c, unit, digits=2):
    """'5.12 us (3.60 to 6.65)': the size of a difference whose whole interval lies on one side of zero."""
    if c["lo"] * c["hi"] <= 0:
        return iv(c, unit, digits)
    lo, hi = sorted((abs(c["lo"]), abs(c["hi"])))
    f = "%." + str(digits) + "f"
    return (f + " %s (" + f + " to " + f + ")") % (abs(c["mean"]), unit, lo, hi)


CODE_INTRO = """<p>The change has 18 new lines in one file, <code>h/tron/models/self_attention.hpp</code>: one include line, and 17 lines in the dot-product loop of the function <code>apply_page_tok</code> (10 comment lines and 7 code lines) %s. The view shows these lines with the code around them. The lines on green are new.</p>""" % r("patch")

CODE_AFTER = """<ul>
<li>The loop visits the key tokens of one KV page. <code>keys[i]</code> is the K row of token i.</li>
<li>The new lines compute the address of the K row that lies 8 rows after the current one. They ask the CPU for the 4 cache lines of that row.</li>
<li>The compiler turns the inner loop into 4 <code>prefetcht0</code> instructions per key token, with no branch. The kernels of both models hold exactly these 4 instructions %s.</li>
<li>For the last 8 rows of a page the address lies behind the K rows. The memory there is the V data of the same kv_block %s. So the address never leaves the memory of the kv_block.</li>
<li>A prefetch instruction does not change what a program computes. The Intel text says that it "does not affect the functional behavior of the program", and that it causes no exception without the LOCK prefix %s. The AMD text says: "If the operand specifies an invalid memory address, no exception occurs, and the instruction has no effect" %s.</li>
<li>The text of the PR differs from the text of the tested fix build in three points: the name of one constant, the wording of the comment, and one pair of braces around the new lines, which the PR text does not have. The compiled code is the same: the sections .text, .rodata and .data of the two rinzler builds are equal byte for byte, and both kernels still hold the 4 prefetch instructions %s.</li>
</ul>""" % (r("builds"), r("tron"), r("intelman"), r("amdman"), r("builds"))


# ---------------------------------------------------------------------------------------------------------------
# The test of 2026-12-04: design text (static), and texts with numbers from the read-outs.
def tonight_intro(load_lines):
    return """<p>The test asks three questions on the machine of the nightly tests. Does the request remove the loss at a slow place? Does it cost time at a fast place? Does it help llama-3.1-8b too?</p>
<ul>
<li><b>Machine.</b> andoria-b1a3, between two nightly tests. The engines of the nightly test were stopped for the test, with jhan's yes for this task, and they were not started again %(record)s.</li>
<li><b>Builds.</b> The base build and the fix build, and one more copy of each. The copies measure how much two copies of one build differ.</li>
<li><b>Place.</b> The setting chooses the place of <code>s_pages</code>, with no change of the build. Stack pointer samples of every build and setting confirmed the place before the measured runs %(positions)s.</li>
<li><b>Block passes.</b> Every kind of run once per block pass, in an order drawn at random from a fixed seed. A comparison pairs two runs of the same block pass.</li>
<li><b>Two measures.</b> A pilot run gives the layer time. A counted run gives the decode rate as the nightly test reads it.</li>
<li><b>Rule, fixed before the first run.</b> It is the rule of the earlier root-cause work. The limits for Muse Glimmer 30B are 2.6 us of layer time and 0.85 %% of decode rate (half of the nightly loss, which was 1.7 %% when the rule was written). The limits for llama-3.1-8b are 5.3 us and 0.55 %%. The verdict comes from the 97.5 %% interval of the paired differences: "differs" when the whole interval lies outside the limit, "same" when it lies inside, "open" otherwise. A comparison that is open after 4 block passes gets 4 more block passes, once %(record)s.</li>
<li><b>Noise check.</b> Each pilot queue holds 3 reference runs of a nightly package. When they differ by more than the limit, the layer-time verdicts of the queue are not used.</li>
<li><b>Machine load.</b> %(load)s %(loadref)s</li>
</ul>""" % {"record": r("record"), "positions": r("positions"), "load": load_lines, "loadref": r("load")}


# ---------------------------------------------------------------------------------------------------------------
# Intel: the stored runs of 2026-12-03/04 with the draft of the request (queue fq, record intel-queue.md).
INTEL_STORED_ROWS = [
    # case, layer time fix, base, difference text, decode rate fix, base, difference text, verdict of the decode rate
    ("4 users, AMX on", "226.13", "226.38", "-0.114 % (-0.757 to +0.530)", "79.370", "79.376", "-0.005 % (-0.784 to +0.774)", "no loss"),
    ("4 users, AMX off", "252.26", "253.22", "-0.379 % (-0.748 to -0.010)", "73.174", "72.980", "+0.267 % (-0.168 to +0.703)", "no loss"),
    ("16 users, AMX on", "518.86", "518.88", "-0.002 % (-0.375 to +0.370)", "34.883", "35.065", "-0.513 % (-1.270 to +0.243)", "open"),
    ("16 users, AMX off", "656.92", "667.06", "-1.519 % (-1.727 to -1.311)", "29.446", "29.142", "+1.044 % (+0.654 to +1.435)", "no loss"),
]


def intel_stored_html(table):
    """The stored Intel results as a table. Verdict words of that record: "no loss" = the whole interval lies above the limit of that work."""
    def mark(v):
        return '<span class="chip %s">%s</span>' % ("open" if v == "open" else "same", esc(v))
    rows = [[esc(a), b, c, esc(d), mark("no loss"), e, f, esc(g), mark(h)] for a, b, c, d, e, f, g, h in INTEL_STORED_ROWS]
    return table(["Case (Muse Glimmer 30B, delphi-3b35)", "Layer time, fix (us)", "Base (us)", "Difference, 97.5 % interval", "Verdict",
                  "Decode rate, fix (tokens/s per user)", "Base", "Difference, 97.5 % interval", "Verdict"], rows, num_cols=(1, 2, 3, 5, 6, 7))


# ---------------------------------------------------------------------------------------------------------------
# The list "missing before this can be a PR" of the handoff of 2026-12-02, with the state of 2026-12-04.
def handoff_points_html(table, state):
    """state: dict point number -> (chip class, chip word, text). Points whose state does not depend on tonight's runs are fixed here."""
    fixed = {
        2: ("same", "done", "The base build is tron main <code>cef015a563</code> without the change. Its kernels are compared with the kernels of the fix build %s." % r("builds")),
        7: ("open", "jhan's choice", "The request does not depend on the place of any array. So it can replace the placement of draft PR 5666, or stand beside it. The new PR names this as an open item."),
        8: ("same", "kept simple", "This is still the first prefetch instruction in <code>h/</code> and <code>src/</code> of tron main. The PR keeps it local to the loop: one use does not need a shared helper."),
        9: ("same", "done", "The comment has new words. It states what is measured, and it says where the address of the last rows lies."),
        10: ("same", "done", "The address is an integer sum now, so no pointer arithmetic leaves the K array. The compiled kernels did not change by this %s." % r("builds")),
    }
    names = {1: "Why the change is needed on one CPU only", 2: "A base build without the change", 3: "Intel CPU: test with AMX on and with AMX off",
             4: "Decode rate on the AMD CPU, for both models", 5: "llama-3.1-8b: the rest of the loss, and the cost at the fast place",
             6: "A second AMD machine", 7: "Relation to PR 5666", 8: "First prefetch instruction in tron: a shared helper?",
             9: "The comment of the draft", 10: "The address arithmetic of the draft"}
    rows = []
    for n in range(1, 11):
        cls, word, text = state.get(n) or fixed[n]
        rows.append([str(n), esc(names[n]), '<span class="chip %s">%s</span>' % (cls, esc(word)), text])
    return table(["No.", "Missing point of the handoff", "State", '<span style="display:inline-block;min-width:420px">What holds on 2026-12-05</span>'], rows)


# ---------------------------------------------------------------------------------------------------------------
# Texts with numbers from the read-outs.
def share(part, whole):
    return "%.0f %%" % (100.0 * abs(part) / abs(whole))


def removed(f, tag, word, lo_ok, hi_ok):
    """How much of the cost of the slow place the request removes, counted in two ways: comparison 3 over
    comparison 1, and 1 - comparison 2 over comparison 1. The word (for example "three quarters") is written by
    hand, so the call fails when the two numbers leave the range that the word covers."""
    c1, c2, c3 = f[tag + "1"], f[tag + "2"], f[tag + "3"]
    a = 100.0 * abs(c3["mean"]) / abs(c1["mean"])
    b = 100.0 * (1.0 - abs(c2["mean"]) / abs(c1["mean"]))
    lo, hi = sorted((a, b))
    assert lo_ok <= lo and hi <= hi_ok, (tag, lo, hi)
    return "about %s (%.0f to %.0f %%, by two ways of counting)" % (word, lo, hi)


def removed_layer(f):
    return removed(f, "gp", "three quarters", 70.0, 80.0)


def removed_rate(f):
    return removed(f, "gc", "four fifths", 76.0, 86.0)


def passes_word(c):
    return "%d block passes" % c["pairs"]


def verdict_word(c):
    """The verdict of one comparison in words that fit behind a number."""
    v = c["plain"]
    if v.startswith("differs"):
        return "verdict \"differs\""
    return "verdict \"%s\"" % v


def facts(t):
    """All numbers of the test that the hand-written texts use, by name."""
    f = {}
    for cell, measure, unit, tag in (("G", "pilot", "us", "gp"), ("G", "counted", "%", "gc"), ("L", "pilot", "us", "lp"), ("L", "counted", "%", "lc")):
        for no in range(1, 10):
            c = comp(t, cell, measure, no)
            if c:
                f["%s%d" % (tag, no)] = c
                f["%s%d_iv" % (tag, no)] = iv(c, unit)
                f["%s%d_v" % (tag, no)] = verdict_word(c)
    return f


def ref_runs_text(t):
    """One sentence per pilot queue on its reference runs (noise check)."""
    out = []
    for g in (t or {}).get("groups", []):
        if g["measure"] != "pilot":
            continue
        for arm, ref in sorted(g["refs"].items()):
            for q, rq in sorted((ref.get("by_queue") or {"": ref}).items()):
                if rq.get("values"):
                    out.append("queue %s, nightly package %s: %s us, span %.2f us (limit %s us)%s" % (
                        q or "?", arm, ", ".join("%.2f" % v for v in rq["values"]), rq["span"] or 0.0, g["limit"],
                        ", NOISY" if rq["noisy"] else ""))
    return out


LLAMA_TPS = load("pilot-tps-L.json")   # decode rates of the llama-3.1-8b pilot runs (pilot-tps.py), or None


def kind_mean(t, cell, measure, kind):
    """Mean of one kind of run (for example b@fast) in one group of the read-out, or None."""
    for g in (t or {}).get("groups", []):
        if g["cell"] == cell and g["measure"] == measure and kind in g["kinds"]:
            return g["kinds"][kind]["mean"]
    return None


def tps_line(tps, no):
    """Decode rate of the pilot runs for one comparison: 'mean % (lo to hi), n block passes', or None."""
    for d in (tps or {}).get("differences", []):
        if d["no"] == no and d.get("pairs"):
            return "%+.2f %% (%+.2f to %+.2f, %d block passes)" % (d["mean"], d["lo"], d["hi"], d["pairs"])
    return None


def llama_after(t, f):
    """The reading of the llama-3.1-8b runs (cell L, layer time). Every number comes from the read-out files."""
    base_fast = kind_mean(t, "L", "pilot", "b@fast")
    pc = lambda c: "%.1f %%" % (100.0 * abs(c["mean"]) / base_fast)
    o = ["<h4>What the test shows for llama-3.1-8b</h4>",
         "<p>Three places of the score array in this kernel: the slow place (byte 1,280, the slowest place of the earlier work), the fast place (byte 3,072), "
         "and the place of the nightly package (byte 704). The last one is derived from the size of the thread-local data of the package, and a position run confirmed it for our builds %s. "
         "The layer time of the base build at the fast place is %.2f us.</p><ul>" % (r("positions"), base_fast)]
    o.append("<li><b>The places cost the base build more than in the Muse Glimmer kernel.</b> Slow place against fast place: layer time %s (%s of the layer time), %s.%s</li>" % (
        f["lp1_iv"], pc(f["lp1"]), f["lp1_v"],
        (" Place of the nightly package against fast place: %s (%s), %s." % (f["lp8_iv"], pc(f["lp8"]), f["lp8_v"])) if "lp8" in f else ""))
    if "lp3" in f:
        share = 100.0 * abs(f["lp3"]["mean"]) / f["lp1"]["mean"]
        o.append("<li><b>The request removes about %s of the cost of the slow place.</b> Slow place, fix build against base build: %s, %s. That is %.0f %% of the %.2f us that the place costs the base build.</li>" % (
            "two thirds" if 60 <= share <= 72 else "%.0f %%" % share, f["lp3_iv"], f["lp3_v"], share, f["lp1"]["mean"]))
    if "lp7" in f:
        o.append("<li><b>At the place of the nightly package the fix build is faster too.</b> Fix build against base build: %s, %s. %s</li>" % (
            f["lp7_iv"], f["lp7_v"],
            "The interval contains the limit of 5.3 us, so the rule says open. It does not contain zero. The 4 further block passes of this comparison did not run in this window." if f["lp7"]["plain"] == "open" else ""))
    if "lp2" in f:
        o.append("<li><b>The request is no full remedy for this kernel.</b> Fix build, slow place against fast place: %s, %s. So a rest of %s of the layer time stays at the slow place, and it is larger than the limit of 5.3 us.%s "
                 "The rule for a confirmed fix asks for the verdict same in this comparison. For llama-3.1-8b this condition is not met.</li>" % (
                     f["lp2_iv"], f["lp2_v"], pc(f["lp2"]),
                     (" At the place of the nightly package the rest is %s, %s." % (f["lp9_iv"], f["lp9_v"])) if "lp9" in f else ""))
    if "lp4" in f:
        c4 = f["lp4"]
        zero = "The interval does not contain zero" if not (c4["lo"] <= 0.0 <= c4["hi"]) else "The interval contains zero"
        first = ""
        if c4.get("first_look"):
            fl = c4["first_look"]
            first = " The first look of 4 block passes was open (%+.2f us, %+.2f to %+.2f), so the comparison got 4 more block passes by the rule." % (fl["mean"], fl["lo"], fl["hi"])
        o.append("<li><b>At the fast place the request costs time in this kernel.</b> Fix build against base build: %s after %d block passes, %s. That is %s of the layer time. %s.%s</li>" % (
            f["lp4_iv"], c4["pairs"], f["lp4_v"], pc(c4), zero, first))
        o.append("<li><b>Hypothesis for that cost (not shown).</b> The request adds 4 instructions per K row. The kernel of llama-3.1-8b does a quarter of the work per K row "
                 "(4 query heads per KV head, against 16 in the Muse Glimmer kernel), so the same 4 instructions are a larger share of its loop. A count of the instructions per layer in both builds would confirm or reject it.</li>")
    tps = LLAMA_TPS
    if tps and tps_line(tps, 4):
        o.append("<li><b>Decode rate, for information only.</b> No counted run (4 rounds, no timers) exists for this model, so the rule gives no verdict on its decode rate. "
                 "The pilot runs (1 round, timers on) record a decode rate too %s. Fix build against base build: slow place %s, place of the nightly package %s, fast place %s. "
                 "Base build, slow place against fast place: %s.</li>" % (r("pilottps"), tps_line(tps, 3), tps_line(tps, 7), tps_line(tps, 4), tps_line(tps, 1)))
    else:
        o.append("<li>Only the layer time is measured for this model. The decode rate of llama-3.1-8b with the request is not measured on the AMD machine.</li>")
    o.append("</ul>")
    return "\n".join(o)


def tonight_after(t, counted_second_look_ran):
    """The reading of the test, with every number from the read-out."""
    f = facts(t)
    if "gp1" not in f or "gc1" not in f:
        return '<p class="warn">The read-out is not complete.</p>'
    o = ["<h4>What the test shows for Muse Glimmer 30B</h4><ul>"]
    o.append("<li><b>The slow place costs the base build time, as the nightly test shows it.</b> Base build, slow place against fast place: layer time %s, %s. Decode rate %s, %s. "
             "The nightly test lost 1.81 %% of decode rate with PR 5022 %s.</li>" % (f["gp1_iv"], f["gp1_v"], f["gc1_iv"], f["gc1_v"], r("nightly")))
    o.append("<li><b>The request removes most of that cost.</b> At the slow place, fix build against base build: layer time %s, %s. Decode rate %s, %s. "
             "That is %s of the cost of the place in layer time, and %s in decode rate.</li>" % (
                 f["gp3_iv"], f["gp3_v"], f["gc3_iv"], f["gc3_v"], removed_layer(f), removed_rate(f)))
    o.append("<li><b>The request costs nothing measurable at the fast place.</b> Fix build against base build: layer time %s, %s. Decode rate %s, %s.</li>" % (
        f["gp4_iv"], f["gp4_v"], f["gc4_iv"], f["gc4_v"]))
    # The rest at the slow place (comparison 2).
    p2, c2 = f["gp2"], f["gc2"]
    rest = "<li><b>A rest at the slow place.</b> Fix build, slow place against fast place: layer time %s after %d block passes, %s." % (f["gp2_iv"], p2["pairs"], f["gp2_v"])
    if p2.get("first_look"):
        fl = p2["first_look"]
        rest += " The first look of 4 block passes was open (%+.2f us, %+.2f to %+.2f), so the comparison got 4 more block passes by the rule." % (fl["mean"], fl["lo"], fl["hi"])
    rest += " Decode rate: %s after %d block passes, %s." % (f["gc2_iv"], c2["pairs"], f["gc2_v"])
    if c2["plain"] == "open" and not counted_second_look_ran:
        rest += " By the rule this comparison gets 4 more block passes. They did not fit into the run window, so it stays open."
    o.append(rest + "</li>")
    o.append("<li><b>Two copies of one build.</b> Copy 2 against copy 1 at the slow place. Base build: layer time %s (%s), decode rate %s (%s). Fix build: layer time %s (%s), decode rate %s (%s). "
             "So two copies of one build can differ by a few tenths of a percent in decode rate. A difference of that size between two builds is not a finding.</li>" % (
                 f["gp5_iv"], f["gp5_v"], f["gc5_iv"], f["gc5_v"], f["gp6_iv"], f["gp6_v"], f["gc6_iv"], f["gc6_v"]))
    refs = ref_runs_text(t)
    if refs:
        o.append("<li><b>Noise check.</b> Reference runs: %s. %s</li>" % ("; ".join(refs), r("readout")))
    o.append("</ul>")
    # llama
    if "lp1" in f:
        o.append(llama_after(t, f))
    return "\n".join(o)


# ---------------------------------------------------------------------------------------------------------------
# Exploring builds: other forms of the request (queue kq4).
EXPLORE_FORMS = [("q@slow", "4 rows ahead"), ("t@slow", "16 rows ahead"), ("p@slow", "8 rows ahead, plus rows 1 to 7 at the start of a visit"),
                 ("s@slow", "8 rows ahead, plus the V data of the page")]

EXPLORE_INTRO = """<p>The fix asks for the K row 8 rows ahead. Four exploring builds ask in another way. They are no part of the PR. The question: does another form of the request remove the rest of the loss at the slow place?</p>
<ul>
<li><b>4 rows ahead</b> and <b>16 rows ahead</b>: the same request with another distance.</li>
<li><b>8 rows ahead, plus rows 1 to 7 at the start of a visit</b>: the request of the fix never covers the first 8 rows of a page visit. This build asks for them when the loop reads the first row.</li>
<li><b>8 rows ahead, plus the V data of the page</b>: this build also asks for the V data, which the code reads after the loop.</li>
</ul>
<p>Each exploring build ran once per block pass at the slow place, in the 4 block passes of the second look. The base build and the fix build ran at both places in the same block passes. These runs are exploring: 4 values per form, no rule and no verdict %s.</p>
<p>All four builds have the frame size, the place of <code>s_pages</code> and the thread-local block of the fix build, so one setting gives all of them the same place. One caveat: the kernel of the build with the rows 1 to 7 is 365 bytes longer, and it starts at another byte of its 64-byte line. A difference of that build can also come from the code layout %s.</p>""" % (r("explore"), r("builds"))


# t value of a 97.5 % interval on both sides (quantile 0.9875), by degrees of freedom. The rule of the test uses the
# same interval: mean +- 2.09 x sd for 4 pairs, mean +- 1.00 x sd for 8.
T9875 = {1: 25.452, 2: 6.205, 3: 4.177, 4: 3.495, 5: 3.163, 6: 2.969, 7: 2.841}


def mean_interval(d):
    """The 97.5 % interval of the mean of the pair differences of one exploring difference."""
    n = len(d["differences"])
    half = T9875[n - 1] * d["sd"] / n ** 0.5
    return d["mean"] - half, d["mean"] + half


def explore_queue(x):
    for q in (x or {}).get("queues", []):
        if q["queue"] == "kq4":
            return q
    return None


def explore_words(d):
    """How a form compares with the form of the PR, from the interval of the mean of the paired differences."""
    lo, hi = mean_interval(d)
    if hi < 0:
        return "The interval lies below zero: in these 4 block passes this form needs less time than the form of the PR"
    if lo > 0:
        return "The interval lies above zero: in these 4 block passes this form needs more time than the form of the PR"
    return "The interval contains zero: these runs do not tell this form apart from the form of the PR"


def explore_caption(x):
    q = explore_queue(x)
    if not q:
        return "DRAFT"
    left = {d["kind"]: d for d in q["differences"] if d["against"] == "b@fast"}
    if "b@slow" not in left or "f@slow" not in left:
        return "The runs are not complete."
    others = [left[k]["mean"] for k, _ in EXPLORE_FORMS if k in left]
    return ("Without a request the slow place leaves <b>%+.2f us</b> per layer. With the request of the PR <b>%+.2f us</b> are left. "
            "The four other forms leave %+.2f to %+.2f us. Exploring runs: 4 block passes, no verdict.") % (
                left["b@slow"]["mean"], left["f@slow"]["mean"], min(others), max(others))


def explore_after(x):
    q = explore_queue(x)
    if not q:
        return ""
    vs = {d["kind"]: d for d in q["differences"] if d["against"] == "f@slow"}
    left = {d["kind"]: d for d in q["differences"] if d["against"] == "b@fast"}
    o = ["<h4>What the exploring runs show</h4><ul>"]
    for k, name in EXPLORE_FORMS:
        if k in vs:
            d = vs[k]
            lo, hi = mean_interval(d)
            o.append("<li><b>%s.</b> Against the form of the PR, paired inside a block pass: %+.2f us (%+.2f to %+.2f us). %s.</li>" % (
                esc(name[0].upper() + name[1:]), d["mean"], lo, hi, explore_words(d)))
    o.append("<li><b>Four forms were compared with the form of the PR at once.</b> With four comparisons, one interval can lie beside zero by chance more often than the 97.5 % of one interval says. "
             "So a form that looks better here is a reason for a test with the rule. It is not a finding.</li>")
    o.append("</ul>")
    return "\n".join(o)


# ---------------------------------------------------------------------------------------------------------------
# The exploring form with the V data at both places (queues kq4 and kq5, read-out vform-readout.py).
VFORM_NAMES = {"E1": "Form with the V data against the form of the PR, both at the slow place",
               "E2": "Form with the V data against the base build, both at the fast place",
               "E3": "Form with the V data: slow place against fast place",
               "E4": "Form with the V data at the slow place against the base build at the fast place",
               "E5": "Form of the PR at the slow place against the base build at the fast place"}
VFORM_SCOPE = {"new block passes": "the 4 block passes of the check", "all block passes": "all 8 block passes, with the first look"}


def vform_html(v, table):
    """The check of the form with the V data. The table comes from the read-out. The reading (STATE["vform_after"]) is written by hand after the read-out."""
    if not v or not v.get("differences") or not any(d["scope"] == "new block passes" for d in v["differences"]):
        # The check at both places did not run: the first look of this form is in the table above, and STATE says why.
        return "<h4>The form with the V data: no check at both places in this run window</h4>" + (STATE["vform_after"] or '<p class="warn">The reason is not written yet.</p>')
    o = ["<h4>The form with the V data, checked at both places</h4>"]
    o.append("<ul>")
    o.append("<li><b>Why this check.</b> In the first exploring look the form with the V data left the least of the place loss. A second request per key token could also cost time where the loop is fast. "
             "So the last queue of the run window ran this form at both places, in place of the planned second look of the decode-rate comparison 2 %s.</li>" % r("record"))
    o.append("<li><b>What ran.</b> 4 more block passes. Per block pass: the form with the V data at the slow place and at the fast place, the form of the PR at the slow place, and the base build at the fast place %s.</li>" % r("vform"))
    o.append("<li><b>Selection.</b> This form was picked because it was the best of four in the first look. So its values of the first look are likely too good. "
             "The 4 block passes of the check were planned after the pick, and they are free of that effect. The table shows them alone first.</li>")
    o.append("</ul>")
    rows = []
    for d in v["differences"]:
        rows.append([esc(VFORM_NAMES[d["name"]]), esc(VFORM_SCOPE[d["scope"]]), str(d["pairs"]), "%+.2f us" % d["mean"], "%+.2f to %+.2f us" % (d["lo"], d["hi"]),
                     "no" if not d["holds_zero"] else "yes", "%+.2f %%" % d["tps_percent_mean"]])
    o.append(table(['<span style="display:inline-block;min-width:300px">Difference (A against B)</span>', '<span style="display:inline-block;min-width:170px">Block passes used</span>',
                    "Pairs", "Layer time, A - B", "97.5 % interval of the mean", "Interval contains zero?",
                    "Decode rate of the same pilot runs, A against B"], rows, num_cols=(2, 3, 4, 6)))
    o.append(STATE["vform_after"] or '<p class="warn">The reading of this check is not written yet.</p>')
    return "\n".join(o)


# ---------------------------------------------------------------------------------------------------------------
# The answer to prompt item 2, the Short version and the closing sections. STATE holds the facts that no read-out
# file holds: the PR, the Intel check, the token identity check. It is edited by hand at the end of the work.
CI_READ = "04:30 UTC on 2026-12-05"          # read time of the PR state (gh pr view), set by hand at the last read
STATE = {
    "pr_url": "https://github.com/positron-ai/tron/pull/5741", "pr_number": 5741,          # the new draft PR
    "intel": None,                              # text on the fresh Intel check (HTML), or None while the slot is not free
    "ci_state": ("At the head <code>9fb74fda1d</code> the Lint job (with the format check of the C++ code) and 5 small checks pass: CI machinery contracts, CI machinery tests, deb-smoke-tests, "
                 "Fresh Cabal plan and Nix Toolchain Contracts. The 12 build, test and benchmark jobs are skipped. They start with the label <code>Run CI</code>. "
                 "The draft had no review, no comment and no review request at %s, more than 2 hours after the last push. Draft PR 5666 got no automated review either, so the automated review likely comes at the step to \"ready for review\" (not verified)." % CI_READ),
    "identity": None,                           # text on the token identity check (HTML), or None
    "counted_second_look": False,               # did the second look of the decode-rate comparison 2 run?
    "llama_words": None,                        # one clause on llama-3.1-8b for the Short version, written after the read-out
    "vform_words": None,                        # one sentence on the exploring form with the V data for the Short version (ends with a space)
    "vform_after": ("<ul><li>The check of this form at both places was planned as the last queue of the run window (16 runs). It did not run.</li>"
                    "<li>Reason: the record fixed a rule at 00:59 UTC. When the first look of the llama-3.1-8b comparison at the fast place ends open, the last queue is the second look of that comparison. "
                    "The first look ended open, so the second look took the last queue %s.</li>"
                    "<li>So this form has only the first look of the table above. It was picked as the best of four forms, so its first values are likely too good. It has no test by the rule, and no run at the fast place.</li>"
                    "<li>Its run list is kept for a later run window %s.</li></ul>") % (r("choice"), r("vform")),                        # the reading of the check of that form (HTML), written by hand after the read-out
}


def pr_link():
    if STATE["pr_url"]:
        return '<a href="%s">draft PR #%s</a>' % (STATE["pr_url"], STATE["pr_number"])
    return "the draft PR (not opened yet)"


# ---------------------------------------------------------------------------------------------------------------
# The Intel check of 2026-12-05 with the builds of this work. Facts file: exec/kprefetch-pr-20261204/intel-texts.py.
INTEL_FRESH = load("intel-fresh.json")


def intel_case_text(c):
    return "%s with AMX %s %+.2f %% (%+.2f to %+.2f)" % (c["model"], c["amx"], c["diff"], c["lo"], c["hi"])


def intel_fresh_sentence():
    """The Intel check with the builds of this work in plain sentences (HTML), from the facts file."""
    cs = INTEL_FRESH["cases"]
    n = sorted({c["n"] for c in cs})
    head = ("It ran on 2026-12-05 with runtron (the command-line tool of tron) on our half of delphi-3b35: fix build against base build, %s per case %s. "
            % ("%d passes" % n[0] if len(n) == 1 else "4 or 8 passes", r("intelfresh")))
    parts = []
    for w, lead in (("no loss", "no loss of the nightly size"), ("open", "open"), ("loss", "a loss")):
        sel = [c for c in cs if c["word"] == w]
        if sel:
            parts.append("%s in %d of %d cases (%s)" % (lead, len(sel), len(cs), ", ".join(intel_case_text(c) for c in sel)))
    return head + "Decode rate: " + ", ".join(parts) + "."


def identity_sentence():
    """The token identity check in plain sentences (HTML). It fails when a case is not identical: such a result needs words by hand."""
    ids = INTEL_FRESH["identity"]
    assert all(i["fix"].startswith("identical, ") and i["repeat"].startswith("identical, ") for i in ids), ids
    counts = sorted({i["fix"].replace("identical, ", "") for i in ids})
    assert len(counts) == 1, counts
    return ("Measured on 2026-12-05 on delphi-3b35 with one user, temperature 0, prompt 1024 and 256 generated tokens %s. The fix build generates the same tokens as the base build "
            "in %d of %d cases (both models, with AMX on and with AMX off): %s in each case. The repeat of the base build is identical in each case too."
            % (r("intelfresh"), len(ids), len(ids), counts[0]))


def intel_fresh_html(table):
    """Table of the Intel check: one row per model and AMX mode."""
    def chip(w):
        return '<span class="chip %s">%s</span>' % ({"no loss": "same", "open": "open"}.get(w, "differs"), esc(w))
    order = sorted(INTEL_FRESH["cases"], key=lambda c: (c["cell"], c["amx"] != "on"))
    ident = {(i["cell"], i["amx"]): i for i in INTEL_FRESH["identity"]}
    rows = []
    for c in order:
        i = ident[(c["cell"], c["amx"])]
        rows.append([esc("%s, AMX %s" % (c["model"], c["amx"])), "%d" % c["n"], "%.3f" % c["fix_mean"], "%.3f" % c["base_mean"],
                     esc("%+.2f %% (%+.2f to %+.2f)" % (c["diff"], c["lo"], c["hi"])), esc("%.2f %%" % c["limit"]), chip(c["word"]), esc(i["fix"])])
    ld = INTEL_FRESH["load"]
    def rng(a, b):
        return "%.1f %%" % a if "%.1f" % a == "%.1f" % b else "%.1f to %.1f %%" % (a, b)
    note = ("<p class=\"meta\">Decode rate in tokens/s per user: the mean over the users of the rate that runtron prints. Cases: Muse Glimmer 30B with 8 users at prompt 1024, and llama-3.1-8b with 32 users "
            "at prompt 4096 and CPU attention, each on our 4 cards. A pass runs each build once, in random order. Limit: half of the nightly loss of the model. Verdict \"no loss\": the whole 97.5 %% interval "
            "lies above the limit. Machine load over the %d runs: our CPUs were %s busy before each run, the other CPU socket was %s busy (another account), and our cards were closed %s.</p>"
            % (ld["runs"], rng(*ld["ours"]), rng(*ld["socket0"]), r("intelfresh")))
    return table(["Case (delphi-3b35, runtron)", "Passes", "Decode rate, fix (tokens/s per user)", "Base", "Difference, 97.5 % interval", "Limit", "Verdict",
                  "Tokens, fix against base"], rows, num_cols=(1, 2, 3, 4, 5)) + note


def intel_fresh_chart():
    """Charts of the Intel check: a dot with its interval per case. The cases near zero get a chart of their own, with the limit of the rule."""
    cs = sorted(INTEL_FRESH["cases"], key=lambda c: (c["cell"], c["amx"] != "on"))

    def row(c, with_limit):
        d = {"name": "%s, AMX %s" % (c["model"], c["amx"]), "sub": "%d passes" % c["n"], "value": c["diff"], "lo": c["lo"], "hi": c["hi"],
             "cls": "era1", "points": c["diffs"], "tag": "%+.2f %%" % c["diff"]}
        if with_limit:
            d["limit"] = c["limit"]
        return d
    near = [c for c in cs if -1.5 <= c["lo"] and c["hi"] <= 1.5]
    far = [c for c in cs if c not in near]
    legend = ('<div class="legend"><span>dot: mean of the passes</span><span>line: 97.5 %% interval of the mean</span><span>small ticks: single passes</span>%s</div>')
    unit = "% of decode rate, fix build minus base build (right of 0 = the fix build is faster)"
    o = []
    if near:
        o.append("<figure>%s%s<figcaption>%s</figcaption></figure>" % (
            legend % "<span>dashed mark: limit of the rule (a loss of half the nightly loss)</span>",
            K.dot_interval([row(c, True) for c in near], unit, 2, "Intel check, cases near zero: decode rate of the fix build minus the base build", w=900, pad_left=250,
                           zero_label="no difference"),
            "Each of these %d cases lies right of its limit with its whole interval: no loss of the nightly size.%s" % (
                len(near), " The chart below shows all cases at one scale." if far else "")))
    if far:
        o.append("<figure>%s%s<figcaption>%s</figcaption></figure>" % (
            legend % "",
            K.dot_interval([row(c, False) for c in cs], unit, 2, "Intel check, all cases at one scale: decode rate of the fix build minus the base build", w=900, pad_left=250,
                           zero_label="no difference"),
            "All %d cases at one scale. %s. The other cases stay within 1.5 %% of zero." % (
                len(cs), " and ".join("%s with AMX %s stands at %+.2f %%" % (esc(c["model"]), c["amx"], c["diff"]) for c in far))))
    return "\n".join(o)


def intel_fresh_reading():
    """What the table of the Intel check says (HTML list). A case whose whole interval lies above +1 % gets its own items."""
    cs = sorted(INTEL_FRESH["cases"], key=lambda c: (c["cell"], c["amx"] != "on"))
    o = ["<ul>"]
    ok = [c for c in cs if c["word"] == "no loss"]
    o.append("<li><b>No loss of the nightly size in %d of %d cases.</b> The whole interval of each of these cases lies above its limit.</li>" % (len(ok), len(cs)))
    above = [c for c in cs if c["lo"] > 0 and c["lo"] <= 1.0]
    for c in above:
        o.append("<li>%s with AMX %s: the interval lies above zero (%+.2f %%, %+.2f to %+.2f). The rule has no word for a gain, so this is a description.</li>" % (
            esc(c["model"]), c["amx"], c["diff"], c["lo"], c["hi"]))
    for c in [c for c in cs if c["lo"] > 1.0]:
        o.append("<li><b>%s with AMX %s decodes %.1f %% faster with the request</b>: %.3f against %.3f tokens/s per user (interval %+.2f to %+.2f %%, %d passes). "
                 "With AMX off the loop of the PR handles every key token. This model ran with CPU attention, which means that the FPGA cards take no attention work.</li>" % (
                     esc(c["model"]), c["amx"], c["diff"], c["fix_mean"], c["base_mean"], c["lo"], c["hi"], c["n"]))
        if c["cell"] == "l8b" and c["amx"] == "off":
            # The two sentences hold only for these values: the base build inside the stored range (with 0.1 of room), the fix build above it.
            assert 13.43 <= c["base_mean"] <= 13.73 and c["fix_mean"] > 13.63, (c["base_mean"], c["fix_mean"])
            o.append("<li>The rate of the base build is the usual one for this case. The record of 2026-11-27 holds 13.53 to 13.63 tokens/s per user for four builds in the same case with AMX off %s. "
                     "So the fix build is faster than every stored value of this case.</li>" % r("amxoffab"))
        on = [d for d in cs if d["cell"] == c["cell"] and d["amx"] == "on"]
        if on and c["amx"] == "off":
            d = on[0]
            o.append("<li>The same model with AMX on: %.3f (base build) and %.3f (fix build) tokens/s per user. So with AMX off the base build is %.1f %% slower than with AMX on, and the fix build is %.1f %% slower.</li>" % (
                d["base_mean"], d["fix_mean"], 100.0 * (1.0 - c["base_mean"] / d["base_mean"]), 100.0 * (1.0 - c["fix_mean"] / d["fix_mean"])))
        o.append("<li><b>Hypothesis (not shown):</b> in this case the reads of the K rows miss the cache of the Intel CPU often when no request asks for them. "
                 "A test: sample the cache misses of the K-row reads in the base build and in the fix build (perf on delphi-3b35, which needs the kernel setting <code>perf_event_paranoid</code> at 1 or lower. The slot file says that it stood at 1 at 03:02 UTC on 2026-12-05 %s).</li>" % r("intelfresh"))
        o.append("<li>Not tested: whether the place of the score array plays a part in this case, and other cells. The case ran in one cell: 32 users in one process, prompt 4096. "
                 "The AMD machine ran this model in another cell (4 engines with 8 users each), so the numbers of the two machines are no matched pair.</li>")
    o.append("</ul>")
    return "\n".join(o)


def llama_intel_reason():
    """One more reason for the llama-3.1-8b choice, when the Intel check shows a clear gain for that model. Empty otherwise."""
    g = [c for c in (INTEL_FRESH or {}).get("cases", []) if c["cell"] == "l8b" and c["lo"] > 1.0]
    if not g:
        return ""
    c = g[0]
    on = [d for d in INTEL_FRESH["cases"] if d["cell"] == "l8b" and d["amx"] == "on"][0]
    return (" One more fact for this choice: on the Intel CPU with AMX %s (the switch <code>TRON_AMX_DISABLE=1</code>) the tested form decodes %.1f %% faster for this model. "
            "With AMX on it decodes %.2f %% faster (%+.2f to %+.2f). Both numbers are in the section on the Intel CPU." % (c["amx"], c["diff"], on["diff"], on["lo"], on["hi"]))


def intel_unit_html():
    """One list with the unit tests of the PR head on the Intel CPU, from the record of unit-tests-3b35.sh. Empty when the record is missing."""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "n-unit-test-intel.txt")
    if not os.path.exists(p):
        return ""
    lines = open(p).read().splitlines()
    if not lines[-1].startswith("UNIT-TEST-INTEL: ok"):
        raise SystemExit("the unit tests on the Intel machine did not all pass: write this item by hand")
    runs = [l for l in lines if l.startswith("OK  ")]
    assert len(runs) == 4 and all("All tests passed (" in l for l in runs), runs
    def count(l):                                     # "265808 assertions in 83 test cases" -> "265,808 assertions in 83 test cases"
        n, rest = l.split("All tests passed (")[1].rstrip(")").split(" ", 1)
        return "%s %s" % ("{:,}".format(int(n)), rest)
    names = [l.split()[1] for l in runs]
    assert names == ["t_llama_unit", "t_llama_unit", "t_amx_numerics", "t_amx_dispatch_dtype"] and "TRON_AMX_DISABLE=1" in runs[1], names
    return ("<ul><li><b>Unit tests of the code text of the PR on the Intel CPU: all pass.</b> The test programs are the ones of the build machine, byte for byte. They ran on 8 of our CPUs of delphi-3b35 on 2026-12-05 %s.</li>"
            "<li><code>t_llama_unit</code>: %s with the default environment (the AMX code runs), and %s with <code>TRON_AMX_DISABLE=1</code> (the loop of the PR handles every key token).</li>"
            "<li><code>t_amx_numerics</code>: %s. The build machine has no AMX and skipped 2 of these 5 test cases.</li>"
            "<li><code>t_amx_dispatch_dtype</code>: %s.</li></ul>" % (r("intelfresh"), count(runs[0]), count(runs[1]), count(runs[2]), count(runs[3])))


if INTEL_FRESH:
    STATE["intel"] = intel_fresh_sentence()
    STATE["identity"] = identity_sentence()


def llama_share(f):
    """Share of the cost of the slow place of llama-3.1-8b that the request removes, in percent, with its plain words."""
    share = 100.0 * abs(f["lp3"]["mean"]) / f["lp1"]["mean"]
    return share, ("about two thirds" if 60 <= share <= 72 else "about %.0f %%" % share)


def llama_clause(t, f):
    """The llama-3.1-8b clause of the Short version, from the read-out. Empty while the llama runs are not read."""
    if "lp3" not in f or "lp4" not in f or "lp1" not in f:
        return ""
    base_fast = kind_mean(t, "L", "pilot", "b@fast")
    _, words = llama_share(f)
    return ("For llama-3.1-8b the request removed %s of the loss in layer time at the slowest byte of the test and cost %.1f %% of the layer time at a fast byte (%+.2f us per layer, %s), and the " % (
        words, 100.0 * f["lp4"]["mean"] / base_fast, f["lp4"]["mean"], f["lp4_v"]))


def intel_short_clause():
    """The clause of the Short version on the Intel check. Empty while the check has not run. It stops when a case needs words by hand."""
    if not INTEL_FRESH:
        return ""
    cs, ids = INTEL_FRESH["cases"], INTEL_FRESH["identity"]
    if any(c["word"] != "no loss" for c in cs) or any(not i["fix"].startswith("identical, ") for i in ids):
        raise SystemExit("the Intel check has a case that is not 'no loss' or not identical: write the clause of the Short version by hand")
    return "on the Intel CPU the fix build lost no decode rate of the nightly size in %d of %d cases and generated the same tokens as the base build" % (len(cs), len(cs))


def short_html(t):
    f = facts(t)
    if "gp3" not in f or "gc3" not in f:
        return "<p>DRAFT</p>"
    s1 = ("<p>On the AMD EPYC 9654 CPU, the software attention loop of tron is slow when one stack array of its kernel starts at certain bytes of its 4,096-byte memory page, "
          "and PR 5022 moved that array of Muse Glimmer 30B to such a byte (nightly decode rate -1.81 %).</p>")
    removed_layer(f), removed_rate(f)   # the hand-written words below hold only inside the ranges of these two calls
    s2 = ("<p><b>Yes, the prefetch request in the C++ code is still the best of the 8 candidate fixes</b>, and it is prepared as %s: on the machine of the nightly tests the request for the K rows removed "
          "about three quarters of the loss of Muse Glimmer 30B in layer time (%+.2f us per layer) and about four fifths in decode rate (%+.2f %%) at such a byte, "
          "and it cost nothing measurable at a fast byte for that model.</p>") % (pr_link(), f["gp3"]["mean"], f["gc3"]["mean"])
    lc, ic, tail = llama_clause(t, f), intel_short_clause(), ", and the "
    if lc and ic:
        assert lc.endswith(tail), lc
        lc = lc[:-len(tail)] + ", " + ic + tail
    elif ic:
        lc = ic[0].upper() + ic[1:] + tail
    s3 = ("<p>%squestion why only the AMD CPU shows the loss is answered in part only (a proved difference between the two systems is not covered).</p>") % (lc or "The ")
    return s1 + s2 + s3


def item2_answer(t):
    f = facts(t)
    if "gp3" not in f or "gc3" not in f:
        return "<p>DRAFT</p>"
    o = ["<p><b>Yes.</b> Of the 8 candidate fixes in the records, the prefetch request for the K rows is still the best one. It is prepared as %s.</p>" % pr_link()]
    o.append("<h4>What speaks for it</h4><ul>")
    o.append("<li><b>It acts where the loss is measured.</b> On the machine of the nightly tests, at the place of the nightly package, the fix build needs %s less per layer than the base build. "
             "Its decode rate is %s higher %s. The place costs the base build %s per layer and %s of decode rate.</li>" % (
                 mag(f["gp3"], "us"), mag(f["gc3"], "%"), r("readout"), mag(f["gp1"], "us"), mag(f["gc1"], "%")))
    o.append("<li><b>For Muse Glimmer 30B it costs nothing measurable where the loop is fast already.</b> At the fast place, fix build against base build: layer time %s, %s. Decode rate %s, %s.</li>" % (
        f["gp4_iv"], f["gp4_v"], f["gc4_iv"], f["gc4_v"]))
    o.append("<li><b>It does not depend on one stack layout.</b> The place of the array changes with the size of the thread-local data of every package. The request acts in the loop itself, so it needs no fixed place. "
             "The other candidates that remove the loss do it by fixing one place (table below).</li>")
    if "lp3" in f:
        o.append("<li><b>It also acts in the kernel of llama-3.1-8b.</b> Layer time, fix build against base build: slow place %s (%s)%s.</li>" % (
            f["lp3_iv"], f["lp3_v"],
            (", place of the nightly package %s (%s)" % (f["lp7_iv"], f["lp7_v"])) if "lp7" in f else ""))
    o.append("<li><b>It is small and it cannot change a result.</b> 18 new lines in one file, 17 of them in one function. No data layout changes. A prefetch instruction changes no register and no memory, and it raises no exception %s %s.</li>" % (r("intelman"), r("amdman")))
    o.append("<li><b>The Intel CPU.</b> The stored runs with the same kernel code show no loss in layer time in 4 of 4 cases, and no loss in decode rate in 3 of 4 cases (1 case open) %s. %s</li>" % (
        r("intelq"), STATE["intel"] or "A fresh run with the fix build of this work waits for the machine slot of delphi-3b35."))
    o.append("</ul><h4>What it does not do</h4><ul>")
    p2, c2 = f["gp2"], f["gc2"]
    o.append("<li><b>It leaves a rest at the slow place.</b> Fix build, slow place against fast place: layer time %s, %s after %d block passes. Decode rate %s, %s after %d block passes.</li>" % (
        f["gp2_iv"], f["gp2_v"], p2["pairs"], f["gc2_iv"], f["gc2_v"], c2["pairs"]))
    if "lp4" in f and f["lp4"]["plain"] != "same":
        o.append("<li><b>For llama-3.1-8b a cost at the fast place is not excluded.</b> Layer time, fix build against base build at the fast place: %s, %s after %d block passes. "
                 "The decode rate of this model is not measured on the AMD machine.</li>" % (f["lp4_iv"], f["lp4_v"], f["lp4"]["pairs"]))
    elif "lp4" in f:
        o.append("<li><b>llama-3.1-8b at the fast place.</b> Layer time, fix build against base build: %s, %s after %d block passes. The decode rate of this model is not measured on the AMD machine.</li>" % (
            f["lp4_iv"], f["lp4_v"], f["lp4"]["pairs"]))
    if "lp2" in f:
        o.append("<li><b>llama-3.1-8b keeps a rest too.</b> Fix build, slow place against fast place: %s, %s. The base build: %s.</li>" % (f["lp2_iv"], f["lp2_v"], f["lp1_iv"]))
    o.append("<li><b>It does not name the cause.</b> The request treats the effect: the reads of the K rows miss the first-level cache more often at a slow place. What the AMD CPU does there is not named. "
             "The question why the Intel CPU does not show the loss is answered in part only. A proved difference between the two systems is not covered.</li>")
    o.append("<li><b>It does not replace the choice on draft PR 5666.</b> That PR removes the whole loss of Muse Glimmer 30B by a fixed place for two arrays. Both changes can stand together: at a fast place of the Muse Glimmer kernel the request costs nothing measurable. This choice is jhan's.</li>")
    o.append("</ul>")
    return "\n".join(o)


SLOT_FILE = "/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35/icap-slot.txt"


def slot_wait_text():
    """Text on the Intel run that waits. It holds only while the slot file ends with the two request lines of this work, so the build checks that."""
    lines = open(SLOT_FILE).read().splitlines()
    if len(lines) != 5 or not lines[-1].startswith("REQUEST-CORRECTION"):
        raise SystemExit("the slot file of delphi-3b35 changed: write STATE['intel'] or a new text for the Intel run")
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return ("It did not run. It waits for the machine slot of delphi-3b35. Another session of ours (muse-glimmer-d3) holds the slot. It runs in another container, so this session cannot send it a message. "
            "My request stands in the slot file of that machine since 2026-12-04 22:37 UTC. At %s no release line followed it. "
            "That session started its queue aq5 at 01:46 UTC (27 runs), and its record names one more queue behind it (aq7, 43 runs). The start scripts and the builds for this run are ready." % now)


def intel_section(table):
    o = ["<h3>The Intel CPU: what is measured</h3><ul>"]
    o.append("<li>The loop of the PR runs on the Intel CPU too. With AMX on, the AMX code handles about 96.3 %% of the key tokens of the CPU, and this loop handles the rest. With AMX off, this loop handles every key token, as on the AMD CPU %s.</li>" % r("intelq"))
    o.append("<li><b>Stored runs of 2026-12-03/04 on delphi-3b35.</b> The draft of the request against its base build, Muse Glimmer 30B, 8 pairs per case. The kernels of that pair equal the kernels of the fix build and the base build of this work, instruction for instruction %s. The rest of the builds differs: they come from an earlier base commit.</li>" % r("builds"))
    o.append("</ul>")
    o.append(intel_stored_html(table))
    o.append("<ul>")
    o.append("<li>Layer time: no loss in 4 of 4 cases. With AMX off the fix build is faster.</li>")
    o.append("<li>Decode rate: no loss in 3 of 4 cases. The case with 16 users and AMX on is open: the lower end of its interval (-1.270 %) lies below the limit of -0.85 %.</li>")
    o.append("<li>Machine load in those runs: socket 0 was about 42.5 %% busy by another account, and our CPUs were 0.0 %% busy before the queue %s.</li>" % r("intelq"))
    o.append("<li>Not measured on the Intel CPU before today: llama-3.1-8b with the request, and the token identity of the fix build.</li>")
    o.append("<li><b>Fresh run with the builds of this work.</b> %s</li>" % (STATE["intel"] or slot_wait_text()))
    o.append("</ul>")
    if INTEL_FRESH:
        o.append(intel_fresh_chart())
        o.append(intel_fresh_html(table))
        o.append(intel_fresh_reading())
        o.append(intel_unit_html())
    return "\n".join(o)


CANDIDATES_INTRO = ("<p>The records hold 8 candidate fixes. The table sorts them by what they do. Under the table, each candidate has its evidence for and against it, "
                    "with the source of every item. The judgment column is mine.</p>")


def verdict_b(t):
    f = facts(t)
    if "gp3" not in f or "gc3" not in f:
        return "DRAFT"
    text = ("<b>Best candidate.</b> On the machine of the nightly tests it removes about three quarters of the cost of the slow place of Muse Glimmer 30B in layer time and about four fifths in decode rate. "
            "For that model it costs nothing measurable at the fast place. A rest of %s per layer stays at the slow place.") % mag(f["gp2"], "us")
    if "lp3" in f and "lp2" in f and "lp4" in f:
        _, words = llama_share(f)
        text += (" For llama-3.1-8b it removes %s of the cost of the slowest place, a rest of %s per layer stays there, and at the fast place it costs %s (%s)."
                 % (words, mag(f["lp2"], "us"), f["lp4_iv"], f["lp4_v"]))
    return text


def pr_section():
    o = ["<h3>The PR, and what waits for jhan</h3><ul>"]
    if STATE["pr_url"]:
        o.append("<li><b>%s</b> is open as a draft, with the label <code>Skip benchmarks</code>. Its description holds the test results of this page. PR 5666 is unchanged.</li>" % pr_link().replace("draft PR", "Draft PR"))
    else:
        o.append("<li>The PR is not opened yet.</li>")
    o.append("<li><b>Waits for jhan's word:</b> the label <code>Run CI</code>, the manual run of the legacy CI workflow (the only CI pipeline that builds the AMX code), and the step to \"ready for review\".</li>")
    if STATE.get("ci_state"):
        o.append("<li><b>CI state of the draft.</b> %s</li>" % STATE["ci_state"])
    o.append("<li><b>jhan's choice:</b> whether draft PR 5666 stays open beside the new PR, is closed, or waits for the nightly numbers after a merge.</li>")
    o.append("<li><b>A choice for jhan and the reviewers: the request in the kernel of llama-3.1-8b.</b> The PR holds the tested form, with the request in the kernels of both models. Three ways exist:<ul>"
             "<li>Keep the request in both kernels (the tested form). llama-3.1-8b then gains at its slow places and pays the cost at a fast place.</li>"
             "<li>Keep the request in the 16-head kernel of Muse Glimmer 30B only. llama-3.1-8b then keeps the code of the base build, with its full place cost and no cost at a fast place. No build and no test of this form exists.</li>"
             "<li>A cheaper request for the 4-head kernel, for example one request per K row. No build and no test of this form exists.</li></ul>"
             "My recommendation is the first way: at the derived place of the nightly package the tested form is faster, and it lowers the largest place cost of this kernel. The numbers are in the llama-3.1-8b list above.%s</li>" % llama_intel_reason())
    if STATE["identity"]:
        o.append("<li><b>Token identity.</b> %s</li>" % STATE["identity"])
    else:
        o.append("<li><b>Token identity is not measured yet.</b> A prefetch instruction cannot change a result %s %s. The check that proves it for this build runs on delphi-3b35 with the Intel run. It waits for the machine slot.</li>" % (r("intelman"), r("amdman")))
    o.append("<li><b>The system test of this change is the nightly test.</b> No unit test can observe a prefetch request. After a merge, the nightly decode rate of Muse Glimmer 30B on andoria-b1a3 shows whether the gain holds in the package with all models.</li>")
    o.append("</ul>")
    return "\n".join(o)


def handoff_state(t):
    """State of the points 1, 3, 4, 5, 6 of the handoff list, from the read-out and from STATE."""
    f = facts(t)
    st = {}
    st[1] = ("open", "answered in part",
             "The cause inside the AMD CPU is not named. In a plain C program the Intel CPU shows an effect of the same kind, 24 to 31 times smaller. What makes it larger on the AMD machine is not known. "
             "A proved difference between the two systems is not covered %s." % r("fronts"))
    st[3] = ("open" if not STATE["intel"] else "same", "stored runs only" if not STATE["intel"] else "done",
             (STATE["intel"] or "The stored runs of 2026-12-03/04 cover AMX on and AMX off for Muse Glimmer 30B with the same kernel code (section on the Intel CPU above). The run with the builds of this work waits for the machine slot."))
    if "gc3" in f:
        text = "Muse Glimmer 30B: measured. Fix build against base build at the slow place: %s. At the fast place: %s. " % (f["gc3_iv"], f["gc4_iv"])
        text += "llama-3.1-8b: the decode rate is not measured on the AMD machine. Its layer time is measured (next row)."
        st[4] = ("open", "one model of two", text)
    if "lp3" in f:
        st[5] = ("same" if f["lp4"]["plain"] == "same" else "open", "measured",
                 "Layer time on the machine of the nightly tests, fix build against base build: slow place %s (%s), fast place %s (%s)%s." % (
                     f["lp3_iv"], f["lp3_v"], f["lp4_iv"], f["lp4_v"],
                     (", place of the nightly package %s (%s)" % (f["lp7_iv"], f["lp7_v"])) if "lp7" in f else ""))
    else:
        st[5] = ("none", "runs not complete", "The llama-3.1-8b runs of the test are not read yet.")
    st[6] = ("open", "not today",
             "The test of today ran on one AMD machine, the machine of the nightly tests. andoria-07 was not available. An earlier exploring test on andoria-07 exists: there the request took the layer loss "
             "from +5.23 us to +1.52 us (4 users, prompt 2048) %s." % r("fronts"))
    return st


def rest_html(t, table):
    return "\n".join([intel_section(table),
                      "<h3>The list \"missing before this can be a PR\" of 2026-12-02, today</h3>",
                      "<p>The handoff of the prefetch draft listed ten missing points %s. This is their state.</p>" % r("handoff"),
                      handoff_points_html(table, handoff_state(t)),
                      pr_section()])

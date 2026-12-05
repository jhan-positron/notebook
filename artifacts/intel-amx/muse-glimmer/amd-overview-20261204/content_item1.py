#!/usr/bin/env python3
"""amd-overview-20261204: the texts of prompt item 1 of the result page (the sorted overview of all work fronts).

content.py imports this module. Every number here comes from data/fronts.json (collected from the records of the
sessions, each fact with its source file and line) or from data/nightly_table.json (read from the Talos service).
"""
import html

esc = html.escape

ITEM1 = "sort through test reports and test results from peer and previous sessions"

# (front id, name in the lanes chart, finding in the lanes chart, main result as HTML, state)
FRONTS = [
    ("nightly-detection", "1 Nightly watch", "AMD -1.8 %, Intel +6.7 % since PR 5022",
     "On the first night with PR 5022 the decode rate of Muse Glimmer fell by 1.6 % on the AMD machine of the nightly tests, and it stayed low. "
     "On the Intel machine it rose by 6.9 %. The machine state of the low nights looks like the nights before.",
     "Answered: the drop starts with PR 5022."),
    ("reproduction-stack-position", "2 Reproduction", "the place of the stack data decides",
     "The loss repeats on two AMD test machines with the nightly builds started by hand: -2.87 % and -1.96 %. "
     "A C library setting that moves the thread stacks gives the speed back with no change of the build: +3.22 %. "
     "So the place of the stack data inside a 4,096-byte memory page decides.",
     "Answered for Muse Glimmer. The llama-3.1-8b part is open."),
    ("fixed-placement-pr5666", "3 Fixed place (draft PR 5666)", "byte 2,304 removes the loss of Muse Glimmer",
     "A fixed place at byte 2,304 for the two work arrays of the Muse Glimmer kernel removes the loss: +0.09 % against the nightly build before PR 5022. "
     "Draft PR 5666 holds this change. It covers Muse Glimmer only.",
     "The draft PR is open. jhan asked for a general solution."),
    ("pr5666-general-solution", "4 General placement", "no rule gives the right offset",
     "The design reply on the PR gives one rule and five steps. Two parts are missing: no rule gives the offset "
     "(byte 2,304 is one of the slowest places for llama-3.1-8b), and the wrapper costs 0.59 % for llama-3.1-8b on the Intel CPU. "
     "The work arrays lie on 4 KiB stack pages.",
     "Design only. The regular scan of the stack position has not started."),
    ("root-cause-b1a3", "5 Root cause (run window 1)", "prefetch request: places 'same' for Muse Glimmer",
     "On the machine of the nightly tests the slow place costs +5.40 us per layer (2.4 %). The effect follows the array that the softmax step writes. "
     "A prefetch request for the K row 8 tokens ahead makes the two places 'same' for Muse Glimmer (+0.53 us), with no cost at the fast place. "
     "For llama-3.1-8b it removes 65 % of a much larger loss.",
     "The cause inside the CPU is not named."),
    ("intel-same-places", "6 Intel: same places", "Intel CPU: 8 of 8 comparisons 'same'",
     "On the Intel CPU the two arrays lie at the same offsets as on the AMD machines. The place changes no layer time there: "
     "8 of 8 comparisons are 'same'. With AMX on, the dot-product loop handles 3.4 % to 4.8 % of the key tokens on the Intel CPU.",
     "Answered on the PR (comment of 2026-12-01)."),
    ("intel-amd-difference-plan", "7 Intel against AMD: plan", "settings, users, cache load: not the cause",
     "Ruled out as the difference between the two systems: the run settings and the count of users. Not supported: first-level cache load, "
     "the pace of the loop, the size of the caches. On the AMD CPU the effect needs 4 or more users on one engine.",
     "Not answered."),
    ("intel-amd-followup", "8 Intel against AMD: follow-up", "captures: more L1 misses on AMD, no TLB signal",
     "The draft prefetch build shows no loss in layer time on the Intel CPU in 4 of 4 cases. The capture on the AMD CPU shows that K-row reads miss "
     "the first-level cache about four times as often at the slow place. No TLB measure differs on either CPU. A plain C program of 489 lines "
     "reproduces the delay on the AMD machine, and a 24 to 31 times smaller effect on the Intel machine.",
     "Answered in part. A proved difference between the two systems is not covered."),
    ("block-search-pr5022", "9 Block search in PR 5022", "gate line + second buffer = the whole loss",
     "Two code changes of PR 5022 together give the whole loss (-2.91 %): the gate line and the second thread-local buffer. "
     "Both act by moving the stack data. The commit before the PR loses 3.40 % at the slow place with no code change. "
     "'return false' in the gate function alone does not remove the loss.",
     "Answered. Some checks wait for jhan."),
    ("kprefetch-pr", "10 Prefetch fix and PR (this work)", "tonight: test on the nightly machine",
     "This work. The prefetch request as a build of tron main, tested on the machine of the nightly tests with the loads of the nightly test. "
     "Results: prompt item 2 below.",
     "See prompt item 2."),
]
LANE_NAME = {f[0]: f[1] for f in FRONTS}
LANE_FIND = {f[0]: f[2] for f in FRONTS}

ITEM1_INTRO = """
<p>Ten lines of work ("fronts") exist on this slowdown, from 2026-11-25 to today. Several sessions ran them, partly at the same time.</p>
<ul>
<li>The facts below come from the records of those sessions: the record files, the result files and the memory notes. Each fact has its source [Ref1].</li>
<li>Numbers of other sessions are not measured again here. Where two records disagree, the list "Statements that later work corrected" names both.</li>
<li>The fronts 1 to 9 are sorted by their first day. Front 10 is this work.</li>
</ul>
"""

NIGHTLY_CAPTION = ("<b>The AMD machine lost 1.8 % with PR 5022, and the Intel machine gained 6.7 %.</b> Each dot is the decode rate of one nightly test "
                   "(Muse Glimmer 30B, 8 users, prompt 1024). The two panels have their own scale. Source: the Talos service [Ref2].")
LANES_CAPTION = ("One row per front. A block marks a day on which the front ran tests or wrote results (UTC dates). "
                 "The orange block is tonight's run window. The fronts 5, 7, 8 and 9 ran in parallel from 2026-12-01 to 2026-12-04.")


def _refs_index(fronts):
    """One reference number per source file; the lines are collected for the reference list."""
    files = {}

    def add(source):
        path, _, where = source.partition(":") if "#" not in source else source.partition("#")
        files.setdefault(path, set())
        if where:
            files[path].add(where)
        return path

    for f in fronts["fronts"]:
        for r in f["results"]:
            add(r["source"])
        for c in f["corrections"]:
            add(c["source"])
    for key in ("established", "open_questions"):
        for e in fronts[key]:
            add(e["source"])
    for c in fronts["candidate_fixes"]:
        for e in c["evidence_for"] + c["evidence_against"]:
            add(e["source"])
    for c in fronts["contradictions"]:
        add(c["a_source"]); add(c["b_source"])
    return files


def source_refs(fronts, first_number):
    """Reference list entries for the source files, and a function that gives the index text of one source."""
    files = _refs_index(fronts)
    order = sorted(files)
    number = {p: first_number + i for i, p in enumerate(order)}

    def lines(p):
        nums = sorted({w for w in files[p] if w.isdigit()}, key=int)
        other = sorted({w for w in files[p] if not w.isdigit()})
        parts = []
        if nums:
            parts.append("lines " + ", ".join(nums))
        if other:
            parts.append("sections: " + "; ".join(other))
        return (" (" + "; ".join(parts) + ")") if parts else ""

    entries = ["<code>%s</code>%s" % (esc(p), esc(lines(p))) for p in order]

    def ref(source):
        path = source.partition(":")[0] if "#" not in source else source.partition("#")[0]
        return '<a href="#ref%d" title="%s">[Ref%d]</a>' % (number[path], esc(source), number[path])

    return entries, ref


def fronts_html(fronts, table, chip, ref):
    by = {f["id"]: f for f in fronts["fronts"]}
    rows = []
    for fid, name, _, result, state in FRONTS:
        f = by[fid]
        days = f["first_day"][5:] if f["first_day"] == f["last_day"] else "%s to %s" % (f["first_day"][5:], f["last_day"][5:])
        pages = "<br>".join('<a href="%s">%s</a>' % (esc(p["url"]), esc(p["title"])) for p in f["pages"] if p.get("url", "").startswith("http"))
        machines = "<br>".join(esc(m.split(" (")[0]) for m in f["machines"])
        rows.append(["<b>%s</b><br>%s" % (esc(name), esc(f["question"])), days, machines, result, esc(state), pages or "-"])
    out = [table(["Front and its question", "Days (2026)", "Machines", "Main result", "State", "Result pages"], rows)]
    out.append('<p class="meta">The pages are artifacts of the sessions. Some hold statements that later work corrected: see the list below.</p>')
    # every result of every front, folded
    out.append("<h3>Every result, front by front</h3>")
    out.append("<p>Each line gives the claim, its numbers, the verdict word of its rule, and its source. "
               "The word \"exploring\" marks a test without a pass or fail limit: its result is an observation, not a proof.</p>")
    for fid, name, _, _, _ in FRONTS:
        f = by[fid]
        items = []
        for r in f["results"]:
            kind = "" if r["kind"] == "measured" else ' <span class="chip none">%s</span>' % esc(r["kind"])
            verdict = (" " + chip_text(chip, r["verdict_word"])) if r["verdict_word"] else ""
            items.append("<li>%s <span class=\"meta\">%s</span>%s%s %s</li>" % (esc(r["claim"]), esc(r["numbers"]), kind, verdict, ref(r["source"])))
        extra = ""
        if f["corrections"]:
            extra += "<h4>Corrected inside this front</h4><ul>%s</ul>" % "".join(
                "<li>Earlier: %s Later: %s %s</li>" % (esc(c["earlier"]), esc(c["later"]), ref(c["source"])) for c in f["corrections"])
        if f["open"]:
            extra += "<h4>Open</h4><ul>%s</ul>" % "".join("<li>%s</li>" % esc(o) for o in f["open"])
        if f["waits_for_jhan"]:
            extra += "<h4>Waits for jhan</h4><ul>%s</ul>" % "".join("<li>%s</li>" % esc(w) for w in f["waits_for_jhan"])
        out.append("<details><summary>Front %s: %d results. Who: %s</summary><p><b>Method.</b> %s</p><ul>%s</ul>%s</details>" % (
            esc(name), len(f["results"]), esc(f["who"]), esc(f["method"]), "".join(items), extra))
    # established
    out.append("<h3>What the records establish</h3>")
    out.append("<ol>%s</ol>" % "".join("<li>%s %s</li>" % (esc(e["text"]), ref(e["source"])) for e in fronts["established"]))
    out.append("<h3>What is open</h3>")
    out.append("<ol>%s</ol>" % "".join("<li>%s %s</li>" % (esc(e["text"]), ref(e["source"])) for e in fronts["open_questions"]))
    out.append("<h3>Statements that later work corrected, and records that disagree</h3>")
    rows = []
    for c in fronts["contradictions"]:
        rows.append(["%s %s" % (esc(c["a"]), ref(c["a_source"])), "%s %s" % (esc(c["b"]), ref(c["b_source"])), esc(c.get("newer", "")), esc(c.get("note", ""))])
    out.append(table(["Statement A", "Statement B", "Which is newer", "Note"], rows))
    waits = []
    for fid, name, _, _, _ in FRONTS:
        for w in by[fid]["waits_for_jhan"]:
            waits.append("<li><b>%s:</b> %s</li>" % (esc(name), esc(w)))
    out.append("<h3>Decisions that wait for jhan, from all fronts</h3>")
    out.append("<details><summary>%d items</summary><ul>%s</ul></details>" % (len(waits), "".join(waits)))
    nf = fronts.get("not_found", [])
    if nf:
        out.append("<h3>Looked for and not found in the records</h3><ul>%s</ul>" % "".join("<li>%s</li>" % esc(x) for x in nf))
    return "\n".join(out)


def chip_text(chip, word):
    w = word.strip()
    low = w.lower()
    cls = "differs" if low.startswith(("differs", "loss")) else "open" if low.startswith(("open", "not decided", "no verdict", "no result")) else "same"
    return '<span class="chip %s">%s</span>' % (cls, esc(w))

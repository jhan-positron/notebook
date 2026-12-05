#!/usr/bin/env python3
"""intel-amd-diff-20261202: the two-part layout of the result page (an investigation report).

Part 1 answers the question for a reader who knows the field. It must print on two US Letter pages, and it ends with
a rule labeled "End of part 1". Part 2 is the record: every check with its conditions, its result and its files, and
the source of every number of part 1.

gen_report.py calls build() of this file. The charts, the tables and the section texts of part 2 come from
report_text.py (T) and gen_report.py (G). Every number of a sentence comes from the read-outs through a {name}.
print_check.py of this folder prints the page and says on which page part 1 ends.

Words: finding = one statement of part 1 with its own heading. Check = one test or one read-out of stored runs.
Block = the time that the dot-product loop needs for 16 key tokens. Tick = one count of the CPU clock counter.
"""
import re

W1 = 720          # width of the figures of part 1 in px: the text width of a letter page with margins of 0.5 inch
RED = "#b3261e"   # the mark "first difference" (a status color, always with a text label)

CSS = """
/* The two-part layout. Part 1 has the text width of a letter page (720 px) on the screen too, so the screen shows
   the line breaks of the print. */
.part1 { font-size: 12.2px; line-height: 1.43; display: flex; flex-direction: column; gap: 6px; background: var(--panel);
  border: 1px solid var(--rule); border-radius: 6px; padding: 22px 26px 16px; max-width: 774px; box-sizing: border-box; min-width: 0; }
.part1 p, .part1 ul, .part1 ol { max-width: none; }
.part1 header { gap: 4px; } .part1 h1 { font-size: 20.5px; } .part1 .meta { font-size: 11px; line-height: 1.4; }
.part1 h2 { font-size: 13.4px; line-height: 1.3; margin: 1px 0 0; padding-top: 5px; border-top: 1px solid var(--rule); text-wrap: wrap; break-after: avoid; }
.part1 section { gap: 4px; }
.part1 .short { padding: 7px 13px 8px; gap: 3px; } .part1 .short h2 { border: 0; padding: 0; margin: 0; }
.part1 figure { padding: 6px 10px 6px; gap: 3px; break-inside: avoid; }
.part1 figure svg { min-width: 600px; font-variant-numeric: tabular-nums; }
.part1 figcaption { font-size: 10.9px; line-height: 1.38; }
.part1 .take { font-size: 11.8px; line-height: 1.38; }
.part1 details { padding: 2px 12px; font-size: 11.6px; } .part1 details > ul { margin-top: 5px; }
.part1 code { font-size: 11px; }
.endpart { display: flex; align-items: center; gap: 12px; font-family: var(--display); font-weight: 600; font-size: 12.6px; margin-top: 1px; break-inside: avoid; }
.endpart::before, .endpart::after { content: ""; flex: 1; border-top: 2px solid var(--ink); }
.parthead { display: flex; flex-direction: column; gap: 6px; }
.parthead h2 { font-size: 24px; margin: 0; }
h3 { font-family: var(--display); font-size: 15px; margin: 6px 0 0; }
.tag { display: inline-block; font-family: var(--body); font-size: 11.5px; font-weight: 600; line-height: 1.5; padding: 0 8px; border-radius: 999px;
  background: var(--note); border: 1px solid var(--rule); color: var(--ink); vertical-align: 2px; margin-right: 6px; white-space: nowrap; }
.rec table { table-layout: fixed; } .rec th:first-child, .rec td:first-child { min-width: 0; }
.rec th:nth-child(1) { width: 21%; } .rec th:nth-child(2) { width: 8%; } .rec th:nth-child(3) { width: 26%; } .rec th:nth-child(4) { width: 26%; }
.rec th:nth-child(5) { width: 19%; }
.src table { table-layout: fixed; } .src th:first-child, .src td:first-child { min-width: 0; }
.src th:nth-child(1) { width: 27%; } .src th:nth-child(2) { width: 33%; } .src th:nth-child(3) { width: 40%; }
@page { size: letter; margin: 0.5in; }
@media print {
  * { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  body { background: #ffffff; }
  .wrap { display: block; max-width: none; padding: 0; }
  .wrap > * { margin-bottom: 18px; }
  .part1 { border: 0; border-radius: 0; padding: 0; max-width: none; margin-bottom: 0; }
  .parthead { break-before: page; }
  /* Nothing may be wider than the paper: the browser would shrink the whole print, part 1 included. */
  .scroll { overflow: visible; }
  figure svg, .part1 figure svg { min-width: 0; }
  table { font-size: 10.4px; } td.num { white-space: normal; } th, td { padding-right: 6px; } td { overflow-wrap: anywhere; }
  table code, td .sub { font-size: inherit; }
  th:first-child, td:first-child { min-width: 0; }
  pre { white-space: pre-wrap; } p, ul, ol { max-width: none; }
  figure, tr { break-inside: avoid; } h2, h3 { break-after: avoid; }
  #tip { display: none; }
}
"""


# ---- small helpers ---------------------------------------------------------------------------------------------------
def mean_of(s):
    """'+108.0 ticks (+73.0 to +143.0 ticks)' -> '+108.0 ticks'."""
    return s.split(" (")[0]


def tx(x, y, s, size=10.4, anchor="start", fill="#1b1f24", weight=400, esc=None):
    return '<text x="%.1f" y="%.1f" font-size="%.1f" text-anchor="%s" fill="%s" font-weight="%d">%s</text>' % (
        x, y, size, anchor, fill, weight, esc(s))


def box(x, y, w, h, stroke, fill="#ffffff", sw=1.2, rx=4):
    return '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%d" fill="%s" stroke="%s" stroke-width="%.1f"/>' % (x, y, w, h, rx, fill, stroke, sw)


def arrow(x1, y, x2, color):
    """A horizontal arrow with a small head at x2."""
    d = 1 if x2 > x1 else -1
    head = "M%.1f %.1f L%.1f %.1f L%.1f %.1f Z" % (x2, y, x2 - 6 * d, y - 3.2, x2 - 6 * d, y + 3.2)
    return '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.3"/><path d="%s" fill="%s"/>' % (x1, y, x2 - 5 * d, y, color, head, color)


def svg1(h, body, aria, G):
    return '<div class="scroll"><svg viewBox="0 0 %d %d" role="img" aria-label="%s">%s</svg></div>' % (W1, h, G.esc(aria), "".join(body))


def fig(chart, take, caption):
    return '<figure>%s<p class="take">%s</p><figcaption>%s</figcaption></figure>' % (chart, take, caption)


# ---- the numbers of part 1 -------------------------------------------------------------------------------------------
def more_numbers(n, data, T, G):
    """Names that only this layout uses: the mean of an interval without its interval, a value without its unit,
    the length of one tick, and the load ranges."""
    for key in ("t10a_T_D0_blk", "t10a_T_D8_blk", "t10a_T_D0_layer", "t10a_T_D8_layer", "t10a_T_RA_blk", "t10a_T_RB_blk", "t10a_T_RB_layer",
                "t1_c", "t1_o", "t1b_i", "t2i_a_layer", "t2a_a_layer", "t2a_a_layer_us", "t3_XA", "t7_T_block", "t7_base_block",
                "t9a_N_blk", "t9a_D_blk", "t9a_T_blk", "t9a_K_blk", "t9a_X_blk", "t9i_T_blk", "t9i_X_blk"):
        n[key + "_m"] = mean_of(n[key])
    for key, name in (("t9i_T_blk", "t9i_T_v"), ("t9a_T_blk", "t9a_T_v")):
        n[name] = mean_of(n[key]).rsplit(" ", 1)[0]
    n["t10a_T_RB_layer_abs"] = n["t10a_T_RB_layer_m"].lstrip("+-")
    for machine in ("intel", "amd"):
        v, cnt = G.load_range(machine, [r for _, m, rs in T.run_lists(data) if m == machine for r in rs])
        for k, name in (("busy_all", "all"), ("busy_node0", "node0"), ("busy_node1", "node1")):
            if k in v:
                n["load_%s_%s" % (machine, name)] = "%.2f to %.2f %%" % v[k]
        n["load_%s_runs" % machine] = "%d" % cnt
    for key, name in (("test10_amd", "amd"), ("test10_intel", "intel")):
        c = data.get(key, {}).get("cells", {}).get("T")
        if c:
            n["tick_" + name] = "%.3f ns" % (1e9 / c["hz"])
    a = data.get("test2_amd", {}).get("A")
    if a:
        n["t2a_a_slow_m"] = "%.2f points" % a["slow"]["mean"]
    # Finding 3 says in fixed words that the intervals of 1 and 2 users include zero. Fail when the data stop saying so.
    for cell in ("N", "D"):
        bd = data.get("test9_amd", {}).get(cell, {}).get("block_diff_ticks")
        assert bd is None or bd["lo"] < 0.0 < bd["hi"], "test9_amd, cell %s: the interval does not include zero, change the text of finding 3" % cell
    return n


# ---- part 1: the texts -----------------------------------------------------------------------------------------------
META1 = ("tron PR 5666. Runs of 2026-12-02 and 2026-12-03 (UTC) on delphi-3b35 (Intel Xeon 6962P) and andoria-b1a3 (AMD EPYC 9654). "
         "Plan [Ref1], record [Ref2]. CPU load before the runs: {load_amd_all} of all CPUs on the AMD machine, {load_intel_all} on the "
         "Intel machine (other users, on the CPU socket that our runs did not use) [Ref5]. Page made %s.")
MORE_WORDS = [
    "<b>Root-cause work</b>: the earlier investigation of this loss on three AMD machines. Its record is [Ref7], and its handoff is [Ref3].",
    "<b>Finding</b>: one statement of part 1 with its own heading. <b>Check</b>: one test, or one read-out of stored runs. "
    "<b>Plan label</b>: the name of a check in the plan and in the files, such as test 2.",
]
OPENING = [
    "The cause is <b>not proved</b>: no test names the difference between the two systems that makes one attention layer of tron "
    "(the inference program under test) about 2 % slower on the AMD CPU only, when one work array starts 0 to 640 bytes after a memory "
    "page boundary (the slow offset).",
    "The narrowest supported finding: at that offset the stored key rows (K rows) reach the dot-product loop of the AMD CPU late, and "
    "a prefetch request in software (an instruction that asks the CPU to load data ahead) takes the layer time loss from "
    "{t10a_T_D0_layer_m} (microseconds) to {t10a_T_D8_layer_m} ({t10a_T_removed} less).",
    "The part of the AMD core that makes the rows late is not known.",
]
PREVIEW = ("<b>Why this answer follows.</b> (1) On the AMD CPU a prefetch request for the K rows removes the block difference between the "
           "two offsets. (2) The Intel CPU has no such loss in any tested condition. (3) The other tested differences between the two "
           "systems do not explain the loss. The test behind this finding was small: 4 rounds on one AMD machine. Its result is an "
           "observation. It is not a proof.")
FIX = ("<b>The fix is proposed, and this report does not verify it.</b> The dot-product loop of the attention code reads one K row for "
       "each key token. It is slow on the AMD CPU when the score array (the array that the softmax step writes) lies at the slow offset "
       "and one engine (a process of the production server) serves 4 or more users at the same time: some K rows are then not in the "
       "first-level cache when the loop reads them. The proposed change lets the loop ask for the K row that it reads 8 key tokens "
       "later, so that the row is loaded before the loop reaches it (Figure 1).")
FINDINGS = [
    ("f1", "Finding 1. On the AMD CPU a prefetch request for the K rows removes the block difference: {t10a_T_D0_blk_m} without it, "
           "{t10a_T_D8_blk_m} with it",
     ["The probe build (a test build with the offsets and the request as switches) ran on the AMD CPU with one engine and 4 users, "
      "at both offsets, without and with the request, in 4 rounds "
      "[Ref2]. A block is the time that the loop needs for 16 key tokens, in ticks of the CPU clock ({tick_amd}). Without the request "
      "{t10a_T_A0_slow} of the blocks are slow at the slow offset and {t10a_T_B0_slow} at the fast offset (a slow block takes at least "
      "1.5 times the usual block). With it the shares are {t10a_T_A8_slow} and {t10a_T_B8_slow}. Sampled reads of the root-cause work "
      "(the earlier investigation of this loss) agree: on two other machines with the same AMD CPU 8.1 % and 8.9 % of the reads of "
      "K rows miss the first-level cache at the slow offset, against 4.4 % and 4.3 % at a fast offset [Ref7].",
      "<b>Not tested.</b> Near the end of a memory page of K rows the request also asks for the first V data, and the test does not "
      "separate the two. The request also lowered the layer time at the fast offset by {t10a_T_RB_layer_abs}. A stored comparison with "
      "another probe build gave +0.03 us there [Ref7], and no run explains that gap."]),
    ("f2", "Finding 2. The Intel CPU has no such loss: {t2i_a_slow_a} of its blocks are slow at the slow offset and {t2i_a_slow_b} at "
           "the fast offset (AMD CPU: {t2a_a_slow_a} and {t2a_a_slow_b})",
     ["The same probe build ran on both CPUs with one engine and 4 users, in 8 pairs of runs (Figure 2) [Ref2]. No other Intel test "
      "shows a loss: the block difference is {t9i_T_blk} with 4 users and {t9i_X_blk} with 16 users, and one run at each of "
      "{scan_i_count} array offsets stays within {scan_i_lo} and {scan_i_hi} of the median.",
      "<b>Not tested.</b> AMX (an instruction set of the Intel CPU) is off in every Intel run, so that both CPUs run the same loop "
      "code. The production runs have AMX on. Only one Intel machine was tested, and other users kept its other CPU socket busy in every run."]),
    ("f3", "Finding 3. The other tested differences between the two systems do not explain it: the AMD CPU still loses {t1b_i_m} per layer "
           "with the run settings of the Intel runs ({t1_o_m} with its own)",
     ["Three are ruled out: the AMD CPU loses with the value of the Intel side (Figure 3) [Ref2] [Ref3]. Three are not supported: the "
      "check went against the explanation and does not cover every form of it. The AMD loss also needs load: the block difference "
      "is {t9a_N_blk_m} with 1 user and {t9a_D_blk_m} with 2 users (both intervals include zero), and {t9a_K_blk_m} with 8 users."]),
]
UNRESOLVED_HEAD = "Not resolved: which part of the AMD core makes the K rows late"
UNRESOLVED = [
    "One lead comes from counters of the root-cause work (exploring, AMD CPU only). At the slow offset 5.5 % fewer requests of the "
    "first-level stream prefetcher (a part of the AMD core that loads data ahead by itself) find their line in the second-level "
    "cache: 923 against 977 for each million multiply-add operations [Ref7]. The test that can name the part switches the hardware "
    "prefetchers off one by one. It needs root on an AMD machine [Ref1]. Also not explained: the {t10a_T_D8_layer_m} that stay "
    "with the request, the fall of the block difference from 8 to 16 users, and the {t10a_T_B8_slow} of AMD blocks that stay slow "
    "at both offsets.",
]
EDITS_HEAD = "File edit of the proposed fix (tron repository, not applied)"
EDITS = [
    "Update <code>h/tron/models/self_attention.hpp</code> so that the dot-product loop asks at each key token for the K row that it "
    "reads 8 tokens later, with one prefetch instruction for each cache line of that row. The draft was never pushed, and no test "
    "machine ran it. It still needs a corrected address arithmetic and a test with AMX on, among other points [Ref3].",
]


# ---- part 1: the figures ---------------------------------------------------------------------------------------------
def fig_request(data, n, G):
    """Figure 1: what the request changes in the loop (left), and the measured block time of the four settings (right)."""
    v = data.get("test10_amd", {}).get("cells", {}).get("T")
    if not v:
        return ""
    e, ORANGE, INK, MUTED, RULE = G.esc, G.ORANGE, G.INK, G.MUTED, G.RULE
    st, ct = v["settings"], v["contrasts"]
    h = 158
    b = ['<rect x="0" y="0" width="%d" height="%d" fill="#ffffff"/>' % (W1, h)]
    # left: the loop without and with the request
    b.append(tx(0, 10, "The loop over the K rows of one page", 10.4, weight=600, esc=e))
    cw, ch, x0 = 25.0, 16.0, 6.0
    for row, (y, title, note) in enumerate((
            (33.0, "Today: the loop reads the K row of key token i", ("At the slow offset some rows are not in the", "first-level cache yet, and the loop waits.")),
            (104.0, "With the request: it also asks for the row of token i + 8", ("That row is loaded before the loop reaches it.", ""))), 0):
        b.append(tx(x0, y - 6, title, 10.0, esc=e))
        for k in range(10):
            b.append(box(x0 + k * cw, y, cw - 2, ch, INK if k == 0 else MUTED, ORANGE if k == 0 else "#ffffff", 1.0, 2))
            b.append(tx(x0 + k * cw + (cw - 2) / 2, y + 11.5, "i" if k == 0 else ("+%d" % k), 9.0, "middle", "#ffffff" if k == 0 else MUTED,
                        600 if k == 0 else 400, esc=e))
        if row == 1:
            xa, xb = x0 + (cw - 2) / 2, x0 + 8 * cw + (cw - 2) / 2
            b.append('<path d="M%.1f %.1f V%.1f H%.1f V%.1f" fill="none" stroke="%s" stroke-width="1.3"/>' % (xa, y + ch, y + ch + 8, xb, y + ch + 5, INK))
            b.append('<path d="M%.1f %.1f L%.1f %.1f L%.1f %.1f Z" fill="%s"/>' % (xb, y + ch, xb - 3.2, y + ch + 6, xb + 3.2, y + ch + 6, INK))
            b.append(box(x0 + 8 * cw, y, cw - 2, ch, INK, "#fde3d3", 1.4, 2))
            b.append(tx(x0 + 8 * cw + (cw - 2) / 2, y + 11.5, "+8", 9.0, "middle", INK, 600, esc=e))
            b.append(tx(x0, y + ch + 21, note[0], 9.8, fill=MUTED, esc=e))
        else:
            b.append(tx(x0, y + ch + 12, note[0], 9.8, fill=MUTED, esc=e))
            b.append(tx(x0, y + ch + 23.5, note[1], 9.8, fill=MUTED, esc=e))
    # right: dumbbell of the mean block, ring = fast offset, dot = slow offset
    b.append('<line x1="276" y1="2" x2="276" y2="%d" stroke="%s" stroke-width="1"/>' % (h - 3, RULE))
    b.append(tx(290, 10, "Mean time of one block of 16 key tokens, AMD CPU, 4 users", 10.4, weight=600, esc=e))
    lo, hi, ax0, ax1 = 2300.0, 2550.0, 418.0, 608.0
    X = lambda val: ax0 + (ax1 - ax0) * (val - lo) / (hi - lo)
    top, rh = 26.0, 38.0
    val = lo
    while val <= hi + 1e-6:
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (X(val), top, X(val), top + 2 * rh, RULE))
        b.append(tx(X(val), top + 2 * rh + 11, "{:,.0f}".format(val), 9.2, "middle", MUTED, esc=e))
        val += 50.0
    b.append(tx((ax0 + ax1) / 2, top + 2 * rh + 22, "ticks of the CPU clock (one tick is %s)" % n["tick_amd"], 9.2, "middle", MUTED, esc=e))
    b.append(tx(666, top - 5, "layer time loss", 9.4, "middle", MUTED, esc=e))
    for i, (label, sa, sb, ck) in enumerate((("without the request", "A0", "B0", "D0"), ("with the request", "A8", "B8", "D8"))):
        cy = top + i * rh + rh / 2 + 4
        a, f = st[sa]["block"], st[sb]["block"]
        b.append(tx(290, cy + 3.5, label, 10.2, weight=600, esc=e))
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (X(f), cy, X(a), cy, ORANGE))
        b.append('<circle cx="%.1f" cy="%.1f" r="5" fill="#ffffff" stroke="%s" stroke-width="2"/>' % (X(f), cy, ORANGE))
        b.append('<circle cx="%.1f" cy="%.1f" r="5" fill="%s" stroke="#ffffff" stroke-width="1.5"/>' % (X(a), cy, ORANGE))
        gap = "%+.1f ticks" % ct[ck]["block"]["mean"]
        if X(a) - X(f) > 50:
            b.append(tx(X(f) - 9, cy + 3.5, "{:,.0f}".format(f), 9.4, "end", INK, esc=e))
            b.append(tx(X(a) + 9, cy + 3.5, "{:,.0f}".format(a), 9.4, "start", INK, esc=e))
            b.append(tx((X(a) + X(f)) / 2, cy - 8, gap, 10.0, "middle", INK, 600, esc=e))
        else:
            b.append(tx(X(a) + 9, cy + 3.5, "{:,.0f} and {:,.0f}".format(f, a), 9.4, "start", INK, esc=e))
            b.append(tx(X(a), cy - 8, gap, 10.0, "middle", INK, 600, esc=e))
        b.append(tx(666, cy + 3.5, "%+.2f us" % ct[ck]["layer_us"]["mean"], 10.4, "middle", INK, 600, esc=e))
    ly = h - 5
    b.append('<circle cx="295" cy="%.1f" r="4.2" fill="#ffffff" stroke="%s" stroke-width="1.8"/>' % (ly - 3.3, ORANGE))
    b.append(tx(304, ly, "fast offset (the array starts 2,304 bytes after a page boundary)", 9.4, fill=MUTED, esc=e))
    b.append('<circle cx="600" cy="%.1f" r="4.4" fill="%s"/>' % (ly - 3.3, ORANGE))
    b.append(tx(609, ly, "slow offset (512 bytes)", 9.4, fill=MUTED, esc=e))
    take = ("Figure 1. With the request the gap between the two offsets closes from %s to %s, and the layer time loss falls from %s to %s." % (
        n["t10a_T_D0_blk_m"], n["t10a_T_D8_blk_m"], n["t10a_T_D0_layer_m"], n["t10a_T_D8_layer_m"]))
    cap = "Left: a sketch of 10 K rows. Right: means of 4 rounds of the probe build. Layer time loss: slow offset minus fast offset."
    return fig(svg1(h, b, "The dot-product loop without and with a prefetch request for the K rows, and the mean block time of the AMD CPU "
                    "at the slow and the fast array offset in both cases", G), take, cap)


def fig_reproduce(data, n, G):
    """Figure 2: from the starting condition and the trigger to the symptom, on both CPUs, with the first difference marked."""
    ti, ta = data.get("test2_intel", {}).get("A"), data.get("test2_amd", {}).get("A")
    if not ti or not ta:
        return ""
    e, BLUE, ORANGE, INK, MUTED = G.esc, G.BLUE, G.ORANGE, G.INK, G.MUTED
    h = 112
    b = ['<rect x="0" y="0" width="%d" height="%d" fill="#ffffff"/>' % (W1, h)]
    for x, label in ((0, "Starting condition"), (163, "Trigger"), (318, "In the loop: blocks of 16 key tokens"), (545, "Symptom: one attention layer")):
        b.append(tx(x, 9, label, 9.8, fill=MUTED, weight=600, esc=e))
    b.append(box(0.6, 15, 140, 92, MUTED))
    for i, line in enumerate(("The same probe build", "on both CPUs.", "One engine, 4 users.", "The score array starts", "2,304 bytes after a", "page boundary.")):
        b.append(tx(8, 29 + i * 13.0, line, 10.0, esc=e))
    b.append(arrow(141, 61, 162, INK))
    b.append(box(163, 15, 132, 92, MUTED))
    for i, line in enumerate(("Move the array", "to 512 bytes after", "a page boundary.", "Nothing else", "changes.")):
        b.append(tx(171, 29 + i * 13.0, line, 10.0, esc=e))
    for (y, color, name, t) in ((15.0, BLUE, "Intel CPU", ti), (64.0, ORANGE, "AMD CPU", ta)):
        cy = y + 21.5
        b.append('<path d="M295 61 H306 V%.1f H312" fill="none" stroke="%s" stroke-width="1.3"/>' % (cy, INK))
        b.append('<path d="M318 %.1f L312 %.1f L312 %.1f Z" fill="%s"/>' % (cy, cy - 3.2, cy + 3.2, INK))
        first = t["slow"]["verdict"] != "same"
        b.append(box(318, y, 205, 43, RED if first else color, "#ffffff", 2.0 if first else 1.4))
        b.append(tx(326, y + 13, name, 10.0, fill=INK, weight=600, esc=e))
        b.append(tx(326, y + 25.5, "slow blocks: %.2f %%, then %.2f %%" % (t["slow"]["mean_b"], t["slow"]["mean_a"]), 10.0, esc=e))
        b.append(tx(326, y + 38, "first difference from expected" if first else "as expected: no change", 9.6,
                    fill=RED if first else MUTED, weight=600 if first else 400, esc=e))
        b.append(arrow(523, cy, 544, INK))
        b.append(box(545, y, 174, 43, color, "#ffffff", 1.4))
        b.append(tx(553, y + 13, "layer time %+.2f %%" % t["layer"]["mean"], 10.0, weight=600, esc=e))
        b.append(tx(553, y + 25.5, "(%+.2f to %+.2f %%), %+.2f us" % (t["layer"]["lo"], t["layer"]["hi"], t["layer_us"]["mean"]), 9.6, esc=e))
        verdict = t["layer"]["verdict"].split(",")[0]
        rule = {"same": "inside the %.2f %% limit: same", "differs": "beyond the %.2f %% limit: differs"}.get(verdict, "at the %.2f %% limit: open")
        b.append(tx(553, y + 38, rule % t["layer"]["limit"], 9.6, fill=MUTED, esc=e))
    take = "Figure 2. The same trigger adds %s of slow blocks on the AMD CPU and none on the Intel CPU." % n["t2a_a_slow_m"]
    cap = "8 pairs of runs for each CPU. Expected: the offset does not change the loop time. Limit: half of the loss of the nightly test."
    return fig(svg1(h, b, "From the starting condition and the trigger to the symptom on the Intel CPU and on the AMD CPU, with the share of "
                    "slow blocks and the layer time of each", G), take, cap)


def fig_narrow(data, n, G):
    """Figure 3: every checked difference between the two systems as one branch, with the observation and the status."""
    e, INK, MUTED, RULE = G.esc, G.INK, G.MUTED, G.RULE
    rows = [
        ("Run settings: 1 engine, 55 workers (CPU threads), 16 huge pages (Intel runs) against 2, 70 or 71, 44 (AMD runs)",
         "Check: the AMD CPU with the settings of the Intel runs. It still loses {t1b_i_m} per layer.", "ruled out", 0),
        ("Users on one engine: 4 in the first runs of both CPUs",
         "Check: 4 and 16 users. Block difference on Intel: {t9i_T_v} and {t9i_X_blk_m}. On AMD: {t9a_T_v} and {t9a_X_blk_m}.", "ruled out", 0),
        ("Linux kernel and C library versions, and the work on the second CPU socket",
         "Check: an AMD machine with the Intel versions loses too. The AMD CPU loses with an idle and with a busy second socket.", "ruled out", 0),
        ("First-level data cache of a core: 48 KiB on the Intel CPU, 32 KiB on the AMD CPU",
         "Check: the Intel CPU with 16 KiB of extra cache load. Its layer time still changes by {t3_XA_m} only.", "not supported", 1),
        ("Pace of the loop: {t2i_a_pace_b} per key token on the Intel CPU, {t2a_a_pace_b} on the AMD CPU",
         "Check: the AMD loop slowed to {t7_T_pace_b}. Block difference: {t7_T_block_m} ({t7_base_block_m} before). Its control is undecided.",
         "not supported", 1),
        ("Caches of the workers: est. 542 MiB on the Intel CPU, est. 358 MiB on the AMD CPU",
         "Check: Intel with 16 users ({t9i_X_rows} of rows in one decode step). Block difference: {t9i_X_blk_m}.", "not supported", 1),
        ("Hardware prefetchers (parts of a core that load data ahead): each vendor has its own set",
         "Check: a prefetch request in software on AMD. Block difference: {t10a_T_D0_blk_m} without it, {t10a_T_D8_blk_m} with it.",
         "kept, not proved", 2),
    ]
    rh, top = 26.0, 4.0
    h = int(top + len(rows) * rh + 38)
    b = ['<rect x="0" y="0" width="%d" height="%d" fill="#ffffff"/>' % (W1, h)]
    b.append('<line x1="9" y1="%.1f" x2="9" y2="%.1f" stroke="%s" stroke-width="1.6"/>' % (top + 4, top + len(rows) * rh + 12, INK))
    for i, (what, check, status, kind) in enumerate(rows):
        y = top + i * rh
        cy = y + 10
        b.append('<line x1="9" y1="%.1f" x2="20" y2="%.1f" stroke="%s" stroke-width="1.6"/>' % (cy, cy, INK))
        b.append('<circle cx="9" cy="%.1f" r="3.4" fill="%s"/>' % (cy, INK))
        b.append(tx(25, y + 9.5, what.format_map(n), 10.0, weight=600, esc=e))
        b.append(tx(25, y + 21.0, check.format_map(n), 9.8, fill=INK, esc=e))
        fill, ink, stroke = (("#eef2f6", INK, RULE), ("#ffffff", INK, MUTED), (INK, "#ffffff", INK))[kind]
        b.append('<rect x="622" y="%.1f" width="97" height="16" rx="8" fill="%s" stroke="%s" stroke-width="1"/>' % (y + 2, fill, stroke))
        b.append(tx(670.5, y + 13.3, status, 9.4, "middle", ink, 600, esc=e))
        if i:
            b.append('<line x1="25" y1="%.1f" x2="719" y2="%.1f" stroke="%s" stroke-width="1"/>' % (y - 1.5, y - 1.5, RULE))
    yb = top + len(rows) * rh + 2
    b.append(box(20, yb, 699, 32, INK, "#fdf1ea", 1.4))
    b.append(tx(28, yb + 13, "What is left: at the slow offset the AMD core does not load some K rows in time. Which part of the core does that is not known.",
                9.9, weight=600, esc=e))
    b.append(tx(28, yb + 25.5, "Not tested: the memory speed and the firmware settings of the two machines.", 9.8, esc=e))
    take = "Figure 3. One tested difference is left: at the slow offset the AMD core does not load some K rows in time."
    cap = "Block difference: mean block at the slow offset minus the fast offset. Cache sizes are estimates from reported sizes."
    return fig(svg1(h, b, "The differences between the Intel system and the AMD system that the tests checked, with the observation and the "
                    "status of each", G), take, cap)


# ---- part 2: the record ----------------------------------------------------------------------------------------------
PART2_INTRO = [
    "This part is the record behind part 1. It is written for a reader who checks the findings against their sources.",
    "The plan and the files name the checks by labels. The first table gives the label of each check, so that a reader can find it in the "
    "record [Ref2]. A cell is one load: a count of engines and users with one prompt length.",
    "Every interval is the mean of the pair differences plus and minus a factor times their standard deviation. The factor comes from the "
    "count of pairs: 0.62 for 16 pairs, 1.00 for 8 pairs, 1.29 for 6 pairs and 2.09 for 4 pairs [Ref2].",
]
CHECKS = [
    # time of the read (UTC), check, label of the plan, finding, conditions, result, read-out key, run names
    ("2026-12-02 19:45", "Probe build with block timers on the Intel CPU", "test 2", "2",
     "delphi-3b35, AMX off, one engine, 55 workers, 16 huge pages, 4 users, prompt 1024. Score array at 512 against 2,304 bytes. 8 pairs.",
     "Layer time {t2i_a_layer}, \"{t2i_a_layer_verdict}\". Slow blocks {t2i_a_slow_a} against {t2i_a_slow_b}. Mean block {t2i_a_block}.",
     "test2_intel", "H__Y__p51*, H__Y__p52*"),
    ("2026-12-02 20:29", "One run at each of 32 array offsets on the Intel CPU", "test 2b", "2",
     "The set-up of the row above. Offsets 0 to 3,968 bytes in steps of 128 bytes, one run each.",
     "All {scan_i_count} runs lie within {scan_i_lo} and {scan_i_hi} of their median. {scan_i_above} lie above the candidate limit of 1.17 %.",
     "scan_intel", "H__Y__p64000 to p64031"),
    ("2026-12-02 21:12", "Two engines and one engine on the AMD CPU", "test 1", "3",
     "andoria-b1a3, base build without block timers, both work arrays at 512 against 2,304 bytes, prompt 1024. Two engines with 4 users each "
     "(the control), and one engine with 4 users, 70 workers and 44 huge pages. 16 pairs each. Limit of the rule: 2.6 us.",
     "Two engines: {t1_c}, \"{t1_c_verdict}\". One engine: {t1_o}, \"{t1_o_verdict}\". One set of 4 pairs was noisy by its reference runs "
     "and ran once more, as the rule says. The read-out uses the sets {t1_sets}.",
     "test1", "G__E__p41*, H__E__p42*"),
    ("2026-12-02 21:22", "Extra load on the first-level cache of the Intel CPU", "test 3", "3",
     "delphi-3b35, probe build with extra reads, one engine, 4 users. Three settings: no extra reads, 4 extra reads for each key token over "
     "4 memory pages (16 KiB), and 4 extra reads in 1 page (the control). 8 pairs each.",
     "Layer time: {t3_base}, {t3_XA} and {t3_XB}. All three are \"same\" by the rule.",
     "test3_intel", "H__Y2__p53*, H__Y2__p54*, H__Y2__p55*"),
    ("2026-12-02 22:35", "The AMD CPU with the run settings of the Intel runs", "test 1b", "3",
     "andoria-b1a3, one engine, 55 workers, 16 huge pages, 4 users, both work arrays at 512 against 2,304 bytes. 16 pairs.",
     "{t1b_i}, \"{t1b_i_verdict}\". That is {t1b_ratio} times the loss with 70 workers and 44 huge pages.",
     "test1b", "I__B__p44*"),
    ("2026-12-02 23:13", "Probe build with block timers on the AMD CPU", "test 2, AMD side", "2",
     "andoria-b1a3, one engine, 70 workers, 44 huge pages, 4 users, prompt 1024. Score array at 512 against 2,304 bytes. 8 pairs.",
     "Layer time {t2a_a_layer} ({t2a_a_layer_us}), \"{t2a_a_layer_verdict}\". Slow blocks {t2a_a_slow_a} against {t2a_a_slow_b}. "
     "Mean block {t2a_a_block}.",
     "test2_amd", "H__Y__p46*, H__Y__p47*"),
    ("2026-12-03 00:14", "The AMD loop slowed to the pace of the Intel loop", "test 7", "3",
     "andoria-b1a3, probe build with waits, one engine, 4 users. Three settings: no wait, a wait at every key token, and the same total wait "
     "once per page visit (the control). 8 pairs each. Limit of the rule for the mean block: 37.0 ticks.",
     "Block difference: {t7_base_block} without a wait, {t7_T_block} with the wait at every key token (\"{t7_T_block_verdict}\"), "
     "{t7_V_block} with the control (\"{t7_V_block_verdict}\").",
     "test7_amd", "H__Y2__p56*, H__Y2__p57*, H__Y2__p58*"),
    ("2026-12-03 00:44", "4 and 16 users on the Intel CPU", "test 9, Intel side", "2, 3",
     "delphi-3b35, AMX off, one engine, prompt 2048, 1,024 generated tokens. {t9i_pairs} pairs for each count of users. Exploring.",
     "Block difference: {t9i_T_blk} with 4 users, {t9i_X_blk} with 16 users.",
     "test9_intel", "T__Y__p63*, X__Y__p66*"),
    ("2026-12-03 01:34", "1, 2, 4, 8 and 16 users on the AMD CPU", "test 9, AMD side", "3",
     "andoria-b1a3, one engine, 70 workers, 44 huge pages, prompt 2048, 1,024 generated tokens. {t9a_pairs} pairs for each count of users. Exploring.",
     "Block difference: {t9a_N_blk}, {t9a_D_blk}, {t9a_T_blk}, {t9a_K_blk} and {t9a_X_blk}.",
     "test9_amd", "N__Y__p61*, D__Y__p62*, T__Y__p63*, K__Y__p65*, X__Y__p66*"),
    ("2026-12-03 01:39", "The prefetch request on the Intel CPU", "test 10, Intel side", "other",
     "delphi-3b35, AMX off, one engine, the fast offset, without and with the request, 4 and 16 users. 8 pairs each. Exploring.",
     "Layer time with the request minus without it: {t10i_T_RB_layer} with 4 users, {t10i_X_RB_layer} with 16 users.",
     "test10_intel", "T__Y__p69*, X__Y__p70*"),
    ("2026-12-03 01:51", "The prefetch request on the AMD CPU", "test 10, AMD side", "1",
     "andoria-b1a3, one engine, 4 users, prompt 2048, both offsets, each without and with the request. 4 rounds. Exploring.",
     "Block difference between the offsets: {t10a_T_D0_blk} without the request, {t10a_T_D8_blk} with it. Layer time loss: "
     "{t10a_T_D0_layer} and {t10a_T_D8_layer}.",
     "test10_amd", "T__Y__p67*, T__Y__p68*"),
]
SOURCES = [
    # number of part 1, read-out key or None, field and calculation
    ("{t10a_T_D0_blk_m} and {t10a_T_D8_blk_m} (block difference without and with the request)", "test10_amd",
     "<code>cells.T.contrasts.D0.block</code> and <code>D8.block</code>: mean of the 4 round differences, slow offset minus fast offset."),
    ("{t10a_T_D0_layer_m} and {t10a_T_D8_layer_m} (layer time loss)", "test10_amd",
     "<code>cells.T.contrasts.D0.layer_us</code> and <code>D8.layer_us</code>."),
    ("{t10a_T_removed} (part of the loss that the request removes)", "test10_amd",
     "100 x (1 - D8.layer_us.mean / D0.layer_us.mean), from the values before rounding."),
    ("{t10a_T_A0_slow}, {t10a_T_B0_slow}, {t10a_T_A8_slow}, {t10a_T_B8_slow} (slow blocks)", "test10_amd",
     "<code>cells.T.settings.A0.slow</code>, <code>B0</code>, <code>A8</code>, <code>B8</code>: A is the slow offset, 8 is the request."),
    ("The four mean blocks of Figure 1", "test10_amd", "<code>cells.T.settings.A0.block</code>, <code>B0</code>, <code>A8</code>, <code>B8</code>."),
    ("{t10a_T_RB_layer_abs} lower (the request at the fast offset)", "test10_amd", "<code>cells.T.contrasts.RB.layer_us</code>: {t10a_T_RB_layer}."),
    ("{tick_amd} (one tick of the AMD CPU)", "test10_amd", "1e9 / <code>cells.T.hz</code>, the measured rate of the clock counter."),
    ("{t2i_a_slow_a} and {t2i_a_slow_b}, and the Intel boxes of Figure 2", "test2_intel",
     "<code>A.slow.mean_a</code> and <code>mean_b</code>, <code>A.layer</code> (percent of the fast offset) and <code>A.layer_us</code>."),
    ("{t2a_a_slow_a} and {t2a_a_slow_b}, {t2a_a_slow_m}, and the AMD boxes of Figure 2", "test2_amd",
     "<code>A.slow.mean_a</code>, <code>mean_b</code> and <code>mean</code>, <code>A.layer</code> and <code>A.layer_us</code>."),
    ("{t2i_a_pace_b} and {t2a_a_pace_b} (time of the loop for each key token)", "test2_intel",
     "<code>A.block.mean_b</code> x 1e9 / 16 / <code>A.hz</code>. The AMD value comes from the AMD read-out of the same test in the same way."),
    ("{t9i_T_blk_m} and {t9i_X_blk_m} (Intel CPU, 4 and 16 users), {t9i_X_rows}", "test9_intel",
     "<code>T.block_diff_ticks</code>, <code>X.block_diff_ticks</code>, <code>X.rows_mib_per_step</code>."),
    ("{scan_i_lo} and {scan_i_hi} (32 offsets)", "scan_intel", "Lowest and highest <code>table.&lt;offset&gt;.dev_percent</code>."),
    ("{t3_XA_m} (16 KiB of extra cache load)", "test3_intel", "<code>XA.layer</code>."),
    ("{t1_o_m} (one engine with its own settings)", "test1", "<code>one_engine</code>."),
    ("{t1b_i_m} (the run settings of the Intel runs)", "test1b", "<code>intel_setup</code>."),
    ("{t7_T_block_m} at {t7_T_pace_b}, {t7_base_block_m} before", "test7_amd",
     "<code>T.block</code> and <code>base.block</code>. The pace is <code>T.block.mean_b</code> x 1e9 / 16 / <code>T.hz</code>."),
    ("{t9a_N_blk_m}, {t9a_D_blk_m}, {t9a_T_blk_m}, {t9a_K_blk_m}, {t9a_X_blk_m} (AMD CPU, 1 to 16 users)", "test9_amd",
     "<code>N</code>, <code>D</code>, <code>T</code>, <code>K</code>, <code>X</code>: <code>block_diff_ticks</code>."),
    ("0 to 640 bytes (the slow range of array offsets on the AMD CPU)", "scan_amd",
     "A stored scan of the root-cause work with one run at each of 32 offsets: the 6 offsets from 0 to 640 lie {scan_a_slow_range} above "
     "the median on average (<code>table.&lt;offset&gt;.dev_percent</code>). The handoff gives the share of slow blocks by offset in its "
     "section 3.2 [Ref3]."),
    ("{load_amd_all} and {load_intel_all} (CPU load before the runs)", None,
     "The line <code>load:</code> of each run record, sampled for 5 s before the run: the lowest and the highest value over the "
     "{load_amd_runs} AMD runs and the {load_intel_runs} Intel runs of the load table of part 2 [Ref5]."),
    ("48 KiB and 32 KiB (first-level data cache of a core), and the run settings of Figure 3", None,
     "The cache sizes: the handoff, section 1.3, read from the machines [Ref3]. The run settings (engines, workers, huge pages): the "
     "designs of the tests in the record [Ref2]."),
    ("About 2 % (the size of the loss)", None,
     "The layer time differences in percent of the fast offset: {t1_c_pct} (two engines), {t1_o_pct} (one engine), {t2a_a_layer_m} "
     "(probe build) and {t10a_T_D0_layer_pct} (4 users at prompt 2048). The read-outs of the rows above hold them."),
    ("Est. 542 MiB and est. 358 MiB (caches of the workers)", None,
     "Intel: 55 workers x 2 MiB of second-level cache + 432 MiB of third-level cache. AMD: 70 workers x 1 MiB + 9 core groups x 32 MiB, "
     "when the 70 workers fill 9 groups of 8 cores. The cache sizes are read from the machines [Ref3]."),
    ("8.1 %, 8.9 %, 4.4 % and 4.3 % (reads of K rows that miss the first-level cache)", None,
     "The record of the root-cause work, section \"Result of D1\", row \"K-row reads that miss L1\": 8.11 and 8.90 at the slow place, "
     "4.41 and 4.27 at a fast place, on andoria-11 and andoria-07 [Ref7]."),
    ("923 against 977, and 5.5 % (requests of the first-level stream prefetcher)", None,
     "The record of the root-cause work, state row of 2026-12-01 18:19 UTC [Ref7]. Slow offset: (944.8 + 913.7 + 931 + 902.4) / 4 = 923.0. "
     "Fast offset: (987.5 + 964.5 + 985 + 970.6) / 4 = 976.9. 923.0 / 976.9 - 1 = -5.5 %. Unit: events for each million multiply-add operations."),
    ("+0.03 us (the stored comparison of the request at the fast offset)", None,
     "The record of the root-cause work, section \"Comparisons P1\" [Ref7]."),
]
CANDIDATES_INTRO = [
    "The plan counts the question as answered when one change removes the loss on the AMD CPU, or brings it to the Intel CPU, and that "
    "change is a named difference between the two systems [Ref1]. No test of this report reaches that.",
    "The table has one row for each difference. Figure 3 of part 1 shows the same rows in 7 groups. It says \"ruled out\" where the "
    "table says \"Not the difference\", and \"kept, not proved\" where the table says \"Open\".",
]
OTHER_INTRO = [
    "These checks support no finding of part 1 directly. They describe the loss on the AMD CPU, or they did not run.",
    "The prefetch request on the Intel CPU is such a check too. The first table of part 2 marks it with \"other\", and the section "
    "on the prefetch request holds its values.",
]
NOT_RUN = [
    "<b>The hardware prefetchers of the AMD CPU off, one by one</b> (test 4 of the plan). Not run: it needs a change of a CPU register, "
    "and the rules of andoria-b1a3 forbid that [Ref1].",
    "<b>Cache and prefetch counters on the Intel CPU</b> (test 5). Not run: counter access is closed for our account on delphi-3b35.",
    "<b>Which of the two settings, 55 workers or 16 huge pages, makes the loss {t1b_ratio} times larger</b> (the follow-up of test 1b). "
    "Its design is fixed, and it did not run in the window [Ref2].",
    "<b>The context length on the AMD CPU</b> (test 8). Its smoke runs showed a cap of the CPU work. It was replaced by the test with "
    "1 to 16 users before any run of it [Ref2].",
    "<b>The scan of 32 offsets on the AMD CPU with one engine</b> (the AMD side of test 2b, optional). Not run. The stored AMD scan "
    "used two engines and an older probe build.",
]
LEADS = [
    "<b>Sampled reads of K rows</b> (the root-cause work, 2026-11-30, exploring). On andoria-11 and andoria-07, two other machines with "
    "the AMD EPYC 9654, 8.11 % and 8.90 % of the sampled reads of K rows miss the first-level cache at the slow place, against 4.41 % "
    "and 4.27 % at a fast place [Ref7].",
    "<b>Counters of the AMD core</b> (the root-cause work, 2026-12-01, exploring). At the slow offset the requests of the first-level "
    "stream prefetcher that find their line in the second-level cache fall from 977 to 923 for each million multiply-add operations "
    "(-5.5 %). The lines that come into the first-level cache by demand from the third-level cache rise from 123 to 169 (+37.1 %). "
    "The requests of the first-level stride prefetcher that find their line in the second-level cache rise from 44 to 65 (+45.1 %). "
    "The state row of 2026-12-01 18:19 UTC holds these and the other events, with the 4 values of each side [Ref7].",
    "<b>The request at the fast offset</b> (the root-cause work, 2026-12-01). A comparison with another probe build and two engines "
    "gave +0.03 us for the request at the fast offset, with the verdict \"same\" [Ref7]. This report measured {t10a_T_RB_layer} "
    "with one engine and 4 users at prompt 2048. No run explains the gap.",
    "<b>The vendor texts</b> name the hardware prefetchers of both cores. The Intel text names a next-page prefetcher, and the AMD texts "
    "name none [Ref8]. No test of this report switched a prefetcher.",
]
# heading of report_text.build() -> (finding tag, new heading)
PART2_ORDER = [
    ("A prefetch request for the K rows", "Finding 1", "The prefetch request for the K rows, on both CPUs"),
    ("Inside the dot-product loop", "Finding 2", "Block timers in the dot-product loop of both CPUs"),
    ("One run at each of 32 offsets", "Finding 2", "One run at each of 32 array offsets"),
    ("Layer time at the slow offset against the fast offset", "Findings 2 and 3", "Every layer time comparison of both CPUs"),
    ("The other quantities of the block timers", None, None),
    ("The AMD loop at the pace of the Intel loop", "Finding 3", "The AMD loop at the pace of the Intel loop"),
    ("More users: more K and V rows in every decode step", "Findings 2 and 3", "1 to 16 users on one engine"),
]
OTHER_ORDER = [
    ("Where the difference sits inside a layer", "Other check", "Where the difference sits inside a layer"),
    ("How long one block takes on each CPU", "Other check", "How long one block takes on each CPU"),
]
TAIL_ORDER = ["Machine load during the runs", "What these tests cannot show", "Waits for jhan", "References"]


def old_sections(parts):
    """The sections of report_text.build() by their heading (h2, or the summary of a folded block)."""
    out = {}
    for p in parts:
        m = re.search(r"<h2>(.*?)</h2>", p, re.S) or re.search(r"<summary>(.*?)</summary>", p, re.S)
        if m:
            out[m.group(1)] = p
    return out


def retitle(section, old, tag, new):
    if new is None:
        return section
    return section.replace("<h2>%s</h2>" % old, '<h2><span class="tag">%s</span>%s</h2>' % (tag, new), 1)


def checks_table(data, n, G):
    rows = []
    for when, what, label, finding, cond, result, key, runs in CHECKS:
        f = data.get(key, {}).get("_file", "no read-out")
        src = "<code>%s</code><span class=\"sub\">runs <code>%s</code></span>" % (G.esc(f.replace(".json", "")), G.esc(runs))
        name = "%s<span class=\"sub\">plan label: %s</span><span class=\"sub\">read %s UTC</span>" % (G.esc(what), G.esc(label), when)
        rows.append([name, finding, G.esc(cond.format_map(n)), G.esc(result.format_map(n)), src])
    return '<div class="rec">%s</div>' % G.table(["Check", "Finding", "Conditions", "What it showed", "Read-out file and run files"], rows, num_from=99)


def sources_table(data, n, G):
    rows = []
    for what, key, how in SOURCES:
        f = ("<code>%s</code>" % G.esc(data[key]["_file"].replace(".json", ""))) if key and key in data else ("-" if key is None else "no read-out")
        rows.append([G.esc(what.format_map(n)), f, how.format_map(n)])
    return '<div class="src">%s</div>' % G.table(["Number in part 1", "Read-out file (JSON)", "Field, and the calculation of a derived value"], rows, num_from=99)


def build(data, T, G, made):
    """The whole page inside the wrapper, as a list of HTML strings."""
    old = old_sections(T.build(data, G))
    n = more_numbers(T.numbers(data), data, T, G)
    T.group_rows(data, n, G)
    paras, bullets = T.paras, T.bullets
    # ---- part 1 ----
    p1 = ['<header><h1>%s</h1><p class="meta">%s</p></header>' % (T.H1, (META1 % made).format_map(n))]
    p1.append('<section class="short"><h2>Short version</h2>%s</section>' % paras(OPENING, n))
    p1.append("<details><summary>Words used here</summary><ul>%s</ul></details>" % "".join("<li>%s</li>" % w for w in list(T.WORDS) + MORE_WORDS))
    p1.append("<section>%s</section>" % paras([PREVIEW, FIX], n))
    p1.append(fig_request(data, n, G))
    figures = {"f2": fig_reproduce(data, n, G), "f3": fig_narrow(data, n, G)}
    for key, head, texts in FINDINGS:
        p1.append("<section><h2>%s</h2>%s</section>" % (head.format_map(n), paras(texts, n)))
        if key in figures:
            p1.append(figures[key])
    p1.append("<section><h2>%s</h2>%s</section>" % (UNRESOLVED_HEAD, paras(UNRESOLVED, n)))
    p1.append("<section><h2>%s</h2>%s</section>" % (EDITS_HEAD, paras(EDITS, n)))
    p1.append('<div class="endpart" role="separator">End of part 1</div>')
    out = ['<div class="part1">%s</div>' % "\n".join(p1)]
    # ---- part 2 ----
    out.append('<div class="parthead"><h2>Part 2: the investigation record</h2>%s</div>' % paras(PART2_INTRO, n))
    out.append("<section><h2>The checks in the order of their reads</h2>%s%s</section>" % (
        "<p>Each row is one check with new runs. The read time under a check is the time of the state row of the record that holds the "
        "end of the queue and the one read [Ref2]. The read-out files are in the folder of [Ref4], as text and as JSON. The run files "
        "are in the folders of [Ref5]: a star in a run name stands for the last digits of the run number.</p>",
        checks_table(data, n, G)))
    out.append("<section><h2>Where every number of part 1 comes from</h2>%s%s</section>" % (
        "<p>The page code reads each value from the JSON file of the read-out and formats it. No number is typed into a sentence.</p>",
        sources_table(data, n, G)))
    out.append('<section><h2>Every candidate difference between the two systems, with its status</h2>%s<p>%s</p>%s</section>' % (
        paras(CANDIDATES_INTRO, n), T.ANSWER[-1].format_map(n), T.candidates_table(n, G)))
    for heading, tag, new in PART2_ORDER:
        if heading in old:
            out.append(retitle(old[heading], heading, tag, new))
    out.append("<section><h2>Other checks</h2>%s<h3>Leads from the root-cause work, with no new run</h3>%s<h3>Checks that did not run</h3>%s</section>" % (
        paras(OTHER_INTRO, n), bullets(LEADS, n), bullets(NOT_RUN, n)))
    for heading, tag, new in OTHER_ORDER:
        if heading in old:
            out.append(retitle(old[heading], heading, tag, new))
    for heading in TAIL_ORDER:
        if heading in old:
            out.append(old[heading])
    used = {h for h, _, _ in PART2_ORDER + OTHER_ORDER} | set(TAIL_ORDER) | {"Short version", "Words used here", 'Is "why only on the AMD CPU" answered?'}
    left = [h for h in old if h not in used]
    assert not left, "sections of report_text.build() without a place in the two-part layout: %s" % left
    return out

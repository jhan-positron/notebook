#!/usr/bin/env python3
"""Build pr5022-bisect.html: the investigation report of the block search of tron PR 5022 on the AMD CPU.

Words: tron = the inference program under test. PR 5022 = the tron change that came with the nightly build of
2026-11-26. Block = one of the 5 code changes of the PR that reach the server program. Block search = builds that
hold only a part of the blocks, compared in counted runs. The search ran in two directions: blocks added to the
commit before the PR, and blocks taken out of the PR (revert builds).

Shape of the page (skill report-investigation):
  part 1  the answer for a reader who knows the field: at most two letter pages, ends with the rule "End of part 1"
  part 2  the investigation record: every check, the source of every number of part 1, the code in full

Every number of the page is read from files of the record, never typed in:
  analysis-*.json, places.json, sampler-other-samples.json, load-*.json, engine-split.txt, l2-chain.log,
  queue-counted.log, l2/*.json, l2/*.txt, l2/logs/*.attnstats
      under intel-AMX/exec/results/pr5022-bisect-20261202/andoria-07
  README.md, code/*, patches/*
      under intel-AMX/exec/pr5022-bisect-20261202 (code/ is written by code-excerpts.py from the tron commits)
  summary.json
      under intel-AMX/exec/results/pr5022-bisect-20261202/asm-check-20261203 (written by asm-check.py: symbols, sizes and
      calls read from 12 compiled builds after three questions of jhan on 2026-12-03)
  page-before/pr5022-bisect.html, page-before/README.md
      under the same folder: copies of the page version of 2026-12-03 07:48 UTC and of the record of that time. The item
      "Fifth" of the list of errors (section I) quotes the faults of that version from them
  desk/desk-facts.json, source/source-reading.md, engine-split-601-604.txt, rounds-601-604.txt, collision-check-601-604.txt
      under intel-AMX/exec/results/pr5022-bisect-20261202/gate-off-20261204 (the evidence folder of the test of jhan of
      2026-12-04: the PR with "return false" in the gate function shape_ok, builds o and l, passes 601 to 604)
  kernel-pair-<pair>.txt, build-<letter>.txt, text-compare.txt
      under intel-AMX/exec/results/pr5022-bisect-20261202/build
Every code line of the page is copied from code/ and patches/. find() stops the script when a quoted line is not
in these files. need() stops the script when a verdict in the result files differs from the one the prose was
written for, so a new run cannot leave old prose beside new numbers. said() stops the script when a text that the
page takes from a record is not in that record. asm_checks() stops the script when summary.json does not hold what
the prose on the compiled builds says. gate_checks() does the same for desk-facts.json and for the passes 601 to 604.

Usage: python3 -B gen_page.py        (writes pr5022-bisect.html beside this script)
Then:  python3 -B print_check.py     (prints the page, counts the letter pages of part 1, checks the page break)
"""
import datetime
import glob
import html
import json
import math
import os
import re
import statistics

M = "\u2212"  # minus sign
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = "/home/jhan/workspace/intel-AMX"
# BISECT_OUT replaces the output file (layout tests). BISECT_ONLY=part2 hides part 1 (screenshot of part 2).
# BISECT_RES and BISECT_README replace the results folder and the README: a layout test with stand-in numbers, made
# before a queue has ended. Such a test needs BISECT_OUT, and its page carries a mark, so stand-in numbers never
# reach the real page.
REC = ROOT + "/exec/pr5022-bisect-20261202"
RES = os.environ.get("BISECT_RES", ROOT + "/exec/results/pr5022-bisect-20261202/andoria-07")
STAND_IN = "BISECT_RES" in os.environ or "BISECT_README" in os.environ
if STAND_IN and "BISECT_OUT" not in os.environ:
    raise SystemExit("gen_page.py: a layout test with stand-in numbers needs BISECT_OUT")
BUILD = ROOT + "/exec/results/pr5022-bisect-20261202/build"
LIMIT = 0.85         # percent: half of the nightly loss of Muse Glimmer
NIGHTLY_LOSS = 1.7   # percent: the loss of Muse Glimmer in the nightly test of the AMD machine
esc = html.escape


def stop(text):
    raise SystemExit("gen_page.py: " + text)


def load(name):
    return json.load(open(os.path.join(RES, name)))


SRC = {"EP": load("analysis-endpoint.json"), "SE": load("analysis-search.json"), "FX": load("analysis-fixed.json"),
       "S8": load("analysis-second.json"), "SB": load("analysis-same.json"), "RV": load("analysis-revert.json"),
       "RC": load("analysis-revert-copies.json"), "R8": load("analysis-revert-second.json"), "R2": load("analysis-revert-copies2.json"),
       "GO": load("analysis-gateoff.json")}
FILE = {"EP": "analysis-endpoint.json", "SE": "analysis-search.json", "FX": "analysis-fixed.json",
        "S8": "analysis-second.json", "SB": "analysis-same.json", "RV": "analysis-revert.json",
        "RC": "analysis-revert-copies.json", "R8": "analysis-revert-second.json", "R2": "analysis-revert-copies2.json",
        "GO": "analysis-gateoff.json"}
PASSES = {"EP": "101 to 104", "SE": "201 to 204", "FX": "301 to 304", "S8": "201 to 204 and 301 to 304", "SB": "401 to 404", "RV": "501 to 504",
          "RC": "501 to 504", "R8": "501 to 508", "R2": "505 to 508",   # RC: pairs read after the first look; R8: the two looks together; R2: the second look alone
          "GO": "601 to 604"}   # GO: the test of jhan of 2026-12-04, the PR with "return false" in the gate function shape_ok (README: "gate-off test")
PL = load("places.json")
LOADS = {"EP": load("load-endpoint.json"), "SE": load("load-search.json"), "FX": load("load-fixed.json"), "SB": load("load-same.json"),
         "RV": load("load-revert.json"), "R2": load("load-revert-second.json"), "GO": load("load-gateoff.json")}
SP_OTHER = load("sampler-other-samples.json")   # per sampler run: the samples that are not at the main stack pointer offset (sp-other-samples.py)
README = open(os.environ.get("BISECT_README", os.path.join(REC, "README.md")), encoding="utf-8").read()
README_FLAT = re.sub(r"\s+", " ", README)   # every line break as one blank: for a quoted sentence that runs over two lines of the file
ASM_DIR = ROOT + "/exec/results/pr5022-bisect-20261202/asm-check-20261203"
ASM = json.load(open(os.path.join(ASM_DIR, "summary.json"), encoding="utf-8"))   # the compiled builds, read by asm-check.py
GATE_DIR = ROOT + "/exec/results/pr5022-bisect-20261202/gate-off-20261204"   # evidence folder of the test of jhan of 2026-12-04
DESK = json.load(open(os.path.join(GATE_DIR, "desk", "desk-facts.json"), encoding="utf-8"))   # the builds o, l, g, n, C and D, read at the desk
ROUND1 = os.path.join(GATE_DIR, "apply-round1")   # data that was written after the review of the page of this test
SP_ALL = json.load(open(os.path.join(ROUND1, "sampler-other-samples-20-runs.json"), encoding="utf-8"))   # sp-other-samples.py, run again after the test: every sampler run
KERNEL_ENDS = json.load(open(os.path.join(ROUND1, "kernel-entry-exit-o-l.json"), encoding="utf-8"))   # entry code and exit code of the attention function in the builds o and l
SYM_OL = json.load(open(os.path.join(GATE_DIR, "desk", "symbol-compare-o-l.json"), encoding="utf-8"))   # the symbols of build o against those of build l
SYM_OG = json.load(open(os.path.join(GATE_DIR, "desk", "symbol-compare-o-g.json"), encoding="utf-8"))   # the symbols of build o against those of build g
CODE_OL = json.load(open(os.path.join(GATE_DIR, "desk", "code-compare-o-l.json"), encoding="utf-8"))    # the instructions of build o against those of build l
if not LIMIT * 2 == NIGHTLY_LOSS or any(d["cells"]["G"]["limit"] != LIMIT for d in SRC.values()):
    stop("the limit of the analysis files is not %.2f" % LIMIT)


def said(text, where=None, what="the README"):
    """Stop when a record does not hold this text. Returns the text."""
    if text not in (README if where is None else where):
        stop("%s does not hold the text %r" % (what, text))
    return text


# ----------------------------------------------------------------------------- data access
def pair(src, a, b):
    """The paired difference of build b against build a (percent of build a) over the passes of one analysis file."""
    r = SRC[src]["cells"]["G"]["pairs"].get("%s_%s" % (a, b))
    if not r or "lo" not in r:
        stop("no pair %s:%s in %s" % (a, b, FILE[src]))
    return r


def need(src, a, b, verdict):
    """Stop when the files do not hold the verdict that the prose states."""
    r = pair(src, a, b)
    if r["verdict"] != verdict:
        stop("prose expects \"%s\" for %s:%s of %s, the files say %s" % (verdict, a, b, src, r["verdict"]))
    return r


def rates(src, arm, passes=None):
    """The run rates of one build in tokens per second, one per pass."""
    v = SRC[src]["cells"]["G"]["rates"][arm]
    return [v[str(p)] for p in passes] if passes else [v[k] for k in sorted(v)]


def rate(src, arm, passes=None):
    return statistics.fmean(rates(src, arm, passes))


def pair_rates(src, a, b):
    """Mean rates of both builds of a pair over the passes of the pair."""
    r = pair(src, a, b)
    return rate(src, a, r["passes"]), rate(src, b, r["passes"])


def place(arm, what="s_pages"):
    """Offset in bytes (modulo 4,096) of the stack pointer or of an array, measured in the sampler run of the build."""
    row = PL[arm]
    if not (row.get("measured") and row["measured"].get("equal_to_prediction")):
        stop("no measured place for arm %s that equals the prediction" % arm)
    return row["measured"][what]


def pct(v):
    """+1.54 or −0.59, with the real minus sign."""
    text = "%.2f" % abs(v)
    return text if float(text) == 0 else ("+" if v >= 0 else M) + text


def n(v):
    return "{:,}".format(v)


def span(r):
    return "%s to %s" % (pct(r["lo"]), pct(r["hi"]))


def v(src, a, b, with_span=False):
    """The mean paired difference as text, e.g. "−2.89 %" or "−2.89 % (−3.37 to −2.42)"."""
    r = pair(src, a, b)
    return "%s %%" % pct(r["mean"]) + (" (%s)" % span(r) if with_span else "")


def pill_raw(r):
    """(colour class, word) of one pair. The word joins the verdict of analyze.py (against the limit) with its sign
    read-out (against 0): a pair whose whole interval is below 0 without being below the limit is a smaller loss."""
    verdict, below0 = r["verdict"], r["hi"] < 0
    if verdict == "loss":
        return "bad", "loss"
    if verdict == "stable":
        return "ok", "stable"
    if verdict == "gain":
        return "und", "gain"
    if verdict == "no loss of the nightly size":
        if r["lo"] > LIMIT:
            return "und", "gain"
        return ("und", "small loss") if below0 else ("ok", "no loss")
    if verdict == "open":
        return ("und", "partial loss") if below0 else ("und", "open")
    stop("unknown verdict %r" % verdict)


def pill_of(r):
    """(colour class, word) of one pair, after a check that the word list defines the word."""
    cls, text = pill_raw(r)
    if "<b>%s</b>" % text not in WORDS:
        stop("the word list does not define the pill word %r" % text)
    return cls, text


def pill(r):
    cls, text = pill_of(r)
    return '<span class="pill %s">%s</span>' % (cls, text)


def share_of_pr():
    """Percent of the loss of the whole PR that the second buffer alone gives, both read over the same 8 passes."""
    t, d = pair("S8", "C", "T"), pair("S8", "C", "D")
    if not (t["passes"] == d["passes"] and len(t["passes"]) == 8 and d["hi"] < 0):
        stop("no share: C:T and C:D need the same 8 passes and a loss of the PR")
    return 100.0 * t["mean"] / d["mean"]


# ----------------------------------------------------------------------------- the compiled builds (summary.json of asm-check.py)
ASM_ARMS = "CDSTUjgbnhfm"   # the 12 builds that asm-check.py read. Build j: the gate line in the code form of the PR, on the commit before the PR
GATE_FUNCTIONS = ("group_heads_ok", "shape_ok", "eligible")   # the compile-time condition that decides which model shapes get the AMX code
KERNELS = {"QK": "qk_rowmajor_128x4", "PV": "weights_times_v_128x4", "pack": "pack_q_group_128x4"}   # the three AMX kernels, as the word list names them


def asm(arm):
    """The facts of one compiled build in summary.json."""
    return ASM["builds"][arm]


def asm_fn(arm):
    """The attention function of Muse Glimmer in one compiled build, as asm-check.py read it."""
    return ASM["builds"][arm]["attention_function"]


def fact(key):
    """One fact that asm-check.py takes from the evidence files of the checks. asm-check.py checks that each file holds the text."""
    hits = [f for f in ASM["from_evidence"] if f["key"] == key]
    if len(hits) != 1:
        stop("summary.json holds %d facts with the key %r" % (len(hits), key))
    return hits[0]


def evidence(key):
    """Value of one fact of the evidence files."""
    return fact(key)["value"]


def kernel_bytes(arm, which, heads):
    """Size in bytes of one compiled function of an AMX kernel. which: "pv" or "qk". heads: 4, 16, or None for the function of before the template."""
    hits = [f["bytes"] for f in asm(arm)["%s_kernel_functions" % which] if f["template_argument"] == heads]
    if len(hits) != 1:
        stop("summary.json holds %d compiled functions of the %s kernel for %r heads in build %s" % (len(hits), which, heads, arm))
    return hits[0]


def amx_calls(arm):
    """Count of the calls of AMX functions (namespace tron::amx_attn_h128g4) in the attention function of one build."""
    return asm_fn(arm)["calls_into_amx_namespace"]["count"]


def asm_checks():
    """Stop when summary.json does not hold what the prose on the compiled builds says."""
    b, C, S, T = ASM["builds"], PL["C"], PL["S"], PL["T"]
    if list(b) != list(ASM_ARMS) or ASM["differences"] != 0 or ASM["comparisons"] <= 0:
        stop("summary.json does not hold the 12 builds of the text with 0 differences")
    said("made %d comparisons and found %d differences" % (ASM["comparisons"], ASM["differences"]), README_FLAT)
    if amx_calls("S") <= 0:
        stop("the attention function of build S holds no call of an AMX function; the text says that the gate line adds them")
    for arm in ASM_ARMS:
        row, f, p = b[arm], b[arm]["attention_function"], PL["S" if arm == "j" else arm]
        # no build holds a gate function as a symbol, and no attention function calls through a pointer
        if sorted(row["gate_symbols"]) != sorted(GATE_FUNCTIONS) or any(c != 0 for t in row["gate_symbols"].values() for c in t.values()) or f["indirect_calls"] != 0:
            stop("build %s holds a symbol of a gate function or an indirect call; the text says that no build does" % arm)
        # asm-check.py and the desk read (places.json) give the same sizes
        if (row["thread_local_block_bytes"], f["frame_bytes"], f["instructions"], f["s_pages_frame_byte"], f["dot_q_frame_byte"]) != (
                p["tls"], p["frame"], p["instructions"], p["s_byte"], p["q_byte"]):
            stop("summary.json and places.json give other sizes for build " + arm)
        # the calls of AMX functions come with the large stack frame, so with a gate that accepts 16 heads
        if f["frame_bytes"] not in (C["frame"], S["frame"]) or amx_calls(arm) != (amx_calls("S") if f["frame_bytes"] == S["frame"] else 0):
            stop("build %s: the calls of AMX functions do not come with the large stack frame; the text says they do" % arm)
        # two buffers of the PV kernel come with the large thread-local block
        if (row["thread_local_block_bytes"] not in (C["tls"], T["tls"]) or any(x["bytes"] != P_BYTES for x in row["buffers"])
                or len(row["buffers"]) != (2 if row["thread_local_block_bytes"] == T["tls"] else 1)):
            stop("build %s: the buffers of the PV kernel do not fit the size of the thread-local block" % arm)
    names = {arm: [(x["name"], x["template_argument"]) for x in b[arm]["buffers"]] for arm in ASM_ARMS}
    if (any(names[a] != [("P", None)] for a in "CSj") or any(names[a] != [("P", None), ("P_second", None)] for a in "TU")
            or any(names[a] != [("P", 4), ("P", 16)] for a in "Dghfm") or any(names[a] != [("pv_weights_one_buffer", None)] for a in "bn")
            or any(len(b[a]["pv_kernel_functions"]) != (1 if a in "CSTUj" else 2) for a in ASM_ARMS)):
        stop("the buffers or the compiled functions of the PV kernel are not those that the text states")
    sj = ASM["pairs"]["S_j"]
    if not (sj["equal"] and sj["first_differing_offset"] is None and sj["sha256_S"] == sj["sha256_j"] == b["S"]["sha256"] == b["j"]["sha256"]
            and sj["bytes_S"] == sj["bytes_j"] == sj["bytes_compared"] == b["S"]["bytes"] == b["j"]["bytes"]):
        stop("build j does not equal build S byte for byte; the text says it does")
    # build g: the second buffer without a caller of the 16-head function
    if evidence("references_to_the_16_head_pv_kernel_in_build_g") != 0 or amx_calls("g") != 0 or len(b["g"]["buffers"]) != 2:
        stop("build g is not as the text states: no reference to the 16-head PV kernel, and both buffers")
    # block 3: it changes the 16-head QK kernel only, and build h does not compile its header
    rows = evidence("debug_line_rows_of_amx_attn_transpose_hpp")
    if not (kernel_bytes("C", "qk", None) == kernel_bytes("D", "qk", 4) == kernel_bytes("h", "qk", 4) and kernel_bytes("h", "qk", 16) > kernel_bytes("D", "qk", 16)
            and rows["D"] > 0 and rows["h"] == 0 and asm_fn("h")["bytes"] == asm_fn("D")["bytes"]):
        stop("block 3 is not as the text states: 16-head QK kernel larger in build h, header not compiled into build h")
    # the gate line: stack objects, the frame bytes of the AMX arrays, and the run-time check that runs on every CPU
    amx_arrays = evidence("frame_bytes_of_the_amx_arrays")
    if not (evidence("gate_stack_objects") > S["frame"] - C["frame"] > 0
            and (amx_arrays["AMX output array amx_o"], amx_arrays["AMX score array s_pages"]) == (S["s_byte"], S["q_byte"])
            and asm_fn("S")["loop_per_key_token_instructions"] > asm_fn("C")["loop_per_key_token_instructions"]
            and evidence("key_token_loop_instructions") == {a: asm_fn(a)["loop_per_key_token_instructions"] for a in "SC"}
            and evidence("attention_statistics_amx_visits_in_the_sampler_runs") == 0 and evidence("attention_statistics_amx_available_false") > 0):
        stop("the facts on the gate line in summary.json are not those that the text states")
    # the prose writes these counts of the run-time check in the singular, and it says "one statistics file per server process and run"
    if any(evidence("gate_test_" + key) != 1 for key in ("calls_of_available_per_call", "byte_stores_per_call", "byte_compares_at_exit_per_call",
                                                         "byte_compares_per_query_token_and_page", "pointer_tests_per_query_token_and_page")):
        stop("a count of the run-time check that the gate line adds is not 1; the text says 1")
    objects = fact("gate_stack_objects")
    if sum(objects["parts"].values()) != objects["value"] or len(objects["parts"]) != 4:
        stop("the stack objects that the compiler adds for the gate line do not add up to the sum of summary.json")
    # the word list names the three AMX kernels: the attention function with the gate line calls each of them
    called = [re.sub(r"<\d+>$", "", name) for a in "SD" for name in asm_fn(a)["calls_into_amx_namespace"]["names"]]
    if any(called.count(name) != 2 for name in KERNELS.values()):
        stop("the attention function with the gate line does not call the three AMX kernels that the word list names")
    # the loop per key token: the text gives one count for the test build, one for the PR build and one for the reference
    if not asm_fn("S")["loop_per_key_token_instructions"] > asm_fn("D")["loop_per_key_token_instructions"] > asm_fn("C")["loop_per_key_token_instructions"]:
        stop("the loop per key token is not longest in the test build and shortest in the reference; the text lists the three counts in this order")
    # the gate line moves the score array by the same count of bytes with and without the second buffer
    if (place("S") - place("C")) % 4096 != (place("U") - place("T")) % 4096:
        stop("the gate line does not move the score array by the same count of bytes with and without the second buffer")
    # asm-check.py counted the statistics files before the test of 2026-12-04. stat_files() reads the files of that test.
    if evidence("attention_statistics_amx_available_false") != 2 * (len(LOGS) - len(GATE_RUNS)):
        stop("the count of the attention statistics files is not 2 per run; the text says one file per server process and run")


# ----------------------------------------------------------------------------- code: read the files of the record
class Row:
    """One line of code. kind: ctx (unchanged), add, del. no: its line number (new file; old file for del)."""

    def __init__(self, kind, no, text, hunk=0):
        self.kind, self.no, self.text, self.hunk = kind, no, text, hunk


def record_lines(path):
    """(header lines, body lines) of one file under the record folder. Header lines start with '# '."""
    raw = open(os.path.join(REC, path), encoding="utf-8").read().split("\n")
    if raw and raw[-1] == "":
        raw.pop()
    k = 0
    while k < len(raw) and raw[k].startswith("# "):
        k += 1
    return [l[2:] for l in raw[:k]], raw[k:]


def parse_diff(path):
    """Rows of a unified diff or of a patch file, with line numbers from the hunk headers."""
    _, lines = record_lines(path)
    rows, old, new, hunk, starts = [], None, None, -1, []
    for line in lines:
        m = re.match(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", line)
        if m:
            old, new, hunk = int(m.group(1)), int(m.group(3)), hunk + 1
            starts.append((new, int(m.group(4) or 1)))
            continue
        if old is None:
            continue   # the file header of the diff
        sign, text = line[:1], line[1:]
        if sign in (" ", ""):
            rows.append(Row("ctx", new, text, hunk))
            old, new = old + 1, new + 1
        elif sign == "+":
            rows.append(Row("add", new, text, hunk))
            new += 1
        elif sign == "-":
            rows.append(Row("del", old, text, hunk))
            old += 1
        else:
            stop("line of %s is not a diff line: %r" % (path, line))
    if not rows:
        stop("no diff rows in " + path)
    return rows, starts


def parse_numbered(path):
    """{line number: Row} of a file with numbered source lines ("<number><tab><text>")."""
    _, lines = record_lines(path)
    out = {}
    for line in lines:
        m = re.match(r"\s*(\d+)\t(.*)$", line)
        if m:
            out[int(m.group(1))] = Row("ctx", int(m.group(1)), m.group(2))
    return out


def find(rows, kind, text):
    """Index of the one row of this kind with exactly this text."""
    hits = [i for i, r in enumerate(rows) if r.kind == kind and r.text == text]
    if len(hits) != 1:
        stop("the code files hold %d %s rows with the text %r, the page needs exactly 1" % (len(hits), kind, text))
    return hits[0]


def expect(rows, i, kind, text):
    if not (rows[i].kind == kind and rows[i].text == text):
        stop("row %d of the code file is %s %r, the page expects %s %r" % (i, rows[i].kind, rows[i].text, kind, text))
    return i


IF, IF_HUNKS = parse_diff("code/pr5022.amx_attn_iface.hpp.diff")     # PR 5022, the header of the gate line
CP, CP_HUNKS = parse_diff("code/pr5022.amx_attn.cpp.diff")           # PR 5022, the AMX functions
GP, _ = parse_diff("patches/gate-line.patch")                        # test build: the gate line alone
BP, _ = parse_diff("patches/second-tls-buffer.patch")                # test build: a second buffer alone
OP, OP_HUNKS = parse_diff("patches/gate-return-false.patch")         # test of 2026-12-04, build o: the gate function returns false
LP, LP_HUNKS = parse_diff("patches/no-16-head-instantiations.patch") # test of 2026-12-04, build l: no explicit instantiation for 16 heads
SA = parse_numbered("code/before.self_attention.hpp.txt")            # the attention header before the PR
CODE_HEAD = {p: record_lines(p)[0] for p in ("code/pr5022.amx_attn_iface.hpp.diff", "code/pr5022.amx_attn.cpp.diff",
                                             "code/before.self_attention.hpp.txt", "code/check.txt")}
UNCHANGED = record_lines("code/check.txt")[1][0]
if not UNCHANGED.startswith("unchanged: the 69 lines stand in the file of commit 67a380d9c0"):
    stop("code/check.txt does not say that PR 5022 left the quoted block unchanged")


def is_comment(row):
    return re.match(r"\s*//", row.text) is not None


def code_lines_added(rows):
    """Added lines of a patch that are code, not comments."""
    return [r for r in rows if r.kind == "add" and not is_comment(r)]


GATE_LINES, BUFFER_LINES = len(code_lines_added(GP)), len(code_lines_added(BP))
if (GATE_LINES, BUFFER_LINES, len([r for r in GP if r.kind == "del"]), len([r for r in BP if r.kind == "del"])) != (1, 2, 1, 0):
    stop("the patch files do not hold 1 and 2 code lines")


def constant(name):
    """Value of an integer constant of the header diff, e.g. TILE_ROWS_16."""
    hits = [re.match(r"inline constexpr size_t %s = (\d+);$" % name, r.text) for r in IF if r.kind != "del"]
    hits = [m for m in hits if m]
    if len(hits) != 1:
        stop("constant %s not found once in the header diff" % name)
    return int(hits[0].group(1))


P_BYTES = constant("TILE_ROWS_16") * constant("PAGE_TOKENS_64") * 2   # uint16_t has 2 bytes


def gap_label(hidden, unit, crossed=0):
    """Text of a gap row: the hidden rows, and the file lines between two parts (hunks) of a diff when the gap crosses them."""
    k = len(hidden)
    word = "comment line" if k and all(is_comment(r) for r in hidden) else "line"
    text = "%d %s%s%s" % (k, word, "" if k == 1 else "s", unit) if k else ""
    if crossed:
        text += (" and " if text else "") + "%d file line%s outside the diff" % (crossed, "" if crossed == 1 else "s")
    return text + " not shown"


def excerpt(rows, spans, unit="", tags=None, keys=(), hunks=None):
    """Items of a code block: the rows of each span (first index, last index), with a gap row between two spans
    and at a border between two parts of a diff. tags: {index: note of the report}. keys: indexes of the rows in bold.
    hunks: (first new line, count of new lines) of every part of the diff, needed when a gap crosses a border."""
    def between(first_hunk, last_hunk):
        if first_hunk == last_hunk:
            return 0
        if hunks is None:
            stop("a code gap crosses two parts of a diff, and the hunk list is missing")
        return sum(hunks[h + 1][0] - (hunks[h][0] + hunks[h][1]) for h in range(first_hunk, last_hunk))

    items, prev = [], None
    for a, b in spans:
        if prev is not None:
            if a <= prev:
                stop("code spans overlap")
            crossed = between(rows[prev].hunk, rows[a].hunk)
            if a > prev + 1 or crossed:
                items.append(("gap", gap_label(rows[prev + 1:a], unit, crossed)))
        for i in range(a, b + 1):
            if i > a and rows[i].hunk != rows[i - 1].hunk:
                items.append(("gap", gap_label([], unit, between(rows[i - 1].hunk, rows[i].hunk))))
            items.append(("row", rows[i], (tags or {}).get(i), i in keys))
        prev = b
    return items


def numbered(first, last):
    """Rows first to last of the attention header before the PR, and a function that maps a line number to its index."""
    rows = [SA[k] for k in range(first, last + 1)]
    return rows, (lambda no: no - first)


TAG_PX, CODE_PX, ROW_PX = 4.9, 5.4, 660.0   # estimated width of a tag character and of a code character; inner row width


def code_block(title, items, small=False):
    """One block of a code figure: a title line and its rows. small: a smaller font, for a block with a line of more than 118 characters."""
    width = max([len(item[1].text) for item in items if item[0] == "row"] + [0])
    if width > (124 if small else 118):
        stop("a code line of %d characters does not fit into the block %r" % (width, title[:40]))
    out = ['<div class="cb%s"><div class="cbh">%s</div>' % (" small" if small else "", title)]
    for item in items:
        if item[0] == "gap":
            out.append('<div class="ln gap"><span class="no"></span><span class="sg"></span><span class="tx">\u22ee %s</span></div>' % item[1])
            continue
        _, row, tag, key = item
        if tag and len(row.text) * CODE_PX + len(re.sub(r"<[^>]+>", "", tag)) * TAG_PX + 30 > ROW_PX:
            stop("the note %r does not fit beside its code line" % tag)
        out.append('<div class="ln %s%s"><span class="no">%d</span><span class="sg">%s</span><span class="tx">%s</span>%s</div>' % (
            row.kind, " key" if key else "", row.no, {"add": "+", "del": "-", "ctx": ""}[row.kind], esc(row.text, quote=False),
            '<span class="tag">%s</span>' % tag if tag else ""))
    out.append('</div>')
    return "\n".join(out)


def code_figure(blocks):
    return '<!--c--><div class="code">\n' + "\n".join(blocks) + '\n</div><!--/c-->'


# ----------------------------------------------------------------------------- figure 2: the two code changes
F_IFACE = "h/tron/kernels/amx_attn_iface.hpp"
F_AMX = "src/tron/kernels/amx_attn.cpp"
F_ATTN = "h/tron/models/self_attention.hpp"
T_GATE_OLD = "  return model_head_size == HEAD_SIZE_128 && model_kv_mul == GROUP_HEADS_4;"
T_GATE_PR = "  return model_head_size == HEAD_SIZE_128 && group_heads_ok(model_kv_mul);"
T_GATE_TEST = "  return model_head_size == HEAD_SIZE_128 && (model_kv_mul == GROUP_HEADS_4 || model_kv_mul == 16);"
T_P = "  alignas(64) thread_local uint16_t P[TILE_ROWS_16][PAGE_TOKENS_64] = {};"
T_P2 = "  alignas(64) thread_local uint16_t P_second[TILE_ROWS_16][PAGE_TOKENS_64] = {};"
T_ASM = "  __asm__ volatile(\"\" : : \"r\"(&P_second[0][0]));"
T_SHAPE_OK = "constexpr bool shape_ok(size_t model_head_size, size_t model_kv_mul) noexcept {"
T_GATE_FALSE = "  return false;"
T_INST_16 = ("template void pack_q_group_128x4<GROUP_HEADS_16>(const bf16*, bf16*) noexcept;",   # the explicit instantiations for 16 heads
             "template void qk_rowmajor_128x4<GROUP_HEADS_16>(",
             "    const_k_row_major_plane_view, const bf16*, float*, size_t) noexcept;",
             "template void weights_times_v_128x4<GROUP_HEADS_16>(",
             "    const_v_vnni_plane_view, const float*, size_t, float*) noexcept;")


def gate_pr_spans():
    """Indexes in the header diff: the new helper group_heads_ok and the changed function shape_ok."""
    g = find(IF, "add", "constexpr bool group_heads_ok(size_t group_heads) noexcept {")
    expect(IF, g + 1, "add", "  return group_heads == GROUP_HEADS_4 || group_heads == GROUP_HEADS_16;")
    expect(IF, g + 2, "add", "}")
    s = find(IF, "ctx", "constexpr bool shape_ok(size_t model_head_size, size_t model_kv_mul) noexcept {")
    expect(IF, s + 1, "del", T_GATE_OLD)
    expect(IF, s + 2, "add", T_GATE_PR)
    expect(IF, s + 3, "ctx", "}")
    return g, s


def buffer_pr_spans():
    """Indexes in the diff of the AMX functions: the template head, the buffer P, the two instantiations."""
    w = find(CP, "add", "void weights_times_v_128x4(const_v_vnni_plane_view v_page,")
    expect(CP, w - 2, "add", "template <size_t group_heads>")
    expect(CP, w - 1, "add", "  requires(group_heads_ok(group_heads))")
    c = find(CP, "add", "  // A function template's thread_local exists once per instantiation, so a")
    expect(CP, c + 1, "add", "  // 4-head call never sees a 16-head call's rows. Note [Tile stores write 16")
    expect(CP, c + 2, "add", "  // rows] relies on that for its zero-row claim.")
    p = expect(CP, c + 3, "ctx", T_P)
    i4 = find(CP, "add", "template void weights_times_v_128x4<GROUP_HEADS_4>(")
    expect(CP, i4 + 1, "add", "    const_v_vnni_plane_view, const float*, size_t, float*) noexcept;")
    expect(CP, i4 + 2, "add", "template void weights_times_v_128x4<GROUP_HEADS_16>(")
    expect(CP, i4 + 3, "add", "    const_v_vnni_plane_view, const float*, size_t, float*) noexcept;")
    return w, c, p, i4


def gate_off_spans():
    """Indexes in the two patches of the test of 2026-12-04, after a check that each patch is the change that the text states.
    Patch of build o: the return line of shape_ok becomes "return false". Patch of build l: the explicit instantiations for 16 heads go.
    Returns (row of shape_ok, removed return line, added return line) of the first patch, and the removed rows of the second."""
    s = find(OP, "ctx", T_SHAPE_OK)
    d = expect(OP, s + 1, "del", T_GATE_PR)
    a = find(OP, "add", T_GATE_FALSE)
    expect(OP, a + 1, "ctx", "}")
    pr_s = find(IF, "ctx", T_SHAPE_OK)
    if ([r.text for r in code_lines_added(OP)] != [T_GATE_FALSE] or sum(1 for r in OP if r.kind == "del") != 1
            or (OP[s].no, OP[d].no) != (IF[pr_s].no, IF[pr_s + 2].no) or OP[a + 1].no - sum(1 for r in OP if r.kind == "add") + 1 != OP[d].no + 1):
        stop("patches/gate-return-false.patch is not the change of the one return line of shape_ok in the file of the PR commit")
    _, _, _, i4 = buffer_pr_spans()
    removed = [i for i, r in enumerate(LP) if r.kind == "del"]
    if ([LP[i].text for i in removed] != list(T_INST_16) or code_lines_added(LP)
            or (LP[removed[3]].no, LP[removed[4]].no) != (CP[i4 + 2].no, CP[i4 + 3].no)):
        stop("patches/no-16-head-instantiations.patch does not take out the three explicit instantiations for 16 heads, and nothing else")
    return s, d, a, removed


# Notes at the code lines of the two changes. Figure 2 of part 1 and the blocks K1 and K7 of part 2 use the same texts,
# with one exception: at the line of the buffer P, K7 keeps the size formula (16 x 64 x 2 bytes), and Figure 2 has NOTE_P.
NOTE_HELPER = "compile-time helper: leaves no code in the build"
NOTE_HEADS = "4 or 16 query heads per KV head"
NOTE_GATE = "the gate line: compile-time condition, no call"
NOTE_COMPILE_TIME = "at compile time: no call in a build"   # stands beside code lines of 83 and 84 characters
NOTE_P = "buffer <code>P</code>: %s bytes, one per compiled function" % n(P_BYTES)
NOTE_FOR_4 = "compiles the function for 4 heads, with its own <code>P</code>"
NOTE_FOR_16 = "compiles it for 16 heads, with its own <code>P</code>: the second <code>P</code>, +%s bytes" % n(P_BYTES)


def fig_code_part1():
    g, s = gate_pr_spans()
    # The closing braces of the two functions (rows g + 2 and s + 3) are not shown: their height pays for two lines of the caption.
    block_a = code_block('Change 1, the gate line <span>· PR 5022 · %s · stack frame of the attention function: %s \u2192 %s bytes</span>'
                         % (F_IFACE, n(PL["C"]["frame"]), n(PL["S"]["frame"])),
                         excerpt(IF, [(g, g + 1), (s, s + 2)], " of the diff", hunks=IF_HUNKS,
                                 tags={g: NOTE_HELPER, g + 1: NOTE_HEADS, s + 2: NOTE_GATE}, keys={s + 2}))
    d, a = find(GP, "del", T_GATE_OLD), find(GP, "add", T_GATE_TEST)
    block_b = code_block('Test build with the gate line alone <span>· patches/gate-line.patch · the same condition in %d code line, in place of line %d of the commit before the PR</span>'
                         % (GATE_LINES, GP[d].no), excerpt(GP, [(a, a)], " of the patch", keys={a}))
    w, c, p, i4 = buffer_pr_spans()
    block_d = code_block('Change 2, the second thread-local buffer <span>· PR 5022 · %s · thread-local block: %s \u2192 %s bytes</span>'
                         % (F_AMX, n(PL["C"]["tls"]), n(PL["T"]["tls"])),
                         excerpt(CP, [(w - 2, w), (c, p), (i4, i4 + 3)], " of the diff", hunks=CP_HUNKS,
                                 tags={w - 2: "the function becomes a template", p: NOTE_P, i4: NOTE_FOR_4, i4 + 2: NOTE_FOR_16}, keys={p}))
    bp, b1 = find(BP, "ctx", T_P), find(BP, "add", T_P2)
    expect(BP, b1 + 1, "add", T_ASM)
    block_e = code_block('Test build with a second buffer alone <span>· patches/second-tls-buffer.patch on the commit before the PR · %d code lines after the buffer <code>P</code> of line %d</span>'
                         % (BUFFER_LINES, BP[bp].no),
                         excerpt(BP, [(b1, b1 + 1)], " of the patch",
                                 tags={b1: "size and alignment of <code>P</code>", b1 + 1: "keeps the buffer in the build"}, keys={b1, b1 + 1}))
    return code_figure([block_a, block_b, block_d, block_e])


# ----------------------------------------------------------------------------- figure 4 (part 2): the 2 x 2 of the added changes
def fac_cell(name, arm, against=None, src="SE", extra="", attr=""):
    head = '<div class="nm"><span>%s</span><span class="by">byte %s</span></div>' % (name, n(place(arm)))
    if against is None:
        body = '<div class="big">reference</div><div class="sm"><b>%.2f</b> tokens per second</div>' % rate(src, arm)
        cls = "ref"
    else:
        r = pair(src, against, arm)
        body = ('<div class="big">%s %% %s</div><div class="sm"><b>%.2f</b> tokens per second</div><div class="sm">interval %s</div>'
                % (pct(r["mean"]), pill(r), pair_rates(src, against, arm)[1], span(r)))
        cls = {"bad": "lossc", "ok": "finec", "und": "openc"}[pill_of(r)[0]]
    return '<div class="cell %s"%s>%s%s%s</div>' % (cls, attr, head, body, extra)


def factorial_html():
    C, S, T = PL["C"], PL["S"], PL["T"]
    whole = pair("SE", "U", "D")
    tail = '<div class="sm vs">against the build with both changes:<br><b>%s %%</b> (%s) %s</div>' % (pct(whole["mean"]), span(whole), pill(whole))
    return "\n".join([
        '<div class="fac">',
        '<div></div>',
        '<div class="colh"><b>Gate line as before</b>stack frame %s bytes</div>' % n(C["frame"]),
        '<div class="colh"><b>Gate line of the PR (%d code line)</b>stack frame %s bytes (+%s)</div>' % (GATE_LINES, n(S["frame"]), n(S["frame"] - C["frame"])),
        '<div></div>',
        '<div class="colh"><b>All 5 code changes of PR 5022</b>both sizes as with both changes</div>',
        '<div class="rowh"><b>One thread-local buffer, as before</b>thread-local block %s bytes</div>' % n(C["tls"]),
        fac_cell("Commit before PR 5022", "C"),
        fac_cell("+ gate line", "S", "C"),
        '<div class="arrow" style="grid-row:span 2"><svg viewBox="0 0 26 60" aria-hidden="true"><path d="M2 30H21M15 24l6 6-6 6" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg></div>',
        fac_cell("PR 5022", "D", "C", extra=tail, attr=' style="grid-row:span 2"'),
        '<div class="rowh"><b>Second thread-local buffer (%d code lines)</b>thread-local block %s bytes (+%s)</div>' % (BUFFER_LINES, n(T["tls"]), n(T["tls"] - C["tls"])),
        fac_cell('+ second buffer <span class="np">\u00b7 8 passes</span>', "T", "C", src="S8"),
        fac_cell("+ both changes", "U", "C"),
        '</div>'])


# ----------------------------------------------------------------------------- figure 3: the path of the search
def chase_html(rows):
    """rows: (step and result, excluded by the step, what is left). The last row is the result."""
    fill = ["#cce3fd", "#b6d5f8", "#9dc8f7", "#6aabf1", "#338ced", "#1757ac"]
    out = ['<div class="chase">',
           '<div class="ch-h">Step and result</div><div class="ch-h">Excluded by the step</div>'
           '<div class="ch-h fun"></div><div class="ch-h">What is left</div>']
    last = len(rows) - 1
    for i, (test, ruled, left) in enumerate(rows):
        a, b = i * 7, (i + 1) * 7
        out.append('<div class="test">%s</div>' % test)
        out.append('<div class="out">%s</div>' % ('<span class="x">\u00d7</span>' + ruled if ruled else ""))
        out.append('<div class="fun"><i style="--c:%s;--a:%d%%;--b:%d%%"></i></div>' % (fill[min(i, 5)], a, b))
        out.append('<div class="left%s"><span>%s</span></div>' % (" cause" if i == last else "", left))
    out.append('</div>')
    return "\n".join(out)


def fig_chase():
    C, S, T = PL["C"], PL["S"], PL["T"]
    xr, yr = pair_rates("EP", "x", "y")
    cr, dr = pair_rates("EP", "C", "D")
    return chase_html([
        ("<b>1 · Reproduce.</b> Nightly builds (all models), Nov 25 → Nov 26: %.2f → %.2f tokens per second (%s). "
         "Our builds (2 models), commit before PR 5022 → PR 5022: %.2f → %.2f (%s)."
         % (xr, yr, v("EP", "x", "y"), cr, dr, v("EP", "C", "D")),
         "The 5 other commits of the nightly range: %s and %s, both stable" % (v("EP", "x", "C"), v("EP", "y", "D")),
         "PR 5022 alone, with 5 code changes (blocks)"),
        ("<b>2 · Desk read of the builds, no run.</b> Gate line: stack frame +%s bytes. Second buffer: thread-local block +%s bytes."
         % (n(S["frame"] - C["frame"]), n(T["tls"] - C["tls"])),
         "The blocks 3, 4 and 5 as movers of stack data",
         "2 changes that move the stack data"),
        ("<b>3 · Changes added to the commit before the PR (Finding %d).</b> Both: %s, and %s against the whole PR."
         % (F_BOTH, v("SE", "C", "U"), v("SE", "U", "D")),
         "Each change alone as the whole cause",
         "Both changes together are enough"),
        ("<b>4 · Changes taken out of the PR (Finding %d).</b> Without both: %s. "
         "Without block 3, 4 or 5: %s, %s, %s against the PR."
         % (F_OUT, v("RV", "C", "n"), v("RV", "D", "h"), v("RV", "D", "f"), v("RV", "D", "m")),
         "A loss from the rest of the PR",
         "<b>Whole loss:</b> gate line + second buffer"),
    ])


# ----------------------------------------------------------------------------- figure 1: every build, its blocks, its decode perf
GROUP_COLOUR = {"fast": "#257de0", "mid": "#00b894", "slow": "#f47230"}   # validated: validate_palette.py, light, all pairs


def place_group(arm):
    """Group of a build by the start byte of its score array."""
    s = place(arm)
    return "slow" if s == 512 else "mid" if s == 4032 else "fast"


FIG_COLS = ["1", "2", "2b", "3", "4", "5"]   # block 2 stands in two columns: its template code (2) and the second buffer that it creates (2b)
FIG_ROWS = [   # (arm of the README matrix, name of the row, dots: (arm, analysis file of its pair against the reference))
    ("C", "Commit before PR 5022", [("C", "SE"), ("Q", "SB"), ("V", "FX")]),
    ("S", "+ gate line · %d code line" % GATE_LINES, [("S", "SE"), ("K", "FX")]),
    ("T", "+ second buffer · %d code lines" % BUFFER_LINES, [("T", "S8")]),
    ("U", "+ both changes", [("U", "SE"), ("Z", "FX")]),
    ("D", "PR 5022", [("D", "SE"), ("W", "FX")]),
    ("g", "PR without the gate line", [("g", "RV")]),
    ("b", "PR without the second buffer", [("b", "RV")]),
    ("n", "PR without both", [("n", "RV")]),
    ("h", "PR without block 3", [("h", "RV")]),
    ("f", "PR without block 4", [("f", "RV")]),
    ("m", "PR without block 5", [("m", "RV")]),
]
FIG_STRIPS = {"S": "Code changes added to the commit before the PR", "D": "The whole PR, and code changes taken out of it"}
NIGHTLY_SETTING = 3968   # the C library setting of all test builds in the search ("Way A")


def matrix_rows():
    """(header cells, {arm: row}) of the README table of the builds against the blocks, after a check of its shape."""
    _, head, rows = readme_table("Which blocks each build holds")
    by_arm = {r[1]: r for r in rows}
    if list(by_arm) != list("CSTUD" + REVERT_ARMS) or [h[0] for h in head[4:9]] != ["1", "2", "3", "4", "5"]:
        stop("the README matrix of the builds and the blocks has other rows or columns than the page expects")
    if [h[2:] for h in head[4:9]] != [b["name"] for b in BLOCKS["blocks"]]:
        stop("the README matrix names the blocks in another way than blocks.json")
    return head, by_arm


def block_marks(arm):
    """The six marks of one build in the figure of the builds: in, no (not in) or out (taken out of the PR)."""
    one, two, three, four, five = matrix_rows()[1][arm][4:9]
    simple = {"in": "in", "in, test form": "in", "not in": "no", "taken out": "out"}
    second = {"in": "in", "part: second buffer only": "in", "in, one buffer": "out", "not in": "no"}
    if two not in second or any(c not in simple for c in (one, three, four, five)):
        stop("the README matrix holds a cell that the figure of the builds does not know (arm %s)" % arm)
    return [simple[one], "in" if two in ("in", "in, one buffer") else "no", second[two], simple[three], simple[four], simple[five]]


def dot_of(arm, src):
    """Rate, pair against the reference, and analysis file of one dot."""
    if arm == "C":
        return {"arm": arm, "rate": rate(src, "C", pair(src, "C", "S")["passes"]), "pair": None, "src": src}
    r = pair(src, "C", arm)
    return {"arm": arm, "rate": pair_rates(src, "C", arm)[1], "pair": r, "src": src}


def builds_svg():
    """Figure of part 1: one row per build, with the blocks that it holds and its change of decode perf against the reference."""
    W, MX0, PITCH, CELL, PX0, PX1, TOP, RH, SH, HI = 720, 204, 13, 10, 296, 652, 28, 14, 13, 0.6
    rows = [(arm, name, [dot_of(a, s) for a, s in dots]) for arm, name, dots in FIG_ROWS]
    pairs = [d["pair"] for _, _, dots in rows for d in dots if d["pair"]]
    lo = float(math.floor(min(r["lo"] for r in pairs)))
    if max(r["hi"] for r in pairs) > HI - 0.2:
        stop("an interval of the figure of the builds ends above %+.1f %%: the axis needs another right end" % (HI - 0.2))
    X = lambda t: PX0 + (t - lo) / (HI - lo) * (PX1 - PX0)
    xm = lambda d: X(d["pair"]["mean"] if d["pair"] else 0.0)
    bottom = TOP + RH * len(rows) + SH * len(FIG_STRIPS)
    s = []
    t = int(lo)
    while t <= 0:
        s.append('<line class="%s" x1="%.1f" x2="%.1f" y1="%d" y2="%d"/>' % ("zero" if t == 0 else "grid", X(t), X(t), TOP - 3, bottom + 3))
        s.append('<text class="tk" x="%.1f" y="%d" text-anchor="middle">%s</text>' % (X(t), bottom + 14, "0" if t == 0 else pct(t)[:-3]))
        t += 1
    # the limit line is drawn row by row, and it leaves out a row whose value label would lie on it
    def label_of(d):
        r = d["pair"]
        return ("%s %%" % pct(r["mean"]), X(r["hi"]) + 6) if r else ("reference", xm(d) + 8)
    limit = lambda y0, y1: s.append('<line class="lim" x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f"/>' % (X(-LIMIT), X(-LIMIT), y0, y1))
    covered = lambda dots: any(lx - 3 <= X(-LIMIT) <= lx + 6.0 * len(label) + 3 for label, lx in map(label_of, dots))
    limit(TOP - 3, TOP)
    limit(bottom, bottom + 3)
    s.append('<text class="tk" x="8" y="%d">change of decode perf against the reference, in percent</text>' % (bottom + 14))
    for k, c in enumerate(FIG_COLS):
        s.append('<text class="gl" x="%.1f" y="%d" text-anchor="middle">%s</text>' % (MX0 + k * PITCH + CELL / 2.0, TOP - 6, c))
    s.append('<text class="gl" x="8" y="%d">Our build (2 models)</text><text class="gl" x="%d" y="%d" text-anchor="end">blocks</text>' % (TOP - 6, MX0 - 6, TOP - 6))
    # the three groups of stack places, labelled above their columns
    for group in ("slow", "mid", "fast"):
        members = [d for _, _, dots in rows for d in dots if place_group(d["arm"]) == group]
        xs = [xm(d) for d in members]
        bytes_ = sorted(set(place(d["arm"]) for d in members))
        label = ("score array at byte " if group == "slow" else "at byte ") + " or ".join(n(b) for b in bytes_)
        s.append('<line x1="%.1f" x2="%.1f" y1="16" y2="16" stroke="%s" stroke-width="2" stroke-linecap="round"/>' % (min(xs) - 6, max(xs) + 6, GROUP_COLOUR[group]))
        s.append('<text class="gl" x="%.1f" y="11" text-anchor="middle">%s</text>' % ((min(xs) + max(xs)) / 2, label))
    y = TOP
    for k, (arm, name, dots) in enumerate(rows):
        if arm in FIG_STRIPS:
            s.append('<line class="grid" x1="0" x2="%d" y1="%.1f" y2="%.1f"/>' % (W, y + 2.5, y + 2.5))
            s.append('<text class="gh" x="8" y="%d">%s</text>' % (y + 11, FIG_STRIPS[arm]))
            limit(y, y + SH)
            y += SH
        cy = y + RH / 2.0
        if k % 2 == 0:
            s.append('<rect class="band" x="0" y="%d" width="%d" height="%d"/>' % (y, W, RH))
        if not covered(dots):
            limit(y, y + RH)
        s.append('<text class="rl" x="8" y="%.1f"><tspan class="rb">%s</tspan></text>' % (cy + 3.6, name))
        for j, mark in enumerate(block_marks(arm)):
            x0, y0 = MX0 + j * PITCH, cy - CELL / 2.0
            s.append('<rect class="m-%s" x="%.1f" y="%.1f" width="%d" height="%d" rx="2"><title>block %s: %s</title></rect>'
                     % (mark, x0, y0, CELL, CELL, FIG_COLS[j], {"in": "in the build", "no": "not in the build", "out": "taken out of the PR"}[mark]))
            if mark == "out":
                s.append('<line class="m-x" x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f"/>' % (x0 + 2.6, x0 + CELL - 2.6, cy, cy))
        for d in dots:
            colour, a, r = GROUP_COLOUR[place_group(d["arm"])], d["arm"], d["pair"]
            moved = PL[a]["setting"] != NIGHTLY_SETTING
            tip = "%s, score array at byte %s, C library setting %s: %.2f tokens per second" % (name, n(place(a)), n(PL[a]["setting"]), d["rate"])
            s.append("<g>")
            if r:
                tip += ", %s %% against the reference (97.5 %% interval %s), passes %s" % (pct(r["mean"]), span(r), PASSES[d["src"]])
                s.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" stroke="%s" stroke-width="2.4" stroke-linecap="round"/>' % (X(r["lo"]), X(r["hi"]), cy, cy, colour))
            label, lx = label_of(d)
            s.append("<title>%s</title>" % tip)
            if moved:
                s.append('<circle cx="%.1f" cy="%.1f" r="3.4" fill="#fff" stroke="%s" stroke-width="2"/>' % (xm(d), cy, colour))
            else:
                s.append('<circle cx="%.1f" cy="%.1f" r="4.2" fill="%s" stroke="#fff" stroke-width="1.4"/>' % (xm(d), cy, colour))
            s.append('<text class="vm" x="%.1f" y="%.1f">%s</text></g>' % (lx, cy + 3.6, label))
        y += RH
    return ('<svg viewBox="0 0 %d %d" role="img" aria-label="Eleven builds. For each one: the blocks of PR 5022 that it holds, and its change of decode perf against the reference with the 97.5 percent interval.">\n'
            % (W, bottom + 20) + "\n".join(s) + "\n</svg>")


# ----------------------------------------------------------------------------- figures 5 to 7 (part 2): every pair
FOREST = [
    {"head": "End-point check \u00b7 passes 101 to 104", "src": "EP",
     "rows": [("x", "y", "x \u2192 y \u00b7 nightly builds (all models): Nov 25 \u2192 Nov 26"),
              ("C", "D", "C \u2192 D \u00b7 our builds (2 models): commit before \u2192 PR 5022"),
              ("y", "D", "y \u2192 D \u00b7 nightly build of Nov 26 \u2192 our build of PR 5022"),
              ("x", "C", "x \u2192 C \u00b7 nightly build of Nov 25 \u2192 our build of the commit before")]},
    {"head": "Code changes added to the commit before the PR · passes 201 to 204", "src": "SE",
     "rows": [("C", "S", "C \u2192 S \u00b7 + gate line"),
              ("C", "T", "C \u2192 T \u00b7 + second thread-local buffer"),
              ("C", "U", "C \u2192 U \u00b7 + both changes"),
              ("C", "D", "C \u2192 D \u00b7 PR 5022"),
              ("S", "U", "S \u2192 U \u00b7 gate line \u2192 both changes"),
              ("T", "U", "T \u2192 U \u00b7 second buffer \u2192 both changes"),
              ("U", "D", "U \u2192 D \u00b7 both changes \u2192 PR 5022"),
              ("D", "E", "D \u2192 E \u00b7 PR 5022 \u2192 second copy of the same build"),
              ("C", "E", "C \u2192 E \u00b7 commit before \u2192 second copy of the PR build"),
              ("U", "E", "U \u2192 E \u00b7 both changes \u2192 second copy of the PR build")]},
    {"head": "Second look of the rule \u00b7 8 passes (201 to 204 and 301 to 304)", "src": "S8",
     "rows": [("C", "T", "C \u2192 T \u00b7 + second thread-local buffer"),
              ("C", "D", "C \u2192 D \u00b7 PR 5022"),
              ("D", "E", "D \u2192 E \u00b7 PR 5022 \u2192 second copy of the same build")]},
    {"head": "Passes 301 to 304 \u00b7 4 more passes of the rule, and the fixed-place runs (\u25cb extra, not asked for)", "src": "FX",
     "rows": [("C", "D", "C \u2192 D \u00b7 PR 5022"),
              ("C", "T", "C \u2192 T \u00b7 + second thread-local buffer"),
              ("D", "E", "D \u2192 E \u00b7 PR 5022 \u2192 second copy of the same build"),
              ("C", "V", "C \u2192 V \u00b7 no code change, score array moved to byte 512", "FX", True),
              ("C", "K", "C \u2192 K \u00b7 + gate line, moved to the place of the PR build", "FX", True),
              ("K", "D", "K \u2192 D \u00b7 gate line at the PR place \u2192 PR 5022", "FX", True),
              ("V", "K", "V \u2192 K \u00b7 old stack frame \u2192 new stack frame, both at byte 512", "FX", True),
              ("C", "W", "C \u2192 W \u00b7 PR 5022, score array moved to byte 1,984", "FX", True),
              ("C", "Z", "C \u2192 Z \u00b7 + both changes, moved to byte 1,984", "FX", True),
              ("D", "W", "D \u2192 W \u00b7 PR 5022: byte 512 \u2192 byte 1,984", "FX", True)]},
    {"head": "Same-build check \u00b7 passes 401 to 404 (\u25cb extra, not asked for)", "src": "SB",
     "rows": [("C", "Q", "C \u2192 Q \u00b7 reference build moved to the second-buffer place", "SB", True),
              ("Q", "T", "Q \u2192 T \u00b7 moved build \u2192 second-buffer build, one place", "SB", True),
              ("C", "T", "C → T · + second thread-local buffer", "SB", True)]},
    {"head": "Code changes taken out of the PR · passes 501 to 504", "src": "RV",
     "rows": [("C", "D", "C → D · PR 5022"),
              ("C", "g", "C → g · PR without the gate line"),
              ("C", "b", "C → b · PR without the second buffer"),
              ("C", "n", "C → n · PR without both"),
              ("C", "h", "C → h · PR without block 3"),
              ("C", "f", "C → f · PR without block 4"),
              ("C", "m", "C → m · PR without block 5"),
              ("D", "g", "D → g · PR → PR without the gate line"),
              ("D", "b", "D → b · PR → PR without the second buffer"),
              ("D", "n", "D → n · PR → PR without both"),
              ("D", "h", "D → h · PR → PR without block 3"),
              ("D", "f", "D → f · PR → PR without block 4"),
              ("D", "m", "D → m · PR → PR without block 5"),
              ("D", "E", "D → E · PR 5022 → second copy of the same build")]},
    {"head": "Passes 501 to 504 · pairs against the second copy of the PR build, read after the results (no test)", "src": "RC",
     "rows": [("C", "E", "C → E · commit before → second copy of the PR build"),
              ("E", "h", "E → h · second copy of the PR → PR without block 3"),
              ("E", "f", "E → f · second copy of the PR → PR without block 4"),
              ("E", "m", "E → m · second copy of the PR → PR without block 5")]},
    {"head": "Second look of the rule · 8 passes (501 to 508) (○ extra: the builds h and m had no open pair)", "src": "R8",
     "rows": [("D", "E", "D → E · PR 5022 → second copy of the same build"),
              ("D", "f", "D → f · PR → PR without block 4"),
              ("E", "f", "E → f · second copy of the PR → PR without block 4"),
              ("D", "h", "D → h · PR → PR without block 3", "R8", True),
              ("E", "h", "E → h · second copy of the PR → PR without block 3", "R8", True),
              ("D", "m", "D → m · PR → PR without block 5", "R8", True),
              ("E", "m", "E → m · second copy of the PR → PR without block 5", "R8", True),
              ("C", "D", "C → D · PR 5022"),
              ("C", "E", "C → E · second copy of the PR build"),
              ("C", "f", "C → f · PR without block 4"),
              ("C", "h", "C → h · PR without block 3", "R8", True),
              ("C", "m", "C → m · PR without block 5", "R8", True)]},
    {"head": "Passes 505 to 508 · four copies of the PR build, and the builds without block 3, 4 or 5 (○ extra, not asked for)", "src": "R2",
     "rows": [("C", "D", "C → D · PR 5022, first copy (memory node 1)"),
              ("C", "r", "C → r · PR 5022, third copy (node 1)", "R2", True),
              ("C", "E", "C → E · PR 5022, second copy (node 0)"),
              ("C", "s", "C → s · PR 5022, fourth copy (node 0)", "R2", True),
              ("C", "h", "C → h · PR without block 3 (node 0)", "R2", True),
              ("C", "f", "C → f · PR without block 4 (node 0)"),
              ("C", "m", "C → m · PR without block 5 (node 0)", "R2", True),
              ("D", "r", "D → r · first copy → third copy, both on node 1", "R2", True),
              ("E", "s", "E → s · second copy → fourth copy, both on node 0", "R2", True),
              ("D", "E", "D → E · first copy (node 1) → second copy (node 0)"),
              ("D", "s", "D → s · first copy (node 1) → fourth copy (node 0)", "R2", True),
              ("r", "s", "r → s · third copy (node 1) → fourth copy (node 0)", "R2", True),
              ("E", "r", "E → r · second copy (node 0) → third copy (node 1)", "R2", True),
              ("D", "f", "D → f · first copy → PR without block 4"),
              ("r", "f", "r → f · third copy → PR without block 4", "R2", True),
              ("E", "f", "E → f · second copy → PR without block 4"),
              ("s", "f", "s → f · fourth copy → PR without block 4", "R2", True),
              ("D", "h", "D → h · first copy → PR without block 3", "R2", True),
              ("r", "h", "r → h · third copy → PR without block 3", "R2", True),
              ("E", "h", "E → h · second copy → PR without block 3", "R2", True),
              ("s", "h", "s → h · fourth copy → PR without block 3", "R2", True),
              ("D", "m", "D → m · first copy → PR without block 5", "R2", True),
              ("r", "m", "r → m · third copy → PR without block 5", "R2", True),
              ("E", "m", "E → m · second copy → PR without block 5", "R2", True),
              ("s", "m", "s → m · fourth copy → PR without block 5", "R2", True)]},
    # the test of jhan of 2026-12-04. Its figure stands in section G (p2_gateoff), not in section L
    {"head": "Test of 2026-12-04 · passes 601 to 604 · return false in the gate function (○ extra: build l, not asked for)", "src": "GO",
     "rows": [("C", "D", "C → D · PR 5022"),
              ("C", "g", "C → g · PR without the gate line"),
              ("C", "o", "C → o · PR with return false, first copy"),
              ("C", "p", "C → p · PR with return false, second copy"),
              ("C", "l", "C → l · return false, no 16-head instantiations", "GO", True),
              ("g", "o", "g → o · PR without the gate line → PR with return false"),
              ("o", "p", "o → p · first copy → second copy of one build"),
              ("o", "l", "o → l · return false → also no 16-head instantiations", "GO", True)]},
]


def rows_of(g):
    """(first arm, second arm, label, source, ring) of every row of one group. ring = True marks an extra run."""
    return [(r[0], r[1], r[2], r[3] if len(r) > 3 else g["src"], len(r) > 4 and r[4]) for r in g["rows"]]


FOREST_PARTS = [   # (sources of the groups, caption text)
    (("EP", "SE", "S8", "FX", "SB"), "The pairs of the passes 101 to 404: the end-point check, the code changes added to the commit before the PR, and the stack place."),
    (("RV", "RC"), "The pairs of the passes 501 to 504: code changes taken out of the PR."),
    (("R8", "R2"), "The pairs of the second look: the passes 501 to 508 together, and the passes 505 to 508 with four copies of the PR build."),
]


def forest_svg(sources):
    PX0, PX1, VX, RH, HH, AXH = 330, 520, 528, 15, 17, 20
    FOREST = [g for g in globals()["FOREST"] if g["src"] in sources]
    if [g["src"] for g in FOREST] != list(sources):
        stop("the figure of the pairs does not find its groups %r" % (sources,))
    got = [pair(src, a, b) for g in FOREST for a, b, _, src, _ in rows_of(g)]
    lo = float(math.floor(min([-1.0] + [r["lo"] for r in got])))
    hi = float(math.ceil(max([1.0] + [r["hi"] for r in got])))
    X = lambda t: PX0 + (t - lo) / (hi - lo) * (PX1 - PX0)
    ph = sum(HH + RH * len(g["rows"]) for g in FOREST)
    s = []
    t = int(lo)
    while t <= hi:
        s.append('<line class="%s" x1="%.1f" x2="%.1f" y1="%d" y2="%d"/>' % ("zero" if t == 0 else "grid", X(t), X(t), HH, ph + 3))
        s.append('<text class="tk" x="%.1f" y="%d" text-anchor="middle">%s</text>' % (X(t), ph + 13, "0" if t == 0 else pct(t)[:-3]))
        t += 1
    s.append('<text class="tk" x="17" y="%d">change of decode perf in percent (to the left: slower)</text>' % (ph + 13))
    y = 0
    for g in FOREST:
        s.append('<rect class="band" x="0" y="%d" width="720" height="%d" rx="2"/>' % (y, HH - 2))
        s.append('<text class="hd" x="6" y="%d">%s</text>' % (y + 11, g["head"]))
        y += HH
        for a, b, label, src, ring in rows_of(g):
            r = pair(src, a, b)
            cy = y + RH / 2
            s.append('<g><title>%s: %s %% (97.5 %% interval %s), %d passes, verdict "%s"</title>' % (label, pct(r["mean"]), span(r), r["n"], r["verdict"]))
            s.append('<rect x="0" y="%d" width="720" height="%d" fill="transparent"/>' % (y, RH))
            s.append('<text class="rl" x="17" y="%.1f">%s</text>' % (cy + 3.6, label))
            for lim in ([-LIMIT, LIMIT] if r.get("two_sided") else [-LIMIT]):
                s.append('<line class="lim" x1="%.1f" x2="%.1f" y1="%d" y2="%d"/>' % (X(lim), X(lim), y + 1, y + RH - 1))
            s.append('<line class="iv" x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f"/>' % (X(r["lo"]), X(r["hi"]), cy, cy))
            s.append('<circle class="%s" cx="%.1f" cy="%.1f" r="%s"/>' % (("ring", X(r["mean"]), cy, "3.4") if ring else ("pt", X(r["mean"]), cy, "4")))
            s.append('<text class="vm" x="%d" y="%.1f">%s %%</text>' % (VX, cy + 3.6, pct(r["mean"])))
            s.append('<text class="vi" x="%d" y="%.1f">%s</text>' % (VX + 47, cy + 3.6, span(r)))
            pcls, ptxt = pill_of(r)
            w = len(ptxt) * 5.05 + 12
            s.append('<rect class="p-%s" x="%.1f" y="%d" width="%.1f" height="%d" rx="6"/>' % (pcls, 720 - w, y + 1, w, RH - 2))
            s.append('<text class="pl p-%s-t" x="%.1f" y="%.1f" text-anchor="middle">%s</text></g>' % (pcls, 720 - w / 2, cy + 3.3, ptxt))
            y += RH
    return ('<svg viewBox="0 0 720 %d" role="img" aria-label="Paired differences of decode perf with their 97.5 %% intervals, one row per pair of builds.">\n'
            % (ph + AXH) + "\n".join(s) + "\n</svg>")


# ----------------------------------------------------------------------------- tables and texts from the record
def md_inline(text):
    """Inline markdown of the README as HTML: code spans and bold."""
    t = esc(text, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)


def readme_section(heading):
    """The lines of the README section whose heading starts with this text, up to the next heading."""
    lines = README.split("\n")
    hits = [i for i, l in enumerate(lines) if l.startswith("#") and l.lstrip("#").strip().startswith(heading)]
    if len(hits) != 1:
        stop("the README has %d headings that start with %r" % (len(hits), heading))
    j = hits[0] + 1
    while j < len(lines) and not lines[j].startswith("#"):
        j += 1
    return lines[hits[0]], lines[hits[0] + 1:j]


def readme_table(heading, which=0):
    """(heading line, header cells, rows) of table number `which` in one README section."""
    title, lines = readme_section(heading)
    tables, cur = [], None
    for l in lines:
        if l.startswith("|"):
            cells = [c.strip() for c in l.strip().strip("|").split("|")]
            if cur is None:
                cur = []
                tables.append(cur)
            if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                cur.append(cells)
        else:
            cur = None
    table = tables[which]
    if any(len(r) != len(table[0]) for r in table):
        stop("a row of the README table under %r has another count of cells" % heading)
    return title.lstrip("#").strip(), table[0], table[1:]


def table_html(header, rows, cls=""):
    """header and rows hold HTML. A cell that starts with a digit or a sign is not aligned by this function."""
    out = ['<div class="scroll"><table%s><tr>%s</tr>' % (' class="%s"' % cls if cls else "", "".join("<th>%s</th>" % h for h in header))]
    out += ["<tr>%s</tr>" % "".join("<td>%s</td>" % c for c in row) for row in rows]
    return "\n".join(out) + "</table></div>"


def pairs_table(src, rows):
    """One row per pair: both mean rates, the mean paired difference, its interval, the values of the passes, the verdict."""
    body = []
    for a, b, what in rows:
        r = pair(src, a, b)
        ra, rb = pair_rates(src, a, b)
        body.append(["%s → %s" % (a, b), what, "%.2f → %.2f" % (ra, rb), "<b>%s %%</b>" % pct(r["mean"]), span(r),
                     "%.2f" % r["sd"], str(r["n"]), " \u00a0".join(pct(d) for d in r["diffs"]),
                     "“%s”%s%s" % (r["verdict"], ", both directions" if r.get("two_sided") else "",
                                   ". The whole interval is above 0: a gain" if r["sign"] == "shows a gain" and not r.get("two_sided") else "")])
    return table_html(["Pair", "What is compared", "Tokens per second", "Mean", "97.5 % interval", "sd", "Passes", "Per pass, in percent", "Verdict of the rule"],
                      body, "num pt pairs")


def rng(lo, hi):
    """A predicted range of the mean, compared after rounding to the 0.1 % of the prediction."""
    return lambda r: lo <= round(r["mean"], 1) <= hi


def ver(*names):
    return lambda r: r["verdict"] in names


def both(f, g):
    return lambda r: f(r) and g(r)


def predictions(heading, src, rules, which=0):
    """The prediction table of the README under this heading, with the measured result and whether the prediction held.
    A row can name several pairs ("D to h, D to f, D to m"). Each pair is one prediction."""
    title, head, rows = readme_table(heading, which)
    if head[0] != "Pair":
        stop("the table under %r is not a prediction table" % heading)
    body, held, seen, counted = [], 0, [], 0
    for cells in rows:
        pairs = re.findall(r"\b([A-Za-z]) to ([A-Za-z])\b", cells[0])
        if not pairs:
            stop("a row of the prediction table under %r names no pair" % heading)
        results, oks = [], []
        for a, b in pairs:
            r = pair(src, a, b)
            if rules[(a, b)] is not None:
                oks.append(rules[(a, b)](r))
            results.append("%s%s %% (%s), \u201c%s\u201d" % ("%s to %s: " % (a, b) if len(pairs) > 1 else "", pct(r["mean"]), span(r), r["verdict"]))
        seen += pairs
        held += sum(oks)
        counted += len(oks)
        body.append([md_inline(c) for c in cells] + ["<br>".join(results), "no prediction" if not oks else "yes" if all(oks) else "<b>not at this look</b>"])
    if sorted(seen) != sorted(rules):
        stop("the prediction table under %r does not fit its rules" % heading)
    return title, table_html([md_inline(h) for h in head] + ["Measured result", "Prediction held"], body, "pt"), held, counted


def engine_split(path=None):
    """The blocks of engine-split.txt (or of another output file of engine-split.py): one pair over one group of passes, read apart for the two engines."""
    out, cur = [], None
    for line in open(path or os.path.join(RES, "engine-split.txt"), encoding="utf-8"):
        m = re.match(r"(\w) to (\w), passes (\d+)-(\d+):", line)
        if m:
            cur = {"a": m.group(1), "b": m.group(2), "passes": "%s to %s" % (m.group(3), m.group(4)), "eng": {}}
            out.append(cur)
            continue
        m = re.match(r"\s+engine 127\.0\.0\.1:(\d+): mean ([+-][\d.]+) % over (\d+) passes \((.*?)\); mean rate of arm (\w) ([\d.]+) tokens per second", line)
        if m:
            cur["eng"][m.group(1)] = {"mean": float(m.group(2)), "rate": float(m.group(6))}
    if not out or any(sorted(b["eng"]) != ["13000", "13001"] for b in out):
        stop("%s is not in the expected form" % os.path.basename(path or "engine-split.txt"))
    return out


def load_line(text):
    """The facts of one load line of a run log (a 5 second sample of the machine)."""
    m = re.match(r"busy_all=([\d.]+)%.*?foreign_max=([\d.]+)%\(([^)]*)\).*?users=\[([^\]]*)\] loadavg=([\d.]+)", text)
    if not m:
        stop("load line not in the expected form: %r" % text)
    return {"busy": float(m.group(1)), "foreign": float(m.group(2)), "name": m.group(3), "users": m.group(4).strip(), "loadavg": float(m.group(5))}


def run_logs():
    """{(arm, pass): facts of the run log} for every run with the marker .ok."""
    out = {}
    for path in sorted(glob.glob(os.path.join(RES, "l2", "G__*__p*.txt"))):
        m = re.match(r"G__(\w)__p(\d+)\.txt$", os.path.basename(path))
        if not m or not os.path.exists(path[:-4] + ".ok"):
            continue
        text = open(path, encoding="utf-8", errors="replace").read()
        start = re.search(r"(\d{4}-\d\d-\d\d)T(\d\d:\d\d):\d\dZ$", text.split("\n", 1)[0])
        before = re.search(r"^load: (.*)$", text, flags=re.M)
        after = re.search(r"^load after the run: (.*)$", text, flags=re.M)
        pc = re.search(r"^page cache before the start: .*?pages of 4 KiB: (.*)$", text, flags=re.M)
        if not (start and before and after and pc):
            stop("the run log %s lacks its start time, a load line or the page cache line" % path)
        shares = {int(k): float(x) for k, x in re.findall(r"node(\d)=\d+ \(([\d.]+) %\)", pc.group(1))}
        pages = {int(k): int(x) for k, x in re.findall(r"node(\d)=(\d+) \(", pc.group(1))}   # count of pages of 4 KiB on each memory node
        fact = load_line(before.group(1))
        fact.update({"start": "%s %s" % (start.group(1), start.group(2)), "after": load_line(after.group(1)), "node1": shares.get(1, 0.0),
                     "node1_pages": pages.get(1, 0), "pages": sum(pages.values()), "head": text.split("\n", 1)[0]})

        out[(m.group(1), int(m.group(2)))] = fact
    return out


def arm_orders():
    """{pass: list of arms in the order of their runs}, from the queue log."""
    out = {}
    for line in open(os.path.join(RES, "l2-chain.log"), encoding="utf-8", errors="replace"):
        m = re.search(r" pass (\d+) cell G arm order: (.*)$", line.rstrip())
        if m:
            out[int(m.group(1))] = m.group(2).split()
    return out


def per_round(arm, pas):
    """The rates of the 4 rounds of one counted run, in tokens per second."""
    return json.load(open(os.path.join(RES, "l2", "G__%s__p%d.json" % (arm, pas))))["summary"]["per_round"]


LOGS = run_logs()
COUNTED = {k: val for k, val in LOGS.items() if k[1] < 9000}
SAMPLER = {k: val for k, val in LOGS.items() if k[1] >= 9000}
RUN_SHAPE = "users=8 rounds=4 prompt=1024 len=1536"   # the test of every counted run, as the first line of its log states it
if any(RUN_SHAPE not in val["head"] or "Muse-Glimmer" not in val["head"] for val in COUNTED.values()):
    stop("a counted run is not the test that the text states")
ORDERS = arm_orders()
# The test of jhan of 2026-12-04 (the PR with "return false" in the gate function shape_ok): 2 sampler runs and 24 counted runs.
GATE_PASSES, GATE_SAMPLER = (601, 602, 603, 604), {"o": 9601, "l": 9602}
GATE_ARMS = "CDgopl"   # arm p is a second copy of build o. l is a lower-case L
GATE_RUNS = {k: val for k, val in LOGS.items() if k[1] in GATE_PASSES or k[1] in GATE_SAMPLER.values()}
if (sorted(k for k in GATE_RUNS if k[1] < 9000) != sorted((a, p) for a in GATE_ARMS for p in GATE_PASSES)
        or sorted(k for k in GATE_RUNS if k[1] >= 9000) != sorted(GATE_SAMPLER.items())):
    stop("the runs of the test of 2026-12-04 are not the 6 arms in the passes 601 to 604 and the sampler runs 9601 and 9602")


def gate_stat_files():
    """The attention statistics files of the runs of the test of 2026-12-04, which asm-check.py did not read:
    count of the files, and the visits of the AMX path that the files of the two sampler runs count."""
    files, visits, counting = 0, 0, 0
    for (arm, p) in sorted(GATE_RUNS):
        paths = sorted(glob.glob(os.path.join(RES, "l2", "logs", "G__%s__p%d.*.attnstats" % (arm, p))))
        if len(paths) != 2:
            stop("the run G__%s__p%d does not have one attention statistics file per server process" % (arm, p))
        for path in paths:
            text = open(path, encoding="utf-8", errors="replace").read()
            if text.count('"amx_available":false') != 1 or '"amx_available":true' in text:
                stop("the attention statistics file %s does not say amx_available false" % os.path.basename(path))
            on = '"on":true' in text
            if on != (p >= 9000):
                stop("the statistics of %s are not switched on for a sampler run and off for a counted run" % os.path.basename(path))
            found = [int(x) for x in re.findall(r'"(?:ready|pending)_amx_visits":(\d+)', text)]
            if on and not found:
                stop("the attention statistics file %s holds no visit count of the AMX path" % os.path.basename(path))
            files, visits, counting = files + 1, visits + sum(found), counting + (1 if on else 0)
    return {"files": files, "amx_visits": visits, "files_with_counts": counting}


GATE_STATS = gate_stat_files()


# ----------------------------------------------------------------------------- page: style
CSS = """
/* layout: one letter-size sheet (7.5 in of text width) on a cool grey ground; figures span the text width */
:root{--ground:#eef1f5;--surface:#ffffff;--ink:#17212b;--ink2:#4b5967;--ink3:#74818e;--rule:#d9e0e8;--grid:#e7ecf1;
--band:#f1f4f8;--blue:#257de0;--blue-d:#1757ac;--orange:#f47230;--aqua:#00b894;--tint:#f2f7fe;--tint-rule:#cfe0f6;
--good-bg:#e4f5e7;--good-rule:#c5e6cb;--good-ink:#075e14;--bad-bg:#fdeceb;--bad-rule:#f3c9c6;--bad-ink:#8f1d1e;
--note-bg:#fdf1d3;--note-rule:#eedca3;--note-ink:#6b4b00;--idle-bg:#e7ecf1;--idle-ink:#4b5967;--link:#1757ac;
--body:"Inter",system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
--head:"Space Grotesk","Inter",system-ui,sans-serif;--mono:"JetBrains Mono",ui-monospace,"SF Mono",Menlo,Consolas,monospace;color-scheme:light}
*{box-sizing:border-box;-webkit-print-color-adjust:exact;print-color-adjust:exact}
html{background:var(--ground)}
body{background:var(--ground);color:var(--ink);font:12.2px/1.45 var(--body);margin:0;padding:0;-webkit-text-size-adjust:100%}
.sheet{max-width:816px;margin:18px auto;background:var(--surface);border:1px solid var(--rule);border-radius:3px;padding:34px 48px 38px}
h1{font:600 21px/1.2 var(--head);letter-spacing:-.01em;margin:0 0 2px;display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:0 12px}
.h1n{font:400 10.9px/1.42 var(--body);letter-spacing:0;color:var(--ink2)}
.meta{color:var(--ink2);font-size:10.9px;line-height:1.42;margin:0 0 7px}
h2{font:600 13.8px/1.25 var(--head);margin:8px 0 3px;padding-top:6px;border-top:1px solid var(--rule);text-wrap:pretty}
h3{font:600 12.6px/1.3 var(--head);margin:13px 0 3px}
p{margin:4px 0}ul,ol{margin:4px 0;padding-left:16px}li{margin:1.5px 0}
code{font-family:var(--mono);font-size:.88em;font-variant-ligatures:none}
a{color:var(--link)}
.r{color:var(--ink3);font-size:.87em;white-space:nowrap}
.short{background:var(--tint);border:1px solid var(--tint-rule);border-radius:6px;padding:7px 13px 8px}
.short p{margin:0;font-size:12.8px;line-height:1.46}.short b{font-family:var(--head);font-weight:600}
.why{list-style:none;padding:0;margin:6px 0 2px;font-size:12px}
.why li{margin:1px 0;padding-left:60px;text-indent:-60px}
.why b{font-family:var(--head);font-weight:600;display:inline-block;width:60px;text-indent:0}
.scroll{overflow-x:auto}
.scroll>svg,.scroll>.chase,.scroll>table,.scroll>.fac,.scroll>.code{min-width:664px}
table{border-collapse:collapse;width:100%;font-size:11.2px;line-height:1.42}
th,td{text-align:left;padding:3.5px 12px 3.5px 0;border-bottom:1px solid var(--rule);vertical-align:top}
th:last-child,td:last-child{padding-right:0}
th{font-weight:600;color:var(--ink2);font-size:10.3px;padding-top:0;vertical-align:bottom}
td b{font-weight:600}
table.num td,table.num th{font-variant-numeric:tabular-nums}
table.pt{font-size:10.4px}table.pt th{font-size:9.8px}table.pt td,table.pt th{padding-right:9px}
table.wide td:first-child{white-space:nowrap}
table.builds td:nth-child(2){min-width:132px}table.builds td,table.builds th{padding-right:6px}
table.asm td:nth-child(2){min-width:186px}table.asm td,table.asm th{padding-right:7px}p.qj{break-after:avoid;font-variant-ligatures:none}
table.blocks tr.bh td,table.mx tr.bh td{background:var(--tint);border-top:1px solid var(--tint-rule);padding:4px 6px}
table.blocks td:nth-child(2),table.blocks td:nth-child(3){white-space:nowrap}table.blocks .cnt{color:var(--ink2)}
table.mx th,table.mx td{padding-right:7px}table.mx td.in,table.mx td.no,table.mx td.part,table.mx td.out{text-align:center;white-space:nowrap;border-left:2px solid var(--surface)}
table.mx td.in{background:#dbe9fb;font-weight:600}table.mx td.part{background:#eef4fd}table.mx td.no{color:var(--ink3)}
table.mx td.out{background:var(--note-bg);font-weight:600;color:var(--note-ink)}
table.mx th:nth-child(n+3):nth-child(-n+7){text-align:center;width:76px}
.leg{font-size:10.6px;color:var(--ink2)}
table.pairs td:nth-child(1),table.pairs td:nth-child(3),table.pairs td:nth-child(4),table.pairs td:nth-child(5){white-space:nowrap}
.pill{display:inline-block;border-radius:999px;padding:0 7px;font:600 10.2px/1.5 var(--body);white-space:nowrap;vertical-align:1px;margin-right:1px}
.ok{background:var(--good-bg);color:var(--good-ink)}.und{background:var(--note-bg);color:var(--note-ink)}
.idle{background:var(--idle-bg);color:var(--idle-ink)}.bad{background:var(--bad-bg);color:var(--bad-ink)}
details{border:1px solid var(--rule);border-radius:6px;padding:3px 12px;margin:7px 0 0;font-size:11.5px}
summary{cursor:pointer;font-weight:600}
summary:focus-visible,a:focus-visible{outline:2px solid var(--blue);outline-offset:2px}
details ul{margin:4px 0 6px}
figure{margin:6px 0 0}
figcaption{color:var(--ink2);font-size:10.9px;line-height:1.43;margin-top:4px}
figcaption b{color:var(--ink);font-weight:600}
.take{font-weight:600;color:var(--ink);font-size:11.4px;margin:3px 0 0}
.legend{display:flex;flex-wrap:wrap;gap:1px 14px;color:var(--ink2);font-size:10.5px;margin:0 0 3px}
.legend i{display:inline-block;margin-right:5px}
.k-dot{width:8px;height:8px;border-radius:50%;vertical-align:-1px;background:var(--ink2)}
.k-ring{width:4px;height:4px;border-radius:50%;vertical-align:-1px;border:2px solid var(--ink2);background:var(--surface);box-sizing:content-box}
.k-bar{width:16px;border-top:2.6px solid var(--blue);vertical-align:3px}
.k-lim{height:11px;border-left:1.5px dashed var(--bad-ink);vertical-align:-2px}
.k-blue{background:var(--blue)}.k-ringb{border-color:var(--blue)}
.k-in,.k-no,.k-out{width:8px;height:8px;border-radius:2px;vertical-align:-1px}
.k-in{background:var(--ink2)}.k-no{border:1px solid #aab5c0}.k-out{background:var(--note-bg);border:1px solid #b98a00}
/* code */
.code{border:1px solid var(--rule);border-radius:6px;overflow:hidden;background:var(--surface)}
.cb+.cb{border-top:1px solid var(--rule)}
.cbh{font:600 10.2px/1.35 var(--body);background:var(--band);padding:2px 8px 2.5px}
.cbh span{font-weight:400;color:var(--ink2)}
.ln{display:grid;grid-template-columns:36px 12px minmax(0,1fr);position:relative;font:400 9px/11.3px var(--mono);font-variant-ligatures:none;white-space:pre}
.ln .no{color:var(--ink3);text-align:right;padding-right:6px}
.ln .sg{text-align:center;color:var(--ink2);font-weight:600}
.ln.add{background:#e6f6e9}.ln.add .sg{color:var(--good-ink)}
.ln.del{background:#fdeceb}.ln.del .sg{color:var(--bad-ink)}
.ln.key .tx{font-weight:600}
.ln.gap{font:400 8.6px/10px var(--body);color:var(--ink3)}
.tag{position:absolute;right:5px;top:0.6px;font:500 8.6px/10px var(--body);color:var(--note-ink);background:var(--note-bg);border:.5px solid var(--note-rule);border-radius:3px;padding:0 5px;white-space:nowrap}
.tag code{font-size:8.2px}
.cb.small .ln{font-size:8.5px}
/* the 2 x 2 of the search */
.fac{display:grid;grid-template-columns:118px minmax(0,1fr) minmax(0,1fr) 18px minmax(0,1.1fr);gap:5px 8px;font-size:11px;line-height:1.36}
.colh,.rowh{color:var(--ink2);font-size:10.3px;line-height:1.34}
.colh{align-self:end}.rowh{align-self:center}
.colh b,.rowh b{display:block;color:var(--ink);font-weight:600;font-size:10.8px}
.cell{border:1px solid var(--rule);border-radius:6px;padding:5px 9px 6px;display:flex;flex-direction:column;justify-content:center}
.cell.lossc{background:var(--bad-bg);border-color:var(--bad-rule)}
.cell.finec{background:var(--good-bg);border-color:var(--good-rule)}
.cell.openc{background:var(--note-bg);border-color:var(--note-rule)}
.cell.ref{background:var(--band)}
.nm{font-weight:600;display:flex;justify-content:space-between;align-items:baseline;gap:6px}
.by{font-weight:400;color:var(--ink2);font-size:10px;white-space:nowrap}
.big{font:600 15.5px/1.25 var(--head);font-variant-numeric:tabular-nums;margin-top:1px}
.big .pill{vertical-align:2px;margin-left:3px}
.sm{color:var(--ink2);font-size:10.3px;font-variant-numeric:tabular-nums}.sm b{color:var(--ink);font-weight:600}
.np{color:var(--ink2);font-weight:400;font-size:10.3px}
.vs{margin-top:5px;padding-top:4px;border-top:1px solid var(--bad-rule)}
.arrow{align-self:center;color:var(--ink3)}
/* the path of the search */
.chase{display:grid;grid-template-columns:minmax(0,2.3fr) minmax(0,.88fr) 34px minmax(0,.9fr);column-gap:12px;font-size:10.9px;line-height:1.38}
.chase>div{padding:2.5px 0;border-top:1px solid var(--grid)}
.chase>.ch-h{border-top:0;padding:0 0 3px;font-size:10.4px;font-weight:600;color:var(--ink2)}
.chase>.fun{padding:0;border-top:0;position:relative}
.fun i{position:absolute;inset:0;margin:0;background:var(--c);clip-path:polygon(var(--a) 0,calc(100% - var(--a)) 0,calc(100% - var(--b)) 100%,var(--b) 100%)}
.chase b{font-weight:600}
.out{color:var(--ink2)}
.x{color:var(--bad-ink);font-weight:600;margin-right:5px}
.left{font-weight:500}
.chase>.cause{border-top:0;padding:2px 0;display:flex;align-items:center}
.cause span{background:var(--blue-d);color:#fff;border-radius:5px;padding:3px 8px;font-weight:500}
/* charts */
svg{display:block;width:100%;height:auto;font-family:var(--body)}
.grid{stroke:var(--grid);stroke-width:1}.zero{stroke:var(--ink3);stroke-width:1}
.lim{stroke:var(--bad-ink);stroke-width:1.4;stroke-dasharray:2.5 2}
.iv{stroke:var(--blue);stroke-width:2.6;stroke-linecap:round}
.bar{stroke:#b9c3cd;stroke-width:2}
.pt{fill:var(--blue);stroke:#fff;stroke-width:1.4}
.ring{fill:var(--surface);stroke:var(--blue);stroke-width:2}
.band{fill:var(--band)}
.tk{fill:var(--ink3);font-size:9.8px;font-variant-numeric:tabular-nums}
.hd{fill:var(--ink);font-size:10.3px;font-weight:600}
.gl{fill:var(--ink2);font-size:9.8px;font-weight:600}
.rl{fill:var(--ink);font-size:10.5px}.rb{font-weight:600}
.vm{fill:var(--ink);font-size:10.3px;font-weight:600;font-variant-numeric:tabular-nums}
.vi{fill:var(--ink2);font-size:9.8px;font-variant-numeric:tabular-nums}
.pl{font-size:9.5px;font-weight:600}
.p-ok{fill:var(--good-bg)}.p-ok-t{fill:var(--good-ink)}.p-und{fill:var(--note-bg)}.p-und-t{fill:var(--note-ink)}
.p-bad{fill:var(--bad-bg)}.p-bad-t{fill:var(--bad-ink)}
.m-in{fill:var(--ink2)}.m-no{fill:none;stroke:#aab5c0;stroke-width:1}.m-out{fill:var(--note-bg);stroke:#b98a00;stroke-width:1}
.m-x{stroke:var(--note-ink);stroke-width:1.5}.gh{fill:var(--ink2);font-size:9.8px;font-weight:600}
.tight li{font-size:11.7px}
/* the two parts */
.endpart{display:flex;align-items:center;gap:12px;margin:9px 0 0;font:600 11.6px/1 var(--head);color:var(--ink2)}
.endpart::before,.endpart::after{content:"";flex:1;border-top:1.5px solid var(--ink3)}
.part2{margin-top:30px}
.part2 h2.p2h{font-size:19px;border-top:0;padding-top:0;margin:0 0 3px}
.part2 h2{margin-top:16px}
.fx{display:inline-block;font:600 9.6px/1.55 var(--body);background:var(--tint);border:1px solid var(--tint-rule);border-radius:4px;padding:0 6px;margin-right:7px;vertical-align:2px;color:var(--blue-d);white-space:nowrap}
dl.chk{display:grid;grid-template-columns:96px minmax(0,1fr);gap:3px 10px;margin:4px 0 6px;font-size:11.6px}
dl.chk dt{color:var(--ink2);font-weight:600}
dl.chk dd{margin:0}
.toc{columns:2;column-gap:28px;font-size:11.4px;padding-left:18px;margin:6px 0}
.refs{margin:4px 0 0;padding-left:0;list-style:none;color:var(--ink2);font-size:10.7px;line-height:1.44;overflow-wrap:anywhere}
.refs li{margin:1px 0}
@media (max-width:700px){.sheet{margin:0;border:0;border-radius:0;padding:20px 16px 28px}.toc{columns:1}}
@page{size:letter;margin:0.5in}
@media print{html,body{background:#fff}.sheet{margin:0;border:0;padding:0;max-width:none}
.part1 figure,.part2 figure,.part1 table,.short,li,details,.cb,tr,.ln,dl.chk>dd{break-inside:avoid}
.part2 .cb{break-inside:auto}.cbh{break-after:avoid}
h2,h3{break-after:avoid}a{color:inherit;text-decoration:none}
.part2{break-before:page;margin-top:0}.scroll{overflow:visible}.part1 h2.pb{break-before:page}}
"""

R = lambda *k: '<span class="r">' + " ".join("[Ref%d]" % i for i in k) + "</span>"
REF_RECORD, REF_RESULTS, REF_CODE, REF_PR, REF_TLS, REF_PROBE, REF_RULE, REF_BUILD, REF_MACHINE, REF_PAGE, REF_ASM, REF_GATE = range(1, 13)
F_BOTH, F_OUT, F_PLACE = 1, 2, 3   # the three findings of part 1: changes added, changes taken out, the stack place


def prune_refs(sections):
    """Drop the reference entries that the text does not cite, and renumber the others in the order of their first citation."""
    body, sep, refs = sections.partition('<ul class="refs">')
    items = {int(k): t for k, t in re.findall(r"<li>\[Ref(\d+)\](.*?)</li>", refs, flags=re.S)}
    cited = []
    for k in re.findall(r"\[Ref(\d+)\]", body):
        if int(k) not in cited:
            cited.append(int(k))
    if not sep or set(cited) - set(items):
        stop("a cited reference is not in the list: %s" % cited)
    new = {old: i + 1 for i, old in enumerate(cited)}
    body = re.sub(r"\[Ref(\d+)\]", lambda m: "[Ref%d]" % new[int(m.group(1))], body)
    tail = refs.partition("</ul>")[2]   # the text behind the list: the end tag of the section
    return body + sep + "\n" + "\n".join("<li>[Ref%d]%s</li>" % (new[k], items[k]) for k in cited) + "\n</ul>" + tail


def write(page):
    out = os.environ.get("BISECT_OUT", os.path.join(HERE, "pr5022-bisect.html"))
    head, body = page.split("</style>", 1)
    parts = re.split(r"(<!--c-->.*?<!--/c-->)", body, flags=re.S)   # code blocks stay as they are
    for i in range(0, len(parts), 2):
        parts[i] = re.sub(r"(\d) (%|us\b|bytes\b|px\b|passes\b|runs\b|GiB\b)", "\\1\u00a0\\2", parts[i])
    page = head + "</style>" + "".join(parts)
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print(out, len(page.encode("utf-8")), "bytes")


def stat_files_all():
    """Count of the attention statistics files of all runs: those that asm-check.py read, and those of the test of 2026-12-04.
    Every one says amx_available false (asm_checks() for the first group, gate_stat_files() for the second)."""
    return evidence("attention_statistics_amx_available_false") + GATE_STATS["files"]


def amx_visits_all():
    """Visits of the AMX path that the statistics files of all sampler runs count."""
    return evidence("attention_statistics_amx_visits_in_the_sampler_runs") + GATE_STATS["amx_visits"]


def fill(text, **values):

    """A text with every token @name@ replaced by its value. Stops when a value has no token in the text, or a token has no value."""
    for name, value in values.items():
        if "@%s@" % name not in text:
            stop("a text holds no token @%s@" % name)
        text = text.replace("@%s@" % name, str(value))
    if re.search(r"@\w+@", text):
        stop("a text holds a token without a value: %s" % re.findall(r"@\w+@", text))
    return text


WORDS = fill("""<details><summary>Words used here</summary><ul>
<li><b>tron</b>: the inference program under test. <b>rinzler</b>: its production server. A <b>build</b> is one compiled rinzler.</li>
<li><b>PR 5022</b>: the tron change (<a href="https://github.com/positron-ai/tron/pull/5022">pull request 5022</a>) that lets the AMX code serve Muse Glimmer, merge commit <code>67a380d9c0</code>. It first came with the nightly build of Nov 26. <b>Commit before PR 5022</b>: <code>1a7e0b637e</code>.</li>
<li><b>AMX</b>: the tile-matrix instructions of the Intel CPU. The AMD CPU does not have them. So the AMX kernels and the AMX page code never run there. The runs agree. Each server process writes one <b>attention statistics file</b> per run (a file with the counters of its attention code). All @STAT_FILES@ files of the search say <code>amx_available</code> false. A <b>visit</b> is one call of the page function <code>apply_page_tok</code>, for one query token, one block of @PAGE_TOKENS@ tokens and one KV head. The file counts the visits per code path. The files of the sampler runs count @AMX_VISITS@ visits of the AMX path.</li>
<li><b>AMX page code</b>: the function <code>apply_dense_amx_page</code>. It computes the attention of one block of 64 tokens with the AMX kernels, and the compiler copies it into the attention function. <b>AMX branch</b>: the AMX page code together with the <b>run-time check</b> in front of it. The check decides at run time whether the AMX page code may run. The AMX page code and the AMX kernels never run on the AMD CPU. The check runs on every CPU. Per call of the attention function: @CALLS@ call of <code>available()</code> (the check whether the CPU has AMX), a zero fill of @FILL@ bytes, @STORES@ byte store and @EXIT_COMPARES@ byte compare. Per query token and block of 64 tokens: @Q_COMPARES@ byte compare and @Q_TESTS@ pointer test.</li>
<li><b>Muse Glimmer</b>: the model under test. Its attention has 16 query heads per KV head. A KV head is one set of stored keys and values that several query heads share. The test: 2 server processes with 4 accelerator cards (FPGA cards) each, 8 users, prompt length 1024 tokens, 1536 generated tokens.</li>
<li><b>Decode perf</b>: generated tokens per second per user, mean over the generated tokens 896 to 1024. This is the read-out of the nightly test. <b>Nightly loss</b>: the drop of this number between the nightly builds of Nov 25 and Nov 26. The nightly test on its AMD machine showed 1.7 %.</li>
<li><b>Nightly build (all models)</b>: the rinzler of a nightly tron package, which holds all production models. Nov 25 has the last normal rates, Nov 26 the first low rates. <b>Our build (2 models)</b>: a rinzler that we compiled with two models. <b>Test build</b>: our build (2 models) of the commit before PR 5022 plus one or both of the two code changes, applied as patch files.</li>
<li><b>Block</b>: one of the 5 code changes of PR 5022 that reach the server program. Part 2, section C, lists every changed code line of each block. <b>Revert build</b>: our build (2 models) of PR 5022 with one or two code changes taken out by a patch file.</li>
<li><b>Reference</b>: our build (2 models) of the commit before PR 5022, run with the C library setting 3,968. A percent without another base compares a build with the reference in the same passes.</li>
<li><b>Attention function</b>: the compiled tron function that computes attention on the CPU for one model shape (<code>apply_page_range</code>). <b>Stack frame</b>: the stack memory of one call of a function. <b>Score array</b>: the work array of the attention function that holds the scores of one block of 64 tokens (<code>s_pages</code>). <b>Query-vector copies</b>: its second work array (<code>dot_q</code>).</li>
<li><b>Memory page</b>: 4,096 bytes of memory. "Starts at byte 512" gives the start address of an array modulo 4,096. <b>Place</b> or <b>stack place</b>: that start byte.</li>
<li><b>Thread-local block</b>: the per-thread variables of a build. The C library puts the block at the top of every thread stack, so its size moves all stack data of the thread. <b>Thread-local buffer</b>: one variable in that block.</li>
<li><b>C library setting</b>: <code>GLIBC_TUNABLES=glibc.rtld.optional_static_tls=&lt;bytes&gt;</code>, 512 by default. More bytes move every stack frame of every thread down, without a rebuild. In the search every one of our builds runs with 3,968, which gives it the stack place of the nightly builds.</li>
<li><b>Gate line</b>: the condition inside <code>shape_ok</code> in <code>amx_attn_iface.hpp</code>. The compiler evaluates it. It is not code of a build: none of the @BUILDS@ checked builds (2 models) holds a symbol, a call or an instruction of <code>shape_ok</code> or of its helper <code>group_heads_ok</code>. It decides which model shapes get the AMX branch compiled into their attention function. Block 1 of the PR writes the condition with the new helper function (the code form of the PR). The test build writes it in @GATE_LINES@ code line (the test form). The commit before the PR has no <code>group_heads_ok</code>, and the test patch does not add it. Both forms give the same build, byte for byte (build j, part 2, section I).</li>
<li><b>Second thread-local buffer</b>, also <b>second <code>P</code></b>: the second copy of the buffer <code>P</code> (@P_BYTES@ bytes), the copy of the 16-head compiled function. <code>P</code> is declared once, inside the AMX function <code>weights_times_v_128x4</code>. PR 5022 made that function a template, and the compiler now compiles it twice, for 4 and for 16 query heads. Each compiled function has its own <code>P</code>. No line of the PR declares a second buffer.</li>
<li><b>Template</b>: a C++ function pattern with a parameter, here the number of query heads per KV head. The compiler makes one compiled function (an <b>instantiation</b>) for each value that the code uses, here one for 4 and one for 16. Each compiled function has its own copy of a thread-local variable that is declared inside it.</li>
<li><b>Explicit instantiation</b>: a C++ statement such as <code>template void f&lt;16&gt;(...);</code>, with no angle brackets directly after the word <code>template</code>. It declares no new function. It makes the compiler emit the compiled code of the template <code>f</code> for the argument 16 in the source file that holds the statement. The body of the kernels stands in the one source file <code>amx_attn.cpp</code>. So, by the C++ rule, PR 5022 needs these statements at the end of that file. One build without the three statements for 16 heads was made: build l of the test of 2026-12-04.</li>
<li><b>Kernel</b>: one of the three AMX functions of the attention code. <b>QK kernel</b>: <code>@QK@</code> (the product of the queries and the keys). <b>PV kernel</b>: <code>@PV@</code> (the product of the attention weights and the values). It holds the buffer <code>P</code>. The third kernel is <code>@PACK@</code>. PR 5022 made each of them a template (block 2).</li>
<li><b>Pass</b>: every build runs the test once, in random order. <b>Pair</b>: two builds that are compared over the same passes. <b>Interval</b>: the 97.5 % confidence interval of the mean paired difference. <b>Limit</b>: 0.85 %, half of the nightly loss of 1.7 %.</li>
<li>Words on a pair: <b>loss</b> = the whole interval is below −0.85 %. <b>partial loss</b> = the whole interval is below 0, and −0.85 % lies inside it. <b>small loss</b> = the whole interval lies between −0.85 % and 0. <b>no loss</b> = the whole interval is above −0.85 %, and it does not lie above +0.85 % as a whole: 0 lies inside it, or its lower end lies between 0 and +0.85 %. <b>stable</b> = the whole interval is inside ±0.85 % (for a pair that is judged in both directions). <b>gain</b> = the whole interval is above +0.85 %. <b>open</b> = 0 and a limit lie inside the interval, so the pair is not decided.</li>
<li><b>Sampler run</b>: a run in which the profiler <code>perf</code> stores the stack pointer of the worker threads. It gives the measured place of the arrays, and it is never counted. <b>Desk read</b>: sizes and places read from the compiled build, without a run.</li>
<li><b>Key token</b>: one earlier token of the text. The attention function compares its stored key with the query. <b>Probe build</b>: a test build of the earlier work, in which a setting places each of the two work arrays alone.</li>
<li><b>Copy</b> of a build: one folder with the files of the build on the local disk of the test machine. <b>Memory node</b>: the memory of one CPU socket. The machine keeps the files of a copy in the memory of one node.</li>
<li><b>Test of 2026-12-04</b> (in the record: gate-off test): the test that jhan asked for on 2026-12-04, PR 5022 with <code>return false</code> in the gate function (part 2, section G). <b>Gate function</b>: <code>shape_ok</code>, the compile-time condition whose body is the gate line. <b>Gate set to <code>return false</code></b>: the body of <code>shape_ok</code> is <code>return false</code>, so no model shape gets the AMX branch.</li>
<li><b>Build o</b> (a lower-case o, not the digit 0): PR 5022 with <code>return false</code> in the gate function. <b>p</b> (lower case): a second copy of build o. It is not the buffer <code>P</code>. <b>Build l</b> (a lower-case L, not the digit 1): build o without the three explicit instantiations for 16 heads.</li>
<li><b>Link step</b>: the last step of a build, in which the linker joins the compiled files into one program. <b><code>--gc-sections</code></b>: the linker option that removes sections that nothing refers to. A section is one piece of code or data of a compiled file.</li>
<li><b>llama-3.1-8b</b>: the second model in our builds (2 models). The AMX code served this model before PR 5022. <b>AMX functions</b>: the functions of the namespace <code>tron::amx_attn_h128g4</code>. The attention function of the PR build calls six of them: the three kernels, <code>available()</code>, <code>begin_region</code> and <code>end_region</code>.</li>
<li><b>Round</b>: one repeat of the request set inside a run. A counted run has 4 rounds. <b>Against 0</b>: where the whole interval of a pair lies: below 0 (shows a loss), above 0 (shows a gain), or around 0 (contains 0).</li>
<li><b>andoria-07</b>: the AMD test machine of this work, with 2 AMD EPYC 9654 CPUs.</li>
</ul></details>""",
             STAT_FILES=stat_files_all(), AMX_VISITS=amx_visits_all(),
             CALLS=evidence("gate_test_calls_of_available_per_call"), FILL=evidence("gate_test_zero_fill_per_call"), STORES=evidence("gate_test_byte_stores_per_call"),
             EXIT_COMPARES=evidence("gate_test_byte_compares_at_exit_per_call"), Q_COMPARES=evidence("gate_test_byte_compares_per_query_token_and_page"),
             Q_TESTS=evidence("gate_test_pointer_tests_per_query_token_and_page"), GATE_LINES=GATE_LINES, P_BYTES=n(P_BYTES),
             BUILDS=len(ASM_ARMS), PAGE_TOKENS=constant("PAGE_TOKENS_64"), QK=KERNELS["QK"], PV=KERNELS["PV"], PACK=KERNELS["pack"])


# ----------------------------------------------------------------------------- part 1
def checks():
    """The verdicts and sizes that the prose states."""
    C, S, T, U, D = (PL[a] for a in "CSTUD")
    if not (D["tls"] == U["tls"] == T["tls"] and D["frame"] == U["frame"] == S["frame"] and S["tls"] == C["tls"] and T["frame"] == C["frame"]
            and D["s_byte"] == U["s_byte"] and D["q_byte"] == U["q_byte"] and T["instructions"] == C["instructions"]):
        stop("the desk read does not hold the sizes that the text states")
    if T["tls"] - C["tls"] != P_BYTES:
        stop("the growth of the thread-local block is not the size of the buffer P")
    for arm, row in PL.items():   # the rule of the stack place, for every build with its setting
        if (64 - row["tls_rounded"] - (row["setting"] - 512) - row["frame"]) % 4096 != row["predicted"]["sp"]:
            stop("the rule of the stack place does not give the predicted place of arm " + arm)
        if row["measured"]["min_share"] < 99.9:
            stop("arm %s: the sampler run does not show one place in 99.9 %% or more of the samples" % arm)
    # sampler-other-samples.json was written on 2026-12-03, before the test of 2026-12-04. Section H reads it: the README sentences of
    # that section give its counts. The same tool ran again after the test (folder apply-round1). That file holds every sampler run of
    # places.json, and section G takes the two runs of the test from it.
    if sorted(SP_ALL) != sorted(PL):
        stop("sampler-other-samples-20-runs.json does not hold every sampler run of places.json")
    if sorted(SP_OTHER) != sorted(a for a in PL if a not in GATE_SAMPLER) or any(SP_ALL[a] != SP_OTHER[a] for a in SP_OTHER):
        stop("sampler-other-samples.json does not hold the sampler runs before the test of 2026-12-04 with the counts of the second run of the tool")
    if any(PL[a]["sampler_run"] != "G__%s__p%d" % (a, p) for a, p in GATE_SAMPLER.items()):
        stop("places.json does not name the sampler runs 9601 and 9602 for the builds o and l")
    # the revert builds: each one sits at the stack place of the build that the text names, and has its sizes
    for arm, twin in REVERT_TWIN.items():
        if any(PL[arm]["measured"][k] != PL[twin]["measured"][k] for k in ("sp", "s_pages", "dot_q")) or PL[arm]["frame"] != PL[twin]["frame"]:
            stop("the revert build %s does not sit at the stack place of the build %s" % (arm, twin))
    if not (PL["g"]["instructions"] == PL["n"]["instructions"] == C["instructions"] and PL["b"]["instructions"] == PL["h"]["instructions"] == D["instructions"]
            and PL["g"]["tls"] == D["tls"] and PL["b"]["tls"] == PL["n"]["tls"] == C["tls"]):
        stop("the desk read of the revert builds does not hold the sizes that the text states")
    for src, a, b, verdict in (("EP", "x", "y", "loss"), ("EP", "C", "D", "loss"), ("EP", "y", "D", "stable"), ("EP", "x", "C", "stable"),
                               ("SE", "C", "U", "loss"), ("SE", "C", "D", "loss"), ("SE", "U", "D", "stable"),
                               ("SE", "C", "S", "no loss of the nightly size"), ("SE", "C", "T", "open"), ("SE", "D", "E", "open"),
                               ("S8", "C", "T", "loss"), ("S8", "D", "E", "stable"), ("S8", "C", "D", "loss"),
                               ("FX", "C", "V", "loss"), ("FX", "C", "K", "loss"), ("FX", "K", "D", "stable"), ("FX", "C", "W", "stable"),
                               ("FX", "C", "Z", "stable"), ("FX", "D", "E", "stable"), ("FX", "V", "K", "stable"),
                               ("SB", "C", "Q", "loss"), ("SB", "Q", "T", "stable"), ("SB", "C", "T", "loss")) + REVERT_VERDICTS:
        need(src, a, b, verdict)
    e4 = pair("FX", "D", "E")
    qt = pair("SB", "Q", "T")
    if not (e4["hi"] < 0 and qt["lo"] < 0 < qt["hi"] and pair("SE", "C", "S")["lo"] < 0 < pair("SE", "C", "S")["hi"]
            and pair("FX", "V", "K")["lo"] > 0):
        stop("a sign read-out of the prose does not hold")
    for arm in "gbn":   # the PR without the block loses less than the PR
        if pair("RV", "D", arm)["lo"] <= 0:
            stop("the pair D to %s does not lie above 0 with its whole interval; the text says it does" % arm)
    if not pair("RV", "C", "b")["lo"] < 0 or pair("RV", "C", "g")["hi"] >= 0:
        stop("a sign read-out of the revert runs does not hold")
    if len(COUNTED) != sum(d["runs"] for d in LOADS.values()):
        stop("the count of counted runs differs between the markers and the load summaries")
    asm_checks()
    gate_checks()



REVERT_TWIN = {"g": "T", "b": "S", "n": "C", "h": "D", "f": "D", "m": "D"}   # revert build: the build with the same stack place and frame
REVERT_VERDICTS = (("RV", "C", "D", "loss"), ("RV", "D", "E", "open"), ("RV", "C", "g", "loss"), ("RV", "C", "b", "no loss of the nightly size"),
                   ("RV", "C", "n", "stable"), ("RV", "C", "h", "loss"), ("RV", "C", "f", "loss"), ("RV", "C", "m", "loss"),
                   ("RV", "D", "h", "stable"), ("RV", "D", "f", "open"), ("RV", "D", "m", "stable"))


# ----------------------------------------------------------------------------- the test of jhan of 2026-12-04 (part 2, section G)
GATE_TASK = ("Please do one more text, when reverting block 1, instead of "
             "`return model_head_size == HEAD_SIZE_128 && (model_kv_mul == GROUP_HEADS_4 || model_kv_mul == 16);`, just do `return False;`. "
             "This basically tell compiler not to bring in Muse Glimmer AMX code at all, neither the data associated with it, right? E.g. the 2nd P. "
             "So we shall see no regression at AMD. But we will still cannot get rid off the code for AMD because we build one binary for both processors "
             "and cpuid read is at run time. Anyway, please do the above test to confirm my understanding")   # the task text of jhan, as the README holds it
GATE_PAIRS = (("C", "D"), ("C", "g"), ("C", "o"), ("C", "p"), ("C", "l"), ("g", "o"), ("g", "p"), ("o", "p"), ("o", "l"), ("p", "l"),
              ("D", "g"), ("D", "o"), ("D", "p"), ("D", "l"))   # the 14 pairs of the read-out, in the order of the README table
GATE_TWO_SIDED = (("C", "o"), ("C", "p"), ("C", "l"), ("g", "o"), ("g", "p"), ("o", "p"))   # the pairs that are judged in both directions
GATE_VERDICTS = {("C", "D"): "loss", ("C", "g"): "open", ("C", "o"): "loss", ("C", "p"): "loss", ("C", "l"): "stable", ("g", "o"): "open",
                 ("g", "p"): "stable", ("o", "p"): "stable"}   # the verdicts that the prose was written for. Every other pair: "no loss of the nightly size"
GATE_STATEMENTS = ("true in part", "not true for the second `P`",   # the verdicts of the README on the statements (a) to (d) of jhan
                   "not true for the build with `return false`. Outside the reading rule: build l (lower-case L), an extra build of this work, "
                   "shows no loss of %.2f %% or more" % LIMIT,
                   "the two facts are right, the conclusion is true in part")
GATE_PLACE_TWIN = {"o": "g", "l": "C"}   # build of the test: the earlier build with the same sizes and the same stack place
SOURCE_READING = re.sub(r"\s+", " ", open(os.path.join(GATE_DIR, "source", "source-reading.md"), encoding="utf-8").read())   # the read of the tron source


def desk_kernels(arm):
    """The compiled AMX kernel functions of one build in desk-facts.json: [(kernel name, head count or None, bytes)]."""
    k = DESK[arm]["kernels"]
    if sorted(k) != sorted(KERNELS.values()):
        stop("desk-facts.json does not hold the three AMX kernels for build " + arm)
    return [(name, e["template_argument"], e["bytes"]) for name in sorted(k) for e in k[name]]


def desk_refs(arm, heads):
    """The rows of desk-facts.json with the references to the three AMX kernel functions of one head count (None: the functions before the template)."""
    want = sorted("%s%s" % (name, "<%d>" % heads if heads else "") for name in KERNELS.values())
    rows = [r for r in DESK[arm]["references"] if r["function"] in want]
    if sorted(r["function"] for r in rows) != want:
        stop("desk-facts.json does not hold the references to the AMX kernel functions for %r heads of build %s" % (heads, arm))
    return rows


def desk_calls(arm, heads):
    """Calls to each of the three AMX kernel functions of one head count in one build. Stops when the three functions do not have one count,
    or when a function is reached in another way than a call (a jump, another relative address, a stored address, a relocation entry)."""
    rows = desk_refs(arm, heads)
    if any(r["jumps"] or r["other_rel32"] or r["address_values_in_data"] or r["relocation_entries"] for r in rows) or len(set(r["calls"] for r in rows)) != 1:
        stop("the references to the AMX kernel functions of build %s are not calls alone, with one count for the three functions" % arm)
    return rows[0]["calls"]


def desk_callers(arm, heads):
    """The model marks of the functions that call the AMX kernel functions of one head count. Every caller is a copy of an attention function."""
    holders = [h for r in desk_refs(arm, heads) for h in r["holders"]]
    if any("16apply_page_rangeI" not in h["holder_marks"] for h in holders):
        stop("a caller of an AMX kernel function in build %s is not an attention function" % arm)
    return sorted(set(h["holder_marks"][0] for h in holders))


def desk_p(arm):
    """[(head count or None, start byte in the thread-local block)] of the buffers P of one build."""
    return [(b["template_argument"], b["offset"]) for b in DESK[arm]["pv_buffers"]]


def kernel_pair_equal(a, b):
    """The count of instructions when kernel-pair.py found the attention function of Muse Glimmer equal in two builds, instruction for
    instruction, with jump targets and addresses relative to the instruction pointer masked. None when the two functions differ."""
    text = open(os.path.join(BUILD, "kernel-pair-%s-%s.txt" % (a, b)), encoding="utf-8").read()
    m = re.search(r"whole kernel, jump targets and rip-relative addresses masked: (\d+) of (\d+) \(build %s\) and (\d+) \(build %s\) instructions equal" % (a, b), text)
    if not m:
        stop("kernel-pair-%s-%s.txt is not in the expected form" % (a, b))
    same = len(set(m.groups())) == 1
    if same != ("CHECK whole kernel at the loosest level: equal (0 differing lines)" in text):
        stop("kernel-pair-%s-%s.txt: the count of equal instructions and the check line do not agree" % (a, b))
    return int(m.group(1)) if same else None


def gate_predicted():
    """{pair: prediction text} from the prediction table that the README fixed before the runs. A row can name several pairs."""
    _, head, rows = readme_table("Gate-off test: predicted results and the reading rule")
    if head != ["Pair", "Prediction", "Source of the prediction"]:
        stop("the prediction table of the test of 2026-12-04 has other columns than the page expects")
    out = {}
    for cells in rows:
        for a, b in re.findall(r"\b([A-Za-z]) to ([A-Za-z])\b", cells[0]):
            out[(a, b)] = cells[1]
    if sorted(out) != sorted(GATE_PAIRS):
        stop("the prediction table of the test of 2026-12-04 does not name the 14 pairs of the read-out")
    return out


GATE_MEAN_RANGE = {("C", "D"): (-3.4, -2.4), ("C", "g"): (-2.0, -0.9), ("C", "o"): (-2.0, -0.9), ("C", "p"): (-2.0, -0.9), ("g", "o"): (-0.9, 0.9), ("g", "p"): (-0.9, 0.9),
                   ("o", "p"): (-0.9, 0.9), ("o", "l"): (0.9, 2.0), ("p", "l"): (0.9, 2.0), ("D", "g"): (0.6, 1.6), ("D", "o"): (0.6, 1.6), ("D", "p"): (0.6, 1.6),
                   ("D", "l"): (2.4, 3.6)}   # the predicted range of the mean in percent, for every pair but C to l. gate_held() checks it against the README table


def gate_miss(k):
    """None when the prediction of the README for one pair held. Otherwise a text that says how the result missed it.
    A range is compared with the exact mean, as the README does for this test. (The earlier prediction tables compare after rounding to 0.1 %.)"""
    r = pair("GO", *k)
    if k == ("C", "l"):
        return None if r["verdict"] == "stable" and r.get("two_sided") else "the pair is not \u201cstable\u201d in both directions"
    lo, hi = GATE_MEAN_RANGE[k]
    if not lo <= r["mean"] <= hi:
        return "the mean lies %.2f percentage points %s the range" % ((lo - r["mean"], "below") if r["mean"] < lo else (r["mean"] - hi, "above"))
    if k == ("C", "D") and r["verdict"] != "loss":
        return "the verdict is not \u201closs\u201d"
    if k in (("C", "g"), ("C", "o"), ("C", "p")) and not (r["hi"] < 0 and r["verdict"] in ("loss", "open")):
        return "the interval does not lie below 0 as a whole"
    return None


def gate_held():
    """{pair: True when the prediction of the README held}, after a check that the README table holds the ranges that gate_miss() tests."""
    texts = gate_predicted()
    for k in GATE_PAIRS:
        if k == ("C", "l"):
            want = "inside \u00b1%.2f %%" % LIMIT
        else:
            lo, hi = GATE_MEAN_RANGE[k]
            want = ("inside \u00b1%.1f %%" % hi if lo == -hi else "\u2212%.1f to \u2212%.1f %%" % (-hi, -lo) if hi < 0 else "+%.1f to +%.1f %%" % (lo, hi))
        if want not in texts[k]:
            stop("the prediction of the README for the pair %s to %s does not hold the range %r that the page tests" % (k[0], k[1], want))
    return {k: gate_miss(k) is None for k in GATE_PAIRS}


def gate_reading():
    """The outcome by the reading rule that the README fixed before the runs: "statement" (statement (c) of jhan holds), "prediction"
    (the prediction of the record holds) or "not decided". Only the pairs from the reference to the two copies of build o count."""
    co, cp = pair("GO", "C", "o"), pair("GO", "C", "p")
    if all(r["verdict"] == "stable" and r.get("two_sided") for r in (co, cp)):
        return "statement"
    if all(r["hi"] < 0 and -2.0 <= r["mean"] <= -0.9 for r in (co, cp)):
        return "prediction"
    return "not decided"


def gate_checks():
    """The test of jhan of 2026-12-04: the sizes, counts and verdicts that the prose of section G states. Stops when a file holds another value."""
    if sorted(DESK) != sorted("olgnCD"):
        stop("desk-facts.json does not hold the builds o, l, g, n, C and D")
    for arm in DESK:   # desk-facts.json against places.json, and against summary.json for the builds that asm-check.py read
        d, f, p = DESK[arm], DESK[arm]["attention"]["G"], PL[arm]
        if (d["pt_tls"]["memory_bytes"], d["pt_tls"]["rounded_up"], f["frame_bytes"], f["instructions"], f["s_pages_frame_byte"], f["dot_q_frame_byte"]) != (
                p["tls"], p["tls_rounded"], p["frame"], p["instructions"], p["s_byte"], p["q_byte"]):
            stop("desk-facts.json and places.json give other sizes for build " + arm)
        if arm in ASM_ARMS and (asm(arm)["sha256"], asm(arm)["bytes"], amx_calls(arm)) != (d["sha256"], d["bytes"], f["calls_into_amx_namespace"]["count"]):
            stop("desk-facts.json and summary.json do not describe the same build " + arm)
        # build n holds the one shared buffer of the revert patch, which has another name than P. The text of section G names no buffer of build n
        if any(b["bytes"] != P_BYTES or (b["name"] != "P" and arm != "n") for b in d["pv_buffers"]):
            stop("a buffer P of build %s in desk-facts.json does not have %d bytes" % (arm, P_BYTES))

    go = LOADS["GO"]["arms"]   # the run records name the builds that the desk read, each with the C library setting of the search
    if sorted(go) != sorted(GATE_ARMS):
        stop("the load summary of the passes 601 to 604 does not hold the six arms of the test")
    for arm in GATE_ARMS:
        if (go[arm]["runs"] != len(GATE_PASSES) or len(go[arm]["builds"]) != 1 or not go[arm]["builds"][0].endswith(" " + DESK[COPY_OF.get(arm, arm) if arm == "p" else arm]["sha256"][:16])
                or go[arm]["settings"] != ["GLIBC_TUNABLES=glibc.rtld.optional_static_tls=%d" % NIGHTLY_SETTING]):
            stop("arm %s of the passes 601 to 604 did not run 4 times with the build that the desk read names and the setting %d" % (arm, NIGHTLY_SETTING))
    said("build o `%s` (%s bytes), build l `%s` (%s bytes)" % (DESK["o"]["sha256"][:16], n(DESK["o"]["bytes"]), DESK["l"]["sha256"][:16], n(DESK["l"]["bytes"])), README_FLAT)
    # the buffers P and the thread-local block
    if not (len(desk_p("o")) == 2 and [h for h, _ in desk_p("o")] == [4, 16] and desk_p("o")[1][1] - desk_p("o")[0][1] == P_BYTES
            and desk_p("o") == desk_p("g") == desk_p("D") and PL["o"]["tls"] == PL["g"]["tls"] == PL["D"]["tls"]):
        stop("build o does not hold the two buffers P and the thread-local block of the PR build; the text says it does")
    if not (desk_p("l") == desk_p("o")[:1] and len(desk_p("C")) == 1 and desk_p("C")[0][1] == desk_p("l")[0][1]
            and PL["l"]["tls"] == PL["C"]["tls"] and PL["o"]["tls"] - PL["l"]["tls"] == P_BYTES):
        stop("build l does not hold one buffer P and the thread-local block of the commit before the PR; the text says it does")
    tls = lambda arm, names: [(t["offset"], t["bytes"]) + ((t["symbol"],) if names else ()) for t in DESK[arm]["tls_symbols"]]
    if tls("o", True) != tls("g", True) or tls("l", False) != tls("C", False) or DESK["l"]["symbols_with_16_head_argument"] or not DESK["o"]["symbols_with_16_head_argument"]:
        stop("the thread-local symbols of the builds o and l, or the symbols for 16 heads, are not as the text states")
    # the AMX kernel functions and the calls to them
    six = [(k, h) for k in sorted(KERNELS.values()) for h in (4, 16)]
    if ([x[:2] for x in desk_kernels("o")] != six or desk_kernels("o") != desk_kernels("g") or desk_kernels("o") != desk_kernels("D")
            or desk_kernels("l") != [x for x in desk_kernels("o") if x[1] == 4] or [x[:2] for x in desk_kernels("C")] != [(k, None) for k in sorted(KERNELS.values())]):
        stop("the AMX kernel functions of the builds o, l, g, D and C are not as the text states")
    copies = len(DESK["o"]["apply_page_range_copies"]["Muse Glimmer"])   # each model has this many compiled copies of its attention function
    if (desk_calls("o", 4), desk_calls("o", 16), desk_calls("l", 4), desk_calls("g", 16)) != (0, 0, 0, 0):
        stop("a build of the test holds a call to an AMX kernel function that the text says has no caller")
    if not (desk_calls("g", 4) == desk_calls("D", 4) == desk_calls("D", 16) == desk_calls("C", None) == copies == 3
            and desk_callers("g", 4) == desk_callers("D", 4) == desk_callers("C", None) == ["3llmI"] and desk_callers("D", 16) == ["Muse_Glimmer"]):
        stop("the callers of the AMX kernel functions in the builds g, D and C are not as the text states")
    # the attention function of Muse Glimmer
    for arm in "ol":
        f = DESK[arm]["attention"]["G"]
        if f["calls_into_amx_namespace"]["count"] != 0 or f["jumps_into_amx_namespace"] != 0 or (f["frame_bytes"], f["instructions"]) != (PL["C"]["frame"], PL["C"]["instructions"]):
            stop("the attention function of build %s holds AMX code, or it does not have the sizes of the commit before the PR" % arm)
    if DESK["D"]["attention"]["G"]["calls_into_amx_namespace"]["count"] == 0 or PL["D"]["frame"] <= PL["o"]["frame"]:
        stop("the attention function of the PR build is not larger than the one of build o; the text says it is")
    if (sorted(re.sub(r"<\d+>", "", x) for x in DESK["D"]["attention"]["G"]["calls_into_amx_namespace"]["names"])
            != sorted(list(KERNELS.values()) + ["available", "begin_region", "end_region"])):
        stop("the attention function of the PR build does not call the six AMX functions that the word list names")

    same = [kernel_pair_equal(a, b) for a, b in (("o", "g"), ("l", "n"), ("l", "C"), ("o", "C"), ("o", "l"))]
    if set(same) != {PL["C"]["instructions"]} or kernel_pair_equal("o", "D") is not None:
        stop("the kernel comparison files do not show the attention function of the builds o and l equal to the one of the builds g, n and C")
    # the stack place: predicted in the README before the runs, measured in the two sampler runs
    _, phead, prows = readme_table("Gate-off test: predicted places")
    if [r[0] for r in prows] != ["o", "p", "l"]:
        stop("the README table of the predicted places of the test of 2026-12-04 has other rows than the page expects")
    for cells in prows:
        want = PL[COPY_OF.get(cells[0], cells[0])]["predicted"]
        if cells[2:5] != [n(want["sp"]), n(want["s_pages"]), n(want["dot_q"])]:
            stop("the predicted place of arm %s in the README is not the one of places.json" % cells[0])
    for arm, twin in GATE_PLACE_TWIN.items():
        if not PL[arm]["measured"]["equal_to_prediction"] or any(PL[arm]["measured"][k] != PL[twin]["measured"][k] for k in ("sp", "s_pages", "dot_q")):
            stop("build %s does not sit at the predicted stack place, the place of build %s" % (arm, twin))
    if any(PL["Q"]["measured"][k] != PL["o"]["measured"][k] for k in ("sp", "s_pages", "dot_q")) or place("W") != place("l"):
        stop("the moved builds Q and W do not sit at the places of the builds o and l; the text on build l says they do")
    # the pairs: verdicts, sign read-outs, and the reading by the rule
    got = SRC["GO"]["cells"]["G"]["pairs"]
    if sorted(got) != sorted("%s_%s" % k for k in GATE_PAIRS):
        stop("analysis-gateoff.json does not hold the 14 pairs of the test of 2026-12-04")
    for k in GATE_PAIRS:
        r = need("GO", k[0], k[1], GATE_VERDICTS.get(k, "no loss of the nightly size"))
        if r["passes"] != list(GATE_PASSES) or bool(r.get("two_sided")) != (k in GATE_TWO_SIDED):
            stop("the pair %s to %s is not read over the passes 601 to 604, or not in the directions that the text states" % k)
        if r["sign"] != ("shows a loss" if r["hi"] < 0 else "shows a gain" if r["lo"] > 0 else "contains 0"):
            stop("the column \"Against 0\" of the pair %s to %s does not fit its interval" % k)
    co, cp, cl, cg, op = (pair("GO", a, b) for a, b in (("C", "o"), ("C", "p"), ("C", "l"), ("C", "g"), ("o", "p")))
    if not (co["hi"] < 0 and cp["hi"] < 0 and cg["hi"] < 0 and cl["lo"] < 0 < cl["hi"] and all(d < 0 for d in cl["diffs"]) and op["lo"] > 0 and all(d > 0 for d in op["diffs"])
            and pair("GO", "o", "l")["lo"] > 0 and pair("GO", "p", "l")["lo"] > 0 and pair("GO", "g", "o")["lo"] < 0 < pair("GO", "g", "o")["hi"]
            and pair("GO", "g", "p")["lo"] < 0 < pair("GO", "g", "p")["hi"] and all(abs(pair("GO", "g", b)["mean"]) < copy_yard() for b in "op")):
        stop("a sign read-out of the test of 2026-12-04 does not hold")
    if gate_reading() != "prediction":
        stop("the reading rule of the test of 2026-12-04 gives %r; the text of section G was written for the outcome \"prediction\"" % gate_reading())
    held = gate_held()
    said("%d of the %d predictions held." % (sum(held.values()), len(held)))
    # the result tables of the README against the result files (the page builds its tables from the files)
    _, rhead, rrows = readme_table("Gate-off test: results", 1)
    if rhead[:1] != ["Pair"] or [tuple(re.match(r"(\w) to (\w)$", r[0]).groups()) for r in rrows] != list(GATE_PAIRS):
        stop("the result table of the README for the passes 601 to 604 does not hold the 14 pairs in the expected order")
    for k, cells in zip(GATE_PAIRS, rrows):
        r = pair("GO", *k)
        mine = ["%s %%" % pct(r["mean"]), span(r), "  ".join(pct(d) for d in r["diffs"]), '"%s"%s' % (r["verdict"], " (both directions)" if r.get("two_sided") else ""), r["sign"]]
        if cells[2:7] != mine or cells[7] != ("yes" if held[k] else "no: " + gate_miss(k)):
            stop("the README row of the pair %s to %s differs from analysis-gateoff.json: %r against %r" % (k[0], k[1], cells[2:8], mine))
    _, shead, srows = readme_table("Gate-off test: results", 2)
    if shead != ["Statement", "Verdict", "Evidence"] or [r[1] for r in srows] != list(GATE_STATEMENTS) or [r[0][:3] for r in srows] != ["(a)", "(b)", "(c)", "(d)"]:
        stop("the README table of the four statements of jhan does not hold the verdicts that the page was written for")
    _, ahead, arows = readme_table("Gate-off test: results", 0)
    if [r[0][:1] for r in arows] != sorted(GATE_ARMS, key=lambda a: -rate("GO", a)) or any(r[3] != "%.3f" % rate("GO", r[0][:1]) for r in arows):
        stop("the README table of the decode perf per arm differs from analysis-gateoff.json")
    # the statistics files of the 26 runs of the test: no visit of the AMX path
    if GATE_STATS["files"] != 2 * len(GATE_RUNS) or GATE_STATS["amx_visits"] != 0 or GATE_STATS["files_with_counts"] != 2 * len(GATE_SAMPLER):
        stop("the attention statistics files of the test of 2026-12-04 are not as the text states")
    gate_off_spans()


def busy_max():
    return max(d["busy_all_max"] for d in LOADS.values())


def copies():
    """The four copies of the PR build in the passes 505 to 508, and the checks of what the text states about them."""
    dr, es_ = pair("R2", "D", "r"), pair("R2", "E", "s")
    means = {a: pair("R2", "C", a)["mean"] for a in "DrEs"}
    order = sorted(means, key=means.get, reverse=True)
    out = {"hyp_n": abs(dr["mean"]) <= 0.3 and abs(es_["mean"]) <= 0.3, "spread": max(means.values()) - min(means.values()),
           "fastest": order[0], "slowest": order[-1], "means": means, "order": order}
    said("Hypothesis N (the node of the copy decides): arm r agrees with arm D, and arm s agrees with arm E, each within")
    said("Hypothesis I (each copy has its own level): the arms r and s do not sort by node.")
    # the text of this report: hypothesis N does not hold, and the fastest and the slowest copy lie on one node
    if out["hyp_n"] or not (order[0] == "s" and order[-1] == "E" and es_["lo"] > 0 and dr["lo"] < 0 < dr["hi"]):
        stop("the four copies of the PR build are not as the text states: s the fastest, E the slowest, D and r equal")
    if not all(pair("R8", "D", "E")["diffs"][k] < 0 for k in range(8)) or pair("R8", "D", "E")["verdict"] != "open":
        stop("the pair D to E over 8 passes is not as the text states")
    return out


def copies_reading(cp):
    """Reading of the check of the copies."""
    es_ = pair("R2", "E", "s")
    moved = [abs(pair("R2", "D", a)["mean"] - pair("RV", "D", a)["mean"]) for a in "hfm"]
    return ("Hypothesis N does not hold. The two copies on node 1 agree: D to r gives %s. The two copies on node 0 do not: E to s gives %s, "
            "with %s to %s %% in the single passes. The fastest copy (s) and the slowest copy (E) both lie on node 0. "
            "So the memory node of a copy does not explain the difference, and each copy has its own level (hypothesis I). The four copies span %.2f %%. "
            "The level of a copy can change between two queues: D to E gave %s in the passes 501 to 504 and %s in the passes 505 to 508, "
            "while the pairs of D with the builds h, f and m moved by %.2f %% at most. No cause is known. "
            "Hypothesis, not tested: the level comes from the physical memory pages that hold the files of the copy, for example through the place of the program code in the caches of the CPU. "
            "The test that would decide it: many fresh copies of one build in one queue, with the physical page numbers of each copy read as root. "
            "This report does not read a difference between two builds at the stack place of the PR as an effect of a build, "
            "when it is not larger than the largest mean difference between two copies of the PR build over 4 passes: %.2f %%."
            % (v("R2", "D", "r", True), v("R2", "E", "s", True), pct(min(es_["diffs"])), pct(max(es_["diffs"])), cp["spread"],
               v("RV", "D", "E"), v("R2", "D", "E"), max(moved), copy_yard()))


def copy_yard():
    """Percent: the largest difference between copies of the PR build in the revert passes. A smaller difference
    between two builds at the stack place of the PR is not read as an effect of a build."""
    return max(-pair("RV", "D", "E")["mean"], copies()["spread"])


def blocks_back():
    """The revert builds of the blocks 3, 4 and 5 that are faster than every copy of the PR build in the passes 505 to 508,
    with the whole interval above 0. This is the reading rule of the README, written before the runs."""
    said("In both cases a block carries a part of the loss only when its revert build is faster than every copy of the PR")
    return [a for a in "hfm" if all(pair("R2", c, a)["lo"] > 0 for c in "DrEs")]


def given_back(arm, src="RV"):
    """Percent of the loss of the PR that the revert build gives back, both read against the reference in the same passes
    (the passes 501 to 504, or those of another analysis file)."""
    d, r = pair(src, "C", "D"), pair(src, "C", arm)
    if not (d["hi"] < 0 and d["passes"] == r["passes"]):
        stop("no share for the revert build %s: the PR shows no loss in the same passes" % arm)
    return 100.0 * (1.0 - r["mean"] / d["mean"])


def queue_ends():
    """End of every counted queue as "2026-12-03 01:54", from the queue log of the test machine. One queue per group of passes, in the order of LOADS."""
    ends = re.findall(r"^queue-counted ended (\d{4}-\d\d-\d\d)T(\d\d:\d\d):\d\dZ: ok", open(os.path.join(RES, "queue-counted.log"), encoding="utf-8", errors="replace").read(), flags=re.M)
    if len(ends) != len(LOADS):
        stop("the queue log holds %d ends of a counted queue, the page knows %d groups of passes" % (len(ends), len(LOADS)))
    return ["%s %s" % e for e in ends]


def last_queue_end():
    """End of the last counted queue as "2026-12-03 01:54"."""
    return said(queue_ends()[-1])


def part1(now):
    C, S, T = PL["C"], PL["S"], PL["T"]
    ur, nr = pair_rates("SE", "C", "U"), pair_rates("RV", "C", "n")
    t8 = pair("S8", "C", "T")
    e4 = pair("FX", "D", "E")
    margin = -LIMIT - t8["hi"]
    rest = [pair("RV", "C", a) for a in "hfm"]
    rest_lo, rest_hi = min(r["mean"] for r in rest), max(r["mean"] for r in rest)
    ref_rates = [rate(s, "C") for s in ("SE", "FX", "SB", "RV")]
    task = said("The thought: Binary search of PR5022 code changes and identify the smallest change causing the regression.", README_FLAT)
    said('The task text of jhan (2026-12-02), verbatim: "%s"' % task, README_FLAT)
    meta = ('<p class="meta">Version of %s UTC. Test: andoria-07 (AMD test machine, 2 EPYC 9654 CPUs), model Muse Glimmer, 8 users, prompt length 1024 tokens, '
            '%d counted runs, complete on %s UTC. Load: at most %.2f %% of all CPUs were busy before a run.'
            '<br><b>Task</b> (jhan, 2026-12-02): \u201c%s\u201d</p>' % (now, len(COUNTED), last_queue_end(), busy_max(), esc(task)))
    short = ('<div class="short"><p><b>Short version.</b> On the AMD test machine, the whole decode perf loss of the model Muse Glimmer after PR 5022 of tron '
             '(the inference program under test) comes from two of its 5 code changes: the gate line (block 1), and the second thread-local buffer that block 2 creates. '
             'Added to the commit before the PR, the two give %.2f tokens per second against %.2f (%s, whole PR %s), and the PR without them gives %.2f against %.2f (%s). '
             'They move the stack data to a slow place, and this search does not say why that place is slow on the AMD CPU only.</p></div>'
             % (ur[1], ur[0], v("SE", "C", "U"), v("SE", "C", "D"), nr[1], nr[0], v("RV", "C", "n")))
    why = ('<ul class="why">'
           '<li><b>Finding %d</b>Added to the commit before the PR, the two changes give the whole loss of the PR.</li>'
           '<li><b>Finding %d</b>Taken out of the PR, the same two changes remove the loss. Without block 3, 4 or 5 the loss stays.</li>'
           '<li><b>Finding %d</b>The stack place decides the loss, with or without the code changes (extra runs, not asked for).</li></ul>'
           % (F_BOTH, F_OUT, F_PLACE))
    block3_file = [f["path"].rsplit("/", 1)[1] for f in BLOCKS["files"] if f["kind"] == "product code (new file)"]
    if block3_file != ["amx_attn_transpose.hpp"] or set(part["file"].rsplit("/", 1)[1] for part in BLOCKS["blocks"][2]["parts"]) != {"amx_attn.cpp", block3_file[0]}:
        stop("the new file of the PR is not the header of block 3; the legend of the figure of the builds names it")
    names = ["<b>%s</b> %s" % (c, t) for c, t in zip(FIG_COLS, ["gate line", "kernels as templates", "the second thread-local buffer, which block 2 creates",
                                                         "transpose in %s" % block3_file[0], "no zero fill", "view in place of a copy"])]
    f1 = "\n".join([
        '<h2>Finding %d. Added to the commit before the PR, both changes give the whole loss (%s, whole PR %s). Alone, the second buffer gives %s and the gate line %s</h2>'
        % (F_BOTH, v("SE", "C", "U"), v("SE", "C", "D"), v("S8", "C", "T"), v("SE", "C", "S")),
        '<figure aria-label="Eleven builds, each with the blocks of the PR that it holds and its change of decode perf against the reference."><div class="legend">'
        '<span><i class="k-in"></i>block in the build</span><span><i class="k-no"></i>not in</span><span><i class="k-out"></i>taken out of the PR</span>'
        '<span><i class="k-dot"></i>mean change, with its 97.5 %% interval</span>'
        '<span><i class="k-ring"></i>the same build at another stack place (extra run, Finding %d)</span>'
        '<span><i class="k-lim"></i>limit: 0.85 %% loss</span>' % F_PLACE,
        '<span><b>Blocks of PR 5022:</b></span>%s</div>' % "".join("<span>%s</span>" % name for name in names),
        '<div class="scroll">', builds_svg(),
        '</div><figcaption><b>Figure 1.</b> Dot: mean paired change of decode perf against the reference in the same 4 passes '
        '(8 for the second-buffer build). The reference is the first row at its own stack place (%.2f to %.2f tokens per second) %s. '
        'Colour: start byte of the score array in its memory page. An earlier probe build found the loss with that array alone %s. '
        'Part 2, section C, lists every changed code line of each block.</figcaption></figure>'
        % (min(ref_rates), max(ref_rates), R(REF_RESULTS), R(REF_PROBE)),
        '<ul class="tight">',
        '<li><b>Second buffer alone: %.0f %% of the loss.</b> In 8 passes it gives %s, the PR %s. '
        'The interval ends %.2f %% below the %.2f %% limit, and two copies of one build differed by %.2f %% in 4 of these passes. '
        'So “loss” is not firm.</li>'
        % (share_of_pr(), v("S8", "C", "T", True), v("S8", "C", "D"), margin, LIMIT, -e4["mean"]),
        '</ul>',
    ])
    rg, rb, rn = pair("RV", "C", "g"), pair("RV", "C", "b"), pair("RV", "C", "n")
    if rn["verdict"] != "stable":
        stop("the pair C to n is not stable; the heading of the finding says so")
    if blocks_back():
        stop("a revert build of the blocks 3, 4 and 5 is faster than every copy of the PR build: the text of the finding needs a rewrite")
    cp, e8, f8 = copies(), pair("R8", "D", "E"), pair("R8", "D", "f")
    if not (e8["hi"] < 0 and f8["hi"] < 0 and e8["verdict"] == f8["verdict"] == "open"):
        stop("the two open pairs are not open with the whole interval below 0 after 8 passes; the text says so")
    f2 = "\n".join([
        '<h2>Finding %d. Taken out of the PR, the same two changes remove the loss: %s without both (interval %s, stable). Without block 3, 4 or 5 the PR keeps its loss (%s to %s)</h2>'
        % (F_OUT, v("RV", "C", "n"), span(rn), pct(rest_lo), "%s %%" % pct(rest_hi)),
        '<ul class="tight">',
        '<li><b>Without the second buffer</b> (one buffer <code>P</code> for both instantiations): %s (interval %s), or %.0f %% of the loss of the PR given back. '
        '<b>Without the gate line:</b> %s (interval %s), or %.0f %% given back. '
        'The two shares are not a plain sum. Added alone, the gate line shows no loss (Finding %d). It shows a loss only at the slow stack place (Finding %d; part 2, section F).</li>'
        % (v("RV", "C", "b"), span(rb), given_back("b"), v("RV", "C", "g"), span(rg), given_back("g"), F_BOTH, F_PLACE),
        '<li><b>Without block 3, 4 or 5,</b> one at a time, the loss stays: %s, %s and %s against the reference. '
        'In 4 more passes (with extra runs, not asked for) none is faster than every copy of the PR build, so none gives a part of the loss back.</li>'
        % (v("RV", "C", "h"), v("RV", "C", "f"), v("RV", "C", "m")),
        '<li><b>Small differences stay open.</b> Over 8 passes a second copy of the PR build gave %s against the first (interval %s), '
        'and the build without block 4 gave %s (%s). Four copies of the PR build span %.2f %%, and their memory node does not explain it. '
        'So an effect of a block below about %.1f %% cannot be separated from the level of one copy.</li>'
        % (v("R8", "D", "E"), span(e8), v("R8", "D", "f"), span(f8), cp["spread"], copy_yard()),
        '</ul>',
    ])
    cv, cw = pair("FX", "C", "V"), pair("FX", "C", "W")
    if not (place("V") == place("D") and place("W") == place("C") and all(PL["Q"]["measured"][k] == PL["T"]["measured"][k] for k in ("sp", "s_pages", "dot_q"))):
        stop("the places of the moved builds are not those that the text of the place finding states")
    f3 = "\n".join([
        '<h2 class="pb">Finding %d. The stack place decides the loss, with or without the code changes: %s with no code change, %s with the whole PR (extra runs, not asked for)</h2>'
        % (F_PLACE, v("FX", "C", "V"), v("FX", "C", "W")),
        '<ul class="tight">',
        '<li><b>No code change, slow place.</b> The build of the commit before the PR, moved by a C library setting to the place of the PR build (score array at byte %s), '
        'gives %.2f tokens per second against %.2f at its own place (%s, interval %s).</li>'
        % (n(place("V")), pair_rates("FX", "C", "V")[1], pair_rates("FX", "C", "V")[0], v("FX", "C", "V"), span(cv)),
        '<li><b>Whole PR, fast place</b> (byte %s): %.2f against %.2f tokens per second (%s, interval %s).</li>'
        % (n(place("W")), pair_rates("FX", "C", "W")[1], pair_rates("FX", "C", "W")[0], v("FX", "C", "W"), span(cw)),
        '<li><b>Every build of Figure 1</b> has the result of its stack place. The six revert builds sit at the places predicted before their runs.</li>',
        '<li><b>Not resolved.</b> Why this place is slow on the AMD CPU and not on the Intel CPU: no run of this work was on an Intel machine, by the rule of the task. '
        'Which data in the stack frame costs the time: every step moves whole frames.</li>',
        '</ul>',
    ])
    _, _, p_row, i4 = buffer_pr_spans()
    code = "\n".join([
        '<h2>The two code changes, with their surrounding code (more code and the revert patches: part 2, section K)</h2>',
        '<figure class="codefig" aria-label="The code of the two changes: the gate line and the second thread-local buffer, each as PR 5022 made it and as the test build holds it."><div class="scroll">',
        fig_code_part1(),
        '</div><figcaption><b>Figure 2.</b> Code lines as in the tron commits and in the patch files of the test builds %s. '
        'Green rows (+) are added. The red row (-) is removed, and it has its old line number. The labels at the right are notes of this report, with sizes read from the compiled builds %s. '
        '<b>Gate line:</b> the compiler evaluates <code>shape_ok</code> and <code>group_heads_ok</code>. The %d checked builds hold no function, call or instruction of them. '
        'Since PR 5022 <code>shape_ok</code> gives true for Muse Glimmer. So the compiler adds the AMX branch to its attention function. '
        'Its AMX page code never runs on the AMD CPU. Its run-time check runs on every CPU. '
        'Block 1 of the PR and line %d give the same build, byte for byte (build j, section I). '
        '<b>Second buffer:</b> <code>P</code> is declared once, at line %d. The lines %d to %d are explicit instantiations. Each compiled function has its own <code>P</code>.</figcaption></figure>'
        % (R(REF_CODE), R(REF_RESULTS), len(ASM_ARMS), GP[find(GP, "add", T_GATE_TEST)].no, CP[p_row].no, CP[i4].no, CP[i4 + 3].no),
    ])
    path = "\n".join([
        '<h2>Path of the search: reproduce, read the builds, add changes, take changes out</h2>',
        '<figure aria-label="The steps of the search, each with what it excluded and what was left."><div class="scroll">', fig_chase(),
        '</div><figcaption><b>Figure 3.</b> Each step of the search with what it excluded and what was left %s. Figure 1 names the blocks.</figcaption></figure>' % R(REF_RECORD),
        '<ul class="tight">',
        '<li><b>Limits.</b> Block 2 was not taken out as a whole: its template code stays in every revert build. One machine and one test. '
        'Copies of one build differ by up to %.1f %%, and the cause is not known (Finding %d).</li>' % (copy_yard(), F_OUT),
        '</ul>',
    ])
    return "\n".join(['<section class="part1" id="part1">', meta, short, why, WORDS, f1, f2, f3, code, path,
                      '<div class="endpart" role="separator">End of part 1</div>', '</section>'])


# ----------------------------------------------------------------------------- part 2
def fx(*numbers):
    """The label in front of a heading of part 2: the findings of part 1 that the check supports."""
    if not numbers:
        return '<span class="fx">Other check</span>'
    return '<span class="fx">%s %s</span>' % ("Finding" if len(numbers) == 1 else "Findings", " and ".join(str(k) for k in numbers))


def chk(items):
    """A check as a list: what was tried, under what conditions, what it showed, where the files are."""
    return '<dl class="chk">' + "".join("<dt>%s</dt><dd>%s</dd>" % (k, val) for k, val in items) + "</dl>"


BUILD_NAME = {
    "x": ("Nightly build (all models), Nov 25", "3 PRs before PR 5022"),
    "y": ("Nightly build (all models), Nov 26", "PR 5022 and 2 later PRs"),
    "C": ("Our build (2 models), commit before PR 5022", "none (reference)"),
    "S": ("Test build with the gate line", "%d code line" % GATE_LINES),
    "T": ("Test build with the second buffer", "%d code lines" % BUFFER_LINES),
    "U": ("Test build with both changes", "%d code lines" % (GATE_LINES + BUFFER_LINES)),
    "D": ("Our build (2 models), PR 5022", "all 5 code changes"),
    "E": ("Second copy of the build of D", "all 5 code changes"),
    "r": ("Third copy of the build of D, written to memory node 1", "all 5 code changes"),
    "s": ("Fourth copy of the build of D, written to memory node 0", "all 5 code changes"),
    "V": ("The build of C, moved by the setting", "none"),
    "K": ("The build of S, moved by the setting", "%d code line" % GATE_LINES),
    "W": ("The build of D, moved by the setting", "all 5 code changes"),
    "Z": ("The build of U, moved by the setting", "%d code lines" % (GATE_LINES + BUFFER_LINES)),
    "Q": ("The build of C, moved by the setting", "none"),
    "g": ("Revert build: PR 5022 without the gate line", "the gate line of block 1 taken out"),
    "b": ("Revert build: PR 5022 without the second buffer", "one buffer P for both instantiations"),
    "n": ("Revert build: PR 5022 without both changes", "the gate line and the second buffer taken out"),
    "h": ("Revert build: PR 5022 without block 3", "transpose loop of before"),
    "f": ("Revert build: PR 5022 without block 4", "zero fill of before"),
    "m": ("Revert build: PR 5022 without block 5", "copy of before"),
    # the test of jhan of 2026-12-04 (section G). l is a lower-case L
    "o": ("Test of 2026-12-04: PR 5022 with <code>return false</code> in the gate function", "the gate function <code>shape_ok</code> returns false"),
    "p": ("Second copy of the build of o", "the gate function <code>shape_ok</code> returns false"),
    "l": ("Test of 2026-12-04: as build o, without the explicit instantiations for 16 heads", "as build o, and the 3 explicit instantiations for 16 heads taken out"),
}
LOAD_OF = {"x": "EP", "y": "EP", "C": "EP", "D": "EP", "S": "SE", "T": "SE", "U": "SE", "E": "SE", "V": "FX", "K": "FX", "W": "FX", "Z": "FX", "Q": "SB",
           "g": "RV", "b": "RV", "n": "RV", "h": "RV", "f": "RV", "m": "RV", "r": "R2", "s": "R2", "o": "GO", "p": "GO", "l": "GO"}
COPY_OF = {"E": "D", "r": "D", "s": "D", "p": "o"}   # copies of a build with the same setting: no sampler run of their own
COPIES = "Ers"   # the copies of the build of D


def letter(arm):
    """The letter of a build in a table cell. The body font draws a lower-case L like a capital i or a digit 1, so the cell says which sign it is."""
    return "<b>%s</b>%s" % (arm, " (lower-case L)" if arm == "l" else "")


def build_id(arm):
    ids = LOADS[LOAD_OF[arm]]["arms"][arm]["builds"]
    if len(ids) != 1:
        stop("arm %s ran more than one build" % arm)
    return ids[0]


def p2_builds():
    rows = []
    if sorted(COPY_OF) != sorted(COPIES + "p") or any(a in PL for a in COPY_OF) or sorted(list(PL) + list(COPY_OF)) != sorted("xyCSTUD" + COPIES + "VKWZQ" + REVERT_ARMS + "opl"):
        stop("the rows of the table of the builds are not the builds of places.json and their copies")
    for arm in "xyCSTUD" + COPIES + "VKWZQ" + REVERT_ARMS + "opl":
        base = COPY_OF.get(arm, arm)
        p = PL[base]
        if arm in COPY_OF and build_id(arm) != build_id(base):
            stop("arm %s is not the build of arm %s" % (arm, base))
        eng = p["measured"]["engines"]
        rows.append([letter(arm), BUILD_NAME[arm][0], BUILD_NAME[arm][1], n(p["setting"]), n(p["tls"]), n(p["frame"]), n(p["instructions"]),
                     n(p["measured"]["sp"]), n(p["measured"]["s_pages"]), n(p["measured"]["dot_q"]),
                     ("<code>%s</code>, %s samples" % (p["sampler_run"], n(sum(e["samples"] for e in eng)))) if arm not in COPY_OF else "none: sizes and places as %s" % base,
                     "<code>%s</code>" % esc(build_id(arm))])

    return table_html(["Letter", "Build", "Code change", "C library setting", "Thread-local block", "Stack frame", "Instructions",
                       "Stack pointer", "Score array", "Query-vector copies", "Sampler run", "Build id and first 16 digits of its sha256"], rows, "num pt builds")


def per_pass(src, a, b):
    return ", ".join(pct(d) for d in pair(src, a, b)["diffs"])


def run_list(src, arm, passes=None):
    return ", ".join("%.2f" % x for x in rates(src, arm, passes))


def p2_numbers():
    C, S, T = PL["C"], PL["S"], PL["T"]
    t8, d8 = pair("S8", "C", "T"), pair("S8", "C", "D")
    P4 = pair("SE", "C", "U")["passes"]
    F1, F2, F3 = "Finding %d" % F_BOTH, "Finding %d" % F_OUT, "Finding %d" % F_PLACE
    rows = []

    def pair_row(where, src, a, b, what):
        r = pair(src, a, b)
        rows.append([where, "%s (%s)" % (v(src, a, b), span(r)), what, "<code>%s</code>, pair %s_%s" % (FILE[src], a, b),
                     "mean of the %d paired differences of the passes %s: %s. Interval: mean ± %.2f (Student's t, sd %.2f)"
                     % (r["n"], PASSES[src], per_pass(src, a, b), r["half"], r["sd"])])

    def rate_row(where, src, arm, what, passes=None):
        rows.append([where, "%.2f tokens per second" % rate(src, arm, passes), what, "<code>%s</code>, rates of %s" % (FILE[src], arm),
                     "mean of the run rates: %s" % run_list(src, arm, passes)])

    def back_row(arm, what):
        d, r = pair("RV", "C", "D"), pair("RV", "C", arm)
        rows.append([F2, "%.0f %% of the loss" % given_back(arm), what, "<code>analysis-revert.json</code>, pairs C_D and C_%s" % arm,
                     "100 × (1 − %.3f / %.3f) = %.1f, with both losses in percent" % (-r["mean"], -d["mean"], given_back(arm))])

    # the line under the title
    rows.append(["Line under the title", "%d counted runs" % len(COUNTED), "runs that enter a result", "markers <code>l2/G__*__p*.ok</code> with a pass number below 9000",
                 " + ".join(str(LOADS[s]["runs"]) for s in LOADS) + " = %d" % len(COUNTED)])
    rows.append(["Line under the title", "complete on %s UTC" % last_queue_end(), "end of the last counted queue", "<code>queue-counted.log</code>, last line “queue-counted ended”",
                 "the time of that line, without its seconds"])
    rows.append(["Line under the title", "%.2f %% of all CPUs" % busy_max(), "largest busy share before a counted run", "<code>load-*.json</code>, <code>busy_all_max</code>",
                 "largest of " + ", ".join("%.2f" % LOADS[s]["busy_all_max"] for s in LOADS)])
    rows.append(["Line under the title", "8 users, prompt length 1024 tokens", "conditions of every counted run", "first line of every run log <code>l2/G__*.txt</code>",
                 "<code>%s</code> in all %d logs of counted runs" % (RUN_SHAPE, len(COUNTED))])
    # the short version
    rows.append(["Short version", "5 code changes", "blocks of PR 5022 that reach the server program", "<code>code/blocks.json</code> (tool <code>block-map.py</code>), section C",
                 "count of the blocks: %d" % len(BLOCKS["blocks"])])
    rate_row("Short version", "SE", "U", "test build with both changes", P4)
    rate_row("Short version", "SE", "C", "the reference in the passes 201 to 204", P4)
    pair_row("Short version, %s, Figures 1 and 3" % F1, "SE", "C", "U", "both changes against the reference")
    pair_row("Short version, %s, Figure 1" % F1, "SE", "C", "D", "whole PR against the reference")
    rate_row("Short version", "RV", "n", "PR without both changes")
    rate_row("Short version, %s" % F2, "RV", "C", "the reference in the passes 501 to 504")
    pair_row("Short version, %s, Figures 1 and 3" % F2, "RV", "C", "n", "PR without both changes against the reference")
    # finding 1: changes added to the commit before the PR
    pair_row("%s, Figure 1" % F1, "S8", "C", "T", "second buffer alone, 8 passes")
    pair_row(F1, "S8", "C", "D", "whole PR over the same 8 passes")
    rows.append([F1, "%.0f %% of the loss" % share_of_pr(), "share of the second buffer alone", "the rows of C_T and C_D over 8 passes", "100 × %.3f / %.3f = %.1f, with both losses in percent" % (-t8["mean"], -d8["mean"], share_of_pr())])
    rows.append([F1, "%.2f %%" % (-LIMIT - t8["hi"]), "distance of the interval from the limit", "<code>analysis-second.json</code>, pair C_T",
                 "upper end %s, limit %s: %.2f − %.2f" % (pct(t8["hi"]), pct(-LIMIT), -t8["hi"], LIMIT)])
    rows.append(["%s, Figure 1" % F1, "%.2f %%" % LIMIT, "limit of the rule", "<code>analyze.py</code>, cell G", "half of the nightly loss: %.1f / 2" % NIGHTLY_LOSS])
    pair_row("%s (two copies of one build), limits" % F1, "FX", "D", "E", "PR build against its second copy, passes 301 to 304")
    pair_row("%s, Figure 1" % F1, "SE", "C", "S", "gate line alone")
    rows.append(["Figures 1 and 2", "%d, %d and %d code lines" % (GATE_LINES, BUFFER_LINES, GATE_LINES + BUFFER_LINES), "size of the two changes in the test builds",
                 "<code>patches/gate-line.patch</code>, <code>patches/second-tls-buffer.patch</code>",
                 "added lines that are not comments: %d (with 1 removed line) and %d" % (GATE_LINES, BUFFER_LINES)])
    # finding 2: changes taken out of the PR
    for arm, what in (("h", "PR without block 3"), ("f", "PR without block 4"), ("m", "PR without block 5")):
        pair_row("%s (the range in its heading), Figure 1" % F2, "RV", "C", arm, what + " against the reference")
    pair_row("%s, Figure 1" % F2, "RV", "C", "b", "PR without the second buffer against the reference")
    pair_row("%s (base of the two shares below)" % F2, "RV", "C", "D", "whole PR against the reference, passes 501 to 504")
    back_row("b", "loss of the PR that the build without the second buffer gives back")
    pair_row("%s, Figure 1" % F2, "RV", "C", "g", "PR without the gate line against the reference")
    back_row("g", "loss of the PR that the build without the gate line gives back")
    for arm, what in (("h", "block 3"), ("f", "block 4"), ("m", "block 5")):
        pair_row("%s, Figure 3" % F2, "RV", "D", arm, "PR build to the PR without %s" % what)
    pair_row("%s (small differences)" % F2, "R8", "D", "E", "PR build against its second copy, passes 501 to 508")
    pair_row("%s (small differences)" % F2, "R8", "D", "f", "PR build to the PR without block 4, passes 501 to 508")
    cp = copies()
    rows.append(["%s (small differences)" % F2, "%.2f %%" % cp["spread"], "the fastest copy of the PR build against the slowest one, passes 505 to 508",
                 "<code>analysis-revert-copies2.json</code>, pairs C_D, C_r, C_E and C_s",
                 "means against the reference: %s. Largest minus smallest: copy %s minus copy %s. Memory nodes of the copies: D and r on node 1, E and s on node 0 (<code>filepages-l2-20261203T0610Z.txt</code>)"
                 % (", ".join("%s %s" % (a, pct(cp["means"][a])) for a in "DrEs"), cp["fastest"], cp["slowest"])])
    rows.append(["%s, limits" % F2, "about %.1f %%" % copy_yard(), "largest difference between copies of the PR build in the revert passes",
                 "the row above, and <code>analysis-revert.json</code>, pair D_E",
                 "larger of %.2f (passes 505 to 508) and %.2f (first copy to second copy, passes 501 to 504)" % (cp["spread"], -pair("RV", "D", "E")["mean"])])
    rows.append([F2, "none faster than every copy", "each build without block 3, 4 or 5 against each of the four copies of the PR build, passes 505 to 508",
                 "<code>analysis-revert-copies2.json</code>, the 12 pairs from D, r, E and s to h, f and m",
                 "lower ends of the 12 intervals: %s. A block gives a part of the loss back only when all 4 of its values are above 0"
                 % ". ".join("%s: %s" % (arm, ", ".join(pct(pair("R2", c, arm)["lo"]) for c in "DrEs")) for arm in "hfm")])
    pair_row("base of the number above (first copy to second copy)", "RV", "D", "E", "PR build against its second copy, passes 501 to 504")
    # finding 3: the place
    pair_row("%s, Figure 1" % F3, "FX", "C", "V", "no code change, score array at byte %s" % n(place("V")))
    rate_row(F3, "FX", "V", BUILD_NAME["V"][0] + " (C library setting %s)" % n(PL["V"]["setting"]))
    rate_row(F3, "FX", "C", "the reference in the passes 301 to 304")
    pair_row("%s, Figure 1" % F3, "FX", "C", "W", "whole PR, score array at byte %s" % n(place("W")))
    rate_row(F3, "FX", "W", BUILD_NAME["W"][0] + " (C library setting %s)" % n(PL["W"]["setting"]))
    pair_row("Figure 1", "SB", "C", "Q", "no code change, at the stack place of the second-buffer build")
    pair_row("Figure 1", "FX", "C", "K", "gate line alone, at the stack place of the PR build")
    pair_row("Figure 1", "FX", "C", "Z", "both changes, score array at byte %s" % n(place("Z")))
    ref = [("SE", "search"), ("FX", "fixed"), ("SB", "same"), ("RV", "revert")]
    rows.append(["Caption of Figure 1", "%.2f to %.2f tokens per second" % (min(rate(s, "C") for s, _ in ref), max(rate(s, "C") for s, _ in ref)),
                 "the reference in the four groups of passes", "rates of C in " + ", ".join("<code>analysis-%s.json</code>" % name for _, name in ref),
                 ", ".join("%.3f" % rate(s, "C") for s, _ in ref)])
    shown = sorted(set(place(a) for row in FIG_ROWS for a, _ in row[2]))
    rows.append(["%s, Figure 1" % F3, "bytes " + ", ".join(n(b) for b in shown), "start of the score array in its memory page", "<code>places.json</code>, <code>measured.s_pages</code>",
                 "(stack pointer offset of the sampler run + frame byte of the array) modulo 4,096"])
    # the code figure and the path of the search
    rows.append(["Figures 2 and 3", "%s to %s bytes (+%s)" % (n(C["frame"]), n(S["frame"]), n(S["frame"] - C["frame"])), "stack frame of the attention function without and with the gate line",
                 "<code>places.json</code>, <code>frame</code> of C and S", "%s − %s" % (n(S["frame"]), n(C["frame"]))])
    rows.append(["Figures 2 and 3", "%s to %s bytes (+%s)" % (n(C["tls"]), n(T["tls"]), n(T["tls"] - C["tls"])), "thread-local block without and with the second buffer",
                 "<code>places.json</code>, <code>tls</code> of C and T", "%s − %s" % (n(T["tls"]), n(C["tls"]))])
    rows.append(["Figure 2", "%s bytes" % n(P_BYTES), "size of the buffer <code>P</code>", "<code>code/pr5022.amx_attn_iface.hpp.diff</code>, constants <code>TILE_ROWS_16</code> and <code>PAGE_TOKENS_64</code>",
                 "%d rows × %d tokens × 2 bytes of <code>uint16_t</code>" % (constant("TILE_ROWS_16"), constant("PAGE_TOKENS_64"))])
    rows.append(["Figure 2", "line numbers of the code", "place of each code line in its file", "the hunk headers of the files under <code>code/</code> and <code>patches/</code>",
                 "counted from the first line of the hunk"])
    other = [a for a in ASM_ARMS if a not in REVERT_ARMS and a != "j"]   # the reference, the PR build and the test builds that ran
    if len(other) + len(REVERT_ARMS) + 1 != len(ASM_ARMS) or any(a not in PL for a in other + list(REVERT_ARMS)):
        stop("the builds that asm-check.py read are not builds of the search plus build j")
    rows.append(["Caption of Figure 2", "%d checked builds" % len(ASM_ARMS), "builds that the tool <code>asm-check.py</code> read (it reads symbols, sizes and calls from a compiled build)",
                 "<code>summary.json</code> in the evidence folder of the check of the compiled builds %s, key <code>builds</code>; section I" % R(REF_ASM),
                 "%d builds of the search (%s and the %d revert builds) + build j, which never ran" % (len(ASM_ARMS) - 1, ", ".join(other), len(REVERT_ARMS))])
    pair_row("Figure 3", "EP", "x", "y", "nightly builds (all models), Nov 25 to Nov 26")
    pair_row("Figure 3", "EP", "C", "D", "our builds (2 models), commit before PR 5022 to PR 5022")
    pair_row("Figure 3", "EP", "x", "C", "nightly build of Nov 25 to our build of the commit before")
    pair_row("Figure 3", "EP", "y", "D", "nightly build of Nov 26 to our build of PR 5022")
    for arm, what in (("x", "nightly build of Nov 25"), ("y", "nightly build of Nov 26"), ("C", "commit before PR 5022"), ("D", "PR 5022")):
        rate_row("Figure 3", "EP", arm, what + ", passes 101 to 104")
    pair_row("Figure 3", "SE", "U", "D", "both changes against the whole PR")
    return table_html(["Where in part 1", "Number", "What it is", "Source", "Calculation"], rows, "pt")


def p2_timeline():
    T = said

    def started(first, last):
        """Start of the first run of a group of passes, from the run logs."""
        return min(val["start"] for (arm, p), val in LOGS.items() if first <= p <= last)

    def period(start, end):
        """A time range. The date of the end is printed only when it differs from the date of the start."""
        if end <= start:
            stop("a time range of the timeline ends before it starts: %s, %s" % (start, end))
        return start + (" to " + end[11:] if start[:10] == end[:10] else "<br>to " + end)

    for first, last, stamp in ((101, 104, "2026-12-02 22:37"), (301, 304, "2026-12-03 00:16"), (401, 404, "2026-12-03 01:28")):
        if started(first, last) != T(stamp):
            stop("the first run of the passes %d to %d did not start at %s" % (first, last, stamp))
    runs = {s: LOADS[s]["runs"] for s in LOADS}
    said("m 04:28:56")
    end = queue_ends()[list(LOADS).index("R2")]
    if end != T(SECOND_END):
        stop("the counted queue of the second look did not end at %s" % SECOND_END)
    gate_end = last_queue_end()
    if list(LOADS)[-1] != "GO" or gate_end != T(GATE_END) or started(GATE_PASSES[0], GATE_PASSES[-1]) != "2026-12-04 16:08":
        stop("the counted queue of the test of 2026-12-04 did not run from 2026-12-04 16:08 to %s" % GATE_END)
    said("The counted queue ran from 16:08:30 to 17:00:46 UTC: 4 passes, %d runs, 0 repeated attempts." % runs["GO"])
    rows = [
        (T("2026-12-02 22:24"), "Machine read before the first run: load, logins, engines, huge page files", "", "J"),
        (T("2026-12-02 22:29"), "Predictions of the end-point check written", fx(F_BOTH, F_OUT), "F"),
        (T("2026-12-02 22:30 to 22:37"), "Sampler runs of the two nightly builds and of our two builds", fx(F_PLACE), "B, H"),
        (period(T("2026-12-02 22:33"), T("2026-12-02 22:46")), "The three test builds built on the build machine sw-dev-01", fx(F_BOTH), "B"),
        (period(T("2026-12-02 22:37"), T("2026-12-02 23:12")), "End-point check: passes 101 to 104, %d counted runs" % runs["EP"], fx(F_BOTH, F_OUT), "F"),
        (T("2026-12-02 22:47"), "Desk read of the three test builds", fx(F_BOTH), "F"),
        (T("2026-12-02 22:48"), "Predictions of the search written", fx(F_BOTH), "F"),
        (T("2026-12-02 23:00"), "Error of mine with the letters of the builds, found and fixed before the first search run", fx(), "I"),
        ("2026-12-02 23:05", "Predictions of the fixed-place runs written", fx(F_PLACE), "H"),
        (T("2026-12-02 23:13 to 23:17"), "Sampler runs of the three test builds", fx(F_PLACE), "B, H"),
        (period(started(201, 204), T("2026-12-03 00:09")), "Changes added to the commit before the PR: passes 201 to 204, %d counted runs" % runs["SE"], fx(F_BOTH), "F"),
        (T("2026-12-03 00:10"), "Predictions for the 4 more passes of the two open pairs written", fx(F_BOTH), "F"),
        (T("2026-12-03 00:10 to 00:16"), "Sampler runs of the four moved builds", fx(F_PLACE), "B, H"),
        (period(T("2026-12-03 00:16"), T("2026-12-03 01:26")),
         "Passes 301 to 304, %d counted runs: 4 more passes for the two open pairs, and the fixed-place runs" % runs["FX"], fx(F_BOTH, F_PLACE), "F, H"),
        (T("2026-12-03 00:31"), "Desk comparison of the builds of two build machines", fx(), "I"),
        ("2026-12-03 00:32", "Predictions of the same-build check written", fx(F_PLACE), "H"),
        (T("2026-12-03 00:39"), "The two engines read apart", fx(), "I"),
        (T("2026-12-03 00:41"), "Order of the builds inside each pass read", fx(), "I"),
        (T("2026-12-03 01:26 to 01:28"), "Sampler run of the reference build with the moved stack place", fx(F_PLACE), "B, H"),
        (T("2026-12-03 01:27"), "Second look of the rule over 8 passes", fx(F_BOTH), "F"),
        (period(T("2026-12-03 01:28"), T("2026-12-03 01:54")), "Same-build check: passes 401 to 404, %d counted runs" % runs["SB"], fx(F_PLACE), "H"),
        (T("2026-12-03 01:36"), "Memory node of the program copies read", fx(), "I"),
        (T("2026-12-03 01:54"), "Machine set back, and memory error counters read", "", "J"),
        (T("2026-12-03 03:57"), "Question of jhan: which blocks were tested with a revert? Answer: none in the runs up to then", fx(F_OUT), "C"),
        (T("2026-12-03 04:09"), "Five revert patches written, and checked against the PR commit", fx(F_OUT), "G, K"),
        (period(T("2026-12-03 04:10"), "2026-12-03 04:28"), "The six revert builds built on the build machine sw-dev-01", fx(F_OUT), "B, G"),
        (T("2026-12-03 04:13"), "Every changed code line of the PR sorted into the 5 blocks", fx(F_OUT), "C"),
        (T("2026-12-03 04:24 to 04:30"), "Desk read of the six revert builds", fx(F_OUT), "G"),
        (T("2026-12-03 04:30"), "Predictions of the revert runs written, and the machine read before the start", fx(F_OUT), "G, J"),
        (T("2026-12-03 04:30 to 04:39"), "Sampler runs of the six revert builds", fx(F_OUT, F_PLACE), "B, G"),
        (period(started(501, 504), T("2026-12-03 05:57")), "Changes taken out of the PR: passes 501 to 504, %d counted runs" % runs["RV"], fx(F_OUT), "G"),
        (T("2026-12-03 05:58"), "Machine set back after the passes 501 to 504", "", "J"),
        (T("2026-12-03 06:07"), "Five more pairs of the passes 501 to 504 read, against the second copy of the PR build", fx(F_OUT), "G"),
        (T("2026-12-03 06:08"), "Machine read before the start of the second look", "", "J"),
        (T("2026-12-03 06:09"), "Plan and predictions of the second look written", fx(F_OUT), "G"),
        (T("2026-12-03 06:10"), "Third copy of the PR build written to memory node 1", fx(F_OUT), "G"),
        (period(started(505, 508), end), "Second look: passes 505 to 508, %d counted runs. 4 more passes for the two open pairs, and two fresh copies of the PR build" % runs["R2"], fx(F_OUT), "G"),
        (T(HYGIENE_REVERT), "Machine set back after the passes 505 to 508", "", "J"),
        (T("2026-12-03 23:04"), "Three questions of jhan on the page version of 07:48 UTC. Four checks of the tron source and of the compiled builds started, with no run on a test machine", fx(), "I"),
        (T("2026-12-03 23:05 to 23:11"), "Build j built on the build machine sw-dev-01: the gate line in the code form of the PR. It equals the test build with the gate line (S) byte for byte", fx(), "I, K"),
        (T("2026-12-04 00:17"), "The tool <code>asm-check.py</code> measured the facts of the checks again in %d builds" % len(ASM_ARMS), fx(), "I"),
        (period(T("2026-12-04 06:41"), gate_end),
         "Test of jhan of 2026-12-04: the PR with <code>return false</code> in the gate function <code>shape_ok</code>. "
         "Two builds made on the build machine sw-dev-01 (%s UTC). Desk read of the two builds and its second measurement, with no run (%s UTC). "
         "%d sampler runs (%s UTC). Passes 601 to 604, %d counted runs (16:08 to %s UTC). Machine set back at %s UTC"
         % (T("2026-12-04 06:44 to 06:50")[11:], T("2026-12-04 06:52 to 07:41")[11:], len(GATE_SAMPLER), T("2026-12-04 16:05 to 16:08")[11:], runs["GO"], gate_end[11:], T(GATE_HYGIENE)[11:]),
         fx(F_OUT), "G, J"),
    ]
    if started(505, 508) != T("2026-12-03 06:10"):
        stop("the first run of the passes 505 to 508 did not start at 2026-12-03 06:10")
    said("written 2026-12-02 23:05 UTC")
    said("written 2026-12-03 00:32 UTC")
    said("predictions: D to E inside ±0.85 %, C to T between −0.9 and −1.5 %")
    if [r[0][:16] for r in rows] != sorted(r[0][:16] for r in rows):
        stop("the rows of the timeline are not in the order of their time")
    return table_html(["Time (UTC)", "Check or step", "Supports", "Section"], [[a, b, c, d] for a, b, c, d in rows], "wide")


def held_text(held, total):
    return "All %d predictions held." % total if held == total else "%d of the %d predictions held." % (held, total)


def p2_finding1():
    title, table, held, total = predictions("Predicted results of the search", "SE", {
        ("D", "E"): ver("stable"), ("C", "D"): both(ver("loss"), rng(-3.4, -2.5)),
        ("C", "S"): both(ver("no loss of the nightly size"), rng(-0.4, -0.1)), ("C", "T"): both(ver("loss", "open"), rng(-1.4, -0.9)),
        ("C", "U"): ver("loss"), ("U", "D"): ver("stable")})
    t8, e8 = pair("S8", "C", "T"), pair("S8", "D", "E")
    # the gate line and the loss: at the setting of the search only the builds with both changes have the score array at the slow place
    with_gate = [a for a in "SUD" + REVERT_ARMS if PL[a]["frame"] == PL["S"]["frame"]]
    if (any(PL[a]["setting"] != NIGHTLY_SETTING for a in with_gate) or PL["K"]["setting"] == NIGHTLY_SETTING or build_id("K") != build_id("S")
            or place("K") != place("U") or pair("FX", "C", "K")["verdict"] != "loss"
            or any((PL[a]["tls"] == PL["T"]["tls"]) != (place(a) == place("U")) for a in with_gate)
            or any((pair("SE" if a in "SUD" else "RV", "C", a)["verdict"] == "loss") != (place(a) == place("U")) for a in with_gate)):
        stop("the builds with the gate line are not as the text of section F states: a loss only at the slow place, which needs the second buffer or another C library setting")
    slow = per_round("E", 204)
    others = [per_round(a, p)[3] for a in "DE" for p in (201, 202, 203, 204) if (a, p) != ("E", 204)]
    log = LOGS[("E", 204)]
    herdr = [1 for val in LOGS.values() for part in (val, val["after"]) if part["name"] == log["name"]]
    return "\n".join([
        '<h3>%sThree test builds against the build of the commit before PR 5022 (passes 201 to 204)</h3>' % fx(F_BOTH),
        chk([("Tried", "Three test builds were made from the commit before PR 5022 with patch files: the gate line alone (S), a second thread-local buffer alone (T), both (U). "
                       "They ran with the reference (C), the PR build (D) and a second copy of the PR build (E) in 4 passes of 6 runs."),
             ("Conditions", "Section A. Every build ran with the C library setting 3,968. A sampler run before the passes gave the place of each test build (section B)."),
             ("Predicted", "%s. %s The pair D to E was open after these 4 passes and stable after 8." % (esc(title), held_text(held, total))),
             ("Showed", "Both changes together give the loss of the PR. The gate line alone gives no loss. The second buffer alone was open: all 4 passes show a loss, and the limit lies inside the interval."),
             ("Files", "<code>analysis-search.json</code>, run records <code>l2/G__&lt;letter&gt;__p201</code> to <code>p204</code> %s. Build records <code>build-s.txt</code>, <code>build-t.txt</code>, <code>build-u.txt</code> %s."
              % (R(REF_RESULTS), R(REF_BUILD)))]),
        '<figure aria-label="A two by two grid of four builds: with and without the gate line, with and without the second thread-local buffer, and the whole PR beside it."><div class="scroll">',
        factorial_html(),
        '</div><figcaption><b>Figure 4.</b> The four builds of the search as a grid, and the PR build beside them. Each box is one of our builds (2 models) at the stack place of the nightly builds (all models). '
        'Percent: decode perf against the reference in the same passes, with the 97.5 %% interval. The reference gives %.2f tokens per second over the 8 passes of the lower left box. '
        'Byte: start of the score array in its memory page, from a sampler run %s.</figcaption></figure>' % (rate("S8", "C", t8["passes"]), R(REF_RESULTS)),
        '<p><b>How the gate line changes decode perf.</b> With the C library setting of the search (%s), the gate line shows a loss only together with the second buffer. '
        'The same test build without the second buffer gives %s when another C library setting (%s) moves its score array to byte %s (letter K, section H). '
        'So the stack place decides the loss, with or without the second buffer (Finding %d).</p>'
        '<ul><li>The gate line makes the stack frame of the attention function larger, and it moves the score array inside the frame (section K). '
        'Together the two effects move the start of the score array by %s bytes inside its memory page.</li>'
        '<li>Alone, the gate line moves the start from byte %s to byte %s. Both places are fast: the gate line alone gives %s.</li>'
        '<li>With the second buffer in the build, it moves the start from byte %s to byte %s. Byte %s is the slow place (section H).</li></ul>'
        % (n(NIGHTLY_SETTING), v("FX", "C", "K", True), n(PL["K"]["setting"]), n(place("K")), F_PLACE,
           n((place("S") - place("C")) % 4096), n(place("C")), n(place("S")), v("SE", "C", "S", True), n(place("T")), n(place("U")), n(place("U"))),
        '<p>The prediction table of the README, with the result beside it. A range of a prediction is compared with the mean after rounding to 0.1 %.</p>',
        table,
        '<p>Result of every pair of these passes:</p>',
        pairs_table("SE", [("C", "S", "+ gate line"), ("C", "T", "+ second buffer"), ("C", "U", "+ both changes"), ("C", "D", "PR 5022"),
                           ("S", "U", "gate line → both changes"), ("T", "U", "second buffer → both changes"), ("U", "D", "both changes → PR 5022"),
                           ("D", "E", "PR 5022 → its second copy"), ("C", "E", "reference → second copy of the PR build"), ("U", "E", "both changes → second copy of the PR build")]),
        '<h3>%sSecond look of the rule: 4 more passes for the two open pairs (passes 301 to 304), read over 8 passes</h3>' % fx(F_BOTH),
        chk([("Tried", "The rule gives an open pair 4 more passes, once. The builds C, D, E and T ran again in the passes 301 to 304, in one queue with the fixed-place runs. "
                       "The two open pairs were then read over all 8 passes."),
             ("Conditions", "As above. The rule allows no third look. The passes 401 to 404 are not added to these 8 passes."),
             ("Predicted", "Written 2026-12-03 00:10 UTC, before the queue: D to E inside ±0.85 %%, and C to T between −0.9 and −1.5 %%. Both held %s." % R(REF_RECORD)),
             ("Showed", "Second buffer alone: %s over 8 passes, “%s”. That is %.1f %% of the loss of the PR over the same passes (%s). "
                        "Same build twice: %s, “%s”." % (v("S8", "C", "T", True), t8["verdict"], share_of_pr(), v("S8", "C", "D"), v("S8", "D", "E", True), e8["verdict"])),
             ("Files", "<code>analysis-second.json</code>, <code>analysis-fixed.json</code> %s." % R(REF_RESULTS))]),
        pairs_table("S8", [("C", "T", "+ second buffer"), ("C", "D", "PR 5022"), ("D", "E", "PR 5022 → its second copy")]),
        '<p>Why the pair D to E was open after 4 passes: the run <code>G__E__p204</code> had one slow round. Its 4 rounds gave %s tokens per second. '
        'The fourth rounds of the other 7 runs of D and E in the passes 201 to 204 gave %.2f to %.2f. The run log shows no cause. '
        'Before this run %.2f %% of all CPUs were busy, and the largest process of another user was <code>%s</code> with %.1f %% of one CPU. '
        'That process is the largest one in %d load samples of this work (section J), so it is not special to this run.</p>'
        % (", ".join("%.2f" % x for x in slow), min(others), max(others), log["busy"], esc(log["name"].split("/")[0]), log["foreign"], len(herdr)),
    ])


def p2_rest():
    title, table, held, total = predictions("Predicted results (written 2026-12-02 22:29 UTC", "EP", {
        ("x", "y"): both(ver("loss"), rng(-3.4, -2.9)), ("C", "D"): both(ver("loss"), rng(-3.4, -2.5)), ("y", "D"): ver("stable"), ("x", "C"): ver("stable")})
    _, dhead, drows = readme_table("Desk read of the three builds")
    if len(readme_table("The code changes of PR 5022 that reach rinzler")[2]) != len(BLOCKS["blocks"]):
        stop("the README and blocks.json do not list the same count of code changes")
    said("208 against 207 instructions")
    first = "\n".join([
        '<h3>%sEnd-point check: do our builds (2 models) show the nightly loss? (passes 101 to 104)</h3>' % fx(F_BOTH, F_OUT),
        chk([("Tried", "The two nightly builds (all models) of Nov 25 and Nov 26 (x, y) ran with our builds (2 models) of the commit before PR 5022 and of PR 5022 (C, D) in 4 passes of 4 runs. "
                       "Without this check a search with our builds is not valid."),
             ("Conditions", "Section A. The nightly builds ran with the default C library setting 512, our builds with 3,968."),
             ("Predicted", "%s. %s" % (esc(title), held_text(held, total))),
             ("Showed", "Our builds show the loss of the nightly builds: %s against %s. Each of our builds equals its nightly build within the interval (%s and %s). "
                        "So the loss lies in PR 5022, and the other 5 commits of the nightly range add nothing that the test can show."
              % (v("EP", "C", "D"), v("EP", "x", "y"), v("EP", "x", "C"), v("EP", "y", "D"))),
             ("Files", "<code>analysis-endpoint.json</code>, run records <code>l2/G__&lt;letter&gt;__p101</code> to <code>p104</code> %s." % R(REF_RESULTS))]),
        table,
        pairs_table("EP", [("x", "y", "nightly builds: Nov 25 → Nov 26"), ("C", "D", "our builds: commit before → PR 5022"),
                           ("y", "D", "nightly build of Nov 26 → our build of PR 5022"), ("x", "C", "nightly build of Nov 25 → our build of the commit before")]),
        '<h3>%sThe 5 code changes of the PR, and the desk read of the compiled builds</h3>' % fx(F_BOTH),
        chk([("Tried", "The diff of PR 5022 was sorted into the 5 code changes that reach the server program (section C). "
                       "Then the compiled builds were read without a run: size of the thread-local block, stack frame of the attention function, frame bytes of the two work arrays, count of instructions (table below)."),
             ("Showed", "The gate line alone gives the whole growth of the stack frame of the PR. The second buffer alone gives the whole growth of the thread-local block. "
                        "The attention function of the second-buffer build equals the one of the reference in all %s instructions. "
                        "The build with both changes has the sizes and the array places of the PR build. Its attention function is not the one of the PR build: "
                        "the loop per key token has 208 against 207 instructions, and it still zero-fills the score array of the AMX branch."
              % n(PL["T"]["instructions"])),
             ("Files", "README, sections “The code changes of PR 5022 that reach rinzler” and “Desk read of the three builds” %s. Tools <code>frame-read.py</code>, <code>kernel-pair.py</code>, <code>tls_read.py</code>." % R(REF_RECORD))]),
        '<p>The table below is a copy from the record. There \u201cTLS block\u201d is the thread-local block, \u201ckernel\u201d is the attention function, and \u201carm\u201d is a build with its setting.</p>',
        table_html([md_inline(h) for h in dhead], [[md_inline(c) for c in r] for r in drows], "num pt"),
    ])
    last = "\n".join([
        '<h3>%sBoth changes against the whole PR</h3>' % fx(F_BOTH, F_OUT),
        chk([("Tried", "The pair U to D of the passes 201 to 204 compares the test build with both changes and the PR build. The two builds have the same stack place."),
             ("Showed", "%s, stable. So the template code of block 2 and the blocks 3, 4 and 5 together add no loss beyond the limit. "
                        "Section G takes each of the blocks 3, 4 and 5 out of the PR alone." % v("SE", "U", "D", True)),
             ("Files", "<code>analysis-search.json</code>, pair U_D (table above) %s." % R(REF_RESULTS))]),
    ])
    return first, last


def p2_place():
    title, table, held, total = predictions("Predicted results of the fixed-place runs", "FX", {
        ("C", "D"): ver("loss"), ("C", "K"): ver("loss"), ("K", "D"): ver("stable"), ("C", "V"): both(ver("loss"), rng(-3.4, -1.0)),
        ("C", "W"): ver("stable"), ("C", "Z"): ver("stable"), ("D", "W"): both(lambda r: r["lo"] > 0, rng(2.5, 3.4))})
    search_ct = pair("SE", "C", "T")["mean"]
    title2, table2, held2, total2 = predictions("Predicted results of the same-build check", "SB", {
        ("C", "Q"): both(lambda r: r["hi"] < 0, rng(-1.5, -0.9)), ("Q", "T"): ver("stable"), ("C", "T"): lambda r: r["lo"] <= search_ct <= r["hi"]})
    # the sampler runs of the search. The two sampler runs of the test of 2026-12-04 are given in section G (checks() names the reason)
    samples = [sum(e["samples"] for e in PL[a]["measured"]["engines"]) for a in SP_OTHER]
    early = sorted(set(val["start"][:10] for (arm, p), val in SAMPLER.items() if p not in GATE_SAMPLER.values()))
    if early != ["2026-12-02", "2026-12-03"] or any(val["start"][:10] != "2026-12-04" for (arm, p), val in SAMPLER.items() if p in GATE_SAMPLER.values()):
        stop("the sampler runs do not have the dates that the text of section H states")
    engines = [e for a in SP_OTHER for e in SP_OTHER[a]["engines"]]
    if sum(e["inside"] for e in engines) != sum(samples) or any(e["main"] + e["other"] != e["inside"] for e in engines):
        stop("sampler-other-samples.json and places.json do not count the same samples")
    other = sum(e["other"] for e in engines)
    above = sorted(set(d for e in engines for d, _ in e["bytes_above_frame_top"]))
    min_share = min(100.0 * e["main"] / e["inside"] for e in engines)
    entry = sum(c for e in engines for k, _, c in e["kernel_byte_and_bytes_above_frame_top"] if k < 16)
    said("%d of the %d lie in the first 16 bytes of the kernel" % (entry, other))
    said("The other %d lie in the exit code of the kernel" % (other - entry))
    said("read with `objdump` in the builds of the arms C, D, S, f and m")
    return "\n".join([
        '<h2 id="sec-h">H. Checks behind Finding %d: the stack place</h2>' % F_PLACE,
        '<p>The fixed-place runs and the same-build check of this section are extras. jhan did not ask for them.</p>',
        '<h3>%sStack pointer of every build, measured in a sampler run</h3>' % fx(F_PLACE),
        chk([("Tried", "One run per build with its setting, with the profiler <code>perf</code> storing the stack pointer of the worker threads inside the attention function. These runs are never counted."),
             ("Showed", "In all %d sampler runs of 2026-12-02 and 2026-12-03 both engines show one stack pointer offset in %.2f %% or more of the samples inside the attention function (%s to %s samples per run), "
                        "and it equals the prediction of the rule in section A. The table in section B holds the values. "
                        "The other samples are %d of %s in all runs, and at most %d per engine and run. "
                        "%d of them lie in the first 16 bytes of the function, where its entry code pushes the saved registers. "
                        "The other %d lie in its exit code (read from the instruction listing of five builds). "
                        "Each has its stack pointer %d to %d bytes above the top of the stack frame. So no sample shows a second stack place. "
                        "The %d sampler runs of the test of 2026-12-04 are not in these counts. Section G gives their places and their counts."
              % (len(SP_OTHER), math.floor(min_share * 100) / 100.0, n(min(samples)), n(max(samples)), other, n(sum(samples)), max(e["other"] for e in engines),
                 entry, other - entry, above[0], above[-1], len(GATE_SAMPLER))),

             ("Files", "<code>places.json</code> (tool <code>places.py</code>), <code>sampler-other-samples.json</code> (tool <code>sp-other-samples.py</code>), "
                       "sampler runs <code>l2/G__&lt;letter&gt;__p9001</code> to <code>p9406</code> %s." % R(REF_RESULTS))]),
        '<h3>%sFixed-place runs: the same builds at other stack places (passes 301 to 304)</h3>' % fx(F_PLACE),
        chk([("Tried", "Four builds of the search ran with another value of the C library setting, with no new build. V: the build of the commit before the PR, score array at byte %s. "
                       "K: the gate-line build at the stack place of the PR build. W: the PR build, score array at byte %s. Z: the build with both changes at the same place."
              % (n(place("V")), n(place("W")))),
             ("Conditions", "Section A, in one queue with the reference (C), the PR build (D), its second copy (E) and the second-buffer build (T): 4 passes of 8 runs."),
             ("Predicted", "%s. %s" % (esc(title), held_text(held, total))),
             ("Showed", "Without a code change, the place gives the loss: %s. With all code changes of the PR, the place takes the loss away: %s. "
                        "The gate-line build at the place of the PR build equals the PR build within the limit: %s."
              % (v("FX", "C", "V", True), v("FX", "C", "W", True), v("FX", "K", "D", True))),
             ("Files", "<code>analysis-fixed.json</code>, run records <code>l2/G__&lt;letter&gt;__p301</code> to <code>p304</code> %s." % R(REF_RESULTS))]),
        table,
        pairs_table("FX", [("C", "V", "no code change, score array at byte %s" % n(place("V"))), ("C", "K", "gate line, at the place of the PR build"),
                           ("K", "D", "gate line at the PR place → PR 5022"), ("V", "K", "old stack frame → new stack frame, both at byte 512"),
                           ("C", "W", "PR 5022, score array at byte %s" % n(place("W"))), ("C", "Z", "both changes, score array at byte %s" % n(place("Z"))),
                           ("D", "W", "PR 5022: byte %s → byte %s" % (n(place("D")), n(place("W")))),
                           ("C", "D", "PR 5022 (repeat)"), ("C", "T", "+ second buffer (repeat)"), ("D", "E", "PR 5022 → its second copy")]),
        '<h3>%sSame-build check: the reference build at the place of the second-buffer build (passes 401 to 404)</h3>' % fx(F_PLACE),
        chk([("Tried", "The second-buffer build (T) and the reference (C) come from two build machines, and their code lies at different addresses (section I). "
                       "So the build of the reference ran once more with the C library setting %s (Q), which gives it the stack place of the second-buffer build."
              % n(PL["Q"]["setting"])),
             ("Conditions", "Section A: 4 passes of 3 runs (C, Q, T)."),
             ("Predicted", "%s. %s" % (esc(title2), held_text(held2, total2))),
             ("Showed", "One build at two stack places: %s. Two builds at one stack place: %s, stable. "
                        "So the loss of the second-buffer build comes from the stack place. The buffer itself, the second build machine and the place of the code add nothing beyond the limit."
              % (v("SB", "C", "Q", True), v("SB", "Q", "T", True))),
             ("Files", "<code>analysis-same.json</code>, run records <code>l2/G__&lt;letter&gt;__p401</code> to <code>p404</code> %s." % R(REF_RESULTS))]),
        table2,
        pairs_table("SB", [("C", "Q", "no code change, at the place of the second-buffer build"), ("Q", "T", "moved build → second-buffer build"), ("C", "T", "+ second buffer (repeat)")]),
    ])


def text_compare():
    """Facts of the desk comparison of the builds (text-compare.txt)."""
    text = open(os.path.join(BUILD, "text-compare.txt"), encoding="utf-8").read()
    start = {m.group(1): int(m.group(2)) for m in re.finditer(r"^(\w)\s+\.rodata at \d+, \d+ bytes; \.tbss at \d+, \d+ bytes; \.text at (\d+), \d+ bytes", text, flags=re.M)}
    ct = re.search(r"^C against T, \.text: (\d+) bytes, (\d+) differ \(([\d.]+) %\) in (\d+) places", text, flags=re.M)
    su = re.search(r"^S against U, \.text: (\d+) bytes, (\d+) differ \(([\d.]+) %\) in (\d+) places", text, flags=re.M)
    sur = re.search(r"^S against U, \.rodata: (\d+) bytes, (\d+) differ", text, flags=re.M)
    if not (ct and su and sur and "C" in start and "T" in start):
        stop("text-compare.txt is not in the expected form")
    return {"shift": start["T"] - start["C"], "ct": ct, "su": su, "sur": int(sur.group(2))}


def scan_points(name):
    """Sorted (offset in bytes, layer time in microseconds) of one scan of the earlier probe build on andoria-11."""
    d = json.load(open(ROOT + "/exec/results/amd-fix-20261128/andoria-11/l2/logs/" + name))
    return sorted((int(k), val) for k, val in d["arms"]["E"]["points"].items())


# ----------------------------------------------------------------------------- section I: the compiled builds (check of 2026-12-03)
ASM_J_NAME = "Test build with the gate line in the code form of the PR (new in this check, never run)"
QUESTIONS = (   # the three questions of jhan of 2026-12-03 in full, as the headings of the README hold them
    "The gate line impact does not make sense to me: this testing code change, '154 + return model_head_size == HEAD_SIZE_128 && "
    "(model_kv_mul == GROUP_HEADS_4 || model_kv_mul == 16);' essentially removed the function call to group_heads_ok. "
    "However I'd expect compiler would inline that simple function and thus the product binary has no function call either. "
    "If not done yet, please poke the binary assembly and confirm whether the function is indeed kept as function or inlined.",
    "h/tron/kernels/amx_attn_transpose.hpp has code changes, is it part of the 5 blocks as you experimented reverting? If not, why not?",
    "I am confused at your explanation, 'second P: thread-local block 14,449 -> 16,497 bytes', what is second P? "
    "weights_times_v_128x4 is a template function declaration here.",
)
BEFORE_DIR = os.path.join(ASM_DIR, "page-before")   # copies of the page and of the README, as they were before the check of the compiled builds
BLOCK3_HEADER = "h/tron/kernels/amx_attn_transpose.hpp"


def before_page():
    """Text of the page version before this one, without tags."""
    raw = open(os.path.join(BEFORE_DIR, "pr5022-bisect.html"), encoding="utf-8").read()
    return html.unescape(re.sub(r"<[^>]+>", "", raw)).replace("\u00a0", " ")


def heads_of(x):
    """" (16 heads)" for a compiled function or a buffer of a template, "" for one of before the template."""
    return " (%d heads)" % x["template_argument"] if x["template_argument"] else ""


def asm_table():
    """One row per build that asm-check.py read: the facts of summary.json."""
    rows = []
    for arm in ASM_ARMS:
        row, f = asm(arm), asm_fn(arm)
        rows.append(["<b>%s</b>" % arm, ASM_J_NAME if arm == "j" else BUILD_NAME[arm][0],
                     str(sum(c for t in row["gate_symbols"].values() for c in t.values())),
                     n(f["instructions"]), n(f["frame_bytes"]), str(amx_calls(arm)),
                     "%d: %s" % (len(row["pv_kernel_functions"]), ", ".join(n(x["bytes"]) + heads_of(x) for x in row["pv_kernel_functions"])),
                     ", ".join("<code>%s</code>%s" % (x["name"], heads_of(x)) for x in row["buffers"]),
                     n(row["thread_local_block_bytes"])])
    return table_html(["Letter", "Build", "Symbols of the 3 gate functions", "Attention function: instructions", "Its stack frame (bytes)", "Its calls of AMX functions",
                       "Compiled functions of the PV kernel, with the size of each (bytes)", "Thread-local buffers of the PV kernel", "Thread-local block (bytes)"], rows, "num pt asm")


def block3_patch():
    """(lines, code lines) of the transpose loop that the revert patch of block 3 puts back, after a check of what the patch removes."""
    rows, _ = parse_diff("patches/revert-3-transpose.patch")
    find(rows, "del", '#include "tron/kernels/amx_attn_transpose.hpp"')
    find(rows, "del", "  transpose_scores<group_heads>(s_transposed, s, s_stride_floats);")
    find(rows, "add", "constexpr size_t TILE_FP32S = TILE_ROWS_16 * TILE_ROW_BYTES_64 / sizeof(float);")
    loop = [r for r in rows if r.kind == "add" and r.hunk == rows[-1].hunk and "BISECT BUILD" not in r.text]
    return len(loop), len([r for r in loop if not is_comment(r) and r.text.strip()])


def p2_asm():
    """The check of the compiled builds after the three questions of jhan on the page version of 2026-12-03 07:48 UTC."""
    b = ASM["builds"]
    for k, q in enumerate(QUESTIONS):
        said('### Question %d of jhan: "%s"\n' % (k + 1, q))
    said("Version of 2026-12-03 07:48 UTC", before_page(), "the page version before this one")
    question = lambda k: '<p class="qj"><b>Question %d of jhan:</b> “%s”</p>' % (k + 1, esc(QUESTIONS[k], quote=False))
    C, S, D = PL["C"], PL["S"], PL["D"]
    # question 1: the symbol tables
    symtab = [b[a]["symtab_entries"] for a in ASM_ARMS]
    dynsym = sorted(set(b[a]["dynsym_entries"] for a in ASM_ARMS))
    inside = b["D"]["group_heads_ok_inside_a_constraint"]
    if len(dynsym) != 1 or inside["other"] != 0 or inside["thread_local_objects"] != len(b["D"]["buffers"]):
        stop("the symbol tables in summary.json are not as the answer to question 1 states")
    said("The name `group_heads_ok` still stands inside %d symbols of the PR build" % (inside["functions"] + inside["thread_local_objects"]), README_FLAT)
    said("jhan expected that the product build has no call of it", README_FLAT)
    said("So the 1-line change of the test build removed no call", README_FLAT)
    said("Every use of the three gate functions in product code stands at a place where C++ needs the value at compile time", README_FLAT)
    # build j
    j_rows, _ = parse_diff("patches/gate-line-pr-form.patch")
    for kind, text in (("add", "inline constexpr size_t GROUP_HEADS_16 = 16;"), ("add", "constexpr bool group_heads_ok(size_t group_heads) noexcept {"),
                       ("del", T_GATE_OLD), ("add", T_GATE_PR)):
        find(j_rows, kind, text)
    built = revert_build("j")
    record = open(os.path.join(BUILD, "build-j.txt"), encoding="utf-8").read()
    for text in ("on claude-sw-dev-01", "clang version 19.1.7", "staged as swdbuild.j-1a7e0b63", "tip 1a7e0b637e", b["j"]["sha256"] + "  gen/rinzler",
                 "CMAKE_BUILD_TYPE:STRING=RelWithDebInfo", "-DTRON_AMX_DISPATCH=ON"):
        said(text, record, "the record of build j")
    said("Build j never ran on a test machine", README_FLAT)
    said("(the tree of the builds S and U)", README_FLAT)
    # question 2: block 3
    holders = [blk["id"] for blk in BLOCKS["blocks"] if any(part["file"] == BLOCK3_HEADER for part in blk["parts"])]
    whole = [part for part in BLOCKS["blocks"][2]["parts"] if part["file"] == BLOCK3_HEADER]
    f_header = [f for f in BLOCKS["files"] if f["path"] == BLOCK3_HEADER][0]
    if holders != [3] or len(whole) != 1 or whole[0]["new"] != "1-%d" % f_header["added"] or f_header["removed"] != 0:
        stop("the header of block 3 is not one whole part of block 3 alone")
    loop, loop_code = block3_patch()
    said("(%d lines, %d of them code lines" % (loop, loop_code), README_FLAT)
    lines = evidence("debug_line_rows_of_amx_attn_transpose_hpp")
    off = evidence("functions_16_bytes_off_modulo_64_in_build_h")
    said("So %s functions behind that kernel start at addresses that differ by 16 bytes modulo 64 from those of the PR build" % n(off), README_FLAT)
    if not any("(modulo 64: 16," in seen for e in fact("functions_16_bytes_off_modulo_64_in_build_h")["evidence_files"] for seen in e["seen"]):
        stop("the evidence file of the shifted functions does not say 16 bytes modulo 64; the text does")
    rows_4, rows_16 = constant("GROUP_HEADS_4"), constant("GROUP_HEADS_16")   # build h: the old loop stores the rows of 4 heads, a model with 16 heads needs 16
    said("The code of block 3 lies in the QK kernel only", README_FLAT)
    said("its 16-head QK kernel stores %d of the %d score rows" % (rows_4, rows_16), README_FLAT)
    if not build_id("h").startswith("swdbuild") or not build_id("D").startswith("b35build"):
        stop("build h and the PR build do not come from the two build machines that the text names")
    if any(asm_fn("h")[k] != asm_fn("D")[k] for k in ("bytes", "instructions", "frame_bytes")) or b["h"]["thread_local_block_bytes"] != b["D"]["thread_local_block_bytes"]:
        stop("the attention function or the thread-local block of build h differs from the PR build; the text says they do not")
    qk_rows = [["<b>%s</b>" % a, BUILD_NAME[a][0], str(len(b[a]["qk_kernel_functions"])), ", ".join(n(x["bytes"]) + heads_of(x) for x in b[a]["qk_kernel_functions"])]
               for a in "CDh"]
    # question 3: the second P
    w, c, p, i4 = buffer_pr_spans()
    said("jhan wrote that the line is a declaration of a template function. That is right: in the C++ grammar an explicit instantiation is a declaration. "
         "But the line declares no new function and no `P`", README_FLAT)
    if D["tls"] - C["tls"] != P_BYTES or b["g"]["thread_local_block_bytes"] != D["tls"]:
        stop("the second P is not the whole difference of the thread-local blocks, or build g does not hold it")
    # not covered
    for a, z, src in (("C", "S", "SE"), ("C", "Z", "FX"), ("C", "W", "FX")):
        if not pair(src, a, z)["lo"] < 0 < pair(src, a, z)["hi"]:
            stop("the interval of the pair %s to %s does not contain 0; the text says it does" % (a, z))
    if not place("Z") == place("W") == place("C"):
        stop("the builds Z and W do not have the score array at the place of the reference")
    said("A nightly build has no full symbol table and no debug data", README_FLAT)
    said("or in any other part of a nightly build", README_FLAT)
    said("sets the same build type (RelWithDebInfo) and the same AMX option (TRON_AMX_DISPATCH on) as our builds", README_FLAT)
    said("Why the stack place is slow on the AMD CPU and not on the Intel CPU is not answered", README_FLAT)
    return "\n".join([
        '<h3>%sThe compiled builds, read after three questions of jhan (2026-12-03)</h3>' % fx(),
        chk([("Tried", "jhan read the page version of 2026-12-03 07:48 UTC and asked three questions. Four checks read the tron source of the two commits and the compiled builds. "
                       "One AI agent did each check. A second AI agent repeated each check with its own tools. No check ran a build on a test machine. "
                       "The tool <code>asm-check.py</code> then measured the facts again in %d builds: %d comparisons with the results of the checks, %d differences %s."
              % (len(ASM_ARMS), ASM["comparisons"], ASM["differences"], R(REF_ASM))),
             ("Conditions", "The %d builds are our builds (2 models): %d builds of the search (section B: the letters C, D, S, T and U, and the six revert builds) and build j, a new build of this check. "
                            "<b>Gate functions</b>: <code>group_heads_ok</code>, <code>shape_ok</code> and <code>eligible</code>. Together they are the compile-time condition that decides which model shapes get the AMX branch. "
                            "<b>Symbol</b>: the name of a function or of a variable in the symbol table of a build. "
                            "The word list of part 1 defines the PV kernel, the QK kernel, the AMX branch and its run-time check."
              % (len(ASM_ARMS), len(ASM_ARMS) - 1)),
             ("Showed", "The three answers below. The record holds each question in full, with the source of every sentence of its answer %s." % R(REF_RECORD)),
             ("Files", "<code>summary.json</code> and <code>summary.md</code> (the facts of the %d builds), <code>workflow-result.json</code> (the results of the four checks and of their repeats) %s. "
                       "README, section “Check of the compiled builds after three questions of jhan” %s. Build record <code>build-j.txt</code> %s."
              % (len(ASM_ARMS), R(REF_ASM), R(REF_RECORD), R(REF_BUILD)))]),

        question(0),
        '<ul><li><b>Answer.</b> <code>group_heads_ok</code> is not kept as a function, and it is not inlined either. The compiler computes its result while it compiles. '
        'jhan expected that the product build has no call of it. That holds: none of the %d checked builds has a call of it. '
        'The commit before the PR has no <code>group_heads_ok</code>. So the 1-line change of the test build removed no call.</li>'
        '<li><b>No symbol.</b> None of the %d builds holds a symbol of a gate function (table below). The full symbol table of a build has %s to %s entries. '
        'Its dynamic symbol table (the names that the build takes from shared libraries or offers to them) has %s entries.</li>'
        '<li><b>The name inside other symbols.</b> The name <code>group_heads_ok</code> still stands inside %d symbols of the PR build: %d compiled functions of the AMX kernels and the %d buffers <code>P</code>. '
        'None of them is the function. Each carries the compile-time condition of its template inside its name.</li>'
        '<li><b>No call.</b> Every use of the gate functions in the product code stands at a place where C++ needs the value at compile time. '
        'The attention function holds %d calls of AMX functions with the gate line and %d without it. None of them is a call of a gate function, and none of the %d builds holds a call through a pointer there.</li>'
        '<li><b>Both forms give the same build.</b> The code form of the PR (helper function and its use) and the 1-line form of the test build give the same build (build j, below). So the pair from the reference to the test build does not compare a function call with a condition that is written in the line. '
        'It compares a gate that refuses 16 heads with a gate that accepts 16 heads.</li>'
        '<li><b>What the gate line does change.</b> For Muse Glimmer the compiler adds the AMX page code and a run-time check in front of it to the attention function: '
        '%s → %s instructions, and a stack frame of %s → %s bytes. The AMX page code never runs on the AMD CPU. The run-time check runs on every CPU. Section K lists the added code.</li></ul>'
        % (len(ASM_ARMS), len(ASM_ARMS), n(min(symtab)), n(max(symtab)), n(dynsym[0]), inside["functions"] + inside["thread_local_objects"], inside["functions"], inside["thread_local_objects"],
           amx_calls("S"), amx_calls("C"), len(ASM_ARMS), n(C["instructions"]), n(S["instructions"]), n(C["frame"]), n(S["frame"])),

        question(1),
        '<ul><li><b>Answer.</b> Yes. The file is block 3, with all its %d code lines (section C). Build h takes block 3 out of the PR.</li>'
        '<li><b>What the patch of build h does</b> (<code>revert-3-transpose.patch</code>, section K). It removes the include of the header and the one call of <code>transpose_scores</code> in <code>amx_attn.cpp</code>. '
        'It puts back the transpose loop of the commit before the PR (%d lines, %d of them code lines) and the constant <code>TILE_FP32S</code> '
        '(the count of 32-bit floats in one tile, the register of the AMX instructions).</li>'
        '<li><b>The header file stays on disk, and it is not compiled into build h.</b> No product file includes it any more. The debug line table of a build maps its code bytes to source lines. '
        'The table of the PR build names the file in %d rows. The table of build h names it in %d rows.</li>'
        '<li><b>Where the code of block 3 lies.</b> In the compiled functions of the QK kernel only (table below). The QK kernel never runs on the AMD CPU. '
        'In build h and in the PR build the attention function has the same size, the same instruction count and the same stack frame: %s bytes, %s instructions and %s bytes. '
        'The thread-local block is the same too (%s bytes).</li>'
        '<li><b>Build h keeps the loss:</b> %s against the reference in the passes %s, and %s against the PR build over the 8 passes %s (section G).</li>'
        '<li><b>Build h is not a copy of the PR build.</b> It comes from the build machine sw-dev-01, and the PR build comes from the test machine delphi-3b35. '
        'Its QK kernel function for 16 heads is %d bytes larger. So the start addresses of %s functions behind it differ by 16 bytes modulo 64 from those of the PR build '
        '(64 bytes is one cache line of the CPU). '
        'The pair from the PR build to build h mixes block 3 with these differences and with the level of one copy.</li>'
        '<li><b>Build h is a build for the AMD CPU only.</b> Its QK kernel function for 16 heads stores %d of the %d score rows. '
        'So the effect of block 3 on a CPU with AMX, where its code runs, is not measured.</li></ul>'
        % (BLOCKS["per_file"][BLOCK3_HEADER]["code_added"], loop, loop_code, lines["D"], lines["h"],
           n(asm_fn("h")["bytes"]), n(asm_fn("h")["instructions"]), n(asm_fn("h")["frame_bytes"]), n(b["h"]["thread_local_block_bytes"]),
           v("RV", "C", "h", True), PASSES["RV"], v("R8", "D", "h", True), PASSES["R8"], kernel_bytes("h", "qk", 16) - kernel_bytes("D", "qk", 16), n(off), rows_4, rows_16),
        table_html(["Letter", "Build", "Compiled functions of the QK kernel", "Size of each (bytes)"], qk_rows, "num pt"),

        question(2),
        '<ul><li><b>Answer.</b> “Second <code>P</code>” is a note of this page. It is not code of line %d. It means the second copy of the thread-local buffer <code>P</code> (%s bytes): '
        'the copy that belongs to the PV kernel function for 16 heads. jhan wrote that the line is a declaration of a template function. '
        'That is right: in the C++ grammar an explicit instantiation is a declaration. But the line declares no new function and no <code>P</code>. '
        'The note stood at a line that shows no <code>P</code>, and it did not say what the line does (errors of mine, at the end of this section).</li>'
        '<li><b><code>P</code> is declared once,</b> at line %d of <code>amx_attn.cpp</code>, inside the function <code>weights_times_v_128x4</code>. PR 5022 did not change that line. '
        'It made the function a template with the head count as its parameter (lines %d to %d).</li>'
        '<li><b>The lines %d to %d are two explicit instantiations.</b> Each one makes the compiler emit the code of the template for one head count in the source file that holds the statement: '
        'the lines %d to %d for 4 heads, and the lines %d to %d for 16 heads.</li>'
        '<li><b>Each compiled function of a template has its own copy of a thread-local variable that is declared inside it.</b> So two compiled functions hold two buffers <code>P</code>.</li>'
        '<li><b>The statement for 16 heads creates the second <code>P</code> without any caller.</b> Build g (the PR without the gate line) holds %d references to the PV kernel function for 16 heads: '
        'no call, no jump and no stored address. It still holds both buffers <code>P</code> and a thread-local block of %s bytes.</li>'
        '<li><b>The second <code>P</code> is the whole difference of the thread-local blocks:</b> %s − %s = %s bytes, the size of one buffer <code>P</code>.</li>'
        '<li><b>Why %s bytes matter.</b> The thread-local block lies at the top of every thread stack, so a larger block moves the stack data of the thread. '
        'The second buffer alone gave %s over 8 passes (section F).</li></ul>'
        % (CP[i4 + 2].no, n(P_BYTES), CP[p].no, CP[w - 2].no, CP[w].no, CP[i4].no, CP[i4 + 3].no, CP[i4].no, CP[i4 + 1].no, CP[i4 + 2].no, CP[i4 + 3].no,
           evidence("references_to_the_16_head_pv_kernel_in_build_g"), n(b["g"]["thread_local_block_bytes"]), n(D["tls"]), n(C["tls"]), n(D["tls"] - C["tls"]), n(P_BYTES),
           v("S8", "C", "T", True)),

        '<p>The %d builds, as <code>asm-check.py</code> read them %s. “Symbols” counts the names of the three gate functions in both symbol tables of a build. '
        'Every buffer of the PV kernel has %s bytes.</p>' % (len(ASM_ARMS), R(REF_ASM), n(P_BYTES)),
        asm_table(),

        '<p><b>Build j.</b> It answers one part of question 1: does the 1-line form of the gate line in the test build give another build than the code form of the PR? It does not.</p>'
        '<ul><li><b>What it is.</b> The commit before the PR with the patch <code>patches/gate-line-pr-form.patch</code>. The patch adds the constant <code>GROUP_HEADS_16</code>, '
        'the function <code>group_heads_ok</code> and its use in <code>shape_ok</code>. That is block 1 in the code form of the PR %s.</li>'
        '<li><b>Where and when.</b> On the build machine sw-dev-01, with the compiler clang 19.1.7, in the work tree of the builds S and U. The compile and link step ended at %s UTC %s.</li>'
        '<li><b>Result.</b> Build j equals the test build S byte for byte: %s bytes each, the same sha256 (<code>%s</code>, first 16 digits), and no differing byte.</li>'
        '<li><b>No run.</b> Build j never ran on a test machine. It needs no run: every result of the test build (letters S and K) holds for it.</li></ul>'
        % (R(REF_CODE), built, R(REF_BUILD), n(b["j"]["bytes"]), b["j"]["sha256_first_16"]),

        '<p><b>Not covered by these checks.</b></p>'
        '<ul><li><b>Nightly builds (all models).</b> The answers are shown for our builds (2 models). A nightly build has no full symbol table and no debug data. '
        'So the evidence is weaker there. It has two parts. No name of a gate function stands in the dynamic symbol table or in any other part of a nightly build. '
        'The preset of the nightly package sets the same build type (RelWithDebInfo) and the same AMX option (TRON_AMX_DISPATCH on) as our builds.</li>'
        '<li><b>The cost of the run-time check, which runs on every CPU.</b> The runs give an upper limit for it. They do not show that it is zero. Three pairs give the limit: %s for the gate line alone (C to S), '
        '%s for the test build with both changes at the stack place of the reference (C to Z), and %s for the PR build at that place (C to W). '
        'Each interval contains 0, and copies of one build differ by up to %.1f %%.</li>'
        '<li><b>Why the stack place is slow on the AMD CPU and not on the Intel CPU.</b> Not answered. These checks name no cause inside the CPU, and they prove no difference between the two systems.</li>'
        '<li><b>More limits.</b> The record lists them in its section “What these checks do not cover” %s.</li></ul>'
        % (v("SE", "C", "S", True), v("FX", "C", "Z", True), v("FX", "C", "W", True), copy_yard(), R(REF_RECORD)),
    ])


def p2_other():
    tc = text_compare()
    if not all(build_id(a).startswith("swdbuild") for a in "STU" + REVERT_ARMS) or not all(build_id(a).startswith("b35build") for a in "CD"):
        stop("the builds do not come from the build machines that the text names")
    es = engine_split()
    mixed = [b for b in es if (b["eng"]["13000"]["mean"] < 0) != (b["eng"]["13001"]["mean"] < 0)]
    if any(abs(e["mean"]) > LIMIT for b in mixed for e in b["eng"].values()):
        stop("a pair has different signs on the two engines, with a change beyond the limit; the text says otherwise")
    sign_text = ("Every pair has the same sign on both engines (table)." if not mixed else
                 "Every pair with a change beyond the limit has the same sign on both engines (table). %d pair%s near 0 %s different signs on the two engines: %s."
                 % (len(mixed), "" if len(mixed) == 1 else "s", "has" if len(mixed) == 1 else "have",
                    ", ".join("%s → %s in the passes %s (%s %% and %s %%)" % (b["a"], b["b"], b["passes"], pct(b["eng"]["13000"]["mean"]), pct(b["eng"]["13001"]["mean"]))
                              for b in mixed)))
    e_rows = [["%s → %s" % (b["a"], b["b"]), b["passes"], "%s %%" % pct(b["eng"]["13000"]["mean"]), "%s %%" % pct(b["eng"]["13001"]["mean"]),
               "%.2f" % b["eng"]["13000"]["rate"], "%.2f" % b["eng"]["13001"]["rate"]] for b in es]
    faster0 = all(b["eng"]["13000"]["rate"] > b["eng"]["13001"]["rate"] for b in es)
    if not faster0:
        stop("the engine on socket 0 is not the faster one in every block")
    ref = [b for b in es if (b["a"], b["b"], b["passes"]) == ("C", "S", "201 to 204")][0]
    # same build twice, per round
    r3 = [100.0 * (e - d) / d for p in (301, 302, 303, 304) for d, e in zip(per_round("D", p), per_round("E", p))]
    r2 = [100.0 * (e - d) / d for p in (201, 202, 203) for d, e in zip(per_round("D", p), per_round("E", p))]
    if not (max(r3) < 0 and min(r2) < 0 < max(r2)):
        stop("the per-round read-out of the same build twice is not as the text states")
    r5 = [100.0 * (e - d) / d for p in (501, 502, 503, 504) for d, e in zip(per_round("D", p), per_round("E", p))]
    e5, e8 = pair("RV", "D", "E"), pair("R8", "D", "E")
    cp = copies()
    # order of the builds
    o_rows = []
    ct4, ct3, ct5 = pair("SE", "C", "T"), pair("FX", "C", "T"), pair("SB", "C", "T")
    diff_of = dict(zip(ct4["passes"] + ct3["passes"] + ct5["passes"], ct4["diffs"] + ct3["diffs"] + ct5["diffs"]))
    for p in sorted(ORDERS):
        if p >= 9000:
            continue
        order = ORDERS[p]
        o_rows.append([str(p), " ".join(order), ("%d of %d" % (order.index("T") + 1, len(order))) if "T" in order else "",
                       ("%d of %d" % (order.index("C") + 1, len(order))),
                       ("%s %%" % pct(diff_of[p])) if p in diff_of else ""])
    if ORDERS[201] != ORDERS[202]:
        stop("the passes 201 and 202 do not have the same order; the text says they do")
    t_first = sum(1 for p in (201, 202, 203, 204) if ORDERS[p][0] == "T")
    before_c = [diff_of[p] for p in sorted(diff_of) if ORDERS[p].index("T") < ORDERS[p].index("C")]
    after_c = [diff_of[p] for p in sorted(diff_of) if ORDERS[p].index("T") > ORDERS[p].index("C")]
    mean_b, mean_a = statistics.mean(before_c), statistics.mean(after_c)
    if not (before_c and after_c and abs(mean_b - mean_a) < 0.1 and min(before_c) <= max(after_c) and min(after_c) <= max(before_c)):
        stop("the pair C to T differs with the order of the two builds; the text says it does not")
    # memory node of the program copies
    node = {}
    for (arm, p), val in LOGS.items():
        node.setdefault(arm, set()).add(val["node1"])
    if any(min(sh) < 50 < max(sh) for sh in node.values()):
        stop("a program copy changed its main memory node between runs; the text says it did not")
    on1 = sorted(a for a, sh in node.items() if min(sh) > 50)
    on0 = sorted(a for a, sh in node.items() if max(sh) < 50)
    if on1 != ["C", "D", "r"] or any(max(node[a]) != 0.0 for a in on0) or not all(a in on0 for a in "Es" + REVERT_ARMS + "opl"):
        stop("the program copies on node 1 are not those of C, D and r, or another copy has pages on node 1")
    share1 = lambda a: ("%.1f %%" % min(node[a])) if min(node[a]) == max(node[a]) else "%.1f to %.1f %%" % (min(node[a]), max(node[a]))
    stray = sorted((k, val) for k, val in LOGS.items() if k[0] in on0 and val["node1_pages"])   # runs of a copy on node 0 with pages on node 1
    if not stray or len(set((k[0], val["node1_pages"], val["pages"]) for k, val in stray)) != 1:
        stop("the runs of a copy on node 0 with pages on node 1 are not runs of one build with one count of pages; the text of section I says so")
    de = [b for b in es if (b["a"], b["b"], b["passes"]) == ("D", "E", "301 to 304")][0]
    de5 = [b for b in es if (b["a"], b["b"], b["passes"]) == ("D", "E", "501 to 504")][0]
    es2 = [b for b in es if (b["a"], b["b"], b["passes"]) == ("E", "s", "505 to 508")][0]
    # the earlier scans of the probe build
    both_pts, q_pts = scan_points("s3a-G-both.json"), scan_points("s3a-G-q.json")
    offs = [k for k, _ in both_pts]
    slow = [val for k, val in both_pts if k <= 640]
    fast = [val for k, val in both_pts if k >= 768]
    steps = [b - a for a, b in zip(offs, offs[1:])]
    if sorted(set(steps)) != [128, 256] or steps != sorted(steps):
        stop("the points of the earlier scan do not have a step of 128 bytes and then one of 256 bytes")
    turn = offs[steps.index(256)]
    if not (offs[0] == 0 and offs[-1] == 3840 and turn == 768 and place("T") not in offs and min(slow) > max(fast)
            and place("T") == place("Q") == 4032 and place("T", "dot_q") == place("Q", "dot_q") == 512 and 512 in [k for k, _ in q_pts]):
        stop("the earlier scan is not as the text of the check at byte 4,032 states")
    probe = re.sub(r"\s+", " ", open(ROOT + "/exec/amd-fix-20261128/README.md", encoding="utf-8").read())
    for text in ("Layer time: the time of one software-attention layer in microseconds (us)",
                 "Both arrays at the same offset: %.1f to %.1f us at the offsets 0 to 640, and %.1f to %.1f us at the offsets 768 to 3,840" % (min(slow), max(slow), min(fast), max(fast)),
                 "`dot_q` alone (`s_pages` at 2,048): %.1f to %.1f us at all %d offsets" % (min(val for _, val in q_pts), max(val for _, val in q_pts), len(q_pts))):
        said(text, probe, "the record of the probe builds")
    t8, q = pair("S8", "C", "T"), pair("SB", "C", "Q")
    # the four faults of the item "Fifth", each read from the copies of the page and of the record before the check of the compiled builds
    old_page = before_page()
    old_record = re.sub(r"\s+", " ", open(os.path.join(BEFORE_DIR, "README.md"), encoding="utf-8").read())
    fault_record = "Neither change acts through instructions that run."
    said("**%s**" % fault_record, old_record, "the copy of the record before the check of the compiled builds")
    fault_caption, fault_words = "On the AMD CPU the branch never runs.", "the AMX code of the PR never runs there"
    fault_calls, fault_title = "eligible() calls shape_ok()", "eligible, which calls it"
    fault_line = CP[buffer_pr_spans()[3] + 2].no
    fault_note = "second P: thread-local block %s \u2192 %s bytes" % (n(PL["C"]["tls"]), n(PL["D"]["tls"]))
    for text in (fault_caption, fault_words, fault_calls, fault_title, "%d+%s%s" % (fault_line, CP[buffer_pr_spans()[3] + 2].text, fault_note)):
        said(text, old_page, "the page version before this one")
    fault_calls_lines = [int(k) for k in re.findall(r"(\d+) [^\n]*" + re.escape(fault_calls), old_page)]
    if fault_calls_lines != [IF[find(IF, "ctx", "  return shape_ok(model_head_size, model_kv_mul) && query_scalar_ok<query_scalar_t>;")].no, 1881] or fault_record in old_page:
        stop("the faults of the page version before this one are not as the item \"Fifth\" states")
    said("The item \"Neither change acts through instructions that run\"", README_FLAT)
    fault_pair = ("Third, the attention function of build h is equal to the one of the PR build in all %s instructions, and build h still gives %s against the first copy over 8 passes."
                  % (n(PL["h"]["instructions"]), v("R8", "D", "h", True)))
    said(fault_pair, old_page, "the page version before this one")
    if "This third reason" in old_page or "Build h is not a copy of the PR build" in old_page:
        stop("the page version before this one already says that build h is not a copy of the PR build; the item \"Fifth\" says it does not")
    return "\n".join([
        '<h2 id="sec-i">I. Other checks</h2>',
        '<p>These checks support no finding of part 1 directly. They ruled out another cause, they answered a question on the code, or they stayed without a result.</p>',
        p2_asm(),

        '<h3>%sCopies of one build: how large is a difference that is no effect of a build?</h3>' % fx(),
        chk([("Tried", "A second copy of the PR build (E), in a folder of its own and with the same setting, ran beside the first copy (D) in the passes 201 to 204, 301 to 304 and 501 to 508. "
                       "Two fresh copies ran in the passes 505 to 508 (r and s, an extra that jhan did not ask for). A <b>copy</b> is one folder on the local disk of the machine with the files of a build. "
                       "The machine keeps the files of a copy in memory, on the memory of one CPU socket (a <b>memory node</b>). The copy of D lies on node 1 and the copy of E on node 0 (next check). "
                       "So copy r was written by a process on a CPU of node 1, and copy s by a process on a CPU of node 0."),
             ("Predicted", "Before the passes 501 to 504: D to E stable. That did not hold. Before the passes 505 to 508: E slower than D in every pass, with a mean of −1.1 to −0.3 %. "
                           "That held. No prediction for the fresh copies, and two hypotheses. N: the node decides, so r agrees with D and s agrees with E, each within 0.3 %. I: each copy has its own level."),
             ("Showed", "Passes 201 to 204: %s, open through one slow round (section F). Passes 301 to 304: %s, and the second copy is slower in every pass. Over these 8 passes: %s, stable. "
                        "Read per round: the second copy is slower in all %d rounds of the passes 301 to 304 (%s to %s %%), and the sign is mixed in the %d rounds of the passes 201 to 203 (%s to %s %%). "
                        "Passes 501 to 504: %s, open. The prediction did not hold. The second copy is slower in %d of these 4 passes and in %d of their %d rounds (%s to %s %%). "
                        "Over the 8 passes 501 to 508: %s, %s, and the second copy is slower in all 8 passes. "
                        "Passes 505 to 508, same node: D to r %s, E to s %s. Different nodes: D to E %s, D to s %s, r to s %s (table). "
                        "Both engines show the difference between the two copies on node 0 (%s %% and %s %%)."
              % (v("SE", "D", "E", True), v("FX", "D", "E", True), v("S8", "D", "E", True), len(r3), pct(min(r3)), pct(max(r3)), len(r2), pct(min(r2)), pct(max(r2)),
                 v("RV", "D", "E", True), sum(1 for x in e5["diffs"] if x < 0), sum(1 for x in r5 if x < 0), len(r5), pct(min(r5)), pct(max(r5)),
                 v("R8", "D", "E", True), e8["verdict"], v("R2", "D", "r", True), v("R2", "E", "s", True), v("R2", "D", "E", True), v("R2", "D", "s", True), v("R2", "r", "s", True),
                 pct(es2["eng"]["13000"]["mean"]), pct(es2["eng"]["13001"]["mean"]))),
             ("Reading", copies_reading(cp)),
             ("Files", "<code>analysis-search.json</code>, <code>analysis-fixed.json</code>, <code>analysis-second.json</code>, <code>analysis-revert.json</code>, <code>analysis-revert-second.json</code>, "
                       "<code>analysis-revert-copies2.json</code>, rounds in <code>l2/G__D__p*.json</code> and <code>l2/G__E__p*.json</code>, <code>filepages-l2-20261203T0610Z*.txt</code> %s. "
                       "README, section “Second look of the revert runs” %s." % (R(REF_RESULTS), R(REF_RECORD)))]),
        '<p>The four copies of the PR build in the passes 505 to 508:</p>',
        pairs_table("R2", [("C", "D", "reference → first copy (node 1)"), ("C", "r", "reference → third copy (node 1)"), ("C", "E", "reference → second copy (node 0)"),
                           ("C", "s", "reference → fourth copy (node 0)"), ("D", "r", "node 1 → node 1"), ("E", "s", "node 0 → node 0"), ("D", "E", "node 1 → node 0"),
                           ("D", "s", "node 1 → node 0"), ("r", "s", "node 1 → node 0"), ("E", "r", "node 0 → node 1")]),

        '<h3>%sThe two engines read apart: does the bad memory module distort the test?</h3>' % fx(),
        chk([("Tried", "Each run has two engines. The engine on port 13000 has its worker CPUs on CPU socket 0, the socket with the memory module that jhan named as bad. "
                       "The engine on port 13001 is on socket 1. Every pair was computed for each engine alone."),
             ("Showed", "%s The engine on socket 0 is the faster one in every row, for example %.2f against %.2f tokens per second for the reference in the passes 201 to 204. "
                        "So the test shows no effect of the bad memory module." % (sign_text, ref["eng"]["13000"]["rate"], ref["eng"]["13001"]["rate"])),
             ("Files", "<code>engine-split.txt</code> (tool <code>engine-split.py</code>) %s." % R(REF_RESULTS))]),
        table_html(["Pair", "Passes", "Change on the engine of socket 0", "On socket 1", "First build of the pair, socket 0, tokens per second", "Socket 1"], e_rows, "num pt"),

        '<h3>%sOrder of the builds inside a pass: is there an effect of the position?</h3>' % fx(),
        chk([("Tried", "The order of the builds inside a pass is a seeded draw. The orders were read from the queue log."),
             ("Showed", "The passes 201 and 202 drew the same order. The second-buffer build (T) ran first in %d of the 4 search passes. "
                        "Over all %d passes with both builds, its pair against the reference gave a mean of %s %% (%s to %s) in the %d passes where it ran before the reference, "
                        "and a mean of %s %% (%s to %s) in the %d passes where it ran after it. So the order of the two builds shows no effect."
              % (t_first, len(diff_of), pct(mean_b), pct(min(before_c)), pct(max(before_c)), len(before_c), pct(mean_a), pct(min(after_c)), pct(max(after_c)), len(after_c))),
             ("Files", "<code>l2-chain.log</code> %s." % R(REF_RESULTS))]),
        table_html(["Pass", "Order of the builds (letters of section B)", "Position of T", "Position of C", "C → T in this pass"], o_rows, "num pt"),

        '<h3>%sMemory node of the program copies</h3>' % fx(),
        chk([("Tried", "Before each run the queue stores on which memory node (NUMA node) the pages of the program copy lie in the page cache of the machine."),
             ("Showed", "The copies of %s lie on node 1 (share of their pages there: %s). The copies of all other builds (%s) lie on node 0. "
                        "In %d of the runs of these builds, %d of the %s pages of the copy lay on node 1 (build %s). In all their other runs every page lay on node 0. "
                        "No copy changed its main node between two runs. So a pair of C or D with another of our builds compares a copy on node 1 with a copy on node 0. "
                        "The copies of C and D come from the earlier work. Copy r was written to node 1 on purpose (check above)."
              % (", ".join(on1[:-1]) + " and " + on1[-1], ", ".join("%s %s" % (a, share1(a)) for a in on1), ", ".join(on0),
                 len(stray), stray[0][1]["node1_pages"], n(stray[0][1]["pages"]), stray[0][0][0])),
             ("Reading", "At the stack place of the reference, pairs across the nodes show no difference: C to W gave %s (passes 301 to 304), and C to n gave %s (passes 501 to 504). "
                         "A plain cost of far memory does not fit the pair D to E: the two engines run on different sockets, and both show the same sign and size "
                         "(%s %% and %s %% in the passes 301 to 304, %s %% and %s %% in the passes 501 to 504). "
                         "The check above tested the node at the stack place of the PR build, with one fresh copy of the PR build on each node: the node does not explain the difference."
              % (v("FX", "C", "W"), v("RV", "C", "n"), pct(de["eng"]["13000"]["mean"]), pct(de["eng"]["13001"]["mean"]),
                 pct(de5["eng"]["13000"]["mean"]), pct(de5["eng"]["13001"]["mean"]))),
             ("Files", "Line “page cache before the start” of every run log <code>l2/G__*.txt</code>, and <code>filepages-l2-*.txt</code> %s." % R(REF_RESULTS))]),

        '<h3>%sBuilds of two build machines: do they differ outside the code change?</h3>' % fx(),
        chk([("Tried", "The code and the constant data of the builds were compared byte by byte at the desk. The reference (C) and the PR build (D) come from the test machine delphi-3b35. "
                       "The three test builds (S, T, U), the six revert builds and build j come from the build machine sw-dev-01. "
                       "So each pair of the PR build with a revert build compares builds of two build machines."),
             ("Showed", "S against U (one machine, one work tree): the code has the same start and size, %s bytes differ (%s %%) in %s places, and the constant data is equal in every byte. "
                        "C against T (two machines): the code has the same size, it starts %s bytes higher in T, and %s bytes differ (%s %%) in %s places."
              % (n(int(tc["su"].group(2))), tc["su"].group(3), n(int(tc["su"].group(4))), n(tc["shift"]), n(int(tc["ct"].group(2))), tc["ct"].group(3), n(int(tc["ct"].group(4))))),
             ("Reading", "The pair C to T mixes the stack place with the place of all code in memory. The same-build check of section H separates them: %s between the two builds at one stack place. "
                         "No build of the PR without a patch came from sw-dev-01. So in the pairs of the PR build with the builds without block 3, 4 or 5, the runs do not separate the effect of the block from the effect of the build machine (section M)."
              % v("SB", "Q", "T", True)),
             ("Files", "<code>text-compare.txt</code> (tool <code>text-compare.py</code>) %s." % R(REF_BUILD))]),

        '<h3>%sOld stack frame against new stack frame at one place of the score array</h3>' % fx(),
        chk([("Tried", "Two fixed-place runs have the score array at byte %s: V with the stack frame without the gate line (query-vector copies at byte %s), and K with the frame of the gate line (copies at byte %s)."
              % (n(place("V")), n(place("V", "dot_q")), n(place("K", "dot_q")))),
             ("Showed", "V to K: %s. The old frame loses more. The whole interval is above 0 and inside the limit." % v("FX", "V", "K", True)),
             ("Reading", "Not attributed. The two builds differ in the frame layout, in the place of the query-vector copies and in the instructions of the attention function. "
                         "The difference is smaller than the difference of two copies of one build in the passes 501 to 504 (%s)." % v("RV", "D", "E").replace(M, "")),
             ("Files", "<code>analysis-fixed.json</code>, pair V_K %s." % R(REF_RESULTS))]),

        '<h3>%sThe place at byte %s against the earlier scans</h3>' % (fx(), n(place("T"))),
        chk([("Tried", "The second-buffer build and the moved reference build have the score array at byte %s and the query-vector copies at byte %s. "
                       "This place was compared with the scans of the earlier probe build on the AMD machine andoria-11 (2026-11-29). "
                       "Their measure is the layer time: the time of one attention layer that the CPU computes, in microseconds."
              % (n(place("T")), n(place("T", "dot_q")))),
             ("Showed", "Here: a loss of %.1f to %.1f %% at this place. The scan with both arrays at one offset has %d points: one every 128 bytes from byte %s to byte %s, then one every 256 bytes to byte %s. "
                        "Its layer time is %.1f to %.1f microseconds at the offsets 0 to 640, and %.1f to %.1f at the offsets %s to %s. "
                        "The scan that moved the query-vector copies alone, with the score array at byte 2,048, has %d points. Byte 512 is one of them. Its layer time is %.1f to %.1f microseconds at all of them. "
                        "Byte %s is not a point of a scan."
              % (min(-t8["mean"], -q["mean"]), max(-t8["mean"], -q["mean"]), len(both_pts), n(offs[0]), n(turn), n(offs[-1]), min(slow), max(slow), min(fast), max(fast), n(turn), n(offs[-1]),
                 len(q_pts), min(val for _, val in q_pts), max(val for _, val in q_pts), n(place("T")))),
             ("Reading", "In the scan the query-vector copies at byte 512 were not slow. So the scan gives no sign that the copies cause the loss at this place. "
                         "A joint effect of the two arrays at this pair of places was not tested. "
                         "Hypothesis, not tested: the slow zone of the score array begins between byte %s and byte %s, and byte %s lies at its edge. "
                         "The test that would decide it: the probe build with the score array alone at offsets from %s to 4,095."
              % (n(offs[-1]), n(place("T")), n(place("T")), n(offs[-1]))),
             ("Files", "Rows S3a to S3c of the record of the probe builds, and its files <code>s3a-G-both.json</code> and <code>s3a-G-q.json</code> %s." % R(REF_PROBE))]),

        '<h3>%sErrors of mine, and what they touched</h3>' % fx(),
        chk([("First", "The arms file of the first sampler queue exported the list of all builds. So the queue ran all four builds in pass 9001 and would have repeated them in pass 9002. "
                       "I wrote four marker files by hand, the queue skipped pass 9002, and I renamed the markers to <code>.skipped</code>. No run of pass 9002 exists. No counted run was touched."),
             ("Second", "The settings file of the machine already used the letters S and E for builds of the earlier fix work, and the queue reads it after the arms file. "
                        "The search would have run those builds. Found at 23:00 UTC, before the first search run. The letters now stand at the end of the settings file, "
                        "and every run record names its build with the first 16 digits of its sha256 (section B)."),
             ("Third", "The page version of 2026-12-03 04:19 UTC had three faults, corrected here. The column “Section” of its timeline (section E) named every section after section B one letter early. "
                       "Its code blocks of section K carried the letter J. Its text said that 100.0 % of the samples of a sampler run show one stack pointer offset, "
                       "where the exact share is the one of section H. No number of a result was touched."),
             ("Fourth", "From the desk read of the revert builds (2026-12-03 04:30 UTC) until 07:28 UTC the record said that all changed instructions of the builds without block 4 and without block 5 lie in the AMX branch, "
                        "which never runs on the AMD CPU. For the build without block 4 that was wrong: its loop per key token differs from the loop of the PR build (section G). "
                        "The table row of that build in the same record held the count 208 against 207 from the start. "
                        "The prediction “stable” for the pair from the PR build to this build rested on that statement, which the record marked as a hypothesis. The prediction did not hold. "
                        "No published page held the wrong line."),
             ("Fifth", "The page version of 2026-12-03 07:48 UTC and the record had four faults, found through the three questions of jhan and corrected here."
                       "<ul><li><b>One.</b> The record said “%s” The page said the same in other words: “%s” (caption of Figure 2) and “%s” (word list). "
                       "That was too strong for the gate line. The correct statement: the second buffer changes no instruction of the attention function. The gate line adds instructions. "
                       "Of these, the AMX page code never runs on the AMD CPU, and the run-time check in front of it runs on every CPU. "
                       "The runs give an upper limit for the cost of that check. They do not show that the cost is zero.</li>"
                       "<li><b>Two.</b> Two notes of section K, at the code lines %d and %d, said “%s”, and the title of K1 said “%s”. "
                       "None of the %d checked builds holds such a call: the compiler evaluates these functions.</li>"
                       "<li><b>Three.</b> In Figure 2 the note “%s” stood at code line %d. That line shows no <code>P</code>, and the note did not say what the line does.</li>"
                       "<li><b>Four.</b> Section G used the pair from the PR build to build h (%s over 8 passes) like a pair of two copies of one build. "
                       "Build h is not a copy of the PR build. It comes from the build machine sw-dev-01, and the PR build comes from delphi-3b35. "
                       "Its QK kernel function for 16 heads is %d bytes larger. So the cause of the difference of this pair is not known (sections G and M).</li></ul>"
                       "No number of a result was touched."
              % (fault_record, fault_caption, fault_words, fault_calls_lines[0], fault_calls_lines[1], fault_calls, fault_title, len(ASM_ARMS), fault_note, fault_line,
                 v("R8", "D", "h"), kernel_bytes("h", "qk", 16) - kernel_bytes("D", "qk", 16))),
             ("Files", "README, section “State”, rows of 2026-12-02 22:34 and 23:00, and of %s and %s (section O) %s. "
                       "The faults of the item “Third” were read from an exact copy of the page version of 04:19 UTC %s. "
                       "The faults of the item “Fifth” were read from the copies of the page version of 07:48 UTC and of the record in the folder <code>page-before</code> %s."
              % (said("2026-12-03 07:28"), said("2026-12-03 07:36 to 07:47"), R(REF_RECORD), R(REF_RESULTS), R(REF_ASM)))]),

        '<h3>Checks that did not run</h3>',
        '<ul><li>Any run on an Intel machine. The rule of the task forbids it.</li>'
        '<li>A build that takes block 2 out of the PR as a whole. The revert build b takes out its second buffer only.</li>'
        '<li>The probe build with the score array alone at offsets from %s to 4,095.</li>'
        '<li>One copy of a build moved from one memory node to the other, and run on both. The passes 505 to 508 ran two fresh copies of the PR build, one per node (above).</li>'
        '<li>Several copies of each revert build. Each one ran as one copy, so the level of a copy and an effect of the build are not separated below about %.1f %%.</li>'
        '<li>A test of the cause of the difference between copies of one build.</li></ul>' % (n(offs[-1]), copy_yard()),
    ])


SECOND_END = "2026-12-03 07:21"       # end of the counted queue of the second look, as the README State row gives it
GATE_END = "2026-12-04 17:00"         # end of the counted queue of the test of 2026-12-04 (passes 601 to 604), as the README gives it
GATE_HYGIENE = "2026-12-04 17:01"     # the clock time of the machine hygiene after that queue, as the README State row gives it

HYGIENE_REVERT = "2026-12-03 07:23"   # the clock time of the machine hygiene after the last run, as the README State row gives it
HYGIENE_REVERT_TEXT = "no engine and no queue of ours ran"
HYGIENE_REVERT_GIB = "6.1"


def listed(items):
    """"a, b and c": the items of a list in a sentence."""
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def p2_load():
    rows = []
    for src, name in (("EP", "End-point check, passes 101 to 104"), ("SE", "Changes added, passes 201 to 204"),
                      ("FX", "Passes 301 to 304"), ("SB", "Same-build check, passes 401 to 404"), ("RV", "Changes taken out, passes 501 to 504"),
                      ("R2", "Second look, passes 505 to 508"), ("GO", "Test of 2026-12-04 (gate function returns false), passes 601 to 604")):
        d = LOADS[src]
        first, last = int(PASSES[src][:3]), int(PASSES[src][-3:])
        mine = [val for (arm, p), val in COUNTED.items() if first <= p <= last]
        if len(mine) != d["runs"] or any(val["users"] or val["after"]["users"] for val in mine):
            stop("run logs and load summary differ for " + src)
        if max(val["busy"] for val in mine) != d["busy_all_max"] or max(val["foreign"] for val in mine) != d["foreign_max"]:
            stop("the largest load of the run logs is not the one of the load summary for " + src)
        rows.append([name, str(d["runs"]), "%.2f %%" % d["busy_all_max"], "%.2f %%" % max(val["after"]["busy"] for val in mine),
                     "%.1f %% of one CPU (%s)" % (d["foreign_max"], esc(d["foreign_name"].split("/")[0])),
                     "none" if not d["other_logins"] else esc(", ".join(d["other_logins"])),
                     "%.0f to %.0f" % (min(val["loadavg"] for val in mine), max(val["loadavg"] for val in mine)),
                     "%.0f to %.0f" % (min(val["after"]["loadavg"] for val in mine), max(val["after"]["loadavg"] for val in mine))])
    # every load sample of the work: one before and one after each run, sampler runs included
    samples = [part for val in LOGS.values() for part in (val, val["after"])]
    names = {}
    for part in samples:
        names.setdefault(part["name"], []).append(part["foreign"])
    order = sorted(names, key=lambda k: -len(names[k]))
    # a load line names a process as "name/user". The name of a kernel thread can hold a "/" itself (kworker/u787:5+flush-259:0), so the user is the part after the last "/"
    largest = ", ".join("<code>%s</code> (user %s) in %d sample%s with %s%.1f %% of one CPU" % (
        esc(k.rsplit("/", 1)[0]), esc(k.rsplit("/", 1)[1]), len(names[k]), "" if len(names[k]) == 1 else "s", "" if len(names[k]) == 1 else "at most ", max(names[k])) for k in order)
    kworker = [k for k in names if k.startswith("kworker/")]
    if len(kworker) != 1 or "flush" not in kworker[0] or not kworker[0].endswith("/root"):
        stop("the load samples do not name one kworker thread of the user root that writes file data; the text explains that name")
    if "tailscaled/root" not in names:
        stop("no load sample names tailscaled; the text explains that name")
    compact = [(arm, p, when, part["foreign"]) for (arm, p), val in LOGS.items() for when, part in (("before", val), ("after", val["after"]))
               if part["name"].startswith("kcompactd")]
    compact_counted = sorted(c for c in compact if c[1] < 9000)
    if not compact or len(compact_counted) == len(compact) or any(c[3] > 2.0 for c in compact_counted):
        stop("the load samples with a kcompactd thread are not as the text states them")
    compact_text = "%d of them belong to sampler runs, which are never counted." % (len(compact) - len(compact_counted))
    if compact_counted:
        compact_text += " The other%s: %s." % ("" if len(compact_counted) == 1 else "s", ", ".join(
            "the sample %s the counted run of build %s in pass %d, with %.1f %% of one CPU" % (when, arm, pas, share) for arm, pas, when, share in compact_counted))
    ordered = sorted(LOGS.values(), key=lambda val: val["start"])
    clock = lambda val: datetime.datetime.strptime(val["start"], "%Y-%m-%d %H:%M")
    fresh = [val for k, val in enumerate(ordered) if k == 0 or (clock(val) - clock(ordered[k - 1])).total_seconds() > 600]
    later = [val["loadavg"] for val in ordered if not any(val is f for f in fresh)]
    if len(fresh) != 4 or max(f["loadavg"] for f in fresh) >= min(later):
        stop("the runs after a pause do not start at a lower load average than the other runs; the text says so")
    before = open(os.path.join(RES, "hugepages-before.txt"), encoding="utf-8").read().split("\n")
    after = open(os.path.join(RES, "hugepages-after.txt"), encoding="utf-8").read().split("\n")
    size = lambda lines: sorted(set(l.split()[1] for l in lines if l.startswith("/dev/hugepages/")))
    if size(before) != size(after) or len(size(before)) != 1:
        stop("the huge page files of the other user do not have their old size")
    said("0 corrected and 0 uncorrected errors on both memory controllers")
    said("who` printed none")
    said("5.0 GiB in total")
    said("%s GiB in total" % HYGIENE_REVERT_GIB)
    said("load 0.16, no login, no engine")
    said("load average 0.16, no login, no process of ours, 256 of 272 huge pages free")
    said("load average 0.05, no login, no engine and no queue of ours, 256 of 272 huge pages free")
    said(HYGIENE_REVERT_TEXT)
    # the machine before and after the runs of the test of 2026-12-04
    said("| 2026-12-04 16:05 | start of the queues on andoria-07, after a look on the machine at 16:05:19 | look: no login, 1-minute load average 0.07, no process of ours, "
         "the 4 huge page files of bcraig at 4,294,967,296 bytes (4 GiB), 256 of 272 huge pages free")
    said("| %s | machine hygiene on andoria-07 after the queue, at 17:01:17 to 17:01:30 | `restore-hugepages.sh` (copy `scripts-07`) ran at 17:01:20: "
         "the four huge page files of bcraig (`slice-0..3-of-8`) are at 4,294,967,296 bytes (4 GiB), 256 of 272 huge pages free" % GATE_HYGIENE)
    said("Second look at 17:01:30: the process list showed the shell of this check only, and no login. The memory error counters are 0 in the output of 17:01:20.")
    hygiene = open(os.path.join(GATE_DIR, "hygiene-after-601-604.txt"), encoding="utf-8", errors="replace").read()
    left = re.search(r"^([\d.]+)G\s+/var/tmp/jhan\s*$", hygiene, flags=re.M)   # the line of the command du -sh
    if not left or len(re.findall(r"\bce=0 ue=0\b", hygiene)) != 2:
        stop("hygiene-after-601-604.txt does not hold the size of /var/tmp/jhan and 0 errors on both memory controllers")
    said("and %s GiB in `/var/tmp/jhan`" % left.group(1), README_FLAT)
    said("so the sizes before the restore are not in a file", README_FLAT)
    said("Left on andoria-07: the arm folders `l2-arm-o`, `l2-arm-p` and `l2-arm-l` under `/var/tmp/jhan`, and the script copy `scripts-07`.", README_FLAT)
    if int(size(after)[0]) != 4294967296 or not all("2026-12-04 17:01:20" in l for l in after if l.startswith("/dev/hugepages/")):
        stop("hugepages-after.txt is not the record of 2026-12-04 17:01:20 with files of 4 GiB")
    return "\n".join([
        '<h2 id="sec-j">J. Machine load during the runs, and the state of the machine</h2>',
        '<p>The queue measures the machine for 5 seconds before every run and again after it, and stores both samples in the run log. '
        'The table gives the largest value of each group of counted runs %s.</p>' % R(REF_RESULTS),
        table_html(["Group of runs", "Counted runs", "Largest busy share of all CPUs before a run", "After a run", "Largest process of another user before a run", "Other logins",
                    "1-minute load average before a run", "After a run"], rows, "num"),
        '<ul><li><b>Busy share.</b> It is the direct measure of the 5 seconds before a start: at most %.2f %% of all CPUs in the %d counted runs.</li>'
        '<li><b>Load average.</b> The 1-minute load average is high before a run, with idle CPUs. It is an average over the last minute, and it still counts the server threads of the run before. '
        'The logs show this: the %d runs with no run in the 10 minutes before them (%s UTC) start at a load average of %s, and all other runs start at %.0f to %.0f.</li>'
        '<li><b>Processes of other users.</b> The largest one in each of the %d load samples of the work (one before and one after each of the %d runs, sampler runs included): %s. <code>tailscaled</code> is the service of the Tailscale network (a private network between machines). '
        'The <code>kworker</code> process is a kernel thread that writes file data to the disk. '
        '%d samples name a <code>kcompactd</code> thread (a kernel thread that compacts memory). %s No sample shows a login of another user.</li>'
        '<li><b>Before the first run</b> (2026-12-02 22:24 UTC): load average 0.16, no login, no engine. The machine held four huge page files of another user (bcraig), %s GiB each.</li>'
        '<li><b>After the fourth queue</b> (2026-12-03 01:54 UTC): those four files are back at their size, our four files are removed, no process of ours runs, and no login is open.</li>'
        '<li><b>Before the revert runs</b> (2026-12-03 04:30 UTC): load average 0.16, no login, no process of ours, 256 of 272 huge pages free.</li>'
        '<li><b>Between the two looks of the revert runs</b> (2026-12-03 05:58 UTC): the machine was set back in the same way. Before the second look (06:08 UTC): load average 0.05, no login, no process of ours, 256 of 272 huge pages free.</li>'
        '<li><b>After the passes 505 to 508</b> (%s UTC): the four files of the other user are back at their size again, our four files are removed, no process of ours runs, and no login is open. '
        'Our folders under <code>/var/tmp/jhan</code> stay on the machine (%s GiB with the folders of the earlier work).</li>'
        '<li><b>Memory error counters</b> of the machine (EDAC) after the runs of 2026-12-02 and 2026-12-03: 0 corrected and 0 uncorrected errors on both memory controllers. This read is not a test of the memory module that jhan named as bad.</li>'
        '<li><b>Before the runs of the test of 2026-12-04</b> (16:05 UTC): load average 0.07, no login, no process of ours, 256 of 272 huge pages free. '
        'The four files of the other user had %s GiB each. Section G gives the check against the other work of jhan on this machine.</li>'
        '<li><b>After the last run</b> (%s UTC): the four files of the other user have %s GiB each, 256 of 272 huge pages are free, no process of ours runs, no login is open, '
        'and the memory error counters show 0 errors. Just before this check the script <code>restore-hugepages.sh</code> ran. It sets the four files back to their recorded sizes. '
        'The sizes of the files before the script ran are not in a file: the command that saved the output of the script cut its first lines. '
        'Three more folders of ours stay under <code>/var/tmp/jhan</code> (<code>l2-arm-o</code>, <code>l2-arm-p</code>, <code>l2-arm-l</code>), and the script copy <code>scripts-07</code>. '
        'The folder <code>/var/tmp/jhan</code> has %s GiB in total after this test. The three new folders alone were not measured.</li></ul>'
        % (busy_max(), len(COUNTED), len(fresh), listed([f["start"] for f in fresh]), listed(["%.1f" % f["loadavg"] for f in fresh]), min(later), max(later),
           len(samples), len(LOGS), largest, len(compact), compact_text, int(size(before)[0]) // 2 ** 30, HYGIENE_REVERT, HYGIENE_REVERT_GIB,
           int(size(before)[0]) // 2 ** 30, GATE_HYGIENE, int(size(after)[0]) // 2 ** 30, left.group(1)),

        '<p>Sources: <code>load-*.json</code> (tool <code>load-summary.py</code>), run logs <code>l2/G__*.txt</code>, <code>hugepages-before.txt</code>, <code>hugepages-after.txt</code> %s, README, section “State” %s.</p>'
        % (R(REF_RESULTS), R(REF_RECORD)),
    ])


def full_rows(rows, first, last, unit=" of the diff", tags=None, keys=(), hunks=None):
    return excerpt(rows, [(first, last)], unit, tags, keys, hunks)


def p2_code():
    g, s = gate_pr_spans()
    ns = find(IF, "ctx", "namespace tron::amx_attn_h128g4 {")
    av = find(IF, "ctx", "bool available() noexcept;")
    el = find(IF, "ctx", "  return shape_ok(model_head_size, model_kv_mul) && query_scalar_ok<query_scalar_t>;")
    w, c, p, i4 = buffer_pr_spans()
    w0 = find(CP, "del", "void weights_times_v_128x4(")
    end = find(CP, "ctx", "}  // namespace tron::amx_attn_h128g4")
    bp, b1 = find(BP, "ctx", T_P), find(BP, "add", T_P2)
    a = find(GP, "add", T_GATE_TEST)
    r1, at1 = numbered(1529, 1564)
    r2, at2 = numbered(1626, 1641)
    r3, at3 = numbered(1827, 1940)
    r4, at4 = numbered(1736, 1793)
    for no, text in ((1540, "      const bool amx_on = amx_eligible && amx_attn_h128g4::available();"), (1630, "          const bf16* amx_qp = nullptr;"),
                     (1550, "      std::bitset<max_minibatch_size> amx_packed;"), (1768, "      float corr_arr[operation_kv_mul], m_new_arr[operation_kv_mul],"),
                     (1832, "    TRON(inline)"), (1896, "      tensor<operation_kv_mul, page::page_size> s_pages;"),
                     (1757, "      tensor<operation_kv_mul, page::page_size> s_pages;"),
                     (1790, "      alignas(64) float amx_o[amx_attn_h128g4::TILE_ROWS_16 * operation_head_size];")):
        if SA[no].text != text:
            stop("line %d of the attention header is not %r" % (no, text))
    objects, amx_arrays = fact("gate_stack_objects")["parts"], evidence("frame_bytes_of_the_amx_arrays")
    three = [k for k in objects if k.startswith("three arrays")]
    if len(three) != 1 or objects[three[0]] != 3 * 64 or sorted(objects) != sorted(["AMX score array s_pages", "AMX output array amx_o", "bitset amx_packed"] + three):
        stop("the stack objects of the gate line in summary.json are not the four kinds that the text names")
    calls = asm_fn("S")["calls_into_amx_namespace"]["names"]
    if len(calls) != amx_calls("S") or asm_fn("j") != asm_fn("S"):
        stop("the calls of AMX functions in build S are not as the text states")
    # the revert patch of the gate line changes the return line only: the constant and the helper of block 1 stay in the source of build g
    g_rows, _ = parse_diff("patches/revert-1-gate-line.patch")
    if ([r.text for r in g_rows if r.kind == "del"] != [T_GATE_PR] or T_GATE_OLD not in [r.text for r in g_rows if r.kind == "add"]
            or any(r.kind != "ctx" and ("GROUP_HEADS_16" in r.text or "group_heads_ok(size_t" in r.text) for r in g_rows)):
        stop("the revert patch of the gate line is not a change of the return line alone")
    said("holds 0 references to the 16-head PV kernel", README_FLAT)
    # the test patch of the gate line does not add the helper: the test build writes the condition in the line
    if any("group_heads_ok" in r.text for r in GP) or not any(r.kind == "add" and "group_heads_ok(size_t" in r.text for r in IF):
        stop("the test patch of the gate line names group_heads_ok, or the PR diff does not add it; the text of section K says the opposite")
    # the copy buffer scratch of the commit before the PR: block 5 removes it, and the revert patch of block 5 puts it back
    m_rows, _ = parse_diff("patches/revert-5-copy.patch")
    scratch_parts = [part for part in BLOCKS["blocks"][4]["parts"] if "`scratch`" in part["text"]]
    if (len(scratch_parts) != 1 or scratch_parts[0]["file"] != "h/tron/models/self_attention.hpp" or not re.fullmatch(r"\d+-\d+", scratch_parts[0]["old"])
            or not any(r.kind == "add" and r.text.startswith("        tensor<operation_head_size> scratch;") for r in m_rows)):
        stop("block 5 does not remove the copy buffer scratch as the item \"Stack frame\" of section K states")
    scratch_line = int(scratch_parts[0]["old"].split("-")[0])
    if scratch_line <= r4[-1].no:
        stop("the copy buffer scratch lies inside the lines of K6; the text says it lies behind them")
    said("the copy buffer `scratch` (%d floats, line %d of `h/tron/models/self_attention.hpp`)" % (constant("HEAD_SIZE_128"), scratch_line), README_FLAT)
    said("The size of this object in the frame was not read", README_FLAT)
    if not PL["S"]["frame"] == PL["U"]["frame"] == PL["D"]["frame"] == asm_fn("j")["frame_bytes"]:
        stop("the frame of the test builds and of the PR build is not one size; the text says it is")
    loops = {a: asm_fn(a)["loop_per_key_token_instructions"] for a in "SDC"}
    said("%d instructions in build S, %d in the PR build, and %d in the build of arm C" % (loops["S"], loops["D"], loops["C"]), README_FLAT)
    said("one call of the page function `apply_page_tok`, for one query token, one KV page and one KV head", README_FLAT)
    blocks1 = [
        code_block('K1 · PR 5022 · %s <span>· the constants, the new helper <code>group_heads_ok</code>, the gate line in <code>shape_ok</code>, and <code>eligible</code>, which uses it at compile time</span>' % F_IFACE,
                   full_rows(IF, ns, av, hunks=IF_HUNKS, tags={g: NOTE_HELPER, g + 1: NOTE_HEADS, s + 2: NOTE_GATE, el: NOTE_COMPILE_TIME}, keys={s + 2})),
        code_block('K2 · Test build with the gate line alone · patches/gate-line.patch <span>· the complete patch on the commit before the PR</span>',
                   full_rows(GP, 0, len(GP) - 1, " of the patch", tags={a: "%d code line" % GATE_LINES}, keys={a})),
    ]
    blocks2 = [
        code_block('K3 · %s at the commit before the PR, lines 1529 to 1564 <span>· <code>apply_page_range</code>: the gate at compile time and the switch at run time</span>' % F_ATTN,
                   full_rows(r1, 0, len(r1) - 1, "", tags={at1(1537): "gate at compile time", at1(1540): "false on a CPU without AMX"}, keys={at1(1540)})),
        code_block('K4 · the same header, lines 1626 to 1641 <span>· <code>apply_page_range</code>: the packed query stays null unless <code>amx_on</code> holds</span>',
                   full_rows(r2, 0, len(r2) - 1, "", tags={at2(1630): "null by default", at2(1633): "never true on the AMD CPU"}, keys={at2(1630)})),
        code_block('K5 · the same header, lines 1827 to 1940 <span>· <code>apply_page_tok</code>, compiled inline into the attention function: the gate use, then the two work arrays. PR 5022 left the lines 1872 to 1940 unchanged</span>',
                   full_rows(r3, 0, len(r3) - 1, "", tags={at3(1832): "inline", at3(1881): NOTE_COMPILE_TIME, at3(1883): "null on a CPU without AMX",
                                                           at3(1886): "the AMX page code (K6), compiled inline", at3(1896): "score array: 16 × 64 floats for Muse Glimmer", at3(1910): "query-vector copies",
                                                           at3(1937): "the loop per key token writes the scores"}, keys={at3(1881), at3(1896), at3(1910)})),
        code_block('K6 · the same header, lines 1736 to 1793 <span>· <code>apply_dense_amx_page</code>: the AMX page code that the compiler adds to the attention function of Muse Glimmer when the gate accepts its shape, with its local arrays</span>',
                   full_rows(r4, 0, len(r4) - 1, "", tags={at4(1757): "local array of the AMX page code", at4(1768): "local arrays", at4(1790): "local array: 16 × 128 floats",
                                                           at4(1791): "the function of the buffer <code>P</code>"})),
    ]
    blocks3 = [
        code_block('K7 · PR 5022 · %s <span>· <code>weights_times_v_128x4</code> becomes a template, with the buffer <code>P</code> and the explicit instantiations at the end of the file</span>' % F_AMX,
                   full_rows(CP, w0, end, hunks=CP_HUNKS, tags={w - 2: "the function becomes a template", p: "buffer <code>P</code>: 16 × 64 × 2 bytes = %s bytes" % n(P_BYTES),
                                                                i4: NOTE_FOR_4, i4 + 2: NOTE_FOR_16}, keys={p, i4, i4 + 2})),
        code_block('K8 · Test build with a second buffer alone · patches/second-tls-buffer.patch <span>· the complete patch on the commit before the PR</span>',
                   full_rows(BP, 0, len(BP) - 1, " of the patch", tags={b1: "code line 1 of the test build", b1 + 1: "code line 2: keeps the buffer in the build"}, keys={b1, b1 + 1})),
    ]

    def src(path):
        """The header lines of one file under code/: where its content comes from."""
        head = dict(h.split(": ", 1) for h in CODE_HEAD[path])
        command, sep, rest = head["command"].partition(", with ")
        return "%s. Command: <code>%s</code>%s" % (esc(head["source"]), esc(command), esc(sep + rest))

    revert_blocks = []
    for k, (name, what) in enumerate([
            ("revert-1-gate-line.patch", "the gate line of block 1 taken out: build g, and build n with the next patch"),
            ("revert-2-second-buffer.patch", "the second buffer of block 2 taken out: build b, and build n with the patch before"),
            ("revert-3-transpose.patch", "block 3 taken out: build h"),
            ("revert-4-zero-fill.patch", "block 4 taken out: build f"),
            ("revert-5-copy.patch", "block 5 taken out: build m")]):
        prow, phunks = parse_diff("patches/" + name)
        added, removed = sum(1 for r in prow if r.kind == "add"), sum(1 for r in prow if r.kind == "del")
        revert_blocks.append(code_block('K%d \u00b7 patches/%s <span>\u00b7 the complete patch on the PR commit \u00b7 %s \u00b7 %d lines added, %d removed</span>' % (9 + k, name, what, added, removed),
                                        full_rows(prow, 0, len(prow) - 1, " of the patch", hunks=phunks), small=max(len(r.text) for r in prow) > 118))
    return "\n".join([
        '<h2 id="sec-k">K. The code of the two changes in full, and the revert patches</h2>',
        '<p>Every code line below is copied from the files of the record %s. Green rows (+) are added by the change, red rows (-) are removed. '
        'A line number is the one of the changed version, or of the old version for a removed row. The labels at the right edge are notes of this report. '
        'PR 5022 is the tron pull request with the merge commit <code>67a380d9c0</code> %s.</p>' % (R(REF_CODE), R(REF_PR)),
        '<ul><li><b>Header of the gate line.</b> Source: %s.</li><li><b>AMX functions.</b> Source: %s.</li><li><b>Attention header.</b> Source: %s.</li>'
        '<li><b>Check of the lines 1872 to 1940 of the attention header</b> (the gate use and the two work arrays) against the PR commit: %s. So PR 5022 left them unchanged.</li></ul>'
        % (src("code/pr5022.amx_attn_iface.hpp.diff"), src("code/pr5022.amx_attn.cpp.diff"), src("code/before.self_attention.hpp.txt"), esc(UNCHANGED[len("unchanged: "):])),
        '<h3>Change 1: the gate line</h3>',
        '<p>PR 5022 changes one line of <code>shape_ok</code> and adds the helper <code>group_heads_ok</code>. The test build changes the same line and names the two values in place (K2). '
        'It does not use the helper. The commit before the PR has no <code>group_heads_ok</code>, and the test patch does not add it.</p>'
        '<ul><li><b>The compiler evaluates both forms while it compiles.</b> Neither form leaves a function, a call or an instruction in a build. '
        'None of the %d checked builds holds a symbol of <code>group_heads_ok</code>, <code>shape_ok</code> or <code>eligible</code> (section I) %s.</li>'
        '<li><b>Both forms give the same build.</b> Build j is the commit before the PR with block 1 as the PR wrote it. It equals the test build byte for byte (section I).</li>'
        '<li><b>The test build is a build for the AMD CPU.</b> The AMX functions of the commit before the PR serve 4 heads only. '
        'So the test build would compute wrong results for Muse Glimmer on a CPU with AMX. On the AMD CPU the AMX page code never runs.</li></ul>' % (len(ASM_ARMS), R(REF_ASM)),
        '<div class="scroll">', code_figure(blocks1), '</div>',
        '<h3>What the compiler adds to the attention function when the gate line accepts the shape</h3>',
        '<p><code>eligible()</code> is true at compile time for a model shape that <code>shape_ok</code> accepts. '
        'Then the compiler adds the run-time check of K5 (lines 1881 to 1894) and the AMX page code of K6 to the attention function. '
        'The compiled builds show what that adds for Muse Glimmer %s %s:</p>'
        '<ul><li><b>Instructions and calls.</b> The attention function has %s instructions without the gate line and %s with it (%s in the PR build). '
        'It holds %d calls of AMX functions without the gate line and %d with it: %s.</li>'
        '<li><b>Stack frame.</b> The frame grows from %s to %s bytes, so by %s bytes. Frame byte N is the byte that lies N bytes above the stack pointer. '
        'The normal path is the attention code without AMX, which runs on every CPU.'
        '<ul><li>By the source of the PR commit, the stack objects that the compiler adds when the gate line accepts the shape have %s bytes: '
        'the score array <code>s_pages</code> of the AMX page code (%s bytes), its output array <code>amx_o</code> (%s bytes), its three arrays of 64 bytes '
        'and the flag bits <code>amx_packed</code> (%s bytes). K6 and K3 show these objects at the commit before the PR (lines 1757, 1790, 1768 and 1550).</li>'
        '<li>The commit before the PR is the source of the test build. Its AMX page code declares one more stack object behind the lines of K6: '
        'the copy buffer <code>scratch</code> (%d floats, line %d). Block 5 of the PR removes it. The size of this object in the frame was not read. '
        'The frame has %s bytes in the test build and in the PR build.</li>'
        '<li>The frame grows by less than %s bytes. The two large arrays of the AMX page code lie at the frame bytes of the arrays of the normal path: '
        '<code>amx_o</code> starts at frame byte %s, and the <code>s_pages</code> of the AMX page code at frame byte %s.</li>'
        '<li>The score array of the normal path moves from frame byte %s to frame byte %s, and the query-vector copies move from frame byte %s to frame byte %s.</li></ul></li>'
        '<li><b>What never runs on the AMD CPU.</b> The AMX page code and the AMX kernels. The packed query stays null unless <code>amx_on</code> holds, '
        'and <code>available()</code> is false on a CPU without AMX (K3, K4). The runs agree. Each server process writes one attention statistics file per run '
        '(a file with the counters of its attention code). All %d files of the search say <code>amx_available</code> false. '
        'A visit is one call of the page function <code>apply_page_tok</code>, for one query token, one block of %d tokens and one KV head. The file counts the visits per code path. '
        'The files of the sampler runs count %d visits of the AMX path.</li>'
        '<li><b>What runs on every CPU.</b> The run-time check in front of the AMX page code. Per call of the attention function: %d call of <code>available()</code>, a zero fill of the %d bytes of <code>amx_packed</code>, '
        '%d byte store and %d byte compare. Per query token and block of 64 tokens: %d byte compare and %d pointer test. '
        'The compiled loop per key token has %d instructions in the test build with the gate line, %d in the PR build, and %d in the build of the commit before the PR. '
        'These are counts of compiled code, not of executed instructions.</li>'
        '<li><b>Cost of the code that runs.</b> The runs give an upper limit for it. They do not show that it is zero. '
        'The gate line alone gives %s, and copies of one build differ by up to %.1f %% (section I).</li></ul>'
        % (R(REF_ASM), R(REF_RESULTS), n(PL["C"]["instructions"]), n(PL["S"]["instructions"]), n(PL["D"]["instructions"]),
           amx_calls("C"), amx_calls("S"), ", ".join("<code>%s</code>" % c for c in calls[:-1]) + " and <code>%s</code>" % calls[-1],
           n(PL["C"]["frame"]), n(PL["S"]["frame"]), n(PL["S"]["frame"] - PL["C"]["frame"]), n(fact("gate_stack_objects")["value"]),
           n(objects["AMX score array s_pages"]), n(objects["AMX output array amx_o"]), n(objects["bitset amx_packed"]),
           constant("HEAD_SIZE_128"), scratch_line, n(PL["S"]["frame"]), n(fact("gate_stack_objects")["value"]),
           n(amx_arrays["AMX output array amx_o"]), n(amx_arrays["AMX score array s_pages"]),
           n(PL["C"]["s_byte"]), n(PL["S"]["s_byte"]), n(PL["C"]["q_byte"]), n(PL["S"]["q_byte"]),
           stat_files_all(), constant("PAGE_TOKENS_64"), amx_visits_all(),
           evidence("gate_test_calls_of_available_per_call"), evidence("gate_test_zero_fill_per_call"), evidence("gate_test_byte_stores_per_call"),
           evidence("gate_test_byte_compares_at_exit_per_call"), evidence("gate_test_byte_compares_per_query_token_and_page"),
           evidence("gate_test_pointer_tests_per_query_token_and_page"),
           loops["S"], loops["D"], loops["C"], v("SE", "C", "S", True), copy_yard()),
        '<div class="scroll">', code_figure(blocks2), '</div>',
        '<h3>Change 2: the second thread-local buffer</h3>',
        '<p>No line of the PR declares the second buffer. Three places of K7 together create it:</p>'
        '<ul><li><b>Lines %d to %d: the template head.</b> PR 5022 makes <code>weights_times_v_128x4</code> a template. Its parameter is the number of query heads per KV head.</li>'
        '<li><b>Line %d: the buffer <code>P</code>.</b> It is declared once, inside the function. PR 5022 did not change this line.</li>'
        '<li><b>Lines %d to %d: two explicit instantiations.</b> They declare no new function. Each one makes the compiler compile the function for one head count: the lines %d to %d for 4 heads, '
        'and the lines %d to %d for 16 heads.</li>'
        '<li><b>Each compiled function has its own <code>P</code>,</b> as the comment of the PR above line %d says. So the build holds two buffers <code>P</code>. '
        'The second <code>P</code> is the <code>P</code> of the 16-head function. The thread-local block of the build grows by %s bytes, from %s to %s bytes.</li>'
        '<li><b>The statement for 16 heads creates the second <code>P</code> without any caller.</b> Build g is the PR without the gate line. '
        'It holds %d references to the 16-head function, and it still holds both buffers <code>P</code> (section I) %s.</li>'
        '<li><b>The test build does not use the template.</b> It adds a plain second buffer with the size and the alignment of <code>P</code> (K8). '
        'The function <code>weights_times_v_128x4</code> runs only inside the AMX page code, so never on the AMD CPU.</li></ul>'
        % (CP[w - 2].no, CP[w].no, CP[p].no, CP[i4].no, CP[i4 + 3].no, CP[i4].no, CP[i4 + 1].no, CP[i4 + 2].no, CP[i4 + 3].no, CP[p].no,
           n(P_BYTES), n(PL["C"]["tls"]), n(PL["D"]["tls"]), evidence("references_to_the_16_head_pv_kernel_in_build_g"), R(REF_ASM)),
        '<div class="scroll">', code_figure(blocks3), '</div>',
        '<h3>The revert patches: one code change taken out of the PR</h3>',
        '<p>The tool <code>revert-patches.py</code> writes each patch from the two tron commits and checks that it applies to the PR commit %s. No tron commit is made. '
        'The comment lines that start with \u201cBISECT BUILD\u201d are part of the patches. '
        'The patch K9 puts the old return line of <code>shape_ok</code> back. Block 2 uses the constant <code>GROUP_HEADS_16</code> and the function <code>group_heads_ok</code> of block 1. '
        'So they stay in the source of build g. They leave no code in a build. '
        'The patch K10 takes out the second buffer and keeps the template code: both instantiations of the function share one buffer. '
        'The patches K11 to K13 put the code of the commit before the PR back. Section G holds the builds and their results.</p>' % R(REF_CODE),
        '<div class="scroll">', code_figure(revert_blocks), '</div>',
    ])


def p2_test():
    y, D = PL["y"], PL["D"]
    if y["tls_rounded"] - D["tls_rounded"] != NIGHTLY_SETTING - 512:
        stop("the setting of the test builds is not the difference of the thread-local blocks")
    said("2 x AMD EPYC 9654 96-Core Emb Processor", open(ROOT + "/exec/amd-regress-20261127/README.md", encoding="utf-8").read(), "the record of the machines")
    return "\n".join([
        '<h2 id="sec-a">A. The test, the decision rule and the stack place</h2>',
        '<ul>',
        '<li><b>Machine.</b> andoria-07, an AMD test machine with 2 AMD EPYC 9654 CPUs of 96 cores and 8 accelerator cards %s. jhan named it for this work and said that one memory module is bad. '
        'Bret Craig, the other user of the machine, confirmed through jhan that it was free for these runs %s.</li>' % (R(REF_MACHINE), R(REF_RECORD)),
        '<li><b>Test.</b> Muse Glimmer: 32 query heads on 2 KV heads, head size 128. 2 server processes (engines) with 4 cards each, one engine per CPU socket, 8 users, '
        'prompt length 1024 tokens, 1536 generated tokens. One run has 4 rounds, so 32 requests.</li>',
        '<li><b>Read-out.</b> Decode perf of a run: generated tokens per second per user, mean over the generated tokens 896 to 1024, then the mean over the requests of the run. '
        'This is the read-out of the nightly test.</li>',
        '<li><b>Pass and pair.</b> In one pass every build of the queue runs once, in an order drawn at random. A paired difference is the rate of the second build minus the rate of the first build inside one pass, in percent of the first. '
        'No measurement tool runs during a counted run.</li>',
        '<li><b>Rule</b> %s. The interval is the 97.5 %% confidence interval of the mean paired difference (Student\'s t). The limit is %.2f %%, half of the nightly loss of %.1f %%. '
        '\u201cLoss\u201d: the whole interval is below \u2212%.2f %%. \u201cNo loss of the nightly size\u201d: the whole interval is above it. \u201cOpen\u201d otherwise. '
        'A pair that is judged in both directions is \u201cstable\u201d when the whole interval is inside \u00b1%.2f %%. The rule has two looks: after 4 passes, and once more after 8 passes for an open pair. Each look uses 97.5 %%.</li>'
        % (R(REF_RULE), LIMIT, NIGHTLY_LOSS, LIMIT, LIMIT),
        '<li><b>Stack place of our builds</b> (jhan\'s choice of 2026-12-02, \u201cWay A\u201d in the record). Every one of our builds (2 models) runs with the C library setting %s in place of the default 512. '
        'That moves its stacks down by %s bytes. This is the difference of the thread-local blocks of the nightly build of Nov 26 (%s bytes) and of our build of PR 5022 (%s bytes), both rounded up to 64.</li>'
        % (n(NIGHTLY_SETTING), n(NIGHTLY_SETTING - 512), n(y["tls_rounded"]), n(D["tls_rounded"])),
        '<li><b>Rule of the place</b>, measured in the earlier work %s. Stack pointer offset inside the attention function = (64 \u2212 thread-local block rounded up to 64 \u2212 (setting \u2212 512) \u2212 stack frame) modulo 4,096. '
        'Array offset = (stack pointer offset + frame byte of the array) modulo 4,096. The sampler runs of this work confirm the rule for all %d builds with their settings (section B).</li>' % (R(REF_TLS), len(PL)),
        '<li><b>Words of the record.</b> The files name a build with its setting by a letter, an \u201carm\u201d (section B). \u201cCell G\u201d is the test above. \u201cTLS block\u201d is the thread-local block. '
        '\u201cKernel\u201d is the attention function. \u201cglibc setting\u201d is the C library setting. \u201cl2\u201d marks runs of the server program started by hand, as the nightly test starts it. '
        '\u201cRule pair\u201d is one of the two pairs of the reading rule of the test of 2026-12-04 (C to o, C to p). '
        '\u201cQueue watcher\u201d is the script that prints the decode perf of every build when a pass is complete. '
        '\u201cHygiene\u201d is the check and the restore of the machine after a queue.</li>',
        '</ul>',
    ])


BLOCKS = json.load(open(os.path.join(REC, "code", "blocks.json"), encoding="utf-8"))   # written by block-map.py from the PR diff
REVERT_ARMS = "gbnhfm"
MX_NAME = {   # the build names of the matrix in the section on the blocks
    "C": "Commit before the PR (the reference)", "S": "+ gate line", "T": "+ second buffer", "U": "+ gate line and second buffer",
    "D": "PR 5022",
    "g": "PR without the gate line", "b": "PR without the second buffer (one buffer <code>P</code>)", "n": "PR without the gate line and without the second buffer",
    "h": "PR without block 3 (transpose loop of before)", "f": "PR without block 4 (zero fill of before)", "m": "PR without block 5 (copy of before)",
}
MX_MARK = {   # cell text of the README matrix -> (style class, text on the page)
    "in": ("in", "in"), "not in": ("no", "\u2013"), "in, test form": ("in", "in <sup>a</sup>"),
    "part: second buffer only": ("part", "part <sup>b</sup>"), "taken out": ("out", "taken out"), "in, one buffer": ("part", "in <sup>c</sup>"),
}
MX_RESULT = {"S": ("SE", "C", "S"), "T": ("S8", "C", "T"), "U": ("SE", "C", "U"), "D": ("SE", "C", "D"),
             "g": ("RV", "C", "g"), "b": ("RV", "C", "b"), "n": ("RV", "C", "n"), "h": ("RV", "C", "h"), "f": ("RV", "C", "f"), "m": ("RV", "C", "m")}


def lines_text(span_text):
    """A line range of blocks.json ("136-138") as page text."""
    return span_text.replace("-", "\u2013") if span_text else "none"


def revert_build(arm):
    """Build time of one revert build as "2026-12-03 04:23", from its build record."""
    marker = os.path.join(BUILD, "build-%s.done" % arm)
    if not os.path.exists(marker) or open(marker).read().strip() != "ok":
        stop("the revert build %s has no marker \"ok\"" % arm)
    built = re.search(r"built (\d{4}-\d\d-\d\d)T(\d\d:\d\d):\d\dZ", open(os.path.join(BUILD, "build-%s.txt" % arm), encoding="utf-8").read())
    if not built:
        stop("the record of build %s has no build time" % arm)
    return "%s %s" % built.groups()


def block_takers():
    """{block number: (letter of the revert build that takes out this block alone, its cell in the README matrix)}."""
    _, by_arm = matrix_rows()
    takers = {}
    for arm in REVERT_ARMS:
        cells = by_arm[arm][4:9]
        out = [k for k, cell in enumerate(cells) if cell != "in"]
        if len(out) == 1:
            takers[out[0] + 1] = (arm, cells[out[0]])
    if {k: cell for k, (arm, cell) in takers.items()} != {1: "taken out", 2: "in, one buffer", 3: "taken out", 4: "taken out", 5: "taken out"}:
        stop("the README matrix does not hold one revert build per block, with the second buffer alone for block 2")
    return takers


def blocks_of_file(f):
    """Text of the column "Block, and the build that takes it out" for one file of the PR."""
    takers = block_takers()
    ids = [b["id"] for b in BLOCKS["blocks"] if any(part["file"] == f["path"] for part in b["parts"])]
    if ids:
        only = lambda k: " (its second buffer only)" if takers[k][1] == "in, one buffer" else " (its gate line only)" if k == 1 else ""
        return "; ".join("block %d: build %s%s" % (k, takers[k][0], only(k)) for k in ids)
    if f["path"] in BLOCKS["per_file"]:
        t = BLOCKS["per_file"][f["path"]]
        if t["code_added"] or t["code_removed"]:
            stop("the product file %s has changed code lines in no block" % f["path"])
        return "no block: comments only"
    return "no block: not a product file"


def blocks_table():
    out = ['<div class="scroll"><table class="pt blocks"><tr><th>File</th><th>Lines of the PR</th><th>Lines of the commit before</th><th>What the lines do</th></tr>']
    said("The header file `amx_attn_transpose.hpp` stays on disk and is not compiled into build h", README_FLAT)
    block3_patch()
    more = {3: ' Taken out in build %s (patch <code>revert-3-transpose.patch</code>, section K): the patch removes the include of the header and the call, and it puts the old loop back. '
               'The header file <code>%s</code> stays on disk. It is not compiled into build %s (section I).' % (block_takers()[3][0], BLOCK3_HEADER.rsplit("/", 1)[1], block_takers()[3][0])}
    for b in BLOCKS["blocks"]:
        out.append('<tr class="bh"><td colspan="4"><b>Block %d: %s.</b> %s <span class="cnt">%d code lines added, %d removed.</span>%s</td></tr>'
                   % (b["id"], b["name"], md_inline(b["what"]), b["added"], b["removed"], more.get(b["id"], "")))
        for part in b["parts"]:
            out.append("<tr><td><code>%s</code></td><td>%s</td><td>%s</td><td>%s</td></tr>"
                       % (part["file"].rsplit("/", 1)[1], lines_text(part["new"]), lines_text(part["old"]), md_inline(part["text"])))
    return "\n".join(out) + "</table></div>"


def matrix_table():
    """The builds against the 5 blocks. The marks are read from the README table. The results are read from the analysis files."""
    head, by_arm = matrix_rows()
    out = ['<div class="scroll"><table class="pt mx"><tr><th>Build</th><th>Letter</th>%s<th>Decode perf against the reference</th><th>Against the PR build, same passes</th></tr>'
           % "".join("<th>%d %s</th>" % (b["id"], b["name"]) for b in BLOCKS["blocks"])]
    groups = [("Code changes added to the commit before the PR (passes 201 to 404)", "CSTU"),
              ("The whole PR", "D"),
              ("Code changes taken out of the PR (revert builds, passes 501 to 504)", REVERT_ARMS)]
    for title, arms in groups:
        out.append('<tr class="bh"><td colspan="9">%s</td></tr>' % title)
        for arm in arms:
            cells = []
            for k, cell in enumerate(by_arm[arm][4:9]):
                if cell not in MX_MARK:
                    stop("the README matrix holds the unknown cell %r" % cell)
                style, text = MX_MARK[cell]
                if k == 0 and cell == "taken out":   # block 1: the revert patch takes out the gate line only (p2_code checks the patch)
                    text += " <sup>d</sup>"
                cells.append('<td class="%s">%s</td>' % (style, text))
            against = ""
            if arm == "C":
                result = "reference"
            else:
                src, a, b = MX_RESULT[arm]
                result = "%s, passes %s" % (v(src, a, b, True), PASSES[src])
                if arm in REVERT_ARMS:
                    if PASSES[src] not in by_arm[arm][9]:
                        stop("the README matrix does not name the passes %s for the revert build %s" % (PASSES[src], arm))
                    against = v("RV", "D", arm, True)
                elif arm == "U":
                    against = "%s (this build to the PR build)" % v("SE", "U", "D", True)
            out.append("<tr><td>%s</td><td><b>%s</b></td>%s<td>%s</td><td>%s</td></tr>" % (MX_NAME[arm], arm, "".join(cells), result, against))
    return "\n".join(out) + "</table></div>"


def p2_blocks():
    files, prod = BLOCKS["files"], BLOCKS["product"]
    product_files = [f for f in files if f["kind"].startswith("product code") or f["kind"] == "build file of the product"]
    other = len(files) - len(product_files)
    changed = prod["code_added"] + prod["code_removed"]
    said("It adds %d lines and removes %d lines" % (BLOCKS["all_added"], BLOCKS["all_removed"]))
    said("adds %d code lines and removes %d code lines" % (prod["code_added"], prod["code_removed"]))
    said("Every one of the %d changed code lines lies in exactly one of the %d blocks" % (changed, len(BLOCKS["blocks"])))
    said("%d of the %d files are product files" % (len(product_files), len(files)))
    said("No build of these runs takes a block out of the")
    said("The builds were started on 2026-12-03 04:10 UTC")
    said("jhan asked on 2026-12-03 03:57 UTC")
    built = sorted(revert_build(arm) for arm in REVERT_ARMS)
    file_rows = [["<code>%s</code>" % f["path"], str(f["added"]), str(f["removed"]), f["kind"], blocks_of_file(f)] for f in files]
    one = BLOCKS["blocks"][0]
    if one["name"] != "gate line":
        stop("block 1 of blocks.json is not the gate line")
    said("It needs `group_heads_ok` of block 1, and its call needs the template parameter of block 2", README_FLAT)
    said("g++ 11.4, not with the clang 19.1.7 of the builds", README_FLAT)
    said("This compile check was made on 2026-12-03, after the search", README_FLAT)
    said("This record holds no sentence with the reason why block 3 was left out of that direction", README_FLAT)
    said("U to D not \"stable\": another block of the PR also counts. The next builds then add block 4 (no zero fill) and block 5 (view in place of a copy) to build U, one at a time.", README_FLAT)
    need("SE", "U", "D", "stable")
    said("For block 1 the patch takes out the gate line only", README_FLAT)
    p_line = CP[buffer_pr_spans()[2]].no
    per_file = [["<code>%s</code>" % path, str(t["code_added"]), str(t["code_removed"]), str(t["other_added"]), str(t["other_removed"])]
                for path, t in BLOCKS["per_file"].items()]
    return "\n".join([
        '<h2 id="sec-c">C. All product code changes of PR 5022 in blocks, and the builds that hold them</h2>',
        '<p>jhan asked for this section on 2026-12-03. A <b>product file</b> is a file that is compiled into the server program. '
        'A <b>code line</b> is a changed line that is not blank and not a comment. A <b>block</b> is one code change of the PR, as the record numbers them %s.</p>' % R(REF_RECORD),
        '<ul>',
        '<li>The PR changes %d files. It adds %d lines and removes %d lines %s.</li>' % (len(files), BLOCKS["all_added"], BLOCKS["all_removed"], R(REF_PR)),
        '<li>%d of the %d files are product files. The other %d files are tests, documents and the list of the tests.</li>' % (len(product_files), len(files), other),
        '<li>In the product files the PR adds %d code lines and removes %d code lines. The other changed lines of these files are comments or blank lines (%d added, %d removed). '
        'The build file of the product changed in comments only.</li>' % (prod["code_added"], prod["code_removed"], prod["other_added"], prod["other_removed"]),
        '<li>The tool <code>block-map.py</code> sorts the %d changed code lines into the %d blocks. It stops when a changed code line lies in no block, or in two blocks %s.</li>'
        % (changed, len(BLOCKS["blocks"]), R(REF_CODE)),
        '<li>No line of the PR declares a second buffer. The line that declares the buffer <code>P</code> (line %d) is unchanged. The function around it became a template (block 2), '
        'and the PR has it compiled for 4 and for 16 heads. Each compiled function has its own <code>P</code> (part 1, Figure 2).</li>' % p_line,
        '<li>“%d code line” and “%d code lines” in the figures and in the table of section B are the sizes of the two test patches. They are not sizes of the PR. '
        'In the PR the gate line is block 1 (%d code lines added, %d removed), and no line of the PR declares the second buffer.</li>' % (GATE_LINES, BUFFER_LINES, one["added"], one["removed"]),
        '</ul>',
        '<details><summary>The %d files of the PR, and the changed lines of the %d product files</summary>' % (len(files), len(product_files)),
        table_html(["File of the PR", "Lines added", "Lines removed", "Kind", "Block, and the build that takes it out"], file_rows, "num pt"),
        table_html(["Product file", "Code lines added", "Code lines removed", "Comment or blank lines added", "Comment or blank lines removed"], per_file, "num pt"),
        '</details>',
        '<h3>Every changed code line of the product files, by block</h3>',
        '<p>The line numbers are those of the PR commit and of the commit before it %s. Section K shows the code of the blocks 1 and 2, and the revert patches of all 5 blocks.</p>' % R(REF_CODE),
        blocks_table(),
        '<h3>Which blocks each build holds, and which blocks were taken out</h3>',
        '<p><b>The search ran in two directions.</b> The first runs (passes 201 to 404) added code changes to the commit before the PR. They took no block out of the PR. '
        'The task text of jhan describes a revert of one block at a time, and no report said plainly that no block was reverted, until jhan asked on 2026-12-03 03:57 UTC. '
        'The revert builds were then built (%s to %s UTC), and the passes 501 to 504 ran them %s.</p>' % (built[0], built[-1][11:], R(REF_RECORD)),
        matrix_table(),
        '<p class="leg"><b>in</b>: the build holds the block as the PR wrote it. <b>\u2013</b>: the build does not hold it. <b>taken out</b>: a revert patch removes it from the PR commit. '
        '<sup>a</sup> Block 1 as one changed line, without the constant <code>GROUP_HEADS_16</code> and the function <code>group_heads_ok</code> of the PR. '
        'Both forms are the same compile-time condition. Build j holds block 1 in the code form of the PR on the commit before the PR, and it equals build S byte for byte (section I). '
        '<sup>b</sup> A second plain thread-local buffer with the size and the alignment of <code>P</code>, and nothing else of block 2: no template, no change of the callers. '
        '<sup>c</sup> Block 2 as the PR wrote it, but its two instantiations share one buffer <code>P</code>: the second buffer is taken out. '
        '<sup>d</sup> The revert patch takes out the gate line of block 1 only: it changes the return line of <code>shape_ok</code> back. '
        'The constant <code>GROUP_HEADS_16</code> and the function <code>group_heads_ok</code> stay in the source. They leave no code in a build (section I). '
        'The builds V, K, W, Z and Q of section B are the builds C, S, D, U and C with another C library setting. The builds E, r and s are more copies of build D. '
        'The builds o, p and l of section B belong to the test of 2026-12-04 (section G). They are not in this table.</p>',
        '<ul>',
        '<li><b>Sets that were added to the commit before the PR:</b> block 1 alone (S), the second buffer of block 2 alone (T), and both together (U). '
        'The blocks 3, 4 and 5 were not added there. They were tested in the other direction only (builds h, f and m). '
        'The plan of the search named the blocks 4 and 5 as the next builds of this direction for one case: the pair from the test build with both changes to the PR build is not stable. '
        'That pair was stable: %s. The record holds no sentence with a reason for block 3. '
        'A compile check of 2026-12-03, after the search, shows that block 3 as the PR wrote it does not compile on that commit: its header needs <code>group_heads_ok</code> of block 1, '
        'and its call needs the template parameter of block 2. That was checked with the compiler g++ 11.4, not with the clang 19 of the builds.</li>' % v("SE", "U", "D", True),
        '<li><b>All 5 blocks:</b> the PR itself (D, and its copies E, r and s).</li>',
        '<li><b>Blocks that were taken out of the PR, one at a time:</b> the gate line of block 1 (g), the second buffer of block 2 (b), block 3 (h), block 4 (f) and block 5 (m).</li>',
        '<li><b>Set of blocks that was taken out together:</b> the gate line of block 1 with the second buffer of block 2 (n). No other set of two or more blocks was taken out.</li>',
        '<li><b>Not taken out:</b> block 2 as a whole. Its template code stays in every revert build. That code never runs on the AMD CPU. '
        'Without the gate line it is not part of the attention function of Muse Glimmer (desk read, section G).</li>',
        '<li><b>Results:</b> section F for the added sets, section G for the blocks that were taken out. The builds h, f and m ran 4 more passes (505 to 508, section G).</li>',
        '</ul>',
        '<p><b>What each direction shows.</b></p>',
        '<ul>',
        '<li>An added set that reproduces the loss shows that these changes are enough for the loss.</li>',
        '<li>It does not show that the PR without these changes has no loss. Only a build that takes them out of the PR shows that. Build n is that build: %s, stable.</li>' % v("RV", "C", "n", True),
        '<li>A block that is taken out alone shows whether this block carries a part of the loss in the PR. The blocks 3, 4 and 5 carry none that the test can show (section G).</li>',
        '</ul>',
    ])


def p2_limits():
    go, gp = pair("GO", "g", "o"), pair("GO", "g", "p")
    cg = need("GO", "C", "g", "open")
    said("These runs do not show why decode is slower at this stack place on the AMD CPU and not on the Intel CPU.")
    tls_moved, code_moved, mod64 = gate_five()
    lev, op = gate_g_levels(), pair("GO", "o", "p")
    said("Arm g runs as one copy. A difference between arm g and arm o below about %.1f %% cannot be read as an effect of the build." % copy_yard(), README_FLAT)
    said("Left on the build machine sw-dev-01: the work trees `swd-r1` and `swd-r2` with the two patches applied.", README_FLAT)
    if max(abs(go["mean"]), abs(gp["mean"])) >= copy_yard() or PL["l"]["tls"] >= PL["o"]["tls"] or place("l") == place("o"):
        stop("the limits of the test of 2026-12-04 are not as section M states them")
    return "\n".join([
        '<h2 id="sec-m">M. What this search cannot show</h2>',
        '<ul>',
        '<li><b>Why only the AMD CPU.</b> Not answered. No run of this work was on an Intel machine, by the rule of the task. So the difference between the two systems is not covered by this report. '
        'The test of 2026-12-04 (section G) ran on the AMD machine only. It does not show this difference either.</li>',
        '<li><b>Which data in the stack frame costs the time.</b> Every step of this work moves a whole stack frame. The earlier probe builds moved each array alone and found the loss with the score array %s.</li>' % R(REF_PROBE),
        '<li><b>Block 2 as a whole.</b> No build takes the template code of block 2 out of the PR. The build without the second buffer keeps that code and shares one buffer <code>P</code>. '
        'The template code never runs on the AMD CPU.</li>',
        '<li><b>Sets of blocks.</b> One set of two changes was taken out together (build n). No other set of two or more blocks was built. '
        'The single reverts and build n gave no sign that another set carries a loss.</li>',
        '<li><b>The test builds of the first direction are not the code of the PR.</b> Their second buffer is a plain buffer of the same size and alignment, not the template. '
        'The revert builds are the code of the PR with one change taken out.</li>',
        '<li><b>The revert builds are builds for this test only.</b> The builds b and h would not compute correct results on a CPU with AMX (section G). '
        'For build h the compiled build now shows it: its QK kernel function for 16 heads stores %d of the %d score rows (section I). For build b it is a read of the code. No run tested either build there.</li>'
        % (constant("GROUP_HEADS_4"), constant("GROUP_HEADS_16")),
        '<li><b>The run-time check that the gate line adds.</b> It runs on every CPU. The runs give an upper limit for its cost. They do not show that its cost is zero (sections I and K).</li>',
        '<li><b>Block 3 against the build machine.</b> The pair from the PR build to build h mixes three things: block 3, the build machine (sw-dev-01 against delphi-3b35), '
        'and a shift of the code behind the QK kernel function for 16 heads (section I). The runs do not separate them.</li>',
        '<li><b>One copy per revert build.</b> The build without block 4 was slower than each of four copies of the PR build (section G). '
        'The runs do not separate the level of its one copy from an effect of its code.</li>',
        '<li><b>One machine, one test.</b> andoria-07, Muse Glimmer, 8 users, prompt length 1024 tokens.</li>',
        '<li><b>Small differences.</b> Copies of one build differ: by %s between two copies of the PR build in the passes 301 to 304, by %s in the passes 501 to 504, '
        'and by %.2f %% between the fastest and the slowest of four copies in the passes 505 to 508. The cause is not known (section I). '
        'So these runs cannot separate an effect of block 3, 4 or 5 below about %.1f %% from the level of one copy.</li>'
        % (v("FX", "D", "E").replace(M, ""), v("RV", "D", "E").replace(M, ""), copies()["spread"], copy_yard()),
        '<li><b>Test of 2026-12-04: what removes the loss in the build without the 16-head instantiations (build l).</b> '
        'Build l differs from the build with <code>return false</code> (build o) in five things at once: the three kernel functions for 16 heads, the second <code>P</code>, '
        'the stack place that follows from the smaller thread-local block, the offsets of %d thread-local variables, and the start address modulo 64 bytes of %s function symbols. '
        'The runs of that test cannot say which of the five removes the loss. '
        'Two earlier pairs separate the stack place from the code for the builds of the reference and of the PR (section H): '
        '%s for the PR build with its score array at the byte of the reference, '
        'and %s for the build of the commit before the PR, moved by the C library setting to the stack place of the second-buffer build (the place of the builds g and o). '
        'No such run exists for the builds o and l. The builds o and l are not revert builds (section G).</li>'
        % (tls_moved, n(mod64), v("FX", "C", "W", True), v("SB", "C", "Q", True)),
        '<li><b>Test of 2026-12-04: one copy of the build without the gate line (build g), at two levels.</b> Build g ran as one copy, and its interval is wide: %s against the reference, “%s”. '
        'Its three later runs lie %.2f %% above its run of pass %d and its four runs of 2026-12-03. The cause is not known (section G). '
        'So a difference between build g and build o below about %.1f %% cannot be read as an effect of a build. The measured differences are %s and %s for the two copies of build o. '
        'The code addresses outside the attention function also differ between the two builds (section G).</li>'
        % (v("GO", "C", "g", True), cg["verdict"], lev["shift"], GATE_PASSES[0], copy_yard(), v("GO", "g", "o"), v("GO", "g", "p")),
        '<li><b>Test of 2026-12-04: one copy of build l, and two values for build o.</b> Build l ran as one copy. The two copies of build o differ by %s. '
        'So the size of the loss of build o is known only to that width. No pair of two copies ran at the stack place of the reference and of build l in that test.</li>'
        % v("GO", "o", "p", True),
        '</ul>',
        '<h2 id="sec-n">N. What waits for jhan</h2>',
        '<ul>',
        '<li>Whether the checks that did not run are wanted: the probe build with the score array alone at offsets from 3,840 to 4,095, '
        'a build that takes block 2 out of the PR as a whole, several copies of the build without block 4 beside several copies of the PR build (about 1 hour of runs), '
        'and a test of the cause of the difference between copies of one build.</li>',
        '<li>Our folders under <code>/var/tmp/jhan</code> on andoria-07 stay until jhan says that they can go.</li>',
        '<li>Whether the folders that the test of 2026-12-04 left on the two machines can be deleted (section J names those on andoria-07). On andoria-07, under <code>/var/tmp/jhan</code>: '
        'the three build folders <code>l2-arm-o</code>, <code>l2-arm-p</code> and <code>l2-arm-l</code>, and the copy of the run scripts <code>scripts-07</code>. '
        'On the build machine sw-dev-01: the two work trees <code>swd-r1</code> and <code>swd-r2</code>, with the two patches of the test applied.</li>',
        '<li>Whether more runs of the test of 2026-12-04 are wanted (section G). First, the passes 605 to 608: the verdict “loss” of the second copy of build o depends on %.3f percentage points. '
        'Second, a run of the builds o and l with the C library setting %s, which would separate the stack place from the content of these two builds.</li>'
        % (-LIMIT - pair("GO", "C", "p")["hi"], n(PL["Q"]["setting"])),
        '</ul>',

    ])


GATE_NAME = {   # the six arms of the passes 601 to 604, as section G names them. l is a lower-case L
    "C": "Commit before PR 5022 (the reference)", "D": "PR 5022", "g": "PR without the gate line (revert build of 2026-12-03)",
    "o": "PR with <code>return false</code> in the gate function", "p": "Second copy of build o",
    "l": "As build o, without the three explicit instantiations for 16 heads"}
GATE_WHAT = {   # the 14 pairs of the read-out
    ("C", "D"): "reference → PR 5022", ("C", "g"): "reference → PR without the gate line", ("C", "o"): "reference → build o (a pair of the reading rule)",
    ("C", "p"): "reference → second copy of build o (a pair of the reading rule)", ("C", "l"): "reference → build l",
    ("g", "o"): "PR without the gate line → build o", ("g", "p"): "PR without the gate line → second copy of build o", ("o", "p"): "build o → its second copy",
    ("o", "l"): "build o → build l", ("p", "l"): "second copy of build o → build l", ("D", "g"): "PR 5022 → PR without the gate line",
    ("D", "o"): "PR 5022 → build o", ("D", "p"): "PR 5022 → second copy of build o", ("D", "l"): "PR 5022 → build l"}


def gate_engine(a, b):
    """One pair of the test of 2026-12-04, computed for each engine alone: {port: {"mean", "lo", "hi", "diffs", "verdict"}}.
    The rate of one engine in one run is the field summary.per_engine of the run record. The interval uses the factor of the
    analysis file (half width = factor * standard deviation / root of the count of passes). The verdict is that of a pair that is
    judged for a loss and for a gain. The same code must give the stored pair when it reads the rate of the whole run."""
    ref = pair("GO", a, b)
    factor = ref["half"] * math.sqrt(ref["n"]) / ref["sd"]
    split = [blk for blk in engine_split(os.path.join(GATE_DIR, "engine-split-601-604.txt")) if (blk["a"], blk["b"]) == (a, b)]
    summary = lambda arm, p: json.load(open(os.path.join(RES, "l2", "G__%s__p%d.json" % (arm, p))))["summary"]

    def read(rate_of):
        diffs = [100.0 * (rate_of(summary(b, p)) / rate_of(summary(a, p)) - 1.0) for p in GATE_PASSES]
        mean, half = statistics.fmean(diffs), factor * statistics.stdev(diffs) / math.sqrt(len(diffs))
        lo, hi = mean - half, mean + half
        return {"mean": mean, "lo": lo, "hi": hi, "diffs": diffs,
                "verdict": "loss" if hi < -LIMIT else "gain" if lo > LIMIT else "stable" if -LIMIT < lo and hi < LIMIT else "open"}

    whole = read(lambda s: s["tps"])
    if any(abs(whole[k] - ref[k]) > 1e-6 for k in ("mean", "lo", "hi")):
        stop("the pair %s to %s, computed from the run records, is not the pair of analysis-gateoff.json" % (a, b))
    out = {port: read(lambda s: s["per_engine"]["127.0.0.1:" + port]) for port in ("13000", "13001")}
    if len(split) > 1 or any(abs(blk["eng"][port]["mean"] - out[port]["mean"]) > 0.0051 for blk in split for port in out):
        stop("the pair %s to %s per engine does not have the means of engine-split-601-604.txt" % (a, b))
    return out


def gate_other_samples():
    """The samples of the two sampler runs of the test of 2026-12-04 that are not at the main stack pointer offset:
    {arm: (samples, other samples, of them in the entry code, of them in the exit code)}. The counts come from the second run of
    sp-other-samples.py. A sample in the first 16 bytes of the attention function lies in its entry code (the pushes of the saved
    registers). Every other one must lie in its exit code, behind the instruction that removes the frame (kernel-entry-exit-o-l.json)."""
    out = {}
    for arm, pas in GATE_SAMPLER.items():
        row, ends = SP_ALL[arm], KERNEL_ENDS[arm]
        eng = row["engines"]
        samples, other = sum(e["inside"] for e in eng), sum(e["other"] for e in eng)
        hits = [h for e in eng for h in e["kernel_byte_and_bytes_above_frame_top"]]
        entry = sum(c for byte, _, c in hits if byte < 16)
        leave = sum(c for byte, _, c in hits if ends["exit_code_first_kernel_byte"] < byte <= ends["return_at_kernel_byte"])
        if (row["run"] != "G__%s__p%d" % (arm, pas) or ends["sha256"] != DESK[arm]["sha256"] or ends["frame_complete_at_kernel_byte"] < 16
                or samples != sum(e["samples"] for e in PL[arm]["measured"]["engines"]) or any(e["inside"] != e["main"] + e["other"] for e in eng)
                or sum(c for _, _, c in hits) != other or entry + leave != other):
            stop("the samples of the sampler run of build %s at another stack pointer offset are not as the text of section G states" % arm)
        out[arm] = (samples, other, entry, leave)
    return out


def gate_g_levels():
    """Build g in the passes 501 to 504 and 601 to 604: one copy at two levels. "low" is the mean of the 4 runs of 2026-12-03 and of
    the run of pass 601, "high" the mean of the runs of the passes 602 to 604, "shift" the difference in percent of "low"."""
    day1, day2 = rates("RV", "g"), rates("GO", "g", GATE_PASSES)
    low, high = statistics.fmean(day1 + day2[:1]), statistics.fmean(day2[1:])
    if (LOADS["RV"]["arms"]["g"]["builds"] != LOADS["GO"]["arms"]["g"]["builds"] or len(day1) != 4 or not min(day1) <= day2[0] <= max(day1)
            or min(day2[1:]) <= max(day1 + day2[:1])):
        stop("build g does not show the two levels that the text states: the run of pass 601 at the level of 2026-12-03, the three later runs above it")
    return {"day1": day1, "day2": day2, "low": low, "high": high, "shift": 100.0 * (high / low - 1.0)}


def gate_rounds():
    """{arm: percent by which the rounds 2 and 4 of a run are slower than its rounds 1 and 3, mean over the passes 601 to 604}."""
    out = {}
    for arm in GATE_ARMS:
        rounds = [per_round(arm, p) for p in GATE_PASSES]
        out[arm] = statistics.fmean(100.0 * (1.0 - (r[1] + r[3]) / (r[0] + r[2])) for r in rounds)
    return out


def gate_five():
    """Build o against build l, beside the kernel functions for 16 heads, the second buffer and the stack place: (thread-local
    variables whose offset differs, function symbols with other instructions, function symbols whose start address differs modulo 64 bytes)."""
    tls, fun = SYM_OL["tls"]["shifts"], SYM_OL["functions"]["shifts"]
    off = sorted(set(int(s) % 64 for s in fun) - {0})
    if (sorted(tls) != sorted(["0", str(-P_BYTES)]) or len(off) != 1 or CODE_OL["other_size"] or CODE_OL["other_instruction_count"]
            or CODE_OL["matched"] != SYM_OL["functions"]["matched"]):
        stop("the symbols of the builds o and l do not differ as the text states")
    moved = sum(c for s, c in fun.items() if int(s) % 64)
    said("Build l differs from the build with `return false` in five things at once: the three 16-head kernel functions, the second `P`, "
         "the stack place that follows from the smaller TLS block, the offsets of %d thread-local variables (%s bytes lower in build l, used in %s functions), "
         "and the start address modulo 64 bytes of %s function symbols (%d bytes off)."
         % (tls[str(-P_BYTES)], n(P_BYTES), n(CODE_OL["other_instructions"]), n(moved), off[0]), README_FLAT)
    return tls[str(-P_BYTES)], CODE_OL["other_instructions"], moved


def gate_desk_row(arm, name):
    """One row of the table of the compiled builds in section G, from desk-facts.json."""
    d, f, kern = DESK[arm], DESK[arm]["attention"]["G"], desk_kernels(arm)
    who = {"3llmI": "llama-3.1-8b", "Muse_Glimmer": "Muse Glimmer"}
    parts = [(h, desk_calls(arm, h), desk_callers(arm, h)) for h in sorted(set(x[1] for x in kern), key=lambda h: h or 0)]
    if all(c == 0 for _, c, _ in parts):
        calls = "0 calls for all %d" % len(kern)
    else:
        # a kernel function with callers has one call from each compiled copy of the attention function of one model
        if any(c and any(len(set(x["holder_address"] for x in r["holders"])) != c for r in desk_refs(arm, h)) for h, c, _ in parts):
            stop("a kernel function of build %s has two calls from one copy of an attention function" % arm)
        calls = " ".join(("%s0 calls." % ("For %d heads: " % h if h else "")) if not c else
                         "%s%d calls of each function, one from each of the %d compiled copies of the attention function of %s."
                         % ("For %d heads: " % h if h else "", c, c, ", ".join(who[m] for m in m_)) for h, c, m_ in parts)
    starts = [n(o) for _, o in desk_p(arm)]
    return [letter(arm), name, n(d["pt_tls"]["memory_bytes"]), "%d (at %s %s)" % (len(starts), "byte" if len(starts) == 1 else "the bytes", " and ".join(starts)),
            "%d (%s bytes)" % (len(kern), n(sum(x[2] for x in kern))), calls, n(f["frame_bytes"]), n(f["instructions"]), str(f["calls_into_amx_namespace"]["count"])]


def p2_gateoff():
    """Section G, last sub-section: the test of jhan of 2026-12-04, the PR with "return false" in the gate function shape_ok."""
    s, d, a, removed = gate_off_spans()
    said('The task text of jhan (2026-12-04 06:41 UTC), verbatim: "%s"' % GATE_TASK, README_FLAT)
    texts, held = gate_predicted(), gate_held()
    co, cp, cl, cg, cd = (pair("GO", "C", b) for b in "oplgD")
    go, gp, op, ol, pl = pair("GO", "g", "o"), pair("GO", "g", "p"), pair("GO", "o", "p"), pair("GO", "o", "l"), pair("GO", "p", "l")
    fo, lo, lD = DESK["o"]["attention"]["G"], DESK["o"]["attention"]["L"], DESK["D"]["attention"]["L"]
    kern_o, kern_l = desk_kernels("o"), desk_kernels("l")
    _, _, _, i4 = buffer_pr_spans()
    # the short version, against the short version of the README section
    loses = [-r["mean"] for r in (co, cp)]   # first copy, second copy
    said("%.2f %% in the first copy and %.2f %% in the second copy" % tuple(loses), README_FLAT)
    said("(%s %%, 97.5 %% confidence interval %s %%)" % (pct(cl["mean"]), span(cl)), README_FLAT)
    dg, copies = pair("GO", "D", "g"), len(DESK["o"]["apply_page_range_copies"]["Muse Glimmer"])
    builds = len(set(LOADS["GO"]["arms"][arm]["builds"][0] for arm in GATE_ARMS))
    if builds != len(GATE_ARMS) - 1:
        stop("the six arms of the test of 2026-12-04 do not run five builds")
    # the two builds
    said("| o | `gate-return-false.patch` | `shape_ok` returns false. No model shape gets the AMX branch | yes |")
    said("| l (lower-case L) | `gate-return-false.patch`, `no-16-head-instantiations.patch` | as build o, and the three explicit instantiations for 16 heads at the end of "
         "`amx_attn.cpp` are taken out | no, I added this build |")
    said("My reading of the tron source had predicted that the second `P` stays in build o.", README_FLAT)
    said("Gate = the compile-time condition `shape_ok` (`amx_attn_iface.hpp`, lines %d to %d)" % (OP[s].no, OP[d].no + 1), README_FLAT)
    built = [revert_build(arm) for arm in "ol"]
    if any(b[:10] != "2026-12-04" for b in built) or build_id("o") != build_id("p"):
        stop("the builds o and l were not built on 2026-12-04, or arm p is not the build of arm o")
    # the desk read
    said("### Gate-off test: desk read of the builds (2026-12-04 06:52 to 07:41 UTC, before any run)")
    claims = [c["verdict"] for c in json.load(open(os.path.join(GATE_DIR, "workflow-desk-result.json"), encoding="utf-8"))["verify"]["claims"]]
    counts = (len(claims), claims.count("confirmed"), claims.count("not checked"), claims.count("refuted"))
    if sum(counts[1:]) != counts[0]:
        stop("workflow-desk-result.json holds a verdict of the desk verifier that the page does not know")
    said("Of its %d claims, %d are confirmed and %d were not checked. %d count was corrected" % counts, README_FLAT)
    said("This section does not use that count. No conclusion changed.", README_FLAT)
    said("The explicit instantiation at the lines %d to %d of `amx_attn.cpp` makes the compiler emit that function, with or without a caller." % (CP[i4 + 2].no, CP[i4 + 3].no), README_FLAT)
    said("Neither the template nor the explicit instantiation uses `shape_ok`.", README_FLAT)
    said("`shape_ok` is not named in that file.", SOURCE_READING, "the source reading")
    said("The build file `build.ninja` of the work tree `swd-r1` does not contain it.", README_FLAT)
    said("The build plan `build.ninja` holds `--gc-sections` 0 times", SOURCE_READING, "the source reading")
    said("s in the work tree `swd-r1`. Build l took", README_FLAT)   # swd-r1 is the work tree of build o
    said("facts.amx_available = amx_attn_h128g4::available();", SOURCE_READING, "the source reading")
    said("A comment at `src/CMakeLists.txt` lines 170 to 172 says that these macros do nothing at present.", README_FLAT)
    said("For lld 19 this is not shown here", SOURCE_READING, "the source reading")
    said("The link line of the nightly build (all models) was not read.", SOURCE_READING, "the source reading")
    said("The llama kernel has %s bytes in build o, against %s bytes in the PR build (frame %s against %s bytes, %d against %d calls of AMX functions)."
         % (n(lo["bytes"]), n(lD["bytes"]), n(lo["frame_bytes"]), n(lD["frame_bytes"]), lo["calls_into_amx_namespace"]["count"], lD["calls_into_amx_namespace"]["count"]), README_FLAT)
    avail = {arm: [r for r in DESK[arm]["references"] if r["function"] == "available"] for arm in "oD"}
    if any(len(rows) != 1 for rows in avail.values()) or any("16apply_page_rangeI" in h["holder_marks"] for h in avail["o"][0]["holders"]):
        stop("the calls of available() in build o are not as the text states: none from an attention function")
    avail_attn = sum(1 for h in avail["D"][0]["holders"] if "16apply_page_rangeI" in h["holder_marks"])   # calls of available() in the attention functions of the PR build
    if avail["D"][0]["calls"] - avail_attn != avail["o"][0]["calls"] or len(avail["D"][0]["holders"]) != avail["D"][0]["calls"]:
        stop("the calls of available() in the PR build are not those of build o plus the calls in the attention functions")
    said("### Gate-off test: predicted places (written 2026-12-04 16:05 UTC, before the runs; all at the glibc setting 3,968)")
    said("### Gate-off test: predicted results and the reading rule (written 2026-12-04 16:05 UTC, before the runs)")
    shown = [g for g in FOREST if g["src"] == "GO"][0]["rows"]
    said("line 478 of `self_attention.hpp`, in the constructor of the attention state. Build o has %d calls from it (3 copies of the constructor per model)."
         % avail["o"][0]["calls"], README_FLAT)
    # the reading rule and the limits, as the README fixed them
    said('What jhan expects for the pairs of the rule: no loss, so "stable".')
    said('- Statement (c) of jhan holds when both pairs C to o and C to p are "stable" in both directions.')
    said("- My prediction holds when both whole intervals lie below 0 and both means lie between −0.9 and −2.0 %.")
    said('- Every other result is "not decided".')
    said("- I predict a loss of 0.9 to 2.0 % for build o.", README_FLAT)
    said('Neither pair is "open". So the rule gives no more passes, and the passes 605 to 608 did not run.', README_FLAT)
    share = [100.0 * r["mean"] / cd["mean"] for r in (co, cp)]
    said("That is %.0f %% and %.0f %% of the loss of the whole PR in the same passes" % tuple(share), README_FLAT)
    tls_moved, code_moved, mod64 = gate_five()
    said("These runs cannot say which of the five removes the loss.", README_FLAT)
    said("Only the pairs C to o and C to p can start the 4 more passes of the rule", README_FLAT)
    said('- The decision rule gives a pair that is "open" after 4 passes 4 more passes, once.')
    margin = -LIMIT - cp["hi"]   # percentage points between the upper end of the pair C to p and the limit
    one_run = re.search(r"^C to p: .*\n\s+smallest change of one run that moves this end to the limit: -([\d.]+) % on the run of arm C in pass (\d+)",
                        open(os.path.join(GATE_DIR, "verify-integrity", "margin_C_p.txt"), encoding="utf-8").read(), flags=re.M)
    spread = sorted(100.0 * (max(x) - min(x)) / statistics.fmean(x) for x in (rates("GO", arm, GATE_PASSES) for arm in GATE_ARMS))
    both = co["diffs"] + cp["diffs"]
    if not one_run or not 0 < margin < 0.05 or max(both) >= 0:
        stop("the margin of the pair C to p to the limit is not as the text of section G states")
    said('the word "loss" for C to p depends on %.3f percentage points' % margin, README_FLAT)
    said("A change of %s %% in one run moves this end to the limit" % one_run.group(1), README_FLAT)
    said("The 4 runs of one arm differ by %.2f to %.2f %% in these passes." % (spread[0], spread[-1]), README_FLAT)
    said("All 8 per-pass values of C to o and C to p lie between %s %% and %s %%." % (pct(max(both)), pct(min(both))), README_FLAT)
    said("The prediction for D to g used %s from the passes 501 to 504. The pair gave %s %% in pass 601 and %s to %s %% in the passes 602 to 604."
         % (v("RV", "D", "g"), pct(dg["diffs"][0]), pct(min(dg["diffs"][1:])), pct(max(dg["diffs"][1:]))), README_FLAT)
    before_o = [p for p in GATE_PASSES if ORDERS[p].index("p") < ORDERS[p].index("o")]
    after_o = [p for p in GATE_PASSES if p not in before_o]
    if len(after_o) != 1:
        stop("the order of the two copies of build o in the passes 601 to 604 is not as the text of section G states")
    said("Arm p ran before arm o in the passes %s, and after it in pass %d" % (listed([str(p) for p in before_o]), after_o[0]), README_FLAT)
    rounds = gate_rounds()
    slow = sorted(rounds, key=lambda arm: rounds[arm])
    if slow[0] != "l" or slow[-1] != "D" or min(rounds.values()) <= 0:
        stop("the rounds 2 and 4 are not slower than the rounds 1 and 3 in every arm, least in arm l and most in arm D")
    said("The difference is %s." % listed(["%.2f %% in arm %s" % (rounds[arm], arm) for arm in slow]), README_FLAT)
    said("Each round number has its own request set, the same in every run.", README_FLAT)
    said("The copy of arm o had one sampler run before the queue (pass %d), and the copy of arm p had none." % GATE_SAMPLER["o"], README_FLAT)
    said("the 4 huge page files of bcraig at 4,294,967,296 bytes (4 GiB, equal to `hugepages-before.txt`)", README_FLAT)
    off_modulo = sum(c for s_, c in SYM_OG["functions"]["shifts"].items() if int(s_) % 64)
    said("%s of the %s matched function symbols start at another address modulo 64 bytes" % (n(off_modulo), n(SYM_OG["functions"]["matched"])), README_FLAT)
    # the run that would separate the stack place from the content of the builds o and l: the setting of build Q, by the rule of the place
    at_q = {arm: (64 - PL[arm]["tls_rounded"] - (PL["Q"]["setting"] - 512) - PL[arm]["frame"]) % 4096 for arm in "ol"}
    if at_q["o"] != PL["C"]["measured"]["sp"] or at_q["l"] != PL["g"]["measured"]["sp"] or PL["g"]["measured"]["sp"] != PL["Q"]["measured"]["sp"]:
        stop("the C library setting of build Q does not swap the stack places of the builds o and l; the text says it does")
    said("build o and build l at the glibc setting %s, with one sampler run each" % n(PL["Q"]["setting"]), README_FLAT)
    said("this setting puts build o at the stack pointer offset %s (the place of arm C) and build l at %s" % (n(at_q["o"]), n(at_q["l"])), README_FLAT)
    said("- Arm g runs as one copy.", README_FLAT)
    said("- No two copies of one build have run at this stack place before. The pair o to p is the first.")
    said("- One machine, one cell, one prompt length, as in the whole search.")
    said("Build o differs from build g in the three copies of the llama kernel and in 5 helper functions that only build g has. So code addresses differ.", README_FLAT)
    said("- Which of the moved functions run while Muse Glimmer decodes is not shown.")
    said("- The account bcraig holds 4 huge page files on andoria-07. Their sizes were compared with the stored list before the start. jhan was not asked about this account for this queue.",
         README_FLAT)
    said("- This test does not answer why the loss shows on the AMD CPU and not on the Intel CPU.")
    said("Do not use them for a run with the model llama-3.1-8b.", README_FLAT)
    # the machine during the runs
    load = LOADS["GO"]
    mine = {k: val for k, val in COUNTED.items() if k[1] in GATE_PASSES}
    top = [k for k, val in mine.items() if val["foreign"] == load["foreign_max"]]
    if len(mine) != load["runs"] or len(top) != 1 or top[0][0] != "C" or not load["foreign_name"].startswith("tailscaled/") or load["other_logins"]:
        stop("the load of the passes 601 to 604 is not as the text of section G states")
    said("Another AI agent session of jhan used andoria-07 for short runs of its own test programs until 2026-12-04 06:02 UTC.", README_FLAT)
    said('jhan answered at 16:01 UTC: "please monitor the other session, after it is done, you can start".', README_FLAT)
    said("So I asked jhan at 06:50 UTC how to share the machine, and started no run", README_FLAT)
    said("Its last tool call was at 12:41:23 UTC. Its last login on andoria-07 was a look without a run at 12:37:53 UTC", README_FLAT)
    said("No file of its work changed after 16:00 UTC.", README_FLAT)
    said("The run script `l2-run.sh` takes one load sample of 5 s before the start of a run and a second one after the engines stopped.", README_FLAT)
    said("The run scripts do not check the load during a run.", README_FLAT)
    said('both engines logged "TSC frequency unstable" at 16:37:46 UTC', README_FLAT)
    said("The measured rate fell by 94.5 parts per million (0.0094 %).", README_FLAT)
    said("So the decode perf of one run can be wrong by 0.0094 % at most.", README_FLAT)
    if not open(os.path.join(GATE_DIR, "collision-check-601-604.txt"), encoding="utf-8").read().rstrip().endswith("COLLISION-CHECK clean"):
        stop("collision-check-601-604.txt does not end with the line COLLISION-CHECK clean")
    node1 = lambda arm: [mine[(arm, p)]["node1"] for p in GATE_PASSES]
    stray = max(mine[(arm, p)]["node1_pages"] for arm in "gopl" for p in GATE_PASSES)
    if min(node1("C") + node1("D")) < 90.0 or stray > 10:
        stop("the memory nodes of the program pages in the passes 601 to 604 are not as the text of section G states")
    g_pages = sorted(set((mine[("g", p)]["node1_pages"], mine[("g", p)]["pages"]) for p in GATE_PASSES))
    if len(g_pages) != 1 or g_pages[0][0] != stray:
        stop("the pages of build g on memory node 1 are not the same in the 4 runs of the passes 601 to 604")
    said("arm g has %d of %s pages on node 1" % (g_pages[0][0], n(g_pages[0][1])), README_FLAT)
    lev = gate_g_levels()
    c_days = (rate("RV", "C"), rate("GO", "C"))
    g_level = [100.0 * (lev[k] / c_days[1] - 1.0) for k in ("low", "high")]   # the pair C to g with build g at each of its two levels
    said("The mean of the three later runs (%.3f tokens per second) lies %.2f %% above the mean of the other five runs (%.3f)." % (lev["high"], lev["shift"], lev["low"]), README_FLAT)
    said("Arm C gave the same decode perf on both days (%.3f and %.3f tokens per second)." % c_days, README_FLAT)
    said("The first counted runs of the six earlier queues differ from the other runs of their arm by \u22120.07 to +0.14 %", README_FLAT)
    said("So the earlier queues show no effect of the first run.", README_FLAT)
    said("C to g is %s %% with the first level and %s %% with the second level." % tuple(pct(x) for x in g_level), README_FLAT)
    # the share of the loss that build g gives back: part 1 has the share of the passes 501 to 504, and the item behind "Build g at two levels" names both shares
    rg = pair("RV", "C", "g")
    if not (given_back("g", "GO") > given_back("g") and cg["hi"] - cg["lo"] > rg["hi"] - rg["lo"]):
        stop("the share that build g gives back in the passes 601 to 604 is not larger and less certain than the share of the passes 501 to 504; the text says so")
    said("With the means of the passes 601 to 604 build g gives back %.0f %% (%.0f %% in the passes 501 to 504" % (given_back("g", "GO"), given_back("g")), README_FLAT)
    said("By the same formula the two copies of the build with `return false` give back %.0f %% and %.0f %%." % (given_back("o", "GO"), given_back("p", "GO")), README_FLAT)
    said('Statement (d) makes no claim on the loss. "In part" means: the AMX code must stay in the package, and the loss need not stay with it', README_FLAT)
    # build l against the two copies of build o, beside the largest mean difference between two copies of the PR build
    if not (0 < pl["lo"] < ol["lo"] < copy_yard() < ol["mean"] and "%.2f" % pl["mean"] == "%.2f" % copy_yard()):
        stop("the pairs o to l and p to l do not lie beside the largest difference between two copies as the text of section G states")
    said("Summary: statement (b) of jhan does not hold for the second `P`. `return false` alone does not take the second `P` out of the build. "
         "So statement (c) does not hold for the build that jhan asked for.", README_FLAT)
    g_rates = rates("GO", "g", GATE_PASSES)
    g_rounds = [per_round("g", p) for p in GATE_PASSES]
    first = min(mine, key=lambda k: mine[k]["start"] + "%04d" % ORDERS[k[1]].index(k[0]))
    if (ORDERS[GATE_PASSES[0]][0] != "g" or first != ("g", GATE_PASSES[0]) or g_rates[0] >= min(g_rates[1:])
            or any(g_rounds[0][k] >= min(r[k] for r in g_rounds[1:]) for k in range(len(g_rounds[0])))):
        stop("the run of build g in pass 601 is not the first counted run of the queue with every round lower than in the other passes; the text says so")
    split = {(b["a"], b["b"]): b for b in engine_split(os.path.join(GATE_DIR, "engine-split-601-604.txt"))}
    if any(b["passes"] != PASSES["GO"] for b in split.values()):
        stop("engine-split-601-604.txt does not read the passes 601 to 604")
    eng = lambda a, b: "%s %% and %s %%" % tuple(pct(split[(a, b)]["eng"][e]["mean"]) for e in ("13000", "13001"))
    said("C to o %s, C to p %s, C to l %s" % (eng("C", "o"), eng("C", "p"), eng("C", "l")), README_FLAT)
    if not all(split[k]["eng"][e]["mean"] < -LIMIT for k in (("C", "o"), ("C", "p")) for e in ("13000", "13001")) or not all(abs(split[("C", "l")]["eng"][e]["mean"]) < LIMIT for e in ("13000", "13001")):
        stop("the two engines do not show the same sign for the pairs of the test of 2026-12-04")
    per = {k: gate_engine(*k) for k in (("C", "o"), ("C", "p"), ("C", "l"), ("o", "p"), ("o", "l"), ("p", "l"))}
    words = [[per[k][e]["verdict"] for e in ("13000", "13001")] for k in (("C", "o"), ("C", "p"), ("C", "l"))]
    if (words != [["loss", "loss"], ["open", "loss"], ["stable", "stable"]] or per[("C", "l")]["13001"]["hi"] >= 0 or per[("C", "l")]["13000"]["hi"] <= 0
            or any(x <= 0 for k in (("o", "p"), ("o", "l"), ("p", "l")) for e in per[k].values() for x in e["diffs"])):
        stop("the pairs of the test of 2026-12-04, computed for each engine alone, are not as the text of section G states")
    said('C to p is "open" on the engine of port 13000 (interval %s %%) and "loss" on the engine of port 13001 (interval %s %%).'
         % (span(per[("C", "p")]["13000"]), span(per[("C", "p")]["13001"])), README_FLAT)
    said("on the engine of port 13001 its whole interval lies below 0 (%s %%)" % span(per[("C", "l")]["13001"]), README_FLAT)
    said('C to o is "loss" on both engines (intervals %s %% and %s %%).' % (span(per[("C", "o")]["13000"]), span(per[("C", "o")]["13001"])), README_FLAT)
    ev = lambda k, e: "%s %% (%s)" % (pct(per[k][e]["mean"]), span(per[k][e]))
    off = gate_other_samples()
    sampled = {arm: SAMPLER[(arm, int(PL[arm]["sampler_run"].split("__p")[1]))]["start"] for arm in "gCol"}
    if sampled["g"][:10] != "2026-12-03" or sampled["C"][:10] != "2026-12-02" or min(sampled["o"], sampled["l"]) < "2026-12-04 16:05":
        stop("the sampler runs of the builds g, C, o and l do not have the dates that the text of section G states")
    if not (pill_raw(cg)[1] == "partial loss" and cg["lo"] < -LIMIT < cg["hi"] < 0 and pill_raw(ol)[1] == "no loss" and 0 < ol["lo"] < LIMIT):
        stop("the words of Figure 8 for the pairs C to g and o to l are not as its caption states")
    # (c) the four statements of jhan: statement and verdict from the README, the evidence with the numbers of the files
    _, _, srows = readme_table("Gate-off test: results", 2)
    evid = [
        "Desk read. True for the attention function of Muse Glimmer: %d calls of AMX functions, and all %s instructions equal those of build g (the PR without the gate line). "
        "Not true for the %d AMX kernel functions for 16 heads: they stay in the build, and nothing calls them."
        % (fo["calls_into_amx_namespace"]["count"], n(fo["instructions"]), sum(1 for x in kern_o if x[1] == 16)),
        "Desk read. The second <code>P</code> stays: the thread-local block has %s bytes, as in the PR build. "
        "The stack objects of the AMX page code are removed: the stack frame of the attention function has %s bytes, against %s bytes in the PR build."
        % (n(PL["o"]["tls"]), n(PL["o"]["frame"]), n(PL["D"]["frame"])),
        "Runs. Build o: %s (first copy) and %s (second copy) against the reference, both “%s”. Build l (lower-case L): %s, “%s”. "
        "Build l ran as one copy, and the runs do not exclude a loss of up to %.2f %%. Build l holds one <code>P</code>. "
        "The reading rule defines statement (c) through the two pairs of build o only."
        % (v("GO", "C", "o"), v("GO", "C", "p"), co["verdict"], v("GO", "C", "l"), cl["verdict"], -cl["lo"]),
        "Desk read, and an earlier run. The two facts hold: one package serves both CPUs, and the CPU check runs at run time. "
        "The conclusion holds for the AMX kernel functions: the package must hold them as long as the Intel CPU uses them. "
        "Statement (d) makes no claim on the loss. “In part” means: the AMX code must stay in the package, and the loss need not stay with it. "
        "Build b (the PR with one shared <code>P</code>) keeps the AMX page code of Muse Glimmer, "
        "and it gave %s against the reference (passes %s)."
        % (v("RV", "C", "b", True), PASSES["RV"]),
    ]
    statements = table_html(["Statement in the task text", "Verdict", "Evidence"], [[md_inline(r[0]), "<b>%s</b>" % md_inline(r[1]), e] for r, e in zip(srows, evid)], "pt")
    # (d) the two patches
    o_added, l_added = sum(1 for r in OP if r.kind == "add"), sum(1 for r in LP if r.kind == "add")
    blocks = [
        code_block('G1 · Build o · patches/gate-return-false.patch <span>· the complete patch on the PR commit · %s · %d lines added (%d of them code), 1 removed</span>'
                   % (F_IFACE, o_added, len(code_lines_added(OP))),
                   full_rows(OP, 0, len(OP) - 1, " of the patch", hunks=OP_HUNKS, tags={d: "the gate line of the PR (block 1)", a: "the new body: the gate accepts no model shape"}, keys={a})),
        code_block('G2 · Build l · patches/no-16-head-instantiations.patch <span>· the complete patch on the PR commit, applied together with G1 · %s · '
                   '%d comment lines added, %d lines removed</span>' % (F_AMX, l_added, len(removed)),
                   full_rows(LP, 0, len(LP) - 1, " of the patch", hunks=LP_HUNKS,
                             tags={removed[0]: "taken out: the pack kernel for 16 heads", removed[1]: "taken out: the QK kernel for 16 heads",
                                   removed[3]: "taken out: the PV kernel for 16 heads, the function of the second <code>P</code>"}, keys={removed[0], removed[1], removed[3]})),
    ]
    # (e) the compiled builds
    desk_rows = [gate_desk_row(arm, name) for arm, name in (("C", "Commit before PR 5022 (the reference)"), ("D", "PR 5022"), ("g", "PR without the gate line"),
                                                           ("o", "PR with <code>return false</code>"), ("l", "As build o, without the 16-head instantiations"))]
    # (f) the stack place
    place_rows = []
    for arm in "oplgC":
        p = PL[COPY_OF.get(arm, arm) if arm == "p" else arm]
        triple = lambda key: "%s, %s, %s" % tuple(n(p[key][k]) for k in ("sp", "s_pages", "dot_q"))
        run = SAMPLER[(p["sampler_run"][3], int(p["sampler_run"].split("__p")[1]))]
        place_rows.append([letter(arm), GATE_NAME[arm], triple("predicted"), "not measured: a copy of build o" if arm == "p" else triple("measured"),
                           "none" if arm == "p" else "<code>%s</code> of %s, %s samples" % (p["sampler_run"], run["start"][:10], n(sum(e["samples"] for e in p["measured"]["engines"]))),
                           {"o": "g", "p": "o", "l": "C", "g": "o", "C": "l"}[arm]])
    # (g) the result
    # the second copy of build o had no sampler run: its byte is the predicted one of build o, and the cell says so, as the README table does
    said("| p | PR with `return false`, second copy | %s (predicted, as arm o) |" % n(PL["o"]["predicted"]["s_pages"]))
    rate_rows = [[letter(arm), GATE_NAME[arm], "%s (predicted)" % n(PL["o"]["predicted"]["s_pages"]) if arm == "p" else n(PL[arm]["measured"]["s_pages"])]
                 + ["%.2f" % x for x in rates("GO", arm, GATE_PASSES)] + ["<b>%.2f</b>" % rate("GO", arm)] for arm in sorted(GATE_ARMS, key=lambda k: -rate("GO", k))]
    pair_rows = []
    for k in GATE_PAIRS:
        r, miss = pair("GO", *k), gate_miss(k)
        pair_rows.append(["%s → %s" % k, GATE_WHAT[k], md_inline(re.sub(r'"([^"]*)"', "“\\1”", texts[k])), "<b>%s %%</b>" % pct(r["mean"]), span(r).replace(" ", " "),
                          "  ".join(pct(x) for x in r["diffs"]), "“%s”%s" % (r["verdict"], " †" if r.get("two_sided") else ""), r["sign"],
                          "yes" if miss is None else "<b>no</b>: %s" % miss])
    missed = [k for k in GATE_PAIRS if not held[k]]
    if any(k in (("C", "o"), ("C", "p")) for k in missed) or not missed:
        stop("the predictions that missed are not as the text of section G states")
    miss_size = sorted(float(re.search(r"([\d.]+) percentage points", gate_miss(k)).group(1)) for k in missed)
    runs = load["runs"]
    return "\n".join([
        '<h3 id="sec-g-gate">%sTest of jhan of 2026-12-04: the gate set to <code>return false</code> (passes 601 to 604)</h3>' % fx(F_OUT),
        '<p class="qj"><b>Task text of jhan</b> (2026-12-04 06:41 UTC), verbatim %s: “%s”</p>' % (R(REF_RECORD), md_inline(GATE_TASK)),
        '<p><b>Short version.</b> jhan asked for PR 5022 with <code>return false</code> in the gate function <code>shape_ok</code>, and he expected no decode perf loss on the AMD CPU. '
        'That build keeps the second buffer <code>P</code>, and its decode perf is %.2f %% (first copy) and %.2f %% (second copy) lower than that of the reference, '
        'the build of the commit before the PR (%d passes). '
        'An extra build, with <code>return false</code> and without the three explicit instantiations of the AMX kernels for 16 heads, holds one <code>P</code>, '
        'and it differs from the reference by %s (interval %s %%), inside the limit of %.2f %% (half of the nightly loss).</p>'
        % (loses[0], loses[1], len(GATE_PASSES), v("GO", "C", "l"), span(cl), LIMIT),
        '<p><b>The builds and the runs of this test</b> %s %s:</p>' % (R(REF_GATE), R(REF_BUILD)),
        '<ul><li><b>Gate function.</b> <code>shape_ok</code> is the compile-time condition that decides which model shapes get the AMX branch in their attention function '
        '(lines %d to %d of <code>amx_attn_iface.hpp</code>). Its body is one line, the gate line (list “Words used here”).</li>'
        '<li><b>Build o</b> (a lower-case o): PR 5022 with <code>return false</code> as the body of <code>shape_ok</code>. No model shape gets the AMX branch. jhan asked for this build.</li>'
        '<li><b>Build l</b> (a lower-case L): build o without the three explicit instantiations for 16 heads at the end of <code>amx_attn.cpp</code>. jhan did not ask for it. '
        'It is an extra build of this work. The reason: a read of the tron source, done before the desk read, had predicted that the second <code>P</code> stays in build o. '
        'Build l is the build without the second <code>P</code>.</li>'
        '<li><b>p</b> (lower case) names a second copy of build o on the test machine. It is not the buffer <code>P</code>.</li>'
        '<li><b>Where the builds come from.</b> The builds o and l are our builds (2 models) of the PR commit plus patch files, made on the build machine sw-dev-01 (build records of %s and %s UTC). '
        'No tron commit was made.</li>'
        '<li><b>Runs.</b> Two sampler runs gave the stack place of the builds o and l. Then %d passes ran with %d builds, and build o ran as two copies: the reference (C), the PR build (D), '
        'the PR without the gate line (g, the revert build of 2026-12-03), build o, its second copy p, and build l. Each pass has %d runs. That gives %d counted runs. '
        'Every build ran with the C library setting %s.</li></ul>'
        % (OP[s].no, OP[d].no + 1, built[0], built[1], len(GATE_PASSES), builds, len(GATE_ARMS), runs, n(NIGHTLY_SETTING)),
        '<p><b>The four statements in the task text of jhan, and what the test says about each.</b> The statements and the verdicts are those of the README %s. '
        'The desk read (an inspection of the compiled builds with tools, without a run) answers (a), (b) and (d). The runs answer (c).</p>' % R(REF_RECORD),
        statements,
        '<p><b>The code of the two patches.</b> Green rows (+) are added, red rows (-) are removed. A line number is the one of the changed file, or of the file of the PR commit for a removed row. '
        'The labels at the right edge are notes of this report. The comment lines that start with “BISECT BUILD” are part of the patches %s.</p>' % R(REF_GATE),
        '<div class="scroll">', code_figure(blocks), '</div>',
        '<ul><li><b>G1 changes %d code line.</b> The body of <code>shape_ok</code> becomes <code>return false</code>. The task text quotes the gate line in the test form of section K (K2). '
        'The patch replaces the code form of the PR. Both forms give the same build (build j, section I).</li>'
        '<li><b>G2 takes out the three explicit instantiations for 16 heads</b> (%d lines). It adds comment lines only. As its comment says, the source with G2 compiles only when G1 is applied too: G1 leaves the kernel functions for 16 heads without a caller.</li></ul>'
        % (len(code_lines_added(OP)), len(removed)),
        '<p><b>What the compiled builds hold</b> %s:</p>' % R(REF_GATE),
        '<ul><li>The desk read and its second measurement were done on 2026-12-04 from 06:52 to 07:41 UTC, before any run of this test.</li>'
        '<li>One AI agent did the desk read. A second AI agent measured its numbers again with other commands. It tested %d claims of the desk read: '
        '%d are confirmed, %d were not checked, and %d count was corrected. This report does not use that count. No conclusion changed.</li>'
        '<li>Sizes in the table are bytes. “AMX functions” are the functions of the namespace <code>tron::amx_attn_h128g4</code>.</li>'
        '<li>Each model has %d compiled copies of its attention function. The three right columns of the table describe one copy.</li></ul>' % (counts + (copies,)),
        table_html(["Letter", "Build", "Thread-local block", "Buffers <code>P</code>: count, and start in the thread-local block", "AMX kernel functions: count, and bytes together",
                    "Calls of the AMX kernel functions", "Attention function of Muse Glimmer: stack frame", "Its instructions", "Calls of AMX functions in it"], desk_rows, "num pt"),
        '<ul><li><b>Build o holds both buffers <code>P</code>.</b> Its thread-local block has %s bytes, as in the PR build. '
        'Its list of thread-local symbols equals the list of build g in every name, size and position.</li>'
        '<li><b>The attention function of Muse Glimmer in build o holds no AMX page code.</b> It has %d calls of AMX functions and a stack frame of %s bytes. '
        'Its %s instructions equal those of build g one by one, with jump targets and addresses relative to the instruction pointer masked.</li>'
        '<li><b>The %d AMX kernel functions stay in build o</b> (%s bytes together). Nothing refers to them: 0 calls, 0 jumps, 0 stored addresses and 0 relocation entries (notes in the build that tell the loader where to write an address).</li>'
        '<li><b>Build l holds one <code>P</code></b> and the %d kernel functions for 4 heads (%s bytes together). Nothing calls them. Its thread-local block has %s bytes. '
        'Every thread-local symbol has the position that it has in the build of the commit before the PR. No symbol of the AMX functions in build l names an instantiation for 16 heads. '
        'Its attention function of Muse Glimmer equals the one of the reference build in all %s instructions.</li></ul>'
        % (n(PL["o"]["tls"]), fo["calls_into_amx_namespace"]["count"], n(fo["frame_bytes"]), n(fo["instructions"]), len(kern_o), n(sum(x[2] for x in kern_o)),
           len(kern_l), n(sum(x[2] for x in kern_l)), n(PL["l"]["tls"]), n(PL["l"]["instructions"])),
        '<p><b>Why the second <code>P</code> stays in build o</b> %s %s:</p>' % (R(REF_GATE), R(REF_RECORD)),
        '<ul><li>The second <code>P</code> belongs to the 16-head compiled function of the PV kernel <code>%s</code>. '
        'The explicit instantiation at the lines %d to %d of <code>amx_attn.cpp</code> makes the compiler emit that function, with or without a caller (K7 in section K).</li>'
        '<li>Each compiled function has its own <code>P</code>.</li>'
        '<li>Neither the template nor the explicit instantiation uses <code>shape_ok</code>. So <code>return false</code> in <code>shape_ok</code> changes nothing in them.</li>'
        '<li>The link step does not remove functions that nothing calls. The linker option <code>--gc-sections</code> removes sections that nothing refers to. '
        'The file <code>build.ninja</code> in the work tree of build o (the list of all compile and link commands of the build) does not hold this option.</li>'
        '<li>The CMake files of tron have the macros <code>gc_sections()</code> and <code>lto()</code> for this option and for link-time optimization '
        '(the compiler optimizes across source files in the link step). A comment in these files says that these macros do nothing at present %s.</li>'
        '<li>Not shown: whether the linker of the tron builds (lld 19) would remove the second <code>P</code> with that option. The link step of the nightly build (all models) was not read.</li></ul>'
        % (KERNELS["PV"], CP[i4 + 2].no, CP[i4 + 3].no, R(REF_GATE)),
        '<p><b>What <code>return false</code> does remove:</b></p>',
        '<ul><li>The AMX page code, its run-time check and its stack objects, in the attention functions of both models of the build. '
        'The attention function of the second model, llama-3.1-8b, has %s bytes in build o, against %s bytes in the PR build. Its stack frame has %s against %s bytes, and it holds %d against %d calls of AMX functions.</li>'
        '<li><b>What stays:</b> one source line with a call of <code>available()</code> (the check whether the CPU has AMX). The line stands in the constructor of the attention state, '
        'a tron class (line 478 of <code>self_attention.hpp</code>). It stores the answer in the field <code>amx_available</code> of the attention statistics. '
        'This line does not depend on <code>shape_ok</code>. '
        'Build o holds %d calls of <code>available()</code>, all from the compiled copies of this constructor. The PR build holds %d calls: %d of them are in the attention functions.</li></ul>'
        % (n(lo["bytes"]), n(lD["bytes"]), n(lo["frame_bytes"]), n(lD["frame_bytes"]), lo["calls_into_amx_namespace"]["count"], lD["calls_into_amx_namespace"]["count"],
           avail["o"][0]["calls"], avail["D"][0]["calls"], avail_attn),
        '<p><b>The stack place.</b> The rule of the place (section A) gave the place of each build from its sizes. For the builds o and l the README holds these predictions, '
        'written at 16:05 UTC, before their sampler runs. The places of the builds g and C were measured on %s and %s. '
        'Places are bytes modulo 4,096: stack pointer, score array, query-vector copies %s.</p>' % (sampled["g"][:10], sampled["C"][:10], R(REF_RESULTS)),
        table_html(["Letter", "Build", "Predicted before the run", "Measured in the sampler run", "Sampler run", "The same place as build"], place_rows, "num pt"),
        '<ul><li><b>Build o has the stack place of build g</b> (score array at byte %s). <b>Build l has the stack place of build C</b> (byte %s). Both measured places equal the predictions.</li>'
        '<li>%d of the %s samples of the two sampler runs lie at another stack pointer offset: %d of %s for build o and %d of %s for build l. '
        '%d of them lie in the first 16 bytes of the attention function, where its entry code pushes the saved registers. '
        'The other %d lie in its exit code, at the instructions that restore the saved registers and return. So no sample shows a second stack place %s.</li></ul>'
        % (n(place("o")), n(place("l")), sum(x[1] for x in off.values()), n(sum(x[0] for x in off.values())), off["o"][1], n(off["o"][0]), off["l"][1], n(off["l"][0]),
           sum(x[2] for x in off.values()), sum(x[3] for x in off.values()), R(REF_GATE)),
        '<p><b>The result.</b> Decode perf of each build in tokens per second, one value per pass, sorted by the mean %s:</p>' % R(REF_RESULTS),
        table_html(["Letter", "Build", "Score array at byte"] + ["Pass %d" % p for p in GATE_PASSES] + ["Mean"], rate_rows, "num pt"),
        '<p>The %d pairs of the read-out (l is a lower-case L):</p>'
        '<ul><li>A value is the change of decode perf from the first build to the second, in percent of the first.</li>'
        '<li>The predictions are those that the README fixed at 16:05 UTC, before the runs.</li>'
        '<li>“Verdict of the rule” uses the words of the decision rule (section A). “Loss”: the whole interval is below −%.2f %%. '
        '“No loss of the nightly size”: the whole interval is above −%.2f %%. “Open”: every other case. So a pair can be “open” with its whole interval below 0 (C → g).</li>'
        '<li>† marks a pair that is judged for a loss and for a gain. Such a pair is “stable” when the whole interval is inside ±%.2f %%.</li>'
        '<li>“Against 0” says where the whole interval lies: below 0 (shows a loss), above 0 (shows a gain), or around 0 (contains 0).</li>'
        '<li>Two numbers of the predictions are close, and they mean different things. %.2f %% is the limit of the decision rule. '
        '%.1f %% is the rounded largest mean difference between two copies of the PR build (%.2f %%, section I).</li>'
        '<li>The reading rule of this test uses two pairs: C → o and C → p. The list below Figure %d explains it.</li>'
        '<li>A predicted range is compared with the exact mean here, as the README does for this test. The earlier tables of this section compare after rounding to 0.1 %%. '
        'By that method the prediction for the pair p → l would count as held.</li></ul>'
        % (len(GATE_PAIRS), LIMIT, LIMIT, LIMIT, LIMIT, copy_yard(), copy_yard(), 5 + len(FOREST_PARTS)),
        table_html(["Pair", "What is compared", "Prediction, fixed before the runs", "Mean", "97.5 % interval", "Per pass, in percent", "Verdict of the rule", "Against 0", "Prediction held"],
                   pair_rows, "num pt"),
        '<p>%d of the %d predictions held. The %d others missed their range by %.2f to %.2f percentage points (%s). None of them is a pair of the reading rule. '
        'The prediction for D → g used the %s of the passes %s. The pair gave %s %% in pass %d and %s to %s %% in the three later passes: '
        'build g ran at two levels (list “The machine during these runs” below).</p>'
        % (sum(held.values()), len(held), len(missed), miss_size[0], miss_size[-1], ", ".join("%s → %s" % k for k in missed),
           v("RV", "D", "g"), PASSES["RV"], pct(dg["diffs"][0]), GATE_PASSES[0], pct(min(dg["diffs"][1:])), pct(max(dg["diffs"][1:]))),
        '<figure><div class="legend"><span><i class="k-dot k-blue"></i>mean paired difference</span><span><i class="k-bar"></i>97.5 % interval</span>'
        '<span><i class="k-lim"></i>limit of the verdict: 0.85 %</span><span><i class="k-ring k-ringb"></i>extra run, not asked for</span></div>'
        '<div class="scroll">' + forest_svg(("GO",)) + '</div><figcaption><b>Figure %d.</b> '
        'The build with <code>return false</code> loses decode perf in both copies (rows C → o and C → p), '
        'and the build that also leaves out the 16-head instantiations stays inside the limit (row C → l; l is a lower-case L). '
        'The figure shows %d of the %d pairs of the passes 601 to 604 %s. '
        'The word at the right edge joins the verdict of the rule with the sign of the interval (list “Words used here”). '
        'So the pair C → g is “%s” in the table and “%s” here: its whole interval is below 0, and −%.2f %% lies inside it. '
        'A pair with two limit lines is judged for a loss and for a gain. The row o → l is judged for a loss only. '
        'Its whole interval lies above 0, and its lower end (%s %%) is below +%.2f %%. So its word is “%s”.</figcaption></figure>'
        % (5 + len(FOREST_PARTS), len(shown), len(GATE_PAIRS), R(REF_RESULTS), cg["verdict"], pill_raw(cg)[1], LIMIT, pct(ol["lo"]), LIMIT, pill_raw(ol)[1]),
        '<p><b>The reading of the result</b> %s. Two rules apply. The decision rule of section A gives each pair its verdict. '
        'The reading rule of this test was written into the README at 16:05 UTC, before the runs. '
        'It says which result confirms the expectation of jhan and which result confirms the prediction.</p>' % R(REF_RECORD),
        '<ul><li><b>What jhan expected:</b> no loss for build o. In the words of the decision rule, the two pairs from the reference to the two copies of build o are then “stable”.</li>'
        '<li><b>What the README predicted:</b> a loss of 0.9 to 2.0 %% for build o, with the whole interval below 0. '
        'The reason: the desk read showed that the second <code>P</code> stays. So build o has the thread-local block and the predicted stack place of build g.</li>'
        '<li><b>The three outcomes of the reading rule.</b> Statement (c) holds when both pairs are “stable”. '
        'The prediction holds when both whole intervals lie below 0 and both means lie between −0.9 and −2.0 %%. Every other result is “not decided”.</li>'
        '<li><b>The outcome: the prediction holds, and statement (c) does not hold for build o.</b> The pair from the reference to build o gives %s, '
        'and the pair from the reference to its second copy gives %s. '
        'Both pairs are “%s”: the whole interval lies below −%.2f %%. The two means are %.0f %% and %.0f %% of the loss of the whole PR in the same passes (%s).</li>'
        '<li><b>The verdict of the second copy is not firm.</b> The interval of the second copy ends %.3f percentage points below the limit (%s %% against −%.2f %%). '
        'A change of %s %% in one run moves this end to the limit. The pair is then “open”. The %d runs of one build differ by %.2f to %.2f %% in these passes. '
        'The reading does not depend on this margin: both whole intervals lie below 0, all %d values of the two pairs lie between %s and %s %%, and neither pair is “stable”.</li>'
        '<li><b>No more passes.</b> The decision rule gives a pair that is “open” after 4 passes 4 more passes (section A). '
        'In this test only the two pairs of the reading rule can start them. They would be the passes 605 to 608. '
        'Neither of the two pairs is “open”. So the passes 605 to 608 did not run. The pairs C → g and g → o stay “open” after %d passes. '
        'Whether the passes 605 to 608 run now is a decision of jhan (section N).</li>'
        '<li><b>Build o against the PR without the gate line.</b> The pair from build g to build o gives %s, and the pair from build g to the second copy gives %s. Both intervals contain 0. '
        'Both means are smaller than %.2f %%, the largest mean difference between two copies of the PR build over 4 passes in this search (section I). '
        'The pair g → o is “%s”: it does not exclude a difference of up to %.2f %%. Build g ran at two levels in these passes (list “The machine during these runs” below). '
        'So these runs do not fix the sign of either pair.</li>'
        '<li><b>The two copies of build o</b> differ by %s. The second copy is faster in all %d passes and for both engines. '
        'It ran before the first copy in the passes %s, and after it in pass %d. So the order inside a pass does not explain the sign. '
        'Both copies hold the same build (equal sha256), and the machine kept the files of both in the memory of node 0. The stack place of the second copy was not measured. The first copy had one sampler run before the queue (pass %d), and the second copy had none. '
        'The cause of the difference is not known. This is the first pair of two copies of one build at this stack place.</li>'
        '<li><b>The two engines.</b> Both engines show the same sign for the three pairs from the reference. Computed for each engine alone, '
        'the pair from the reference to build o gives %s and %s. The pair to its second copy gives %s and %s. '
        'The first value of each pair is that of the first engine. By the decision rule the pair to the second copy is “%s” for the first engine and “%s” for the second. '
        'The pair to build l gives %s and %s. It is “%s” for both engines, and for the second engine its whole interval lies below 0.</li></ul>'
        % (v("GO", "C", "o", True), v("GO", "C", "p", True), co["verdict"], LIMIT, share[0], share[1], v("GO", "C", "D"),
           margin, pct(cp["hi"]), LIMIT, one_run.group(1), len(GATE_PASSES), spread[0], spread[-1], len(both), pct(max(both)), pct(min(both)),
           len(GATE_PASSES),
           v("GO", "g", "o", True), v("GO", "g", "p", True), copy_yard(), go["verdict"], -go["lo"],
           v("GO", "o", "p", True), len(op["diffs"]), listed([str(p) for p in before_o]), after_o[0], GATE_SAMPLER["o"],
           ev(("C", "o"), "13000"), ev(("C", "o"), "13001"), ev(("C", "p"), "13000"), ev(("C", "p"), "13001"), words[1][0], words[1][1],
           ev(("C", "l"), "13000"), ev(("C", "l"), "13001"), words[2][0]),
        '<p><b>What build l shows, and what it cannot show:</b></p>',
        '<ul><li><b>Its decode perf equals that of the reference within the limit.</b> The pair from the reference to build l gives %s. '
        'It is “%s”: the whole interval is inside ±%.2f %%. The interval contains 0. All %d passes are below 0. The lower end of the interval is %s %%. '
        'So the runs do not exclude a loss of up to %.2f %%. Build l ran as one copy.</li>'
        '<li><b>Build l is faster than build o:</b> %s against the first copy and %s against the second copy. Both whole intervals lie above 0. '
        'Build l is faster in all %d pass values and for both engines. '
        'The lower ends of both intervals (%s %% and %s %%) lie below %.2f %%, the largest mean difference between two copies of the PR build over 4 passes in this search (section I). '
        'The mean against the second copy (%s %%) is as large as that difference. '
        'So the direction of the difference is supported, and its size is not firm.</li>'
        '<li><b>It cannot separate the content of the build from the stack place.</b> Build l differs from build o in five things at once: the three kernel functions for 16 heads, '
        'the second <code>P</code>, the stack place that follows from the smaller thread-local block, the offsets of %d thread-local variables '
        '(%s bytes lower in build l; %s function symbols hold instructions with such an offset), and the start address modulo 64 bytes of %s function symbols. '
        'These runs cannot say which of the five removes the loss.</li>'
        '<li><b>Two earlier tests of this search separate the stack place from the content of the build.</b> The PR build, moved by the C library setting so that its score array lies '
        'at the byte of the reference (%s), gave %s (pair C → W, passes %s). It holds both buffers <code>P</code> and all six kernel functions. '
        'The build of the commit before the PR, moved to the stack place of the builds g and o, gave %s (pair C → Q, passes %s). It holds one <code>P</code> and no code for 16 heads. '
        'So in these two tests the result followed the stack place, and not the content of the build (Finding %d, section H). No such run exists for the builds o and l.</li>'
        '<li><b>A run that would decide it was not done:</b> the builds o and l with the C library setting %s, with one sampler run each. '
        'By the rule of the place this setting puts build o at the stack pointer offset %s (the place of the reference) and build l at %s (the place of the builds g and Q). '
        'These two offsets are a calculation, not a measurement.</li>'
        '<li><b>What the test says about the understanding of jhan.</b> Statement (b) does not hold for the second <code>P</code>: <code>return false</code> alone does not take the second <code>P</code> out of the build. '
        'So statement (c) does not hold for the build that jhan asked for. '
        'With the second <code>P</code> and the kernel functions for 16 heads out of the build (build l), the runs show no loss of %.2f %% or more. '
        'This does not show that the buffer in the build causes the loss. In the two earlier tests above, the result followed the stack place.</li></ul>'
        % (v("GO", "C", "l", True), cl["verdict"], LIMIT, len(cl["diffs"]), pct(cl["lo"]), -cl["lo"], v("GO", "o", "l", True), v("GO", "p", "l", True),
           len(ol["diffs"]) + len(pl["diffs"]), pct(ol["lo"]), pct(pl["lo"]), copy_yard(), pct(pl["mean"]),
           tls_moved, n(P_BYTES), n(code_moved), n(mod64),
           n(place("W")), v("FX", "C", "W", True), PASSES["FX"], v("SB", "C", "Q", True), PASSES["SB"], F_PLACE,
           n(PL["Q"]["setting"]), n(at_q["o"]), n(at_q["l"]), LIMIT),
        '<p><b>The machine during these runs</b> %s %s:</p>' % (R(REF_RESULTS), R(REF_GATE)),
        '<ul><li><b>Load.</b> The queue measured the machine for 5 seconds before and after every run (section J). Before the %d counted runs at most %.2f %% of all CPUs were busy, and after them at most %.2f %%. '
        'The largest process of another user used %.1f %% of one CPU: <code>tailscaled</code>, the service of the Tailscale network, before the run of the reference build in pass %d. '
        'No sample shows a login of another user.</li>'
        '<li><b>Other work on the machine.</b> Another AI agent session of jhan had used andoria-07 for short runs of its own test programs until 2026-12-04 06:02 UTC. '
        'This work asked jhan at 06:50 UTC how to share the machine, and it started no run. '
        'jhan answered at 16:01 UTC: “please monitor the other session, after it is done, you can start”. '
        'The last tool call of that session was at 12:41:23 UTC. Its last login on andoria-07 was a check without a run at 12:37:53 UTC. No file of its work changed after 16:00 UTC.</li>'
        '<li><b>Check against that work.</b> The run scripts check the load for 5 seconds before a run and for 5 seconds after it. They do not check it during a run. '
        'So after the queue the tool <code>collision-check.py</code> compared the start and end times of the runs with every time stamp of the other work. '
        'Its output ends with “COLLISION-CHECK clean”.</li>'
        '<li><b>Memory node of the copies.</b> The machine kept the files of the copies C and D in the memory of node 1 (%.1f %% of their pages or more). '
        'It kept the files of the copies g, o, p and l in the memory of node 0. In the %d runs of build g, %d of the %s pages of its copy lay on node 1. '
        'The copies o, p and l share one node. So the node does not explain the difference between build l and build o. '
        'The pair from the reference to build l compares a copy on node 1 with a copy on node 0, and it is “%s”.</li>'
        '<li><b>Build g at two levels.</b> In pass %d build g gave %.2f tokens per second. In the three later passes it gave %.2f to %.2f. '
        'The same copy of build g gave %.2f to %.2f tokens per second in the passes %s (2026-12-03). '
        'So the run of pass %d lies at the level of the day before, and the mean of the three later runs lies %.2f %% above the mean of the other five runs. '
        'The reference gave the same decode perf on both days (%.2f and %.2f tokens per second). '
        'All %d rounds of the run of pass %d were lower than the same round of the three later runs. It was the first counted run of the queue. '
        'The first counted runs of the six earlier queues differ from the other runs of their build by −0.07 to +0.14 %%. So the earlier queues show no effect of the first run. '
        'The cause of the two levels is not known. '
        'A pair with build g can move by %.2f percentage points with the level: computed from the mean rates, the pair from the reference to build g is %s %% with the first level '
        'and %s %% with the second.</li>'
        '<li><b>The share of the loss that build g gives back, in the two groups of passes.</b> '
        'In the passes %s the pair from the reference to build g gave %s, “%s”. The share “%.0f %% given back” of part 1 (Finding %d) comes from those passes. '
        'In the passes %s the same pair gives %s, “%s”. With that mean build g gives back %.0f %% of the loss of the PR in the same passes. '
        'The share is 100 × (1 − loss of build g / loss of the PR), with both losses read against the reference in the same passes (section D). '
        'The second share is less certain. The interval of the pair is %.2f percentage points wide in the passes %s, against %.2f in the passes %s. '
        'Build g also ran at two levels in the later passes (item above). '
        'By the same formula the two copies of build o give back %.0f %% and %.0f %% in the passes %s.</li>'
        '<li><b>The clock in pass 603.</b> In the run of build l in pass 603 both server processes logged “TSC frequency unstable” (TSC: the time stamp counter of the CPU). '
        'The measured rate of the counter fell by 94.5 parts per million (0.0094 %%). So the decode perf of one run can be wrong by 0.0094 %% at most.</li>'
        '<li><b>After the runs.</b> Section J gives the state of the machine before and after this queue.</li></ul>'
        % (runs, load["busy_all_max"], max(val["after"]["busy"] for val in mine.values()), load["foreign_max"], top[0][1],
           min(node1("C") + node1("D")), len(GATE_PASSES), g_pages[0][0], n(g_pages[0][1]), cl["verdict"],
           GATE_PASSES[0], g_rates[0], min(g_rates[1:]), max(g_rates[1:]), min(lev["day1"]), max(lev["day1"]), PASSES["RV"],
           GATE_PASSES[0], lev["shift"], c_days[0], c_days[1], len(g_rounds[0]), GATE_PASSES[0],
           abs(g_level[1] - g_level[0]), pct(g_level[0]), pct(g_level[1]),
           PASSES["RV"], v("RV", "C", "g", True), rg["verdict"], given_back("g"), F_OUT,
           PASSES["GO"], v("GO", "C", "g", True), cg["verdict"], given_back("g", "GO"), cg["hi"] - cg["lo"], PASSES["GO"], rg["hi"] - rg["lo"], PASSES["RV"],
           given_back("o", "GO"), given_back("p", "GO"), PASSES["GO"]),
        '<p><b>Limits of this test</b> %s:</p>' % R(REF_RECORD),
        '<ul><li><b>One machine and one test.</b> andoria-07, Muse Glimmer, 2 server processes, 8 users, prompt length 1024 tokens, as in the whole search.</li>'
        '<li><b>Build g ran as one copy, at two levels.</b> Its interval is wide: %s, “%s”. That is %.2f percentage points, against %.2f and %.2f for the two pairs of build o. '
        'A difference between build g and build o below about %.1f %% cannot be read as an effect of the build.</li>'
        '<li><b>Code addresses differ outside the attention function of Muse Glimmer.</b> Build o differs from build g in the attention function of llama-3.1-8b and in 5 helper functions that only build g has. '
        'These differences move the code behind them: %s of the %s function symbols start at another address modulo 64 bytes (one cache line). '
        'Which of these functions run while Muse Glimmer decodes is not shown.</li>'
        '<li><b>One pair of two copies.</b> The pair o → p is the only pair of two copies of one build at this stack place. '
        'So these runs give one value for the difference between two copies at this place (%s), and they give no spread of that difference.</li>'
        '<li><b>Build l ran as one copy.</b> No pair of two copies ran at the stack place of the reference and of build l in this test. '
        'The lower end of the pair from the reference to build l (%s %%) lies %.2f percentage points from the limit. The two copies of build o differ by %s. '
        'A second copy of build l in the same passes would give the difference between two copies at this stack place.</li>'
        '<li><b>Build l changes five things at once</b> (list above).</li>'
        '<li><b>An observation that the README did not predict.</b> The rounds 2 and 4 are slower than the rounds 1 and 3 in every build, by %.2f %% (build l) to %.2f %% (PR build). '
        'Each round number has its own request set, the same in every run. The cause is not known. '
        'Hypothesis, not tested: the size of the loss depends on the request set. Runs with the request sets in another round order would confirm or reject it.</li>'
        '<li><b>The desk read covers our builds (2 models).</b> No nightly build (all models) was read or run in this test.</li>'
        '<li><b>The huge page files of another user.</b> The account bcraig holds 4 huge page files on andoria-07. Their sizes were compared with the stored list before the start. '
        'They were equal: %d GiB each. jhan was not asked about this account for this queue.</li>'
        '<li><b>The builds o and l are builds for this test on the AMD CPU only.</b> They must not be used for a run with the model llama-3.1-8b. In these builds its attention function has no AMX branch, '
        'and its stack frame has %s bytes against %s bytes in the PR build. So its stack place differs, and a result would not compare with the other builds.</li>'
        '<li><b>Not answered: the AMD CPU against the Intel CPU.</b> This test ran on the AMD machine only. It does not answer why the loss shows on the AMD CPU and not on the Intel CPU.</li></ul>'
        % (v("GO", "C", "g", True), cg["verdict"], cg["hi"] - cg["lo"], co["hi"] - co["lo"], cp["hi"] - cp["lo"], copy_yard(),
           n(off_modulo), n(SYM_OG["functions"]["matched"]), v("GO", "o", "p"), pct(cl["lo"]), cl["lo"] + LIMIT, v("GO", "o", "p"),
           rounds["l"], rounds["D"], 4294967296 // 2 ** 30, n(lo["frame_bytes"]), n(lD["frame_bytes"])),
        '<p>Files: <code>analysis-gateoff.json</code>, <code>places.json</code>, <code>load-gateoff.json</code>, run records <code>l2/G__&lt;letter&gt;__p601</code> to <code>p604</code>, '
        'sampler runs <code>l2/G__o__p9601</code> and <code>l2/G__l__p9602</code> %s. The evidence folder of the test and the two patches %s. '
        'Build records <code>build-o.txt</code> and <code>build-l.txt</code>, raw output of the comparisons <code>kernel-pair-&lt;pair&gt;.txt</code> %s. '
        'README, section “Test of jhan of 2026-12-04” %s.</p>' % (R(REF_RESULTS), R(REF_GATE), R(REF_BUILD), R(REF_RECORD)),
    ])


def revert_patch(name):
    """Rows of one revert patch, and the counts of its added and removed lines."""
    rows, _ = parse_diff("patches/" + name)
    return rows, sum(1 for r in rows if r.kind == "add"), sum(1 for r in rows if r.kind == "del")


def both_directions_table():
    """The four combinations of the two changes, each built by adding to the commit before the PR and by taking out of the PR."""
    combos = [("Neither change", "C", None, "n", "RV"), ("Gate line only", "S", "SE", "b", "RV"),
              ("Second buffer only", "T", "S8", "g", "RV"), ("Both changes", "U", "SE", "D", "RV")]
    body = []
    for name, fwd, fsrc, rev, rsrc in combos:
        if any(PL[fwd]["measured"][k] != PL[rev]["measured"][k] for k in ("sp", "s_pages", "dot_q")):
            stop("the builds %s and %s do not share one stack place" % (fwd, rev))
        added = "reference" if fsrc is None else "%s, passes %s" % (v(fsrc, "C", fwd, True), PASSES[fsrc])
        body.append([name, "<b>%s</b>" % fwd, added, "<b>%s</b>" % rev, "%s, passes %s" % (v(rsrc, "C", rev, True), PASSES[rsrc]),
                     n(place(fwd)), n(place(fwd, "dot_q"))])
    return table_html(["Changes in the build", "Built by adding to the commit before the PR", "Decode perf against the reference",
                       "Built by taking out of the PR", "Decode perf against the reference", "Score array at byte", "Query-vector copies at byte"], body, "num pt")


def second_look():
    """Section G: the 4 more passes of the two open pairs, and each revert build of the blocks 3, 4 and 5 against each copy of the PR build."""
    every = lambda lo, hi: (lambda r: all(d < 0 for d in r["diffs"]) and lo <= round(r["mean"], 1) <= hi)
    title, table, held, total = predictions("Second look of the revert runs, and a check of the same-build control", "R2", {
        ("C", "D"): both(ver("loss"), rng(-3.0, -2.4)), ("D", "E"): every(-1.1, -0.3), ("D", "f"): every(-1.3, -0.4),
        ("E", "f"): rng(-0.5, 0.5), ("E", "h"): rng(0.2, 0.9), ("E", "m"): rng(0.2, 0.9),
        ("D", "r"): None, ("D", "s"): None, ("E", "s"): None, ("r", "s"): None}, which=1)
    said('The rule gives an "open" pair 4 more passes, once.')
    said("written 2026-12-03 06:10 UTC, before these runs")
    said("The rule allows no third")
    e8, f8 = pair("R8", "D", "E"), pair("R8", "D", "f")
    if not (e8["passes"] == f8["passes"] == list(range(501, 509)) and pair("R2", "D", "E")["passes"] == list(range(505, 509))):
        stop("the second look does not hold the passes 501 to 508 and 505 to 508")
    back = blocks_back()
    if back:
        stop("a revert build of the blocks 3, 4 and 5 is faster than every copy of the PR build: the text of the second look needs a rewrite")
    cp = copies()
    names = {"h": "block 3", "f": "block 4", "m": "block 5"}
    where = []
    for arm in "hfm":
        rs = [pair("R2", c, arm) for c in "DrEs"]
        below = sum(1 for r in rs if r["hi"] < 0)
        means = [r["mean"] for r in rs]
        where.append("The build without %s: %s to %s %% against the four copies. Whole intervals below 0: %d of 4."
                     % (names[arm], pct(min(means)), pct(max(means)), below))
    if any(pair("R2", c, arm)["lo"] > 0 for arm in "hfm" for c in "DrEs"):
        stop("a revert build of the blocks 3, 4 and 5 is faster than one copy of the PR build with the whole interval above 0: the Reading says that none is")
    if [sum(1 for c in "DrEs" if pair("R2", c, arm)["hi"] < 0) for arm in "hfm"] != [2, 4, 1]:
        stop("the revert builds against the four copies are not as the text of the second look states")
    said("loop per key token 208 against 207 instructions")
    said("instructions (7 against 5 of them padding) and 24 against 25 accesses to a stack slot, and it starts 49 bytes")
    if PL["h"]["instructions"] != PL["D"]["instructions"] or pair("R8", "D", "h")["hi"] >= 0:
        stop("build h is not as the text of the second look states")
    cells = lambda arm: ["<b>%s</b>" % arm, MX_NAME[arm]] + [v("R2", c, arm, True) for c in "DrEs"]
    runs = LOADS["R2"]["runs"]
    return "\n".join([
        '<h3>%sSecond look: 4 more passes for the two open pairs, and two fresh copies of the PR build (passes 505 to 508)</h3>' % fx(F_OUT),
        chk([("Tried", "The rule gives an open pair 4 more passes, once. So the reference (C), the PR build (D), its second copy (E) and the build without block 4 (f) ran 4 more passes. "
                       "Four more arms ran in the same passes as extras that jhan did not ask for: the builds without block 3 and without block 5 (h, m), "
                       "and two fresh copies of the PR build (r on memory node 1, s on memory node 0, section I). That gives 4 passes of 8 runs: %d counted runs." % runs),
             ("Conditions", "Section A. Every build ran with the C library setting 3,968. No sampler run: the builds and their settings are those of the passes 501 to 504."),
             ("Predicted", "README, section “Second look of the revert runs”, written 2026-12-03 06:10 UTC, before these runs. %s The fresh copies had no prediction."
              % held_text(held, total)),
             ("Showed", "Over the 8 passes 501 to 508, the PR build to its second copy gives %s, “%s”. The PR build to the build without block 4 gives %s, “%s”. "
                        "These verdicts close the two pairs: the rule allows no third look. "
                        "In the passes 505 to 508 each of the three revert builds ran beside four copies of the PR build (table below). %s"
              % (v("R8", "D", "E", True), e8["verdict"], v("R8", "D", "f", True), f8["verdict"], " ".join(where))),
             ("Reading", "The rule of the reading was written before the runs: a block carries a part of the loss only when its revert build is faster than every copy of the PR build "
                         "in the same passes, with the whole interval above 0. No revert build of the blocks 3, 4 and 5 meets it against any copy. "
                         "So none of these blocks gives a part of the loss back. "
                         "The test cannot separate an effect below about %.1f %% from the level of one copy, because copies of the PR build differ by that much (section I), "
                         "and each revert build ran as one copy." % copy_yard()),
             ("Block 4", "The build without block 4 (the zero fill put back) is the slowest arm of these passes: %s against the reference. "
                         "It is slower than each of the four copies of the PR build, with every whole interval below 0. This report does not read that as an effect of block 4, for three reasons. "
                         "First, build f ran as one copy, and copies of one build differ by up to %.2f %%. "
                         "Second, two arms that hold block 4 unchanged were as slow at this stack place: the second copy of the PR build in the passes 501 to 504 (%s against the reference), "
                         "and the build of the commit before the PR moved to this place (V, %s, passes 301 to 304). "
                         "Third, the attention function of build h is equal to the one of the PR build in all %s instructions, and build h still gives %s against the first copy over 8 passes. "
                         "This third reason gives weaker support than a pair of two copies of one build would give. Build h is not a copy of the PR build. "
                         "It comes from the build machine sw-dev-01, and the PR build comes from delphi-3b35. Its QK kernel function for 16 heads is %d bytes larger (section I). "
                         "One fact speaks for an effect of the build. The source lines of block 4 lie in the AMX page code, which never runs on the AMD CPU. "
                         "But the compiled loop per key token, which does run, is not the same in build f: 208 against 207 instructions (7 against 5 of them padding), "
                         "24 against 25 accesses to a stack slot, and a start 49 bytes later in the function. In the builds h and m this loop is equal to the loop of the PR build. "
                         "So the runs do not separate the level of the copy from an effect of the code of build f. "
                         "If it is an effect of the build, it comes from this compiled loop code. The zero fill itself lies in the AMX page code and never runs on the AMD CPU. "
                         "In that case block 4 is a gain of the PR, and not a part of its loss. "
                         "The check that would decide it: several copies of build f beside several copies of the PR build."
              % (v("R2", "C", "f"), copy_yard(), v("RC", "C", "E"), v("FX", "C", "V"), n(PL["h"]["instructions"]), v("R8", "D", "h", True),
                 kernel_bytes("h", "qk", 16) - kernel_bytes("D", "qk", 16))),
             ("Files", "<code>analysis-revert-second.json</code> (passes 501 to 508), <code>analysis-revert-copies2.json</code> (passes 505 to 508), "
                       "run records <code>l2/G__&lt;letter&gt;__p505</code> to <code>p508</code> %s. README, section “Second look of the revert runs” %s." % (R(REF_RESULTS), R(REF_RECORD)))]),
        '<p>The prediction table of the README for the passes 505 to 508, with the result beside it:</p>',
        table,
        '<p>Each revert build against each copy of the PR build, passes 505 to 508. Percent change of decode perf from the copy to the revert build, with the 97.5 % interval:</p>',
        table_html(["Letter", "Revert build", "against D, first copy (node 1)", "against r, third copy (node 1)", "against E, second copy (node 0)", "against s, fourth copy (node 0)"],
                   [cells(arm) for arm in "hfm"], "num pt"),
        '<p>The pairs of the rule over the 8 passes 501 to 508:</p>',
        pairs_table("R8", [("D", "E", "PR 5022 → its second copy"), ("D", "f", "PR → PR without block 4"), ("E", "f", "second copy of the PR → PR without block 4"),
                           ("D", "h", "PR → PR without block 3 (extra)"), ("E", "h", "second copy of the PR → PR without block 3 (extra)"),
                           ("D", "m", "PR → PR without block 5 (extra)"), ("E", "m", "second copy of the PR → PR without block 5 (extra)"),
                           ("C", "D", "PR 5022"), ("C", "E", "second copy of the PR build"), ("C", "f", "PR without block 4"),
                           ("C", "h", "PR without block 3 (extra)"), ("C", "m", "PR without block 5 (extra)")]),
        '<p>Every arm of the passes 505 to 508 against the reference:</p>',
        pairs_table("R2", [("C", "D", "PR 5022, first copy (node 1)"), ("C", "r", "PR 5022, third copy (node 1)"), ("C", "E", "PR 5022, second copy (node 0)"),
                           ("C", "s", "PR 5022, fourth copy (node 0)"), ("C", "h", "PR without block 3"), ("C", "f", "PR without block 4"), ("C", "m", "PR without block 5")]),
    ])


def p2_revert():
    title, table, held, total = predictions("Predicted results of the revert runs", "RV", {
        ("C", "D"): both(ver("loss"), rng(-3.4, -2.4)), ("D", "E"): ver("stable"),
        ("C", "g"): both(ver("loss", "open"), rng(-1.7, -0.9)), ("C", "b"): both(ver("no loss of the nightly size"), rng(-0.6, 0.2)),
        ("C", "n"): ver("stable"), ("C", "h"): ver("loss"), ("C", "f"): ver("loss"), ("C", "m"): ver("loss"),
        ("D", "h"): ver("stable"), ("D", "f"): ver("stable"), ("D", "m"): ver("stable")})
    _, dhead, drows = readme_table("Desk read of the revert builds")
    _, bhead, brows = readme_table("Revert builds: one code change taken out of the PR")
    if [r[0] for r in brows] != list(REVERT_ARMS):
        stop("the README table of the revert builds has other rows than the page expects")
    said("Build h: the transpose loop of before the PR writes the score rows 0 to 3 only")
    said("Build b: the comment of the PR at the buffer `P` says that a call for 4 heads must never see the rows of a call")
    said("How the result will be read")
    said("written 2026-12-03 04:30 UTC, before the runs")
    place_rows = []
    for arm in REVERT_ARMS:
        p = PL[arm]
        twin = REVERT_TWIN[arm]
        place_rows.append(["<b>%s</b>" % arm, MX_NAME[arm], "%s, %s, %s" % tuple(n(p["predicted"][k]) for k in ("sp", "s_pages", "dot_q")),
                           "%s, %s, %s" % tuple(n(p["measured"][k]) for k in ("sp", "s_pages", "dot_q")),
                           "%s (%s)" % (twin, MX_NAME[twin].replace(" (the reference)", ""))])
    runs = LOADS["RV"]["runs"]
    return "\n".join([
        '<h2 id="sec-g">G. Checks behind Finding %d: code changes taken out of the PR</h2>' % F_OUT,
        '<p>The task text of jhan describes this test: pick a block, revert it, one block at a time. The runs of section F went the other way, and no report said so plainly until jhan asked '
        '(2026-12-03 03:57 UTC). So these builds and runs were started without a new question %s.</p>' % R(REF_RECORD),
        '<h3>%sSix revert builds against the reference and against the PR build (passes 501 to 504)</h3>' % fx(F_OUT),
        chk([("Tried", "Six revert builds were made from the PR commit with patch files (section K). Five builds take one code change out of the PR, and build n takes out two (table below). "
                       "They ran with the reference (C), the PR build (D) and its second copy (E) in 4 passes of 9 runs: %d counted runs." % runs),
             ("Conditions", "Section A. Every build ran with the C library setting 3,968. A sampler run before the passes gave the place of each revert build. "
                            "The builds are for the AMD CPU only. By a read of the code, two of them would not compute correct results on a CPU with AMX. "
                            "Build h writes 4 of the 16 score rows that a model with 16 query heads per KV head needs. "
                            "In build b, a call for 4 heads could see the rows of a call for 16 heads in the one buffer. No run tested that."),
             ("Predicted", "%s. %s" % (esc(title), held_text(held, total))),
             ("Showed", "The PR without the gate line and without the second buffer has no loss: %s. Without the second buffer alone: %s. Without the gate line alone: %s. "
                        "Each of the blocks 3, 4 and 5 taken out alone leaves the loss of the PR: %s, %s and %s against the PR build. "
                        "Two pairs came out open, against their prediction: the PR build to its second copy (%s), and the PR build to the build without block 4 (%s). "
                        "By the rule they got 4 more passes (next check)."
              % (v("RV", "C", "n", True), v("RV", "C", "b", True), v("RV", "C", "g", True), v("RV", "D", "h", True), v("RV", "D", "f", True), v("RV", "D", "m", True),
                 v("RV", "D", "E", True), v("RV", "D", "f", True))),
             ("Files", "<code>analysis-revert.json</code>, run records <code>l2/G__&lt;letter&gt;__p501</code> to <code>p504</code> %s. Patches <code>patches/revert-*.patch</code> (tool <code>revert-patches.py</code>) %s. "
                       "Build records <code>build-&lt;letter&gt;.txt</code> %s." % (R(REF_RESULTS), R(REF_CODE), R(REF_BUILD)))]),
        '<p>The revert builds, as the README lists them:</p>',
        table_html([md_inline(h) for h in bhead], [[md_inline(c) for c in r] for r in brows], "pt"),
        '<p><b>How a result is read</b> (written before the runs):</p>',
        '<ul><li>A block carries the loss, or a part of it, when the PR without the block loses less than the PR. The pair from the PR build to the revert build then lies above 0 with its whole interval.</li>'
        '<li>A block carries nothing that the test can show when that pair is stable.</li>'
        '<li>The pair from the reference to the revert build says how much loss stays.</li></ul>',
        '<p>The prediction table of the README, with the result beside it. A range of a prediction is compared with the mean after rounding to 0.1 %.</p>',
        table,
        '<p>Every revert build against the reference:</p>',
        pairs_table("RV", [("C", "D", "PR 5022"), ("C", "g", "PR without the gate line"), ("C", "b", "PR without the second buffer"), ("C", "n", "PR without both"),
                           ("C", "h", "PR without block 3"), ("C", "f", "PR without block 4"), ("C", "m", "PR without block 5")]),
        '<p>Every revert build against the PR build, and the PR build against its second copy:</p>',
        pairs_table("RV", [("D", "g", "PR → PR without the gate line"), ("D", "b", "PR → PR without the second buffer"), ("D", "n", "PR → PR without both"),
                           ("D", "h", "PR → PR without block 3"), ("D", "f", "PR → PR without block 4"), ("D", "m", "PR → PR without block 5"),
                           ("D", "E", "PR 5022 → its second copy")]),
        '<p>Five more pairs of the same passes, against the second copy of the PR build. They were read after the results were seen, with no prediction. So they are no test:</p>',
        pairs_table("RC", [("C", "E", "reference → second copy of the PR build"), ("E", "D", "second copy → first copy of the PR build"),
                           ("E", "h", "second copy of the PR → PR without block 3"), ("E", "f", "second copy of the PR → PR without block 4"),
                           ("E", "m", "second copy of the PR → PR without block 5")]),
        second_look(),
        '<h3>%sThe two changes in both directions: four combinations, each built twice</h3>' % fx(F_BOTH, F_OUT),
        chk([("Tried", "Each combination of the two changes exists as two builds: one made by adding changes to the commit before the PR, and one made by taking changes out of the PR. "
                       "The two builds of a row differ in the blocks 2 (template code), 3, 4 and 5, which only the second one holds."),
             ("Showed", "The two builds of every row sit at one stack place, and they give the same result within the intervals (table). "
                        "The loss follows the combination of the two changes, and not the direction of the search."),
             ("Reading", "The effects of the two changes are not a plain sum. The gate line alone costs %s when it is added, and the PR gets %.0f %% of its loss back when the gate line is taken out. "
                         "The second buffer alone costs %s when it is added (%.0f %% of the loss), and the PR gets %.0f %% of its loss back when it is taken out. "
                         "Each change moves the stack data, and the result of a build is the result of its stack place (section H)."
              % (v("SE", "C", "S"), given_back("g"), v("S8", "C", "T"), share_of_pr(), given_back("b"))),
             ("Files", "<code>analysis-search.json</code>, <code>analysis-second.json</code>, <code>analysis-revert.json</code>, <code>places.json</code> %s." % R(REF_RESULTS))]),
        both_directions_table(),
        '<h3>%sDesk read and stack place of the revert builds</h3>' % fx(F_OUT),
        chk([("Tried", "The compiled revert builds were read without a run, before their runs: size of the thread-local block, stack frame and instructions of the attention function. "
                       "Then the rule of the place (section A) gave the predicted place of each build, and a sampler run measured it."),
             ("Showed", "Without the gate line, the attention function is the one of the commit before the PR, instruction for instruction (builds g and n: %s instructions). "
                        "Without the second buffer, the thread-local block has the size of the commit before the PR (builds b and n: %s bytes). "
                        "Block 3 taken out changes no instruction of the attention function. The code of block 3 lies in the compiled functions of the AMX kernel <code>qk_rowmajor_128x4</code> only, "
                        "and that kernel never runs on the AMD CPU. Its function for 4 heads has %s bytes with and without block 3. "
                        "Its function for 16 heads has %s bytes without block 3 and %s bytes with it (section I). "
                        "The source lines of the blocks 4 and 5 lie in the AMX page code, which never runs on the AMD CPU. "
                        "Block 5 taken out leaves the loop per key token equal to the loop of the PR build. Block 4 taken out does not: the loop has 208 against 207 instructions "
                        "(7 against 5 of them padding) and 24 against 25 accesses to a stack slot, and it starts 49 bytes later in the function. "
                        "Until 2026-12-03 07:28 UTC the record said that all changed instructions of both builds lie in the AMX branch. That was wrong for build f (section I, errors of mine). "
                        "All six measured places equal the predicted places."
              % (n(PL["g"]["instructions"]), n(PL["b"]["tls"]), n(kernel_bytes("h", "qk", 4)), n(kernel_bytes("h", "qk", 16)), n(kernel_bytes("D", "qk", 16)))),
             ("Files", "README, sections “Desk read of the revert builds” and “Predicted places of the revert arms” %s. Raw output of the comparison: <code>kernel-pair-&lt;pair&gt;.txt</code> %s. "
                       "<code>places.json</code>, sampler runs <code>l2/G__&lt;letter&gt;__p9401</code> to <code>p9406</code> %s. Sizes of the kernel functions: <code>summary.json</code> %s."
              % (R(REF_RECORD), R(REF_BUILD), R(REF_RESULTS), R(REF_ASM)))]),
        '<p>The desk read, as a copy from the record. There “TLS block” is the thread-local block, “kernel” is the attention function, and “arm” is a build with its setting.</p>',
        table_html([md_inline(h) for h in dhead], [[md_inline(c) for c in r] for r in drows], "num pt"),
        '<p>Places in bytes modulo 4,096: stack pointer, score array, query-vector copies.</p>',
        table_html(["Letter", "Build", "Predicted before the run", "Measured in the sampler run", "The same place as build"], place_rows, "num pt"),
        p2_gateoff(),
    ])


def p2_steps():
    _, head, rows = readme_table("State")
    first, last = rows[0][0][:16], rows[-1][0][:16]
    if not all(re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d", stamp) for stamp in (first, last)):
        stop("the first or the last State row of the README does not start with a time stamp")
    return "\n".join([
        '<h2 id="sec-o">O. Every step of the work with its clock time</h2>',
        '<p>The table is the section \u201cState\u201d of the README at the time of this version %s. A later step stands in the README only. '
        'The table uses the words of the record (section A) and the letters of section B. It is folded. Open it on the page to read the steps.</p>' % R(REF_RECORD),
        '<details><summary>%d steps, from %s UTC to %s UTC</summary>' % (len(rows), first, last),
        table_html([md_inline(h) for h in head], [[md_inline(c) for c in r] for r in rows], "pt wide"),
        '</details>',
    ])


def part2():
    said("2026-12-03 01:55")
    said("In the nightly builds (all models) the TLS block grows by %s bytes" % n(PL["y"]["tls"] - PL["x"]["tls"]), README_FLAT)
    if PL["D"]["tls"] - PL["C"]["tls"] != P_BYTES or PL["y"]["tls"] - PL["x"]["tls"] <= P_BYTES:
        stop("the growth of the thread-local blocks is not as the text of section B states")
    rest_first, rest_last = p2_rest()
    return "\n".join([
        '<section class="part2" id="part2">',
        '<h2 class="p2h">Part 2: the investigation record</h2>',
        '<p>This part is the record behind part 1. It is written for a reader who checks the findings against their sources. '
        'A label in front of a heading names the finding of part 1 that the check supports. '
        'The page generator reads every number from the files of the record %s. Section D names the file for every number of part 1. '
        'The paths are folders of the repository <code>intel-AMX</code> on the agent machine %s %s.</p>' % (R(REF_PAGE), R(REF_RECORD), R(REF_RESULTS)),
        '<p>This report covers the block search only. The fix work and the work on the cause inside the CPU are other reports.</p>',
        '<ol class="toc" type="A">'
        '<li><a href="#sec-a">The test, the decision rule and the stack place</a></li>'
        '<li><a href="#sec-b">The builds and the place of their stack data</a></li>'
        '<li><a href="#sec-c">All product code changes of PR 5022 in blocks, and the builds that hold them</a></li>'
        '<li><a href="#sec-d">Where every number of part 1 comes from</a></li>'
        '<li><a href="#sec-e">The checks in the order of their time</a></li>'
        '<li><a href="#sec-f">Checks behind Finding %d: code changes added</a></li>'
        '<li><a href="#sec-g">Checks behind Finding %d: code changes taken out</a></li>'
        '<li><a href="#sec-h">Checks behind Finding %d: the stack place</a></li>'
        '<li><a href="#sec-i">Other checks</a></li>'
        '<li><a href="#sec-j">Machine load during the runs</a></li>'
        '<li><a href="#sec-k">The code of the two changes, and the revert patches</a></li>'
        '<li><a href="#sec-l">Every pair as a figure</a></li>'
        '<li><a href="#sec-m">What this search cannot show</a></li>'
        '<li><a href="#sec-n">What waits for jhan</a></li>'
        '<li><a href="#sec-o">Every step of the work with its clock time</a></li></ol>' % (F_BOTH, F_OUT, F_PLACE),
        p2_test(),
        '<h2 id="sec-b">B. The builds and the place of their stack data</h2>',
        '<p>One row is one build with its C library setting. The files of the record name it by the letter. Sizes are bytes. Places are bytes modulo 4,096, measured in the sampler run of the row. '
        'In every row the measured stack pointer equals the prediction of the rule in section A %s. A build id that starts with <code>b35build</code> was built on the test machine delphi-3b35 in the earlier work, '
        'and one that starts with <code>swdbuild</code> on the build machine sw-dev-01 for this work %s. '
        'The build id <code>swdbuild.b-67a380d9</code> is the revert build b. It is not the build <code>b35build.b-67a380d9</code> of the letters D and E.</p>' % (R(REF_RESULTS), R(REF_BUILD)),
        p2_builds(),
        '<p>The thread-local block of the nightly builds (all models) grows by %s bytes from Nov 25 to Nov 26 (rows x and y). In our builds (2 models) it grows by %s bytes with the PR (rows C and D). '
        'In our builds the second buffer <code>P</code> gives these %s bytes. A nightly build has no full symbol table (the table that also holds the local names of a build), so its buffer <code>P</code> was not read. '
        'If the nightly build of Nov 26 holds the same second buffer, the cause of the other %s bytes is not known. The nightly range holds PR 5022 and other changes %s.</p>'
        % (n(PL["y"]["tls"] - PL["x"]["tls"]), n(PL["D"]["tls"] - PL["C"]["tls"]), n(P_BYTES), n(PL["y"]["tls"] - PL["x"]["tls"] - P_BYTES), R(REF_RECORD)),
        p2_blocks(),
        '<h2 id="sec-d">D. Where every number of part 1 comes from</h2>',
        '<p>All files are in the results folder %s unless the row names another place. A rate is the mean of the run rates of a build. '
        'A percent is the mean of the paired differences inside the passes, so it can differ in the last digit from the percent between two mean rates.</p>' % R(REF_RESULTS),
        p2_numbers(),
        '<h2 id="sec-e">E. The checks in the order of their time</h2>',
        '<p>Predictions were written into the README before the runs that they predict. Section O holds every step %s.</p>' % R(REF_RECORD),
        p2_timeline(),
        '<h2 id="sec-f">F. Checks behind Finding %d: code changes added to the commit before the PR</h2>' % F_BOTH,
        rest_first,
        p2_finding1(),
        rest_last,
        p2_revert(),
        p2_place(),
        p2_other(),
        p2_load(),
        p2_code(),
        '<h2 id="sec-l">L. Every pair as a figure</h2>',
        '<p>One row is one pair of builds over the same passes. The letters are those of section B. A pair with two limit lines is judged in both directions. '
        'The word at the right edge joins the verdict of the rule with the sign of the interval (list “Words used here”) %s. '
        '%d of the %d pairs of the test of 2026-12-04 are in Figure %d. It stands in section G, in front of this section. The table above that figure holds all %d.</p>'
        % (R(REF_RESULTS), len([g for g in FOREST if g["src"] == "GO"][0]["rows"]), len(GATE_PAIRS), 5 + len(FOREST_PARTS), len(GATE_PAIRS)),
        "\n".join(
            '<figure><div class="legend"><span><i class="k-dot k-blue"></i>mean paired difference</span><span><i class="k-bar"></i>97.5 %% interval</span>'
            '<span><i class="k-lim"></i>limit of the verdict: 0.85 %%</span><span><i class="k-ring k-ringb"></i>extra run, not asked for</span></div>'
            '<div class="scroll">%s</div><figcaption><b>Figure %d.</b> %s</figcaption></figure>' % (forest_svg(sources), 5 + k, text)
            for k, (sources, text) in enumerate(FOREST_PARTS)),
        p2_limits(),
        p2_steps(),
        '<h2>References</h2>',
        '<ul class="refs">',
        '<li>[Ref%d] The record of this work: intel-AMX/exec/pr5022-bisect-20261202/README.md (plan, predictions before each run, every step with its time).</li>' % REF_RECORD,
        '<li>[Ref%d] Results: intel-AMX/exec/results/pr5022-bisect-20261202/andoria-07 (analysis-*.json, places.json, sampler-other-samples.json, load-*.json, engine-split.txt, l2-chain.log, queue-counted.log, one record and one log per run under l2/). Beside that folder, a copy of the page version of 2026-12-03 04:19 UTC: intel-AMX/exec/results/pr5022-bisect-20261202/page/live-1796271548-ef72.html.</li>' % REF_RESULTS,
        '<li>[Ref%d] Code of the two changes: intel-AMX/exec/pr5022-bisect-20261202/code (written by code-excerpts.py and block-map.py from the tron commits 1a7e0b637e and 67a380d9c0) and intel-AMX/exec/pr5022-bisect-20261202/patches (the two patch files of the test builds, and the revert patches written by revert-patches.py).</li>' % REF_CODE,
        '<li>[Ref%d] tron pull request 5022: https://github.com/positron-ai/tron/pull/5022, merge commit 67a380d9c0.</li>' % REF_PR,
        '<li>[Ref%d] Stack position test of 2026-11-28 on andoria-07: intel-AMX/exec/results/amd-regress-20261127/andoria-07/l2/logs/tls-test-G.txt.</li>' % REF_TLS,
        '<li>[Ref%d] Probe build tests of 2026-11-28 and 2026-11-29 on the AMD machine andoria-11 (rows S3a to S3c): intel-AMX/exec/amd-fix-20261128/README.md.</li>' % REF_PROBE,
        '<li>[Ref%d] Decision rule: analyze.py in the record folder. Text of the rule: intel-AMX/muse-glimmer/status/debug-amd-regression.md, section 4.7.</li>' % REF_RULE,
        '<li>[Ref%d] Build records and desk comparison: intel-AMX/exec/results/pr5022-bisect-20261202/build (build-s.txt, build-t.txt, build-u.txt, text-compare.txt, and one record build-&lt;letter&gt;.txt per revert build).</li>' % REF_BUILD,
        '<li>[Ref%d] Machine facts of the AMD test machines: intel-AMX/exec/amd-regress-20261127/README.md.</li>' % REF_MACHINE,
        '<li>[Ref%d] Generator and print check of this page: intel-AMX/muse-glimmer/pr5022-bisect/gen_page.py and print_check.py.</li>' % REF_PAGE,
        '<li>[Ref%d] Check of the compiled builds of 2026-12-03: the evidence folder intel-AMX/exec/results/pr5022-bisect-20261202/asm-check-20261203 '
        '(summary.json and summary.md with the facts of the %d builds, workflow-result.json with the results of the checks, one folder per check and per verifier, '
        'and the folder page-before with the page version before this one), and the tool intel-AMX/exec/pr5022-bisect-20261202/asm-check.py that measures the facts again.</li>' % (REF_ASM, len(ASM_ARMS)),
        '<li>[Ref%d] Test of jhan of 2026-12-04: the evidence folder intel-AMX/exec/results/pr5022-bisect-20261202/gate-off-20261204 '
        '(desk/desk-facts.json and desk/desk-read.md with the desk read of the builds o, l, g, n, C and D, verify-desk with the second measurement, source/source-reading.md with the read of the tron source and of the CMake files of tron, '
        'design-review, readout-601-604.txt, engine-split-601-604.txt, rounds-601-604.txt, load-summary-601-604.txt, collision-check-601-604.txt, hygiene-after-601-604.txt, '
        'verify-results and verify-integrity with the checks of the results after the runs, apply-round1 with the counts of the two sampler runs '
        'and the entry and exit code of the attention function, '
        'and the folder page-before with the page version before this one), and the two patches intel-AMX/exec/pr5022-bisect-20261202/patches/gate-return-false.patch and '
        'intel-AMX/exec/pr5022-bisect-20261202/patches/no-16-head-instantiations.patch. '
        'The comment on the macros gc_sections() and lto() stands in the tron file src/CMakeLists.txt, lines 170 to 172.</li>' % REF_GATE,

        '</ul>',
        '</section>',
    ])


def build(now):
    body = prune_refs(part1(now) + "\n" + part2())
    only = '<style>#part1,.hdr{display:none}.part2{margin-top:0}</style>' if os.environ.get("BISECT_ONLY") == "part2" else ""
    if STAND_IN:   # a layout test: the mark takes no room in the layout
        only += ('<style>body::before{content:"LAYOUT TEST WITH STAND-IN NUMBERS. NOT A RESULT.";position:fixed;top:2px;left:8px;'
                 'font:700 9px sans-serif;color:#b00020;z-index:9}</style>')
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PR 5022 Block Search</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&amp;family=Space+Grotesk:wght@500;600&amp;family=JetBrains+Mono:wght@400;600&amp;display=swap">
<style>%s</style>%s
</head>
<body>
<div class="sheet">
<h1 class="hdr">PR 5022 block search on the AMD CPU <span class="h1n">Part 1: the answer · Part 2: the record · <a href="#sec-g-gate">New test: section G</a></span></h1>
%s
</div>
</body>
</html>
""" % (CSS, only, body)


def main():
    checks()
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M")
    write(build(now))


if __name__ == "__main__":
    main()

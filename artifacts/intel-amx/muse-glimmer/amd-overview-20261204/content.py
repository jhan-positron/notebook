#!/usr/bin/env python3
"""amd-overview-20261204: the hand-written texts of the result page (build_page.py reads this module).

Every number in these texts comes from a record that the reference list names. DRAFT marks a text that waits for
the results of the run window.
"""
import html

esc = html.escape

TITLE = "Muse Glimmer AMD slowdown: sorted results and the fix"
META = "Report of 2026-12-05 on the prompt of 2026-12-04, session muse-glimmer-9d. All times are UTC."
PROMPT = """As of the Muse Glimmer regression at AMD, we worked multiple sessions, please
- sort through test reports and test results from peer and previous sessions
- is the prefetching in C code still the best fix? If so, prepare PR
    - andoira-b1a3 is good to use until CI window
    - another our session is using delphi-3b35, you can coordinate with it when you need Intel testing"""

SHORT = "<p>DRAFT</p>"

WORDS = [
    ("tron, rinzler, runtron", "tron is the inference program under test. rinzler is its production server. One rinzler process with its own FPGA cards is called an engine. runtron is the command-line tool of tron."),
    ("Muse Glimmer 30B, llama-3.1-8b", "The two models of this work. Muse Glimmer 30B has 16 query heads per KV head (kv_mul 16). llama-3.1-8b has 4."),
    ("AMX, AVX", "CPU instruction sets. The Intel CPU of our tests has AMX, and the AMD CPU does not. \"AMX off\" is a run with <code>TRON_AMX_DISABLE=1</code>: the Intel CPU then runs the code path that the AMD CPU runs."),
    ("bf16", "A 16-bit floating point format."),
    ("KV page, K row, V row", "A KV page is a block of 64 stored tokens. The K row and the V row of a token are its key vector and its value vector for one KV head: 128 bf16 values, 256 bytes, 4 cache lines."),
    ("kv_block", "The memory of one KV head for one KV page: 64 K rows (16,384 bytes), then the V data of the same size."),
    ("attention kernel", "The compiled function <code>apply_page_range</code> of one model shape. The source function <code>apply_page_tok</code> with the dot-product loop is compiled into it."),
    ("dot-product loop", "The loop of the kernel that multiplies each K row with the query."),
    ("softmax step", "The step after the dot-product loop. It writes its results into the score array, in place, and then reads the V data."),
    ("score array (<code>s_pages</code>)", "An array of float values on the stack of a worker thread: 4,096 bytes for Muse Glimmer 30B, 1,024 bytes for llama-3.1-8b."),
    ("place", "The byte inside its 4,096-byte memory page at which <code>s_pages</code> starts. \"Byte 512\" means: the array starts 512 bytes behind the start of a memory page."),
    ("slow place, fast place", "The two places of a comparison. Muse Glimmer 30B: byte 512 (slow) and byte 2,304 (fast). llama-3.1-8b: byte 1,280 (slow) and byte 3,072 (fast)."),
    ("thread-local block", "The memory of the thread-local variables of a program. The C library puts it at the top of every thread stack, so its size moves the stack frames, and with them <code>s_pages</code>."),
    ("setting", "The environment text <code>GLIBC_TUNABLES=glibc.rtld.optional_static_tls=&lt;bytes&gt;</code>. The default is 512. A larger value moves the stacks of all threads down by (setting - 512) bytes. The tests use it to choose the place without a change of the build."),
    ("prefetch request", "An instruction (<code>prefetcht0</code>) that asks the CPU to load a cache line before the program reads it."),
    ("nightly package", "The tron package with all models that the nightly test installs. Package x: 2026-11-25, the last one before PR 5022. Package y: 2026-11-26, the first one with PR 5022."),
    ("base build, fix build", "Our rinzler builds with 2 models. Base build: tron main <code>cef015a563</code> of 2026-12-04. Fix build: the same commit plus the prefetch request."),
    ("PR 5022, PR 5666", "PR 5022 turned the AMX attention code on for Muse Glimmer 30B (merged 2026-11-25). PR 5666 is the open draft that gives two stack arrays of the Muse Glimmer kernel a fixed place."),
    ("layer time", "The mean time of one software-attention layer in microseconds (us), from tron's attention timers (<code>TRON_ATTN_STATS=1</code>)."),
    ("decode rate", "Generated tokens per second per user, measured in the capture interval of the nightly test (generated tokens 896 to 1,024)."),
    ("pilot run, counted run", "A pilot run is 1 round with the attention timers on. It gives the layer time. A counted run is 4 rounds without timers. It gives the decode rate as the nightly test reads it."),
    ("block pass", "Every kind of run once, in an order drawn at random from a fixed seed. A comparison pairs two runs of the same block pass."),
    ("interval, limit", "The interval is the 97.5 % interval of the mean of the paired differences: mean plus and minus 2.09 times the standard deviation for 4 pairs, 1.00 times for 8 pairs. The limit is the size that counts, fixed before the runs: half of the nightly loss."),
    ("same, differs, open", "The verdict words of the rule. \"same\": the whole interval is inside the limit. \"differs\": the whole interval is outside the limit. \"open\": every other case."),
    ("exploring", "A test without a pass or fail limit. Its result is an observation, not a proof."),
    ("andoria-b1a3, andoria-07, andoria-11", "AMD machines (2 x AMD EPYC 9654). andoria-b1a3 is the machine of the nightly tests."),
    ("delphi-3b35, delphi-3bda", "Intel machines (Intel Xeon 6962P). delphi-3bda is the machine of the nightly tests. Our Intel runs use delphi-3b35."),
    ("Talos", "The service that holds the results of every nightly session."),
]

from content_item1 import ITEM1, ITEM1_INTRO, NIGHTLY_CAPTION, LANES_CAPTION, LANE_NAME, LANE_FIND, fronts_html, source_refs  # noqa: E402,F401
TONIGHT_ID = "kprefetch-pr"

ITEM2 = "is the prefetching in C code still the best fix? If so, prepare PR"
import content_item2 as I2  # noqa: E402
_T = I2.load("tonight.json")
_X = I2.load("explore-readout.json")
_V = I2.load("vform-readout.json")
SHORT = I2.short_html(_T)
ITEM2_ANSWER = I2.item2_answer(_T)
CODE = "<p>DRAFT</p>"          # build_page.py renders data/final.diff between CODE_INTRO and CODE_AFTER
CODE_INTRO = I2.CODE_INTRO
CODE_AFTER = I2.CODE_AFTER
CANDIDATES_INTRO = I2.CANDIDATES_INTRO
VERDICT_B = I2.verdict_b(_T)
# From load-summary.py at the end of the run window (file load-summary.txt, last line).
LOAD_LINES = ("Before and after every run of the 5 measured queues (133 run records, 266 load samples), all CPUs of the machine were 0.00 to 0.09 % busy. "
              "The largest process of another account used 23.0 % of one CPU (tailscaled, a network service of root). No account was logged in in any sample.")
TONIGHT_INTRO = I2.tonight_intro(LOAD_LINES)
TONIGHT_AFTER = I2.tonight_after(_T, I2.STATE["counted_second_look"])
REST = ""
REFS = I2.REFS


def rest_html(table):
    return I2.rest_html(_T, table)


CELL_NAME = {"G": "Muse Glimmer 30B (2 engines of 4 cards, 8 users, prompt 1024)",
             "L": "llama-3.1-8b (4 engines of 2 cards, 32 users, prompt 4096)"}
COUNTED_NOTE = {"G": "4 rounds, no timers"}
PLACES = {"G": {"slow": "byte 512 of its page", "fast": "byte 2,304"},
          "L": {"slow": "byte 1,280 of its page", "fast": "byte 3,072", "night": "byte 704"}}
PACKAGE = {"x": "2026-11-25, the last one before PR 5022", "y": "2026-11-26, the first one with PR 5022"}


def side_mean(g, kinds, passes):
    """Mean of one side of a comparison: per block pass the mean over its kinds of run, then the mean over the block passes."""
    rows = []
    for p in passes:
        vals = [g["kinds"][k]["values"][g["kinds"][k]["passes"].index(p)] for k in kinds]
        rows.append(sum(vals) / len(vals))
    return sum(rows) / len(rows)


def dumbbell_caption(g, cmp_):
    c3, c4 = cmp_.get(3), cmp_.get(4)
    unit = g["unit"]
    parts = []
    if c3 and c3.get("pairs"):
        parts.append("At the slow place the fix build against the base build: <b>%+.2f %s</b> (%s)." % (c3["mean"], unit, esc(c3["plain"])))
        if len(c3["a"]) > 1:
            value_unit = "tokens/s per user" if g["measure"] == "counted" else "us per layer"
            parts.append("This comparison uses both copies of each build (means %.2f and %.2f %s), and the dots show the first copy of each build." % (
                side_mean(g, c3["a"], c3["passes"]), side_mean(g, c3["b"], c3["passes"]), value_unit))
    if c4 and c4.get("pairs"):
        parts.append("At the fast place: <b>%+.2f %s</b> (%s)." % (c4["mean"], unit, esc(c4["plain"])))
    c7 = cmp_.get(7)
    if c7 and c7.get("pairs"):
        parts.append("At the place of the nightly package: <b>%+.2f %s</b> (%s)." % (c7["mean"], unit, esc(c7["plain"])))
    return " ".join(parts)

# Exploring builds (other forms of the request).
EXPLORE_INTRO = I2.EXPLORE_INTRO
EXPLORE_AFTER = I2.explore_after(_X)


def vform_html(table):
    return I2.vform_html(_V, table)
EXPLORE_ORDER = ["b@slow", "q@slow", "f@slow", "t@slow", "p@slow", "s@slow"]
EXPLORE_NAME = {"b@slow": ("No request", "the base build"),
                "q@slow": ("K row 4 rows ahead", "exploring build q"),
                "f@slow": ("K row 8 rows ahead (the PR)", "the fix build"),
                "t@slow": ("K row 16 rows ahead", "exploring build t"),
                "p@slow": ("8 rows ahead, plus rows 1 to 7 at the start of a visit", "exploring build p"),
                "s@slow": ("8 rows ahead, plus the V data of the page", "exploring build s")}
EXPLORE_TITLE = {"kq4": "Muse Glimmer 30B: what is left of the loss at the slow place, by form of the request"}
EXPLORE_CAPTION = {"kq4": I2.explore_caption(_X)}


# ---------------------------------------------------------------------------------------------------------------
# Prompt item 2: the candidates. The evidence lists come from data/fronts.json (key candidate_fixes). The judgment
# columns are written here by hand.
CANDIDATE_ORDER = ["B", "A", "F", "E", "C", "D", "H", "G"]
CANDIDATE_JUDGMENT = {
    # letter: (short name, acts at every place?, both models?, verdict text)
    "B": ("Prefetch request for the K rows (this PR)", "yes", "yes", None),   # the verdict text is built from tonight's numbers
    "A": ("Fixed place for two arrays of the Muse Glimmer kernel (draft PR 5666)", "it sets one place", "Muse Glimmer only",
          "Not general. It removes the whole loss of Muse Glimmer at one place. No rule gives that place for another model, and byte 2,304 is among the slowest places of llama-3.1-8b."),
    "F": ("Fixed place for the kernels of both models", "it sets one place", "yes",
          "Not chosen. On the Intel CPU it left llama-3.1-8b open at -0.59 % after 8 passes."),
    "E": ("Move the stacks with the C library setting", "it sets one place per build", "one setting for all models",
          "A test tool, not a fix. The right value changes with the size of the thread-local block of every package."),
    "C": ("Take out the two size changes of PR 5022", "no", "-",
          "Not a fix. The changes act only by moving the stack data, and any later change of a size moves it again. One of the two is the line that gives the Intel CPU its gain."),
    "D": ("'return false' in the gate function", "no", "-", "Not a fix. The build still loses 1.07 % to 1.40 %."),
    "H": ("An own array for the softmax step", "no", "-", "Not a fix. The effect follows that array to its new place."),
    "G": ("Kernel without a page-aligned frame", "no", "-", "Not followed. One open comparison and a noisy repeat."),
}


def candidates_html(fronts, table, ref, verdict_b):
    """Table of the candidate fixes, and a folded list of the evidence for and against each."""
    by = {c["name"][0]: c for c in fronts["candidate_fixes"]}
    rows, folds = [], []
    for letter in CANDIDATE_ORDER:
        c = by[letter]
        name, every, models, verdict = CANDIDATE_JUDGMENT[letter]
        rows.append(["<b>%s</b>" % esc(name), esc(c["what"]), esc(every), esc(models), verdict if verdict is not None else verdict_b])
        ev = ""
        for key, title in (("evidence_for", "For"), ("evidence_against", "Against")):
            if c[key]:
                ev += "<h4>%s</h4><ul>%s</ul>" % (title, "".join("<li>%s %s</li>" % (esc(e["text"]), ref(e["source"])) for e in c[key]))
        folds.append("<details><summary>%s: evidence in the records (%d for, %d against)</summary>%s<p><b>State in the records.</b> %s</p></details>" % (
            esc(name), len(c["evidence_for"]), len(c["evidence_against"]), ev, esc(c["state"])))
    head = ['<span style="display:inline-block;min-width:170px">Candidate</span>', '<span style="display:inline-block;min-width:240px">What it does</span>',
            "Acts at every place?", "Both models?", '<span style="display:inline-block;min-width:260px">Judgment</span>']
    return table(head, rows) + "\n".join(folds)

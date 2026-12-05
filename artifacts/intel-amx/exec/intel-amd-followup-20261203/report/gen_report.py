#!/usr/bin/env python3
"""intel-amd-followup-20261203/report: write the report page of jhan's five-item prompt of 2026-12-03 (one HTML file
with a light theme, in the two-part layout of an investigation report).

Words: tron = the inference program under test. Read-out = the stored output of one read-out script (JSON or text).
kvhello = the test program of item 5. Scan = one run of kvhello over 64 settings of the array offsets.
Part 1 = the answer on two letter pages. Part 2 = the record of every check.

Rules of this generator:
- Every number of a chart, a table or a sentence is read from a stored read-out or a record file. The file
  report-inputs.json in the results folder names every file. No measured number is typed here or in report_text.py.
- A read-out that does not exist yet gives "no read-out yet" in its chart and table, and "pending" in its sentence.
- A later run picks up new read-outs without a code change: every kvhello scan file that matches the pattern of
  the inputs file goes into the scan table of part 2, and the read-out of the Intel queue fills Figure 1.
- The prose is in report_text.py beside this file. A text names a number as {name}. A name that no reader declared
  stops the generator.
- Nothing is imported from exec/intel-amd-diff-20261202. The helpers esc, text, hit, svg, table, the CSS, the
  tooltip script and chart_intervals are copies of that folder's gen_report.py and report_investigation.py.

Series colors: slot 1 (blue) of the reference palette of the chart rules for the Intel CPU, slot 2 (orange) for the
AMD CPU, slot 3 (aqua) for the AMD CPU with a prefetch request in the test program (checked with
validate_palette.py, light mode: all checks pass, and the contrast warning of orange and aqua asks for the visible
labels and the tables that every figure has).

Usage: gen_report.py [output file]
Also written: report-part1-numbers.tsv in the results folder (every number of part 1 with its source).
Check of the print layout: python3 -B exec/intel-amd-diff-20261202/print_check.py <page>
"""
import glob
import hashlib
import html
import importlib.util
import json
import math
import os
import decimal
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TASK = os.path.dirname(HERE)
EXEC = os.path.dirname(TASK)
RES = os.path.join(EXEC, "results", "intel-amd-followup-20261203")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RES, "intel-amd-followup-report.html")
# REPORT_INPUTS names another inputs file. It is for layout trials with stand-in data, never for the page itself.
INPUTS = os.environ.get("REPORT_INPUTS") or os.path.join(RES, "report-inputs.json")
NUMBERS_OUT = os.path.join(os.path.dirname(OUT), "report-part1-numbers.tsv")
BLUE, ORANGE, AQUA, INK, MUTED, RULE, BAND = "#257de0", "#f47230", "#1baf7a", "#1b1f24", "#5b6570", "#dfe4ea", "#eef2f6"
GRAY = "#8a929c"
COLOR = {"intel": BLUE, "amd": ORANGE, "req": AQUA, "ref": GRAY}
CPU = {"intel": "Intel CPU", "amd": "AMD CPU", "req": "AMD CPU with the prefetch request", "ref": "AMD CPU, the long program kvhello"}
W, W1 = 880, 720     # width of a figure of part 2, and of part 1 (the text width of a letter page with 0.5 inch margins)
PENDING = "pending"
NO_READOUT = "no read-out yet"
WARNINGS = []        # texts that newer data may have made wrong; shown on the console and at the top of part 2


# ---- small helpers (esc, text, hit, svg, table: copies of the earlier generator) ----------------------------------
def esc(t):
    return html.escape(str(t), quote=True)


def text(x, y, s, size=11, anchor="start", fill=INK, weight=400):
    return '<text x="%.1f" y="%.1f" font-size="%.1f" text-anchor="%s" fill="%s" font-weight="%d">%s</text>' % (
        x, y, size, anchor, fill, weight, esc(s))


def hit(x, y, w, h, tip):
    return '<rect class="hit" x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#ffffff" fill-opacity="0" data-tip="%s"/>' % (
        x, y, w, h, esc(tip))


def svg(h, body, aria, width=W):
    return '<div class="scroll"><svg viewBox="0 0 %d %d" role="img" aria-label="%s">%s</svg></div>' % (width, h, esc(aria), "".join(body))


def table(head, rows, num_from=1):
    th = "".join('<th%s>%s</th>' % (' class="num"' if i >= num_from else "", esc(c)) for i, c in enumerate(head))
    tr = "".join("<tr>%s</tr>" % "".join('<td%s>%s</td>' % (' class="num"' if i >= num_from else "", c) for i, c in enumerate(r)) for r in rows)
    return '<div class="scroll"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (th, tr)


def figure(chart, take, caption, legend=None, inline=False):
    """A chart with its one-line takeaway and its caption. inline = True puts the caption behind the takeaway in one
    paragraph (part 1, where every line counts)."""
    lg = ""
    if legend:
        lg = '<div class="legend">%s</div>' % "".join('<span style="--c:%s">%s</span>' % (COLOR[m], esc(t)) for m, t in legend)
    if inline:
        return '<figure>%s%s<figcaption><span class="take">%s</span> %s</figcaption></figure>' % (lg, chart, take, caption)
    return '<figure>%s%s<p class="take">%s</p><figcaption>%s</figcaption></figure>' % (lg, chart, take, caption)


def show_path(p):
    """A path as the page prints it: relative to the results folder of this task, to exec/, or to the home folder."""
    for base, pre in ((RES + os.sep, ""), (EXEC + os.sep, "exec/"), (os.path.expanduser("~") + os.sep, "~/")):
        if p.startswith(base):
            return pre + p[len(base):]
    return p


def f_int(v):
    return "{:,}".format(int(round(v)))


def f_num(v, d=1):
    return "{:,.{d}f}".format(v, d=d)


def f_pct(v, d=2):
    return "%+.*f %%" % (d, v)


def f_share(v, d=2):
    return "%.*f %%" % (d, v)


def f_rng(lo, hi, d=2, unit=" %"):
    return "%+.*f to %+.*f%s" % (d, lo, d, hi, unit)


def f_ival(q, d=2, unit=" %"):
    """Mean and interval of a quantity dict {mean, lo, hi}."""
    return "%+.*f%s (%+.*f to %+.*f%s)" % (d, q["mean"], unit, d, q["lo"], d, q["hi"], unit)


def ranges(offs, step=64):
    """[0, 64, 128, 512] -> '0 to 128, 512' (runs of neighbouring settings)."""
    offs = sorted(set(offs))
    if not offs:
        return "none"
    out, a, b = [], offs[0], offs[0]
    for o in offs[1:]:
        if o == b + step:
            b = o
            continue
        out.append((a, b))
        a = b = o
    out.append((a, b))
    return ", ".join(f_int(x) if x == y else "%s to %s" % (f_int(x), f_int(y)) for x, y in out)


def warn(msg):
    if msg not in WARNINGS:
        WARNINGS.append(msg)


# ---- the inputs file ---------------------------------------------------------------------------------------------
class Inputs:
    """report-inputs.json: {"readouts": {key: {"file": path} or {"glob": pattern}}}. A path is relative to the results
    folder of this task. A missing file gives None, and the page shows its slot as pending."""

    def __init__(self, path):
        self.spec = json.load(open(path))["readouts"]
        self.cache = {}

    def _abs(self, rel):
        return os.path.normpath(os.path.join(RES, os.path.expanduser(rel)))

    def path(self, key):
        p = self._abs(self.spec[key]["file"])
        return p if os.path.exists(p) else None

    def files(self, key):
        return sorted(glob.glob(self._abs(self.spec[key]["glob"])))

    def json(self, key):
        if key not in self.cache:
            p = self.path(key)
            self.cache[key] = json.load(open(p)) if p else None
        return self.cache[key]

    def text(self, key):
        if key not in self.cache:
            p = self.path(key)
            self.cache[key] = open(p, encoding="utf-8", errors="replace").read() if p else None
        return self.cache[key]

    def name(self, key):
        e = self.spec[key]
        return show_path(self._abs(e.get("file") or e.get("glob")))

    def state(self, key):
        e = self.spec[key]
        if "glob" in e:
            return "%d files" % len(self.files(key))
        return "there" if self.path(key) else "not there yet"


# Keys of numbers that are counts of the page itself and have no read-out file: what the source tables print for them.
PAGE_KEYS = {"page9": "this page (part 2, section 9)"}


class Numbers(dict):
    """name -> text of a number, with the read-out key and the field that it comes from."""

    def __init__(self):
        super().__init__()
        self.how = {}

    def put(self, name, value, key, how):
        assert name not in self, "number %s is declared twice" % name
        self[name] = PENDING if value is None else value
        self.how[name] = (key, how)


class Use(dict):
    """format_map helper: gives the text of a number and notes that the text used it."""

    def __init__(self, n, sink):
        super().__init__()
        self.n, self.sink = n, sink

    def __missing__(self, k):
        if k not in self.n:
            raise KeyError("a text uses {%s}, and no reader declared a number of that name" % k)
        if k not in self.sink:
            self.sink.append(k)
        return self.n[k]


def fill(s, n, sink):
    return s.format_map(Use(n, sink))


# ---- readers -------------------------------------------------------------------------------------------------------
def read_record(I):
    """The state rows of the record README.md: [(time, what, detail)]."""
    md = I.text("record") or ""
    rows = []
    for line in md.split("\n"):
        m = re.match(r"^\| (\d{4}-\d\d-\d\d [^|]*?) \| (.*?) \| (.*) \|\s*$", line)
        if m:
            rows.append((m.group(1).strip(), m.group(2).strip(), m.group(3).strip()))
    return md, rows


def row_time(rows, phrase):
    for when, what, _ in rows:
        if phrase in what:
            return when
    return None


def record_corrections(rows):
    """The state rows of the record whose title starts with CORRECTIONS: [(time, title, [(number, text)])]. The cell
    holds the points as "(1) text (2) text". The texts are kept word for word."""
    out = []
    for when, what, detail in rows:
        if not what.strip().startswith("CORRECTIONS"):
            continue
        items = []
        parts = re.split(r"(?:^|\s)\((\d+)\)\s+", detail)
        for i in range(1, len(parts) - 1, 2):
            n, text = int(parts[i]), parts[i + 1].strip()
            if n == len(items) + 1:
                items.append((n, text))
            elif items:
                items[-1] = (items[-1][0], "%s (%d) %s" % (items[-1][1], n, text))
        out.append((when, what, items))
    return out


def md_inline(s):
    """Escapes a text of the record and turns `code` and **bold** into HTML."""
    s = esc(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)


def prompt_blocks(md):
    """jhan's prompt from the record, as blocks: (kind, depth, text). kind = p (a paragraph), q (a quoted passage of
    the old page), li (a list item, depth 0 or 1)."""
    head = re.search(r"^## (jhan's prompt[^\n]*)", md, re.M)
    body = re.search(r"^## jhan's prompt[^\n]*\n(.*?)(?=^## )", md, re.S | re.M)
    if not head or not body:
        raise SystemExit("the record has no section \"jhan's prompt\": the page cannot quote it")
    lines = [re.sub(r"^> ?", "", ln) for ln in body.group(1).strip("\n").split("\n")]
    blocks, i = [], 0
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1
        elif ln.strip().startswith("```"):
            j, buf = i + 1, []
            while j < len(lines) and not lines[j].strip().startswith("```"):
                buf.append(lines[j].strip())
                j += 1
            blocks.append(("q", 0, " ".join(buf).strip()))
            i = j + 1
        elif re.match(r"^\s*- ", ln):
            m = re.match(r"^(\s*)- (.*)$", ln)
            blocks.append(("li", min(1, len(m.group(1)) // 4), m.group(2).strip()))
            i += 1
        elif re.match(r"^`[^`]*`$", ln.strip()):
            blocks.append(("q", 0, ln.strip()[1:-1]))
            i += 1
        else:
            blocks.append(("p", 0, ln.strip()))
            i += 1
    return head.group(1), blocks


def prompt_items(blocks, marks):
    """Cuts the blocks into the items of the prompt. marks = [(name, start of the first block of the item)]."""
    starts = []
    for name, mark in marks:
        idx = next((i for i, b in enumerate(blocks) if b[2].startswith(mark)), None)
        if idx is None:
            raise SystemExit("the prompt in the record has no block that starts with %r: the items cannot be cut" % mark)
        starts.append((idx, name))
    starts.sort()
    out = {}
    for k, (idx, name) in enumerate(starts):
        end = starts[k + 1][0] if k + 1 < len(starts) else len(blocks)
        out[name] = blocks[idx:end]
    return out


def shorten(s, keep):
    """Keeps the parts of s that the pairs (start words, end words) name, joined by [...]. Returns s when a mark is
    not found, so a changed prompt is quoted whole."""
    parts = []
    for a, b in keep:
        i = s.find(a)
        j = s.find(b, i) if i >= 0 else -1
        if i < 0 or j < 0:
            return s
        parts.append(s[i:j + len(b)])
    out = " […] ".join(parts)
    return out if s.endswith(parts[-1]) else out + " […]"


def prompt_html(title, blocks):
    """The whole prompt as a quote block."""
    out, depth = ['<blockquote class="prompt"><div class="pt">%s</div>' % esc(title[0].upper() + title[1:])], -1
    for kind, d, s in blocks:
        if kind != "li":
            out.append("</ul>" * (depth + 1))
            depth = -1
            out.append('<p%s>%s</p>' % (' class="q"' if kind == "q" else "", md_inline(s)))
            continue
        while depth < d:
            out.append("<ul>")
            depth += 1
        while depth > d:
            out.append("</ul>")
            depth -= 1
        out.append("<li>%s</li>" % md_inline(s))
    out.append("</ul>" * (depth + 1))
    out.append("</blockquote>")
    return "".join(out)


def ask_html(label, blocks, keep=None):
    """One item of the prompt as the subtitle of its section: running text, word for word. A quoted passage of the
    old page may be shortened by [...] (keep)."""
    out = ['<blockquote class="ask"><span class="pt">%s</span> ' % esc(label)]
    for kind, d, s in blocks:
        if kind == "q":
            out.append('<span class="q">“%s”</span> ' % md_inline(shorten(s, keep) if keep else s))
        elif kind == "li":
            out.append('<span class="li">%s %s</span> ' % ("–" if d == 0 else "◦", md_inline(s)))
        else:
            out.append("%s " % md_inline(s))
    out.append("</blockquote>")
    return "".join(out)


def read_fq(I):
    """The read-out of the queue on the Intel machine: (data or None, state, file). state = complete, interim, none.
    The final file wins. Without it the newest interim file is read, and no verdict word is shown."""
    p = I.path("fq")
    if p:
        d = json.load(open(p))
        return d, ("complete" if d.get("complete") else "interim"), p
    files = I.files("fq_interim")
    if files:
        return json.load(open(files[-1])), "interim", files[-1]
    return None, "none", None


def read_fq_spec(I):
    t = I.text("fq_spec")
    runs = []
    for line in (t or "").split("\n"):
        if not line.strip() or line.startswith("#"):
            continue
        f = line.split("|")
        runs.append({"name": "%s__%s__p%s" % (f[1], f[2], f[0]), "cell": f[1], "arm": f[2], "amx_off": "TRON_AMX_DISABLE=1" in f[4]})
    return runs


def krow_stats(side):
    """K-row loads of one stored tron capture: counts by cache level and TLB level (keys 'LVL | TLB')."""
    k = side["k"]
    n = sum(e["n"] for e in k.values())
    lvl = lambda key: key.split("|")[0].strip()
    tlb = lambda key: key.split("|")[1].strip()
    out = {"n": n,
           "miss": sum(e["n"] for key, e in k.items() if lvl(key) != "L1 hit"),
           "l2tlb": sum(e["n"] for key, e in k.items() if tlb(key) == "L2 hit"),
           "walks": sum(e["n"] for key, e in k.items() if tlb(key) == "L2 miss"),
           "wait": sum(e.get("weight_sum", 0.0) for e in k.values()) / n}
    for name in ("L1 hit", "L2 hit", "L3 hit", "RAM hit"):
        out[name] = sum(e["n"] for key, e in k.items() if lvl(key) == name)
    return out


def read_page_shift(I):
    """The scan of the root-cause work with the score array moved by whole pages. From the result text: the layer
    period in ticks. From the state row of the record: the layer time in us."""
    out = {}
    t = I.text("page_shift")
    if t:
        m = re.search(r"([\d,]+) ticks = 1 us", t)
        out["ticks_per_us"] = float(m.group(1).replace(",", "")) if m else None
        out["rows"] = []
        for line in t.split("\n"):
            m = re.match(r"^\s*(\d+) \|\s+(\d+)\s+(\d+)\s+([+-]\d+) \|\s+(\d+)\s+(\d+)\s+([+-]\d+) \|", line)
            if m:
                out["rows"].append({"shift": int(m.group(1)), "t4_a": int(m.group(2)), "t4_b": int(m.group(3)), "t4_d": int(m.group(4)),
                                    "t5_a": int(m.group(5)), "t5_b": int(m.group(6)), "t5_d": int(m.group(7))})
    r = I.text("page_shift_row")
    if r:
        m = re.search(r"\| 2026-12-01 21:13 \|.*?by page shift: (.*?)\. Reference runs", r)
        if m:
            out["us"] = {int(a): float(b) for a, b in re.findall(r"(\d+): ([+-][\d.]+)", m.group(1))}
    return out


def counter_table(d):
    """Counter read-out of kvhello: {event: {offset: mean per 1,000 stores}}, and which offsets are separated from the
    reference offset (the two runs of the offset do not overlap the two runs of the reference)."""
    ref = str(d["ref"])
    out = {}
    for ev, by in d["events"].items():
        mean = {o: sum(v) / len(v) for o, v in by.items() if v}
        sep = {}
        for o, v in by.items():
            r = by.get(ref, [])
            sep[o] = o != ref and len(v) > 1 and len(r) > 1 and (min(v) > max(r) or max(v) < min(r))
        out[ev.replace(":u", "")] = {"mean": mean, "sep": sep}
    return out


FEAT = {"0x0": "level 0: one sum for each row", "0x1": "level 1: 16 results for each row", "0xf": "level 2: 16 bf16 dot products for each row",
        "0x1f": "level 2 and the softmax step (level 3 without the V sums and the result update)",
        "0x5f": "level 2, the softmax step and the result update, no V sums",
        "0x3f": "level 2, the softmax step and the V sums (level 3 without the result update)",
        "0x77": "level 3 without the build of the query copies Q", "0x7b": "level 3 without the fill of S with -inf",
        "0x7f": "level 3: softmax step, V sums and result update"}


def read_scans(I):
    """Every kvhello scan on disk: one dict per scan with its machine, read-out file, tag, decoded conditions and
    the read-out itself (r)."""
    out, seen = [], set()
    for machine, key in (("intel", "scans_intel"), ("amd", "scans_amd")):
        for f in I.files(key):
            for r in json.load(open(f)):
                tag = os.path.basename(r["file"])[:-4]
                tag = tag[7:] if tag.startswith("ladder-") else tag
                if (machine, tag) in seen:       # a later read-out file lists the same scan again
                    continue
                seen.add((machine, tag))
                cfg = dict(re.findall(r"(\w+)=(\S+)", r["config"]))
                moved = [a for a in "sqw" if len({e[a] for e in r["rows"]}) > 1]
                fixed = {a: r["rows"][0][a] for a in "sqw" if a not in moved}
                facts = os.path.join(os.path.dirname(f), "facts-%s.txt" % re.sub(r"-L\d$", "", tag))
                mem, start, cpus = "", "", []
                if os.path.exists(facts):
                    ft = open(facts).read()
                    m = re.search(r"MEM=(\S+)", ft)
                    mem = m.group(1) if m else ""
                    m = re.search(r"^start (\S+)", ft, re.M)
                    start = m.group(1) if m else ""
                    m = re.search(r"CPUS=(\S+)", ft)
                    for part in (m.group(1).split(",") if m else []):
                        a, _, b = part.partition("-")
                        cpus += list(range(int(a), int(b or a) + 1))
                by = r.get("by") or (moved[0] if len(moved) == 1 else "s")
                key_of = lambda e: e[by]
                out.append({"machine": machine, "json": os.path.basename(f), "tag": tag, "cfg": cfg, "moved": moved, "fixed": fixed, "mem": mem,
                            "start": start, "by": by, "r": r, "cpus": cpus,
                            "slow": sorted(key_of(e) for e in r["rows"] if e["slow"]), "fast": sorted(key_of(e) for e in r["rows"] if e["fast"]),
                            "max_row": max(r["rows"], key=lambda e: e["tot_pct"]), "min_row": min(r["rows"], key=lambda e: e["tot_pct"])})
    return out


def find_scan(S, machine, json_name, tag):
    """The scan with this tag on this machine. json_name is the read-out file that is expected to hold it. The tag
    decides, because a tag names one scan file of a machine."""
    for s in S:
        if s["machine"] == machine and s["tag"] == tag:
            return s
    return None


def placement(s):
    """How the threads of a scan lie on the CPUs, from the CPU list of its facts file. On the AMD machine 8
    neighbouring CPU numbers share one third-level cache (the run lists of the record place the threads so)."""
    cpus = s.get("cpus") or []
    if not cpus:
        return ""
    if s["machine"] != "amd":
        return "CPUs %d to %d" % (min(cpus), max(cpus))
    groups = {}
    for c in cpus:
        groups[c // 8] = groups.get(c // 8, 0) + 1
    counts = sorted(set(groups.values()))
    if len(counts) == 1:
        return "%d for each of %d cache groups" % (counts[0], len(groups))
    return "%d to %d for each of %d cache groups" % (counts[0], counts[-1], len(groups))


def corr(a, b):
    """Pearson correlation of two curves {offset: value} over their common offsets, or None."""
    ks = sorted(set(a) & set(b))
    if len(ks) < 3:
        return None
    x, y = [a[k] for k in ks], [b[k] for k in ks]
    mx, my = sum(x) / len(x), sum(y) / len(y)
    den = math.sqrt(sum((p - mx) ** 2 for p in x) * sum((q - my) ** 2 for q in y))
    return sum((p - mx) * (q - my) for p, q in zip(x, y)) / den if den else None


def curve(s):
    """{offset of the scanned array: difference to the median setting in percent} of a scan, or {}."""
    return {e[s["by"]]: e["tot_pct"] for e in s["r"]["rows"]} if s else {}


def read_blocks(I, key):
    """Block times of one scan from its raw output file, read with the reader of the test program's own report script
    (hello/kvhello_report.py, function read). Returns {offset of W: {"b": [ns of block 0..3 for each visit], "k": ns
    of the row loop for each visit, "n": repetitions}} or None. A block is 16 rows."""
    p, rp = I.path(key), I.path("hello_report")
    if not p or not rp:
        return None
    if "kvhello_report" not in I.cache:
        spec = importlib.util.spec_from_file_location("kvhello_report", rp)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        I.cache["kvhello_report"] = mod
    hz, _, rows, offs = I.cache["kvhello_report"].read(p)
    ns = 1e9 / hz
    sets = sorted(offs)
    reps = sorted(r for r in rows if all(s in rows[r] for s in sets))
    out = {}
    for st in sets:
        b = [sum(rows[r][st][8 + i] * ns / rows[r][st][0] for r in reps) / len(reps) for i in range(4)]
        k = sum(rows[r][st][2] * ns / rows[r][st][0] for r in reps) / len(reps)
        out[offs[st][2]] = {"b": b, "k": k, "n": len(reps), "later": sum(b[1:]) / 3.0}
    return out


def read_kcap(I, key):
    """The read-out of a K-row capture on tron (a07/kcap_readout.py --json): the K-row reads of the window that
    counts operations, both sides. Returns {"slow": {...}, "fast": {...}, "problems": [...]} or None."""
    d = I.json(key)
    k = ((d or {}).get("summary_op") or {}).get("k")
    if not k:
        return None
    out = {"problems": d.get("problems", []), "cls": d["summary_op"], "rate": d.get("rate_rounds_1_2") or {}, "counters": {}, "sha": d.get("sha")}
    for side in ("slow", "fast"):
        a = k[side]
        out[side] = {"n": a["n"], "miss": a["miss"], "l1tlb": a["l1tlb"], "l2tlb": a["l2tlb"], "wait": (a["lat"] / a["n"]) if a["n"] else None,
                     "tlbwait": (a.get("tlblat", 0) / a["n"]) if a["n"] else None}
    for ev, v in (d.get("counters") or {}).items():
        sl, fa = [x[2] for x in v.get("slow", [])], [x[2] for x in v.get("fast", [])]
        if sl and fa and sum(fa):
            out["counters"][ev] = {"slow": sl, "fast": fa, "ratio": v.get("ratio") or (sum(sl) / len(sl)) / (sum(fa) / len(fa)),
                                   "sep": v["separated"] if "separated" in v else (min(sl) > max(fa) or max(sl) < min(fa)), "counted": v.get("counted_percent") or []}
    runs = d.get("runs") or {}
    starts = [w["start"] for r in runs.values() for w in (r.get("windows") or {}).values() if isinstance(w, dict) and w.get("start")]
    out["day"] = time.strftime("%Y-%m-%d", time.gmtime(min(starts))) if starts else None
    out["runs"] = {side: sum(1 for r in runs.values() if r.get("side") == side) for side in ("slow", "fast")}
    out["offsets"] = {side: sorted({tuple(o) for r in runs.values() if r.get("side") == side for o in (r.get("offsets") or [])}) for side in ("slow", "fast")}
    return out


KCAP_CLASSES = (("k", "K-row loads of the dot-product loop"), ("q", "loads of the query copies (dot_q) in the loop"), ("s", "score store of the loop (into s_pages)"),
                ("v", "V-row loads of the softmax part"), ("sl", "loads of s_pages in the softmax part"), ("ss", "stores into s_pages in the softmax part"),
                ("fill", "fill stores of s_pages before the loop"))
KCAP_SMALL = ("q", "s", "sl", "ss", "fill")     # the classes that the rule of the capture record calls stack-array classes


def read_kvmini(path):
    """One output file of the short program kvmini (hello/kvmini-*.sh): the head lines and one dict for each section
    ("== title"). Times are ns for each visit, as the program prints them. A section that a script cut with tail has no
    line with the thread count, so its thread count comes from the title. kind = pair (W at two offsets), control (W at
    one offset on both sides), request (with a prefetch request), scan (one offset of a scan), broken (lines missing)."""
    t = open(path, encoding="utf-8", errors="replace").read()
    out = {"file": os.path.basename(path), "path": path, "sections": [], "binaries": [], "start": None, "end": None, "host": None, "loadavg": None}
    m = re.search(r"^start (\S+) host (\S+)(?: binar(?:y|ies) (.+))?$", t, re.M)
    if m:
        out["start"], out["host"], out["binaries"] = m.group(1), m.group(2), (m.group(3) or "").split()
    out["bins"] = dict(re.findall(r"^binary (kvmini\S*) ([0-9a-f]{16})\s*$", t, re.M))      # second run script: one line for each program
    if out["bins"] and not out["binaries"]:
        out["binaries"] = [out["bins"].get("kvmini") or sorted(out["bins"].values())[0]]
    m = re.search(r"^end (\S+)", t, re.M)
    out["end"] = m.group(1) if m else None
    m = re.search(r"^load average (\S+)(?: (\S+) (\S+))?", t, re.M)
    out["loadavg"] = m.group(1) if m else None
    out["loadavg3"] = [x for x in m.groups() if x] if m else []
    sec = None
    for line in t.split("\n"):
        if line.startswith("== "):
            title = line[3:].strip()
            tm = re.search(r"(\d+) threads?", title)
            pm = re.match(r"(kvmini(?:\.\w+)?)\s", title)
            sec = {"title": title, "program": pm.group(1) if pm else "kvmini", "threads": int(tm.group(1)) if tm else None,
                   "pages": None, "s_off": None, "prefetch": None, "slow": None, "fast": None, "diff_ns": None, "diff_pct": None, "se_pct": None,
                   "rounds": None, "notes": []}
            out["sections"].append(sec)
            continue
        if sec is None:
            continue
        m = re.match(r"kvmini\d*: (?:(\d+) query rows?, )?(\d+) threads?, (.+?), S and Q at offset (\d+), prefetch request (\d+) rows ahead", line)
        if m:
            sec["threads"], sec["pages"], sec["s_off"], sec["prefetch"] = int(m.group(2)), m.group(3), int(m.group(4)), int(m.group(5))
            if m.group(1):
                sec["heads"] = int(m.group(1))
            continue
        m = re.match(r"W at offset\s+(\d+) \((slow|fast)\?\)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)", line)
        if m:
            sec[m.group(2)] = {"w": int(m.group(1)), "row": float(m.group(3)), "smv": float(m.group(4)), "visit": float(m.group(5))}
            continue
        m = re.match(r"difference of the visit time: ([-+][\d.]+) ns = ([-+][\d.]+) % \(standard error ([\d.]+) %, (\d+) rounds\)", line)
        if m:
            sec["diff_ns"], sec["diff_pct"], sec["se_pct"], sec["rounds"] = float(m.group(1)), float(m.group(2)), float(m.group(3)), int(m.group(4))
            continue
        if line.strip() and not line.startswith(("ns per visit", "end ", "start ", "load average")):
            sec["notes"].append(line.strip())
    for sec in out["sections"]:
        hm = re.match(r"h(\d+) ", sec["title"])
        if hm:
            sec["heads"] = int(hm.group(1))
        fm = re.match(r"(rate\d*) \d+ threads?.*delay(?: per query row)? (\d+)", sec["title"])
        sec["form"], sec["delay"] = (fm.group(1), int(fm.group(2))) if fm else (None, None)
        sec["reference"] = sec["title"].startswith("kvmini4 reference")
        a, f = sec["slow"], sec["fast"]
        if not a or not f or sec["diff_pct"] is None:
            sec["kind"] = "broken"
        elif "scan" in sec["title"]:
            sec["kind"] = "scan"
        elif a["w"] == f["w"]:
            sec["kind"] = "control"
        elif sec["prefetch"]:
            sec["kind"] = "request"
        else:
            sec["kind"] = "pair"
    return out


def read_kvminis(I, md):
    """Every kvmini output file of both machines, with the name of its build. The record row of kvmini names the three
    builds by the first 16 digits of the SHA-256 of the binary. The binary in the task folder now is the final build."""
    names = {h: "build %s" % n for n, h in re.findall(r"Build (\d) \((?:binary )?([0-9a-f]{16})", md)}
    bp = I.path("kvmini_binary")
    final = hashlib.sha256(open(bp, "rb").read()).hexdigest()[:16] if bp else None
    out = {"amd": [], "intel": [], "final_sha": final, "names": names}
    paths = {"amd": set(I.files("kvmini_amd")), "intel": set(I.files("kvmini_intel_all"))}
    for machine, key in (("amd", "kvmini_final_amd"), ("intel", "kvmini_intel")):
        if I.path(key):
            paths[machine].add(I.path(key))
    for machine in ("amd", "intel"):
        for q in sorted(p for p in paths[machine] if re.match(r"kvmini-run\d+\.txt$", os.path.basename(p))):
            k = read_kvmini(q)
            sha = k["binaries"][0] if k["binaries"] else None
            k["machine"], k["sha"] = machine, sha
            k["build"] = names.get(sha) or ("final build" if sha and sha == final else ("binary %s" % sha if sha else "binary not named"))
            out[machine].append(k)
    return out


def km_pick(k):
    """The sections of one kvmini output file by their role, or None."""
    if not k:
        return None
    secs = [x for x in k["sections"] if x["program"] == "kvmini" and x["kind"] != "broken"]
    first = lambda kind, th=None: next((x for x in secs if x["kind"] == kind and (th is None or x["threads"] == th)), None)
    lab = {}
    for x in k["sections"]:
        if x["program"] != "kvmini" and x["kind"] == "pair":
            lab.setdefault(x["program"], []).append(x)
    return {"file": k, "default": [x for x in secs if x["kind"] == "pair" and x["threads"] == 24], "control": first("control"), "request": first("request"),
            "t1": first("pair", 1), "t12": first("pair", 12), "t36": first("pair", 36), "t48": [x for x in secs if x["kind"] == "pair" and x["threads"] == 48],
            "scan": [x for x in secs if x["kind"] == "scan"], "lab": lab,
            "wrev_scan": [x for x in k["sections"] if x["program"] == "kvmini.wrev" and x["kind"] == "scan"]}


def code_excerpt(src, cuts):
    """Lines of a source text between pairs of markers, with their line numbers. cuts = [(regex of the first line, regex
    of the last line or a line count)]. Returns (HTML of a pre block, count of the code lines shown, None), or
    (None, 0, the marker that was not found)."""
    lines = src.split("\n")
    out, pos, shown = [], 0, 0
    for a, b in cuts:
        i = next((n for n in range(pos, len(lines)) if re.search(a, lines[n])), None)
        if i is None:
            return None, 0, a
        j = (i + b - 1) if isinstance(b, int) else next((n for n in range(i, len(lines)) if re.search(b, lines[n])), None)
        if j is None or j >= len(lines):
            return None, 0, b
        if i > pos and out:
            out.append('<span class="skip">      ... lines %d to %d are not shown ...</span>' % (pos + 1, i))
        for n in range(i, j + 1):
            out.append('<span class="ln">%4d</span>  %s' % (n + 1, esc(lines[n])))
            shown += 1
        pos = j + 1
    return '<pre class="code">%s</pre>' % "\n".join(out), shown, None


def read_vendor_bit(I, name):
    """One bit of the prefetch control register MSR C000_0108 from the stored vendor text (section F.2): (bit number,
    text of the reference word for word, source line), or None."""
    t = I.text("vendor_amd") or ""
    sec = re.search(r"^### F\.2 All bits of MSR C000_0108\n(.*?)(?=^### )", t, re.S | re.M)
    if not sec:
        return None
    m = re.search(r"^\| (\d+) \| (%s\. .*?) \|\s*$" % re.escape(name), sec.group(1), re.M)
    src = re.search(r"^Source: (.*)$", sec.group(1), re.M)
    return (int(m.group(1)), m.group(2), src.group(1) if src else "") if m else None


def sa_all(S):
    return [s for s in S if s["machine"] == "amd"]


def scan_words(s):
    """The conditions of a scan in plain words (for the scan table of part 2)."""
    c = s["cfg"]
    prog = FEAT.get(c.get("feat", ""), "feature mask %s" % c.get("feat"))
    moved = {"sqw": "S, Q and W together", "s": "S alone", "q": "Q alone", "w": "W alone", "sq": "S and Q together", "sw": "S and W together",
             "qw": "Q and W together"}.get("".join(s["moved"]), "none")
    if s["fixed"]:
        moved += " (%s)" % ", ".join("%s at %s" % (a.upper(), f_int(v)) for a, v in sorted(s["fixed"].items()))
    other = []
    if c.get("stride", "1") != "1":
        other.append("next visit %s kv blocks away" % c["stride"])
    if c.get("expsep") == "1":
        other.append("exp results in their own array W")
    if c.get("prefetch", "0") != "0":
        other.append("prefetch request %s rows ahead" % c["prefetch"])
    if c.get("place", "tls") != "tls":
        other.append("arrays on the %s" % c["place"])
    if c.get("scr_off", "1024") != "1024":
        other.append("scratch row of the V sums at offset %s" % f_int(int(c["scr_off"])))
    if c.get("kvoff", "0") != "0":
        other.append("kv blocks start %s bytes after a page boundary" % f_int(int(c["kvoff"])))
    if c.get("blocks") and c["blocks"] != "4096":
        other.append("%s kv blocks for each thread (%s KiB)" % (c["blocks"], f_int(int(c["blocks"]) * 32)))
    if s["mem"] == "4k":
        other.append("4 KiB pages")
    elif s["mem"] == "thp":
        other.append("transparent huge pages (2 MiB pages where the kernel gives them)")
    elif s["mem"] == "h1g":
        other.append("anonymous 1 GiB pages")
    return prog, moved, "; ".join(other) or "-"


def median(v):
    s = sorted(v)
    n = len(s)
    return (s[n // 2] + s[(n - 1) // 2]) / 2.0 if n else None


def ranks(v):
    """Ranks of a list (1 = lowest). Equal values share the mean of their ranks."""
    o = sorted(range(len(v)), key=lambda i: v[i])
    r, i = [0.0] * len(v), 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
            j += 1
        for k in range(i, j + 1):
            r[o[k]] = (i + j) / 2.0 + 1
        i = j + 1
    return r


def spearman(a, b):
    """Rank correlation of two curves {offset: value} over their common offsets, or None."""
    ks = sorted(set(a) & set(b))
    if len(ks) < 3:
        return None
    return corr(dict(zip(ks, ranks([a[k] for k in ks]))), dict(zip(ks, ranks([b[k] for k in ks]))))


def best_shift(a, b):
    """Curve a moved in a circle by 1 to n - 1 of the common offsets against curve b: the highest Pearson correlation
    and its count of steps, or None. It answers: does another alignment of the two curves fit as well as the true one."""
    ks = sorted(set(a) & set(b))
    n = len(ks)
    best = None
    for s in range(1, n if n > 3 else 0):
        c = corr({ks[i]: a[ks[(i + s) % n]] for i in range(n)}, b)
        if c is not None and (best is None or c > best[0]):
            best = (c, s)
    return best


def kcurve(s):
    """{offset of the scanned array: row loop part of the difference to the median setting, percent of the median visit}."""
    return {e[s["by"]]: e["k_pct"] for e in s["r"]["rows"]} if s else {}


def read_es(I):
    """tron's own scan ES of the root-cause work: {offset of the softmax array: {"layer": layer time in us, "loop": loop
    ticks for each ready visit}}. The loop ticks are the last column of the table (kvhello_scan.py reads the same one)."""
    out = {}
    for line in (I.text("tron_scan_es") or "").split("\n"):
        f = [x.strip() for x in line.split("|")]
        if len(f) >= 3 and re.match(r"^\d[\d,]*$", f[0]):
            out[int(f[0].replace(",", ""))] = {"layer": float(f[1].split()[0]), "loop": float(f[-1].split()[0])}
    return out


def read_verdict(I):
    """verdict.txt of the capture on tron: the word (holds, fails) of each of the 8 predictions, the ranges that the
    file prints for the predictions 1 and 7, the pooled ratio of prediction 1 and the context length differences."""
    t = I.text("tron_capture_amd_verdict")
    if not t:
        return None
    out, cur = {"pred": {}}, None
    for line in t.split("\n"):
        m = re.match(r"P(\d)", line)
        if m:
            cur = int(m.group(1))
        m = re.match(r"\s+prediction(?: (\d))?\b.*: (holds|fails)\s*$", line)
        if m and (m.group(1) or cur):
            out["pred"][int(m.group(1)) if m.group(1) else cur] = m.group(2)
    m = re.search(r"prediction: ratio ([\d.]+) to ([\d.]+)", t)
    out["p1_range"] = (m.group(1), m.group(2)) if m else None
    m = re.search(r"ibsop\s+slow [\d. ]+\| fast [\d. ]+\| pooled [\d.]+ against [\d.]+, ratio ([\d.]+)", t)
    out["p1_ratio"] = m.group(1) if m else None
    m = re.search(r"prediction 7 \(([\d.]+) to ([\d.]+) % lower", t)
    out["p7_range"] = (m.group(1), m.group(2)) if m else None
    out["ctx"] = re.findall(r"mean context length of the tokens of the window: .*?slow against fast ([-+][\d.]+) %", t)
    out["tests"] = dict(re.findall(r"^\s+(T\d) \(.*\): (holds|fails)\s*$", t, re.M))
    return out


def read_tlbcheck(I):
    """tlbcheck.txt, section 2b: est. upper bound of the TLB refill time as a share of the clock cycles of the kernel
    function, {"slow": percent, "fast": percent} or None."""
    m = re.findall(r"^(slow|fast): refill .*?share ([\d.]+) %", I.text("tron_capture_amd_tlbcheck") or "", re.M)
    return {a: float(b) for a, b in m} or None


def kcap_pred_rows(md):
    """The table "Verdict on the 8 predictions" of the capture record: [number, prediction, measured, verdict]."""
    m = re.search(r"###[ \d.]*Verdict on the \d+ predictions[^\n]*\n(.*?)\n###? ", md or "", re.S)
    rows = []
    for line in (m.group(1) if m else "").split("\n"):
        f = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(f) == 4 and f[0].isdigit():
            rows.append(f)
    return rows


DECOY = {"kvmini.f0": ("no decoy pass", None, None), "kvmini.aF": ("decoy pass after the real step", "after", "fast"),
         "kvmini.aS": ("decoy pass after the real step", "after", "slow"), "kvmini.bF": ("decoy pass before the real step", "before", "fast"),
         "kvmini.bS": ("decoy pass before the real step", "before", "slow")}      # names of the builds, from the design row of the record

PF_CLASSES = (("l1_stream", "L1 stream"), ("l1_stride", "L1 stride"), ("l1_region", "L1 region"), ("l2_stream", "L2 stream"), ("l2_next_line", "L2 next line"),
              ("l2_up_down", "L2 up/down"), ("l2_burst", "L2 burst"), ("l2_stride", "L2 stride"))      # event name parts of the AMD core and their plain names

H4B_ORDER = ("yt1", "yt2", "yt12", "yt24", "yt24b", "yt48", "yt96", "yP8", "y4k", "ythp", "yb1024", "yb256")       # tags of chain 4b in the order of the page


def h4b_label(s, ref, mib_ref=None):
    """Plain words for one scan of chain 4b, from its configuration line and its CPU list. ref = the reference scan,
    mib_ref = MiB of K and V rows for each thread in the reference (from the record)."""
    c, rc = s["cfg"], (ref or s)["cfg"]
    th = int(c.get("threads", 0))
    words = "%d thread%s" % (th, "" if th == 1 else "s")
    pl = re.sub(r" for each of 1 cache groups$", " in one cache group", placement(s))
    if th > 1 and pl:
        words += " in one cache group" if pl.endswith("in one cache group") else ", %s" % pl
    diff = []
    if c.get("prefetch") != rc.get("prefetch"):
        diff.append("prefetch request %s K rows ahead" % c.get("prefetch"))
    if c.get("pages") != rc.get("pages"):
        diff.append({"0": "K and V rows on 4 KiB pages", "1": "transparent huge pages", "2": "1 GiB pages"}.get(c.get("pages"), "pages=%s" % c.get("pages")))
    if c.get("blocks") != rc.get("blocks") and rc.get("blocks"):
        if mib_ref:
            diff.append("%s MiB of K and V rows for each thread" % f_num(mib_ref * int(c["blocks"]) / int(rc["blocks"]), 0))
        else:
            diff.append("%s kv blocks for each thread" % f_int(int(c["blocks"])))
    return words + ("; " + "; ".join(diff) if diff else "")


def words_list(v):
    """1, 2 and 3."""
    v = [str(x) for x in v]
    return (", ".join(v[:-1]) + " and " + v[-1]) if len(v) > 1 else (v[0] if v else None)


def ns_list(v):
    return (words_list(["{:+,.1f}".format(x) for x in v]) + " ns") if v else None


def pct_list(v):
    return (words_list(["%+.2f" % x for x in v]) + " %") if v else None


def ns_diffs(ss, f):
    """Sections of a kvmini output: the time of column f in the first line minus the second line, for each section."""
    if not ss:
        return None
    v = ["%+.1f" % (x["slow"][f] - x["fast"][f]) for x in ss]
    return (", ".join(v[:-1]) + " and " + v[-1] if len(v) > 1 else v[0]) + " ns"


def pool_samples(smp):
    """Sample read-out of kvhello with captures named slow... and fast...: for each side the pooled counts of the K-row
    loads (all, first block of 16 rows, later three blocks) and the values of each capture and block."""
    out = {}
    for side in ("slow", "fast"):
        caps = [v for lab, v in (smp or {}).items() if lab.startswith(side)]
        if not caps:
            continue
        acc = {"n": 0, "tlb": 0.0, "all": 0.0, "first_n": 0, "first": 0.0, "later_n": 0, "later": 0.0, "runs_all": [], "runs_first": [], "blocks_later": [], "blocks_l2": [],
               "blocks_lat": [], "caps": len(caps)}
        for v in caps:
            k, bb = v["k"], v["by_block"]
            acc["n"] += k["n"]
            acc["tlb"] += k["n"] * (k["l1tlb_pct"] + k["l2tlb_pct"]) / 100.0
            acc["all"] += k["n"] * k["miss_pct"] / 100.0
            acc["runs_all"].append(k["miss_pct"])
            acc["runs_first"].append(bb["0"]["miss_pct"])
            acc["first_n"] += bb["0"]["n"]
            acc["first"] += bb["0"]["n"] * bb["0"]["miss_pct"] / 100.0
            for b in sorted(bb):
                if b == "0":
                    continue
                acc["later_n"] += bb[b]["n"]
                acc["later"] += bb[b]["n"] * bb[b]["miss_pct"] / 100.0
                acc["blocks_later"].append(bb[b]["miss_pct"])
                acc["blocks_l2"].append(bb[b]["l2miss_pct_of_miss"])
                acc["blocks_lat"].append(bb[b]["miss_lat"])
        out[side] = acc
    return out


def read_facts(I):
    """The facts file of every kvhello run block: start time, tag, thread count, load before the run."""
    out = []
    for machine, key in (("intel", "facts_intel"), ("amd", "facts_amd")):
        for f in I.files(key):
            t = open(f).read()
            g = lambda pat: (re.search(pat, t, re.M).group(1) if re.search(pat, t, re.M) else None)
            out.append({"machine": machine, "file": os.path.basename(f), "start": g(r"^start (\S+)"), "tag": g(r"TAG=(\S+)"), "threads": g(r" T=(\d+)"),
                        "loadavg": g(r"^load average (\S+)"), "ours_mean": g(r"our CPUs: mean ([\d.]+) %"), "ours_max": g(r"our CPUs: mean [\d.]+ %, max ([\d.]+) %"),
                        "all_mean": g(r"all CPUs: mean ([\d.]+) %")})
    out.sort(key=lambda e: (e["machine"], e["start"] or ""))
    return out


def read_looks(I):
    """The look-and-start files of andoria-07 (the state of the machine before a chain) and the load snapshots of
    delphi-3b35."""
    looks = []
    for f in I.files("look_amd"):
        t = open(f).read()
        m = re.match(r"(\S+) on andoria-07: (.*)", t)
        la = re.search(r"^load average (\S+) (\S+) (\S+)", t, re.M)
        others = re.search(r"processes of other users above 1 % CPU:\n((?:.+\n)*?)(?=huge page files|\Z)", t)
        n_other = len([ln for ln in (others.group(1).split("\n") if others else []) if ln.strip()])
        busy = re.search(r"busy processes of other accounts \(not root\): (\d+)", t)
        looks.append({"file": os.path.basename(f), "time": m.group(1) if m else "", "what": m.group(2) if m else "", "loadavg": la.group(1) if la else None,
                      "others": n_other if others else None, "busy_other": busy.group(1) if busy else None})
    looks.sort(key=lambda e: e["time"])
    snaps = []
    for f in I.files("load_intel"):
        t = open(f).read()
        m = re.search(r"load snapshot: delphi-3b35 (\S+)", t)
        row = {"file": os.path.basename(f), "time": m.group(1) if m else ""}
        for name in ("socket0", "socket1", "our-app-cores"):
            g = re.search(r"^%s\s+\d+\s+([\d.]+)%%\s+(\d+)" % re.escape(name), t, re.M)
            row[name] = (float(g.group(1)), int(g.group(2))) if g else None
        users = re.findall(r"^(\w+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)$", t, re.M)
        row["top_user"] = max(users, key=lambda u: float(u[3]))[::3] if users else None
        # The short form of the snapshot (queues of the second test of item 3): one line "load: busy_all=..% busy_node0=..% busy_node1=..% ...".
        # It has no time of its own: the time is the stamp in the file name (UTC, to the minute).
        sh = re.search(r"^load: (.*)$", t, re.M)
        if sh and not m:
            kv = dict(re.findall(r"\b(busy_all|busy_node0|busy_node1|loadavg)=([\d.]+)", sh.group(1)))
            st = re.search(r"load-snapshot-(\d{4})(\d\d)(\d\d)-(\d\d)(\d\d)", os.path.basename(f))
            if st and all(k in kv for k in ("busy_all", "busy_node0", "busy_node1")):
                row["time"] = "%s-%s-%sT%s:%sZ" % st.groups()
                row["short"] = {k: float(v) for k, v in kv.items()}
        snaps.append(row)
    snaps.sort(key=lambda e: e["time"])
    return looks, snaps


def quote_rule(path, needle):
    """The line group of a rule file that holds the needle, word for word, or None."""
    p = os.path.expanduser(path)
    if not os.path.exists(p):
        return None
    t = open(p, encoding="utf-8", errors="replace").read()
    i = t.find(needle)
    if i < 0:
        return None
    return needle


# ---- the numbers ---------------------------------------------------------------------------------------------------
def build_numbers(I):
    """Reads every read-out and declares every number that a text may use. Returns (numbers, data for the charts
    and tables)."""
    N, D = Numbers(), {}
    P = N.put
    md, rows = read_record(I)
    D["record_rows"] = rows
    D["record_md"] = md

    def rec(pattern, flags=0):
        m = re.search(pattern, md, flags)
        return m.group(1) if m else None

    P("rec_other_uses", rec(r"(\d+) other uses of the label"), "record", "state row \"Old report page regenerated\": the count of other uses")
    P("fq_est_end", rec(r"est\. end about (\d\d:\d\d UTC on \d{4}-\d\d-\d\d)"), "record", "state row \"queue fq runs on delphi-3b35\": est. end")
    P("sysctl", rec(r"Command given: `([^`]+)`"), "record", "state row \"jhan's answers to three questions\": the command")
    P("pick", rec(r"\(3\) Wording: \"(.+?It is not a proof\.)\""), "record", "state row \"jhan's answers to three questions\": answer 3")
    P("paranoid", rec(r"`kernel\.perf_event_paranoid` = (\d+)"), "record", "state row \"delphi-3b35, read-only look\"")
    P("rec_pages_old", rec(r"layout rule kept, (\d+) pages"), "record", "state row \"Old report page regenerated\": printed pages")
    m = re.search(r"show another picture: ([\d.]+) % at the slow offset against ([\d.]+) % at the fast one", md)
    P("rec_miss_slow", (m.group(1) + " %") if m else None, "record", "state row of the sample chain: miss share of tron at the slow offset")
    P("rec_miss_fast", (m.group(2) + " %") if m else None, "record", "state row of the sample chain: miss share of tron at the fast offset")
    P("rec_rule_ask", rec(r"\(1\) AMD machine: \"(.+?)\"\. \(2\)"), "record", "state row \"jhan's answers to three questions\": answer 1")
    P("rec_b1a3", rec(r"jhan at 23:31 UTC: \"([^\"]+)\""), "record", "state row \"Rhys needs andoria-b1a3\": jhan's words")

    # -- the rule of the queue on the Intel machine
    rule = I.text("fq_rule") or ""
    m = re.search(r"T_LAYER, T_RATE = ([\d.]+), ([\d.]+)", rule)
    D["t_layer"], D["t_rate"] = (float(m.group(1)), float(m.group(2))) if m else (None, None)
    P("t_layer", ("+%.2f %%" % D["t_layer"]) if m else None, "fq_rule", "constant T_LAYER")
    P("t_rate", ("-%.2f %%" % D["t_rate"]) if m else None, "fq_rule", "constant T_RATE")
    m = re.search(r"\(([\d.]+)\s+for 8 pairs, ([\d.]+) for 6", rule)
    fqj = I.json("fq") or {}
    f8 = (((fqj.get("part1") or {}).get("T_on") or {}).get("layer") or {}).get("factor")
    f6 = (((((fqj.get("part2") or {}).get("T") or {}).get("contrasts") or {}).get("A0-B0") or {}).get("layer") or {}).get("factor")
    P("factor_8", m.group(1) if m else (("%.4f" % f8) if f8 else None), "fq_rule" if m else "fq", "head text: the factor for 8 pairs" if m else "part1.T_on.layer.factor")
    P("factor_6", m.group(2) if m else (("%.4f" % f6) if f6 else None), "fq_rule" if m else "fq", "head text: the factor for 6 pairs" if m else "part2.T.contrasts.A0-B0.layer.factor")

    # -- the run list of the queue, and the runs that are done
    spec = read_fq_spec(I)
    done = {os.path.basename(f)[:-3] for f in I.files("fq_ok")}
    D["fq_spec"] = spec
    cnt = lambda pred: sum(1 for r in spec if pred(r))
    D["fq_pairs_planned"] = cnt(lambda r: r["cell"] == "T" and r["arm"] == "F" and not r["amx_off"]) or None
    D["fq_rounds_planned"] = (cnt(lambda r: r["cell"] == "T" and r["arm"] == "Y") // 4) or None
    P("fq_runs_total", f_int(len(spec)) if spec else None, "fq_spec", "count of run lines")
    P("fq_runs_p1", f_int(cnt(lambda r: r["arm"] in "BF")) if spec else None, "fq_spec", "run lines of the builds B (base) and F (fix)")
    P("fq_runs_p2", f_int(cnt(lambda r: r["arm"] == "Y")) if spec else None, "fq_spec", "run lines of the probe build Y")
    P("fq_runs_ref", f_int(cnt(lambda r: r["arm"] == "y")) if spec else None, "fq_spec", "run lines of the nightly build y")
    P("fq_runs_done", f_int(cnt(lambda r: r["name"] in done)) if spec else None, "fq_ok", "run names of the run list that have a marker .ok")
    P("fq_pairs", f_int(D["fq_pairs_planned"]) if D["fq_pairs_planned"] else None, "fq_spec", "run lines of cell T, build F, AMX on")
    P("fq_rounds", f_int(D["fq_rounds_planned"]) if D["fq_rounds_planned"] else None, "fq_spec", "run lines of cell T, build Y, divided by 4 settings")

    # -- the read-out of the queue
    fq, state, fq_file = read_fq(I)
    noisy = bool(fq and fq.get("references", {}).get("noisy"))
    D["fq"], D["fq_state"], D["fq_file"], D["fq_noisy"] = fq, state, fq_file, noisy
    D["fq_valid"] = state == "complete" and not noisy
    fq_key = "fq" if I.path("fq") else "fq_interim"
    for cell, users in (("T", "4"), ("X", "16")):
        for mode in ("on", "off"):
            c = (fq or {}).get("part1", {}).get("%s_%s" % (cell, mode), {})
            for q in ("layer", "rate"):
                v = c.get(q, {})
                ok = D["fq_valid"] and c.get("complete") and "mean" in v
                P("fq_%s_%s_%s" % (cell, mode, q), f_ival(v) if ok else None, fq_key, "part1.%s_%s.%s: mean, lo, hi" % (cell, mode, q))
                P("fq_%s_%s_%s_word" % (cell, mode, q), v.get("word") if ok else None, fq_key, "part1.%s_%s.%s.word" % (cell, mode, q))
        c2 = (fq or {}).get("part2", {}).get(cell, {})
        for con in ("A0-B0", "A8-A0", "B8-B0"):
            for q in ("layer", "rate"):
                v = c2.get("contrasts", {}).get(con, {}).get(q, {})
                ok = D["fq_valid"] and c2.get("complete") and "mean" in v
                name = "fq2_%s_%s_%s" % (cell, con.replace("-", "_"), q)
                P(name, f_ival(v) if ok else None, fq_key, "part2.%s.contrasts.%s.%s: mean, lo, hi" % (cell, con, q))
                P(name + "_word", v.get("word") if ok else None, fq_key, "part2.%s.contrasts.%s.%s.word" % (cell, con, q))
    refs = (fq or {}).get("references", {})
    P("fq_ref_span", f_share(refs["span_percent"]) if refs.get("span_percent") is not None else None, fq_key, "references.span_percent")

    # -- the earlier test of the request on the Intel CPU (AMX off, fast offset)
    t10 = I.json("test10_intel")
    for cell in ("T", "X"):
        q = (t10 or {}).get("cells", {}).get(cell, {}).get("contrasts", {}).get("RB", {}).get("layer_us")
        P("t10i_%s" % cell, f_pct(100.0 * q["mean"] / q["mean_second"]) if q else None, "test10_intel",
          "cells.%s.contrasts.RB.layer_us: 100 x mean / mean_second" % cell)
        P("t10i_%s_us" % cell, f_ival(q, 2, " us") if q else None, "test10_intel", "cells.%s.contrasts.RB.layer_us: mean, lo, hi" % cell)
        P("t10i_%s_pairs" % cell, f_int(q["n"]) if q else None, "test10_intel", "cells.%s.contrasts.RB.layer_us.n" % cell)

    # -- the desk check of the base build and the fix build
    fr = I.text("frame_read") or ""
    desk = {}
    for side in ("base", "fix"):
        m = re.search(r"^%s: .*?(?=^\w+: |\Z)" % side, fr, re.S | re.M)
        blk = m.group(0) if m else ""
        g = lambda pat: (re.search(pat, blk).groups() if re.search(pat, blk) else None)
        desk[side] = {"sha": g(r"sha256 (\w+)"), "tls": g(r"TLS block (\d+) bytes"), "kernel": g(r"(\d+) bytes, (\d+) instructions, frame (\d+) bytes"),
                      "at": g(r"s_pages: stack pointer \+ (\d+); dot_q: stack pointer \+ (\d+)"), "pred": g(r"s_pages offset (\d+), dot_q offset (\d+)")}
        d = desk[side]
        P("tls_" + side, (f_int(int(d["tls"][0])) + " bytes") if d["tls"] else None, "frame_read", "block \"%s\": TLS block" % side)
        P("frame_" + side, (f_int(int(d["kernel"][2])) + " bytes") if d["kernel"] else None, "frame_read", "block \"%s\": frame" % side)
        P("pred_" + side, f_int(int(d["pred"][0])) if d["pred"] else None, "frame_read", "block \"%s\": PREDICTED s_pages offset" % side)
    D["desk"] = desk
    pc = I.text("prefetch_count") or ""
    for side, arm in (("base", "b-"), ("fix", "a-")):
        m = re.search(r"swdbuild\.%s\w+, cell G [^\n]*?(\d+) prefetch instruction" % re.escape(arm), pc)
        desk[side]["prefetch"] = int(m.group(1)) if m else None
        P("pf_" + side, f_int(desk[side]["prefetch"]) if m else None, "prefetch_count", "line of the %s build, cell G: prefetch instructions" % side)
        m = re.search(r"swdbuild\.%s\w+, cell L [^\n]*?frame (\d+) bytes" % re.escape(arm), pc)
        desk[side]["llama_frame"] = int(m.group(1)) if m else None
    kp = I.text("kernel_pair") or ""
    m = re.search(r"DIFFERENT \((\d+) differing lines\)", kp)
    desk["diff_lines"] = int(m.group(1)) if m else None
    P("diff_lines", f_int(desk["diff_lines"]) if m else None, "kernel_pair", "line \"CHECK whole kernel at the loosest level\"")
    m = re.search(r"CHECK dot-product block[^\n]*?: (\w+) \((\d+) and (\d+) instructions\)", kp)
    desk["block"] = m.groups() if m else None
    for side in ("base", "fix"):
        m = re.search(r"build %s, loop per key token: [^,]*, (\d+) instructions" % side, kp)
        desk[side]["loop"] = int(m.group(1)) if m else None
        pos = I.json("positions_" + side)
        desk[side]["pos"] = pos
        P("pos_%s_s" % side, ", ".join(f_int(int(k)) for k in pos["s_pages_offset"]) if pos else None, "positions_" + side, "s_pages_offset: the offsets seen")
        P("pos_%s_q" % side, ", ".join(f_int(int(k)) for k in pos["dot_q_offset"]) if pos else None, "positions_" + side, "dot_q_offset: the offsets seen")
    sm = I.text("smoke") or ""
    shares = [float(x) for x in re.findall(r"AMX on: the AMX code worked on ([\d.]+) % of the key tokens", sm)]
    D["amx_shares"] = shares
    P("amx_share", f_share(min(shares)) if shares else None, "smoke", "lines \"AMX on: the AMX code worked on\": the lowest value of the smoke runs")
    P("amx_rest", f_share(100.0 - min(shares)) if shares else None, "smoke", "100 minus the AMX share")

    # -- earlier tests with AMX on (stored)
    amx = []
    for key, what in (("amx_a2", "both work arrays at offset 512 against 2,304"), ("amx_b3", "the score array at offset 2,560 against 2,304")):
        d = I.json(key)
        q = d["metrics"]["layer_us"] if d else None
        if q:
            amx.append({"key": key, "what": what, "mean": q["mean_percent"], "lo": q["lo"], "hi": q["hi"], "pairs": len(d["passes"]), "word": q.get("verdict", ""),
                        "a": q["mean_a"], "b": q["mean_b"]})
        short = key[4:]
        P(short, ("%+.2f %% (%+.2f to %+.2f %%)" % (q["mean_percent"], q["lo"], q["hi"])) if q else None, key, "metrics.layer_us: mean_percent, lo, hi")
        P(short + "_mean", f_pct(q["mean_percent"]) if q else None, key, "metrics.layer_us.mean_percent")
        P(short + "_pairs", f_int(len(d["passes"])) if d else None, key, "count of passes")
        P(short + "_word", q.get("verdict") if q else None, key, "metrics.layer_us.verdict")
    d = I.json("amx_lq")
    if d:
        amx.append({"key": "amx_lq", "what": "both work arrays at offset 512 against 3,968, moved with a glibc setting",
                    "short": "both work arrays at offset 512 against 3,968 (glibc setting)", "mean": d["mean_percent"], "lo": d["lo_percent"],
                    "hi": d["hi_percent"], "pairs": d["pairs"], "word": d.get("verdict", ""), "a": d["mean_a_us"], "b": d["mean_b_us"]})
    P("lq", ("%+.2f %% (%+.2f to %+.2f %%)" % (d["mean_percent"], d["lo_percent"], d["hi_percent"])) if d else None, "amx_lq", "mean_percent, lo_percent, hi_percent")
    P("lq_mean", f_pct(d["mean_percent"]) if d else None, "amx_lq", "mean_percent")
    P("lq_pairs", f_int(d["pairs"]) if d else None, "amx_lq", "pairs")
    P("lq_word", d.get("verdict") if d else None, "amx_lq", "verdict")
    D["amx_earlier"] = amx
    P("amx_all_same", ("all \"same\"" if amx and all(a["word"] == "same" for a in amx) else "not all \"same\"") if amx else None, "amx_a2",
      "the verdicts of the three read-outs (amx_a2, amx_b3, amx_lq)")
    g = I.json("amx_gscan")
    gs = (g or {}).get("scans", {}).get("glm-m-amxon")
    if gs:
        pts = list(gs["points"].values()) + [gs["repeat_512"]]
        D["gscan"] = {"lo": min(pts), "hi": max(pts), "span": 100.0 * (max(pts) - min(pts)) / gs["mean"], "n": len(gs["points"])}
    P("gscan_rng", ("%.3f to %.3f tokens per second" % (D["gscan"]["lo"], D["gscan"]["hi"])) if gs else None, "amx_gscan", "scans.glm-m-amxon: points and repeat_512")
    P("gscan_span", f_share(D["gscan"]["span"]) if gs else None, "amx_gscan", "scans.glm-m-amxon: 100 x (highest - lowest) / mean")
    P("gscan_n", f_int(D["gscan"]["n"]) if gs else None, "amx_gscan", "scans.glm-m-amxon.points: count")

    # -- stored tron samples: K-row loads by cache level and TLB level
    kr = I.json("krow") or {}
    D["krow"] = {}
    for host, short in (("andoria-07", "a07"), ("andoria-11", "a11")):
        for side in ("slow", "fast"):
            key = next((k for k in kr if k.startswith("%s %s" % (host, side))), None)
            s = krow_stats(kr[key]) if key else None
            D["krow"][(host, side)] = s
            pre = "%s_%s_" % (short, side)
            how = "\"%s\".k: " % (key or "%s %s" % (host, side))
            P(pre + "n", f_int(s["n"]) if s else None, "krow", how + "sum of n")
            P(pre + "miss", f_share(100.0 * s["miss"] / s["n"]) if s else None, "krow", how + "loads whose level is not \"L1 hit\", in percent of all")
            P(pre + "l2tlb", f_int(s["l2tlb"]) if s else None, "krow", how + "loads with TLB \"L2 hit\"")
            P(pre + "walks", f_int(s["walks"]) if s else None, "krow", how + "loads with TLB \"L2 miss\"")
            P(pre + "wait", ("%.1f cycles" % s["wait"]) if s else None, "krow", how + "sum of weight_sum divided by sum of n")
            P(pre + "ram", f_share(100.0 * s["RAM hit"] / s["n"]) if s else None, "krow", how + "loads with level \"RAM hit\", in percent of all")
            P(pre + "l2", f_share(100.0 * s["L2 hit"] / s["n"]) if s else None, "krow", how + "loads with level \"L2 hit\", in percent of all")
            P(pre + "l3", f_share(100.0 * s["L3 hit"] / s["n"]) if s else None, "krow", how + "loads with level \"L3 hit\", in percent of all")
        a, b = D["krow"][(host, "slow")], D["krow"][(host, "fast")]
        P(short + "_ratio", ("%.1f times" % ((a["miss"] / a["n"]) / (b["miss"] / b["n"]))) if a and b else None, "krow", "miss share slow divided by miss share fast, %s" % host)
        P(short + "_points", ("%.2f points" % (100.0 * a["miss"] / a["n"] - 100.0 * b["miss"] / b["n"])) if a and b else None, "krow", "miss share slow minus fast, %s" % host)

    # -- the scan with the score array moved by whole pages (root-cause work)
    ps = read_page_shift(I)
    D["page_shift"] = ps
    us = ps.get("us")
    P("ps_n", f_int(len(us)) if us else None, "page_shift_row", "state row 2026-12-01 21:13: count of the page shifts")
    P("ps_lo", ("%+.2f us" % min(us.values())) if us else None, "page_shift_row", "state row 2026-12-01 21:13: the lowest difference")
    P("ps_hi", ("%+.2f us" % max(us.values())) if us else None, "page_shift_row", "state row 2026-12-01 21:13: the highest difference")
    P("ps_shifts", ("%d to %d" % (min(us), max(us))) if us else None, "page_shift_row", "state row 2026-12-01 21:13: the lowest and the highest page shift")
    pr = ps.get("rows")
    P("ps_ticks", ("%s to %s ticks" % (f_int(min(r["t4_d"] for r in pr)), f_int(max(r["t4_d"] for r in pr)))) if pr else None, "page_shift", "column \"T4 A - B\": lowest and highest")
    P("ps_ticks_us", ("%.2f to %.2f us" % (min(r["t4_d"] for r in pr) / ps["ticks_per_us"], max(r["t4_d"] for r in pr) / ps["ticks_per_us"])) if pr and ps.get("ticks_per_us") else None,
      "page_shift", "column \"T4 A - B\" divided by the ticks for each us of the head line")

    # -- counters and samples of kvhello on the AMD machine
    D["counters"] = {}
    for lev in ("L1", "L2"):
        d = I.json("counters_" + lev)
        D["counters"][lev] = (d, counter_table(d)) if d else None
    c1 = D["counters"]["L1"]
    if c1:
        d, tab = c1
        offs = [str(o) for o in d["offsets"]]
        vis = d["visit_ns"]
        slow_o, fast_o = max(offs, key=lambda o: vis[o]), min(offs, key=lambda o: vis[o])
        D["c1_slow"], D["c1_fast"] = slow_o, fast_o
        wait = tab["ex_no_retire.load_not_complete"]["mean"]
        tlb = tab["ls_l1_d_tlb_miss.all"]["mean"]
    P("c1_slow_off", f_int(int(D["c1_slow"])) if c1 else None, "counters_L1", "visit_ns: the offset with the longest visit")
    P("c1_fast_off", f_int(int(D["c1_fast"])) if c1 else None, "counters_L1", "visit_ns: the offset with the shortest visit")
    P("c1_wait_slow", f_int(wait[slow_o]) if c1 else None, "counters_L1", "events.ex_no_retire.load_not_complete: mean of the passes at the slowest offset")
    P("c1_wait_fast", f_int(wait[fast_o]) if c1 else None, "counters_L1", "events.ex_no_retire.load_not_complete: mean of the passes at the fastest offset")
    P("c1_tlb", ("%.4f to %.4f" % (min(tlb.values()), max(tlb.values()))) if c1 else None, "counters_L1", "events.ls_l1_d_tlb_miss.all: lowest and highest mean of the offsets")
    D["samples"] = {}
    n_all = tlb_all = 0
    spread = []
    for lev in ("L1", "L2", "L3"):
        d = I.json("samples_" + lev)
        D["samples"][lev] = d
        if d:
            n_all += sum(v["k"]["n"] for v in d.values())
            tlb_all += sum(v["k"]["n"] * (v["k"]["l1tlb_pct"] + v["k"]["l2tlb_pct"]) / 100.0 for v in d.values())
            ms = [v["k"]["miss_pct"] for v in d.values()]
            spread.append(max(ms) - min(ms))
    have = any(D["samples"].values())
    P("ibs_n", f_int(n_all) if have else None, "samples_L1", "k.n of every capture, summed over the three read-outs (samples_L1, samples_L2, samples_L3)")
    P("ibs_tlb", f_int(tlb_all) if have else None, "samples_L1", "k.n x (k.l1tlb_pct + k.l2tlb_pct) / 100, summed over the three read-outs")
    P("ibs_captures", f_int(sum(len(d) for d in D["samples"].values() if d)) if have else None, "samples_L1", "count of captures in the three read-outs")
    P("ibs_spread", ("%.2f points" % max(spread)) if spread else None, "samples_L1", "k.miss_pct: the largest difference between two offsets of one level")
    s1 = D["samples"].get("L1") or {}
    P("ibs_L1_slow", f_share(s1["slow512"]["k"]["miss_pct"]) if "slow512" in s1 else None, "samples_L1", "slow512.k.miss_pct")
    P("ibs_L1_ref", f_share(s1["ref2304"]["k"]["miss_pct"]) if "ref2304" in s1 else None, "samples_L1", "ref2304.k.miss_pct")

    # -- the scans of kvhello
    S = read_scans(I)
    D["scans"] = S

    def scan_numbers(pre, machine, json_name, tag):
        s = find_scan(S, machine, json_name, tag)
        key = "scans_" + machine
        how = "%s, scan %s: " % (json_name, tag)
        r = s["r"] if s else None
        P(pre + "_rng", f_rng(r["min_pct"], r["max_pct"]) if s else None, key, how + "min_pct, max_pct")
        P(pre + "_max", f_pct(r["max_pct"]) if s else None, key, how + "max_pct")
        P(pre + "_min", f_pct(r["min_pct"]) if s else None, key, how + "min_pct")
        P(pre + "_slow", f_int(len(s["slow"])) if s else None, key, how + "count of rows with slow = true")
        P(pre + "_fast", f_int(len(s["fast"])) if s else None, key, how + "count of rows with fast = true")
        P(pre + "_slow_at", ranges(s["slow"]) if s else None, key, how + "offsets of the rows with slow = true")
        P(pre + "_fast_at", ranges(s["fast"]) if s else None, key, how + "offsets of the rows with fast = true")
        P(pre + "_ns", (f_num(r["ref_tot_ns"]) + " ns") if s else None, key, how + "ref_tot_ns")
        P(pre + "_ci", ("±%.2f %%" % r["mean_ci_pct"]) if s else None, key, how + "mean_ci_pct")
        return s

    D["ladder"] = {}
    for lev in "0123":
        D["ladder"][("amd", lev)] = scan_numbers("h1a_L" + lev, "amd", "scan-h1.json", "t48-1g-L" + lev)
        D["ladder"][("intel", lev)] = scan_numbers("h1i_L" + lev, "intel", "scan-h1.json", "t48-1g-L" + lev)
    D["s2"] = scan_numbers("s2", "amd", "scan-h3-s.json", "s-L2-L2")
    D["q2"] = scan_numbers("q2", "amd", "scan-h3-q.json", "q-L2-L2")
    for pre, tag in (("r2_L1", "r2-t48-L1"), ("r2_L2", "r2-t48-L2"), ("p8_L1", "P8-t48-L1"), ("p8_L2", "P8-t48-L2"), ("t1_L1", "t1-L1"), ("t1_L2", "t1-L2"),
                     ("t4_L1", "t4-L1"), ("b16_L1", "b16-t48-L1"), ("b16_L2", "b16-t48-L2"), ("b64_L1", "b64-t48-L1"), ("b64_L2", "b64-t48-L2"),
                     ("d211_L3", "d211-t48-L3"), ("d211x", "d211x-t48-L3"), ("k1024_L1", "k1024-t48-L1"), ("k2048_L1", "k2048-t48-L1"),
                     ("stack_L1", "stack-t48-L1"), ("heap_L1", "heap-t48-L1")):
        D[pre] = scan_numbers(pre, "amd", "scan-h2.json", tag)
    for pre, js, tag in (("w48", "scan-h3-w.json", "w-L3dx-L3"), ("s3d", "scan-h3-s.json", "s-L3d-L3"), ("q3d", "scan-h3-q.json", "q-L3d-L3"),
                         ("f0f", "scan-h3c.json", "f0f-s-L2"), ("f1f", "scan-h3c.json", "f1f-s-L3"), ("f3f", "scan-h3c.json", "f3f-s-L3"), ("f5f", "scan-h3c.json", "f5f-s-L3"),
                         ("w12", "scan-h3d-w.json", "sp12-w-L3dx-L3"), ("w24", "scan-h3d-w.json", "sp24-w-L3dx-L3"), ("w36", "scan-h3d-w.json", "sp36-w-L3dx-L3"),
                         ("a24", "scan-h3d-s.json", "sp24-L3d-L3"), ("e71", "scan-h3b-s.json", "e71-L3d-L3"), ("sp48", "scan-h3b-s.json", "sp48-L3d-L3")):
        D[pre] = scan_numbers(pre, "amd", js, tag)
    # -- chains 3e and 3f on the AMD machine (24 threads, 2 for each cache group), and the mirror list of the Intel machine
    for pre, js, tag in (("w24r", "scan-h3e-w.json", "r2-sp24-w-L3"), ("w24p", "scan-h3e-w.json", "sp24-w-P8-L3"), ("w24s512", "scan-h3e-w.json", "sp24-w-sq512-L3"),
                         ("six4", "scan-h3e-w.json", "six4-w-L3"), ("q24", "scan-h3e-q.json", "sp24-q-x-L3"), ("s24", "scan-h3e-s.json", "sp24-s-x-L3"),
                         ("a24r", "scan-h3e-s.json", "r2-sp24-all-L3"), ("sw24", "scan-h3e-s.json", "sp24-sw-L3"), ("a24r3", "scan-h3f-s.json", "r3-sp24-all-L3"),
                         ("a24p", "scan-h3f-s.json", "sp24-all-P8-L3"), ("w24f3f", "scan-h3f-w.json", "sp24-w-f3f-L3"), ("w24f1f", "scan-h3f-w.json", "sp24-w-f1f-L3"),
                         ("w24f77", "scan-h3f-w.json", "sp24-w-f77-L3"), ("w24f7b", "scan-h3f-w.json", "sp24-w-f7b-L3"), ("a12", "scan-h3d-s.json", "sp12-L3d-L3"),
                         ("a36", "scan-h3d-s.json", "sp36-L3d-L3"), ("w48sp", "scan-h3b-w.json", "sp48-w-L3dx-L3"), ("w16", "scan-h3b-w.json", "t16-w-L3dx-L3"),
                         ("w71", "scan-h3b-w.json", "e71-w-L3dx-L3")):
        D[pre] = scan_numbers(pre, "amd", js, tag)
    for pre, tag in (("iw24", "i-t24-w-L3"), ("ia24", "i-t24-all-L3"), ("iw12", "i-t12-w-L3"), ("iw36", "i-t36-w-L3"), ("iw48", "i-t48-w-L3"), ("iw24p", "i-t24-w-P8-L3"),
                     ("is24", "i-t24-s-x-L3"), ("iw24s512", "i-t24-w-sq512-L3")):
        D[pre] = scan_numbers(pre, "intel", "read-out of the mirror list (hello/list-3b35-h3.txt)", tag)
    NAMED = ("w48", "w12", "w24", "w36", "d211x", "w24r", "w24p", "w24s512", "six4", "q24", "s24", "w24f3f", "w24f1f", "w24f77", "w24f7b", "w48sp", "w16", "w71")
    two = [D[k] for k in ("w24", "w24r") if D.get(k)]
    ok2 = len(two) == 2
    ca, cb = curve(D.get("w24")), curve(D.get("w24r"))
    r = corr(ca, cb)
    how2 = "scans sp24-w-L3dx-L3 (scan-h3d-w.json) and r2-sp24-w-L3 (scan-h3e-w.json): "
    P("w24_corr", ("%.3f" % r) if r is not None else None, "scans_amd", how2 + "Pearson correlation of tot_pct over the 64 offsets")
    P("w24_max2", ("%+.2f and %+.2f %%" % tuple(x["r"]["max_pct"] for x in two)) if ok2 else None, "scans_amd", how2 + "max_pct of each")
    P("w24_min2", ("%+.2f and %+.2f %%" % tuple(x["r"]["min_pct"] for x in two)) if ok2 else None, "scans_amd", how2 + "min_pct of each")
    P("w24_slow_union", ranges(sorted(set(two[0]["slow"]) | set(two[1]["slow"]))) if ok2 else None, "scans_amd", how2 + "offsets with slow = true in one of the two")
    P("w24_slow_common", ranges(sorted(set(two[0]["slow"]) & set(two[1]["slow"]))) if ok2 else None, "scans_amd", how2 + "offsets with slow = true in both")
    P("w24_low_at", ranges(sorted(o for o in ca if o in cb and ca[o] < -0.5 and cb[o] < -0.5)) if ok2 else None, "scans_amd", how2 + "offsets with tot_pct below -0.5 in both")
    wal = [D[k] for k in ("w24", "w24r", "w24s512", "w24f3f", "w24f77", "w24f7b") if D.get(k) and D[k]["slow"]]
    D["w_alone_slow"] = wal
    howw = "the W-alone scans with 24 threads of the chains 3d, 3e and 3f that have a row with slow = true (tags sp24-w-L3dx, r2-sp24-w, sp24-w-sq512, sp24-w-f3f, sp24-w-f77, sp24-w-f7b): "
    P("wslow_n", f_int(len(wal)) if wal else None, "scans_amd", howw + "count")
    P("wslow_max_rng", ("%+.2f to %+.2f %%" % (min(x["r"]["max_pct"] for x in wal), max(x["r"]["max_pct"] for x in wal))) if wal else None, "scans_amd",
      howw + "lowest and highest max_pct")
    # the layout of tron main in the test program: S, Q and the exp results in place, all at one common offset
    lay = [D[k] for k in ("a24", "a24r", "a24r3") if D.get(k)]
    D["layout_runs"] = lay
    howl = "scans sp24-L3d-L3, r2-sp24-all-L3, r3-sp24-all-L3: "
    peaks = [x["max_row"][x["by"]] for x in lay]
    cs = [curve(x) for x in lay]
    rr = [corr(cs[i], cs[j]) for i in range(len(cs)) for j in range(i + 1, len(cs))]
    P("lay_runs", f_int(len(lay)) if lay else None, "scans_amd", howl + "count")
    P("lay_peak_at", ", ".join(f_int(o) for o in sorted(set(peaks))) if lay else None, "scans_amd", howl + "offset of the row with the highest tot_pct, each scan")
    P("lay_peak_rng", ("%+.2f to %+.2f %%" % (min(x["r"]["max_pct"] for x in lay), max(x["r"]["max_pct"] for x in lay))) if lay else None, "scans_amd", howl + "lowest and highest max_pct")
    P("lay_corr_rng", ("%.3f to %.3f" % (min(rr), max(rr))) if rr and None not in rr else None, "scans_amd", howl + "Pearson correlation of tot_pct, each pair of scans")
    P("lay_slow", f_int(sum(len(x["slow"]) for x in lay)) if lay else None, "scans_amd", howl + "rows with slow = true")
    hi_all = sorted(o for o in (cs[0] if cs else {}) if all(o in c and c[o] > 0.4 for c in cs))
    lo_all = sorted(o for o in (cs[0] if cs else {}) if all(o in c and c[o] < -0.2 for c in cs))
    P("lay_high_at", ranges(hi_all) if lay else None, "scans_amd", howl + "offsets with tot_pct above +0.4 in every scan")
    P("lay_low_at", ranges(lo_all) if lay else None, "scans_amd", howl + "offsets with tot_pct below -0.2 in every scan")
    m = re.search(r"tron row loop: about ([\d.]+) us per visit", md)
    P("rec_tron_loop", (m.group(1) + " us") if m else None, "record", "state row \"kvhello chain 3d: design\": the row loop of tron for each visit")

    # -- block times of the row loop (a block is 16 rows), from the raw output of three scans
    cnt2 = I.json("counters_L3b")
    D["counters"]["L3b"] = (cnt2, counter_table(cnt2)) if cnt2 else None
    slow_w = fast_w = None
    if cnt2:
        fast_w = int(cnt2["ref"])
        slow_w = next((int(o) for o in cnt2["offsets"] if int(o) != fast_w), None)
    elif D.get("w24"):
        slow_w, fast_w = D["w24"]["max_row"]["w"], D["w24"]["min_row"]["w"]
    D["slow_w"], D["fast_w"] = slow_w, fast_w
    P("slow_w", f_int(slow_w) if slow_w is not None else None, "counters_L3b", "offsets: the offset that is not the reference")
    P("fast_w", f_int(fast_w) if fast_w is not None else None, "counters_L3b", "ref (the reference offset)")
    blk = {k: read_blocks(I, key) for k, key in (("run1", "raw_w24_run1"), ("run2", "raw_w24_run2"), ("req", "raw_w24_request"))}
    D["blocks"] = blk
    pair = lambda b: (b[slow_w], b[fast_w]) if b and slow_w in b and fast_w in b else None
    p1, p2, p3 = pair(blk["run1"]), pair(blk["run2"]), pair(blk["req"])
    howb = "mean over the repetitions of (ticks of the block / visits) x ns for each tick, W at the slow and at the fast offset of the counter chain"
    pcts = lambda f: [100.0 * (f(a) / f(b) - 1.0) for a, b in (p1, p2)] if p1 and p2 else None
    later, first = pcts(lambda e: e["later"]), pcts(lambda e: e["b"][0])
    P("blk_later_pct2", ("%+.1f and %+.1f %%" % tuple(later)) if later else None, "raw_w24_run1", "columns b1 to b3 of the two raw files (raw_w24_run1, raw_w24_run2): " + howb)
    P("blk_first_pct2", ("%+.1f and %+.1f %%" % tuple(first)) if first else None, "raw_w24_run1", "column b0 of the two raw files (raw_w24_run1, raw_w24_run2): " + howb)
    P("blk_later_ns", ("%.1f against %.1f ns" % (p2[0]["later"], p2[1]["later"])) if p2 else None, "raw_w24_run2", "columns b1 to b3: " + howb)
    P("blk_first_ns", ("%.1f against %.1f ns" % (p2[0]["b"][0], p2[1]["b"][0])) if p2 else None, "raw_w24_run2", "column b0: " + howb)
    P("blk_req_pct", ("%+.1f %%" % (100.0 * (p3[0]["later"] / p3[1]["later"] - 1.0))) if p3 else None, "raw_w24_request", "columns b1 to b3: " + howb)
    rl = [e["later"] for e in (blk["req"] or {}).values()]
    P("blk_req_rng", ("%.1f to %.1f ns" % (min(rl), max(rl))) if rl else None, "raw_w24_request", "columns b1 to b3: lowest and highest mean of the 64 offsets")

    # -- counters of chain 2: kvhello level 3, 24 threads, W at the slow against the fast offset
    def c2v(ev):
        t = (D["counters"]["L3b"] or (None, {}))[1].get(ev)
        return (t["mean"].get(str(slow_w)), t["mean"].get(str(fast_w))) if t else None
    vis = (cnt2 or {}).get("visit_ns", {})
    vs, vf = vis.get(str(slow_w)), vis.get(str(fast_w))
    P("c2_visit", ("%s against %s ns" % (f_num(vs), f_num(vf))) if vs and vf else None, "counters_L3b", "visit_ns at the two offsets")
    P("c2_visit_pct", f_pct(100.0 * (vs / vf - 1.0), 1) if vs and vf else None, "counters_L3b", "visit_ns: slow offset against fast offset")
    for name, ev, fmt in (("c2_cycles", "cycles", "%.0f"), ("c2_l2miss", "l2_cache_req_stat.ls_rd_blk_c", "%.2f"), ("c2_pfmem", "ls_hw_pf_dc_fills.dram_io_near", "%.2f"),
                          ("c2_dmem", "ls_dmnd_fills_from_sys.dram_io_near", "%.2f"), ("c2_tlb", "ls_l1_d_tlb_miss.all", "%.4f"), ("c2_wait", "ex_no_retire.load_not_complete", "%.0f"),
                          ("c2_stride", "l2_pf_hit_l2.l1_stride", "%.2f"), ("c2_stream", "l2_pf_miss_l2_l3.l1_stream", "%.2f")):
        v = c2v(ev)
        okv = bool(v and v[0] is not None and v[1] is not None)
        P(name, ((fmt + " against " + fmt) % v) if okv else None, "counters_L3b", "events.%s: mean of the passes, slow offset against fast offset, for each 1,000 stores" % ev)
        P(name + "_pct", f_pct(100.0 * (v[0] / v[1] - 1.0), 1) if okv and v[1] else None, "counters_L3b", "events.%s: slow offset against fast offset" % ev)

    # -- samples of chain 2: K-row loads by block, the captures of one side pooled
    smp2 = I.json("samples_L3b")
    D["samples"]["L3b"] = smp2
    i2 = {}
    for side in ("slow", "fast"):
        caps = [v for lab, v in (smp2 or {}).items() if lab.startswith(side)]
        if not caps:
            continue
        acc = {"n": 0, "tlb": 0.0, "all": 0.0, "first_n": 0, "first": 0.0, "later_n": 0, "later": 0.0, "lat": 0.0, "l2": 0.0, "runs_later": [], "runs_all": [], "caps": len(caps)}
        for v in caps:
            k, bb = v["k"], v["by_block"]
            acc["n"] += k["n"]
            acc["tlb"] += k["n"] * (k["l1tlb_pct"] + k["l2tlb_pct"]) / 100.0
            acc["all"] += k["n"] * k["miss_pct"] / 100.0
            acc["runs_all"].append(k["miss_pct"])
            acc["first_n"] += bb["0"]["n"]
            acc["first"] += bb["0"]["n"] * bb["0"]["miss_pct"] / 100.0
            ln = lm = 0.0
            for b in ("1", "2", "3"):
                mb = bb[b]["n"] * bb[b]["miss_pct"] / 100.0
                ln += bb[b]["n"]
                lm += mb
                acc["lat"] += mb * bb[b]["miss_lat"]
                acc["l2"] += mb * bb[b]["l2miss_pct_of_miss"] / 100.0
            acc["later_n"] += int(ln)
            acc["later"] += lm
            acc["runs_later"].append(100.0 * lm / ln)
        i2[side] = acc
    D["i2"] = i2
    hows = "by_block 1 to 3 of the captures of one side, pooled (n x miss_pct summed, divided by n summed)"
    for side in ("slow", "fast"):
        a = i2.get(side)
        P("i2_later_" + side, f_share(100.0 * a["later"] / a["later_n"]) if a else None, "samples_L3b", "%s side: %s" % (side, hows))
        P("i2_later_runs_" + side, " and ".join("%.2f %%" % x for x in a["runs_later"]) if a else None, "samples_L3b", "%s side: by_block 1 to 3, each capture" % side)
        P("i2_first_" + side, f_share(100.0 * a["first"] / a["first_n"]) if a else None, "samples_L3b", "%s side: by_block 0 of the captures, pooled" % side)
        P("i2_all_" + side, f_share(100.0 * a["all"] / a["n"]) if a else None, "samples_L3b", "%s side: k.miss_pct of the captures, pooled" % side)
        P("i2_wait_" + side, ("%.0f cycles" % (a["lat"] / a["later"])) if a and a["later"] else None, "samples_L3b", "%s side: by_block 1 to 3, miss_lat weighted by the misses" % side)
        P("i2_l2_" + side, ("%.0f %%" % (100.0 * a["l2"] / a["later"])) if a and a["later"] else None, "samples_L3b", "%s side: by_block 1 to 3, l2miss_pct_of_miss weighted by the misses" % side)
    both_i2 = len(i2) == 2
    P("i2_n", f_int(sum(a["n"] for a in i2.values())) if both_i2 else None, "samples_L3b", "k.n of the captures, summed")
    P("i2_tlb", f_int(sum(a["tlb"] for a in i2.values())) if both_i2 else None, "samples_L3b", "k.n x (k.l1tlb_pct + k.l2tlb_pct) / 100 of the captures, summed")
    P("i2_captures", f_int(sum(a["caps"] for a in i2.values())) if both_i2 else None, "samples_L3b", "count of captures")
    P("i2_later_ratio", ("%.1f times" % ((i2["slow"]["later"] / i2["slow"]["later_n"]) / (i2["fast"]["later"] / i2["fast"]["later_n"]))) if both_i2 else None, "samples_L3b",
      "later-block miss share of the slow side divided by that of the fast side")

    # -- the new K-row captures on tron itself (pending until their read-outs exist)
    for short, key in (("kc_a", "tron_capture_amd"), ("kc_i", "tron_capture_intel")):
        kc = read_kcap(I, key)
        D[short] = kc
        for side in ("slow", "fast"):
            a = (kc or {}).get(side)
            P("%s_%s_miss" % (short, side), f_share(100.0 * a["miss"] / a["n"]) if a else None, key, "summary_op.k.%s: miss / n" % side)
            P("%s_%s_tlb" % (short, side), f_share(100.0 * a["l1tlb"] / a["n"], 3) if a else None, key, "summary_op.k.%s: l1tlb / n" % side)
            P("%s_%s_n" % (short, side), f_int(a["n"]) if a else None, key, "summary_op.k.%s.n" % side)
            P("%s_%s_tlb_n" % (short, side), ("%s of %s" % (f_int(a["l1tlb"]), f_int(a["n"]))) if a else None, key, "summary_op.k.%s: l1tlb and n" % side)
            P("%s_%s_wait" % (short, side), ("%.2f cycles" % a["wait"]) if a and a["wait"] is not None else None, key, "summary_op.k.%s: lat / n" % side)
            P("%s_%s_tlbwait" % (short, side), ("%.4f cycles" % a["tlbwait"]) if a and a["tlbwait"] is not None else None, key, "summary_op.k.%s: tlblat / n" % side)
        P(short + "_problems", f_int(len(kc["problems"])) if kc else None, key, "problems: count")
        P(short + "_l2tlb", f_int(kc["slow"]["l2tlb"] + kc["fast"]["l2tlb"]) if kc else None, key, "summary_op.k: l2tlb of both sides, summed")
        P(short + "_day", kc["day"] if kc else None, key, "runs.windows.start: the day (UTC) of the earliest window")
        P(short + "_runs_side", (f_int(kc["runs"]["slow"]) if kc["runs"]["slow"] == kc["runs"]["fast"] else "%d and %d" % (kc["runs"]["slow"], kc["runs"]["fast"])) if kc else None,
          key, "runs: count of the runs of each side")
        ksl, kfa = (kc or {}).get("slow"), (kc or {}).get("fast")
        P(short + "_miss_ratio", ("%.1f times" % ((ksl["miss"] / ksl["n"]) / (kfa["miss"] / kfa["n"]))) if kc and kfa["miss"] else None, key, "summary_op.k: miss / n, slow divided by fast")
        rate = (kc or {}).get("rate") or {}
        rs, rf = rate.get("slow"), rate.get("fast")
        P(short + "_rate", ("%.2f against %.2f tokens per second and user" % (rs, rf)) if rs and rf else None, key, "rate_rounds_1_2: slow and fast")
        P(short + "_rate_pct", f_pct(100.0 * (rs / rf - 1.0)) if rs and rf else None, key, "rate_rounds_1_2: slow against fast")
        # the three TLB tests of the rule that the capture record fixed before the first run (T1, T2, T3)
        small = []
        for c in KCAP_SMALL:
            v = ((kc or {}).get("cls") or {}).get(c)
            if v and v["slow"]["n"] and v["fast"]["n"]:
                small.append((100.0 * v["slow"]["l1tlb"] / v["slow"]["n"], 100.0 * v["fast"]["l1tlb"] / v["fast"]["n"], c))
        top = max(small) if small else None
        tv = (kc["cls"][top[2]] if top else None)
        P(short + "_t2", ("%.2f %% against %.2f %%" % (top[0], top[1])) if top else None, key,
          "summary_op, classes q, s, sl, ss and fill: l1tlb / n of the class with the highest share at the slow side (%s), slow against fast" % (top[2] if top else "none"))
        P(short + "_t2_n", ("%s of %s against %s of %s" % (f_int(tv["slow"]["l1tlb"]), f_int(tv["slow"]["n"]), f_int(tv["fast"]["l1tlb"]), f_int(tv["fast"]["n"]))) if top else None, key,
          "summary_op.%s: l1tlb and n, slow against fast" % (top[2] if top else "none"))
        P(short + "_t2_slow", ("%.2f %%" % top[0]) if top else None, key, "summary_op.%s.slow: l1tlb / n" % (top[2] if top else "none"))
        tl = {ev: c for ev, c in ((kc or {}).get("counters") or {}).items() if "tlb" in ev}
        P(short + "_t3_n", f_int(len(tl)) if tl else None, key, "counters: count of the events with tlb in the name")
        P(short + "_t3_rng", ("%.2f to %.2f" % (min(c["ratio"] for c in tl.values()), max(c["ratio"] for c in tl.values()))) if tl else None, key,
          "counters, events with tlb in the name: mean of the slow values divided by the mean of the fast values, lowest and highest event")
        if kc:
            kc["small"], kc["tlb_counters"] = small, tl
            t1 = 100.0 * ksl["l1tlb"] / ksl["n"] > 1.0 and 100.0 * kfa["l1tlb"] / kfa["n"] <= 1.0
            t2 = any(a > 1.0 and b <= 1.0 for a, b, _ in small)
            t3 = any(c["sep"] and (c["ratio"] > 1.2 or c["ratio"] < 1.0 / 1.2) for c in tl.values())
            kc["tlb_tests"] = [n for n, v in (("T1", t1), ("T2", t2), ("T3", t3)) if v]
            kc["rate_lower"] = bool(rs and rf and rs < rf)
        for name, ev in (("stride", "l2_pf_hit_l2.l1_stride"), ("rdblk", "l2_cache_req_stat.ls_rd_blk_c")):
            c = ((kc or {}).get("counters") or {}).get(ev)
            P("%s_%s_pct" % (short, name), f_pct(100.0 * (c["ratio"] - 1.0), 1) if c else None, key, "counters.%s: mean of the slow values against the mean of the fast values" % ev)
            P("%s_%s_sep" % (short, name), ("separated" if c["sep"] else "not separated") if c else None, key,
              "counters.%s.separated: the values of one side do not overlap the values of the other side" % ev)
            P("%s_%s_counted" % (short, name), ("%.0f %%" % min(c["counted"])) if c and c["counted"] else None, key,
              "counters.%s.counted_percent: the lowest share of the window in which the counter ran (below 100, perf scaled the count)" % ev)

    # -- sample chain 2 sorted by small array: share of the sampled accesses that missed the first-level cache
    arr = I.json("samples_arrays_L3b")
    D["arrays"] = arr
    for pre, name, kind in (("arr_w_st", "W", "st"), ("arr_s_st", "S", "st"), ("arr_s_ld", "S", "ld"), ("arr_q_st", "Q", "st")):
        for side in ("slow", "fast"):
            vals = [100.0 * v[name][kind + "_miss"] / v[name][kind] for lab, v in (arr or {}).items() if lab.startswith(side) and v.get(name) and v[name].get(kind)]
            P("%s_%s" % (pre, side), (" and ".join("%.2f" % x for x in vals) + " %") if vals else None, "samples_arrays_L3b",
              "captures of the %s side, array %s: %s_miss / %s" % (side, name, kind, kind))

    # -- chain 3g: the map of the W effect (one scan for each offset of S)
    mp = I.json("map_3g")
    maps = sorted((mp or {}).get("scans", []), key=lambda x: x["s"])
    D["maps"] = maps
    D["map_by"] = (mp or {}).get("by_distance", [])
    P("map_scans", f_int(len(maps)) if maps else None, "map_3g", "scans: count")
    P("map_with_slow", f_int(sum(1 for x in maps if x["slow"])) if maps else None, "map_3g", "scans with one or more offsets in the list slow")
    P("map_explained", f_share((mp or {}).get("explained_pct", {}).get("sum"), 1) if maps else None, "map_3g", "explained_pct.sum")
    bd = [e for e in (mp or {}).get("by_distance", []) if e["mean"] > 0.9]
    P("map_dist_at", ranges([e["distance"] for e in bd]) if bd else None, "map_3g", "by_distance: the distances whose mean is above +0.9 %")
    P("map_dist_rng", ("%+.2f to %+.2f %%" % (min(e["mean"] for e in bd), max(e["mean"] for e in bd))) if bd else None, "map_3g", "by_distance: lowest and highest mean of these distances")
    for pre, js, tag in (("scr0", "scan-h3h-w.json", "scr0-w-L3"), ("scr2048", "scan-h3h-w.json", "scr2048-w-L3"), ("scr3072", "scan-h3h-w.json", "scr3072-w-L3"),
                         ("scr3072a", "scan-h3h-s.json", "scr3072-all-L3")):
        D[pre] = scan_numbers(pre, "amd", js, tag)
    NAMED = NAMED + ("scr0", "scr2048", "scr3072")
    cells = [e["tot_pct"] for x in maps for e in x["rows"]]
    P("map_cells", f_int(len(cells)) if cells else None, "map_3g", "scans x rows: count of the placements")
    P("map_max", f_pct(max(cells)) if cells else None, "map_3g", "rows.tot_pct: the highest placement")
    P("map_min", f_pct(min(cells)) if cells else None, "map_3g", "rows.tot_pct: the lowest placement")
    P("map_ns_rng", ("%s to %s ns" % (f_int(min(x["ref_tot_ns"] for x in maps)), f_int(max(x["ref_tot_ns"] for x in maps)))) if maps else None, "map_3g",
      "scans.ref_tot_ns: lowest and highest median visit time")
    P("map_explained_d", f_share((mp or {}).get("explained_pct", {}).get("distance"), 1) if maps else None, "map_3g", "explained_pct.distance")
    P("map_explained_w", f_share((mp or {}).get("explained_pct", {}).get("w"), 1) if maps else None, "map_3g", "explained_pct.w")
    span = [e for e in (mp or {}).get("by_distance", []) if bd and bd[0]["distance"] <= e["distance"] <= bd[-1]["distance"]]
    P("map_dist_span", ("%s to %s" % (f_int(span[0]["distance"]), f_int(span[-1]["distance"]))) if span else None, "map_3g",
      "by_distance: from the first to the last distance whose mean is above +0.9 %")
    P("map_span_rng", ("%+.2f to %+.2f %%" % (min(e["mean"] for e in span), max(e["mean"] for e in span))) if span else None, "map_3g",
      "by_distance: lowest and highest mean of all distances inside that span")
    gap = [e for e in span if e["mean"] <= 0.9]
    P("map_gap_at", ranges([e["distance"] for e in gap]) if gap else None, "map_3g", "by_distance: the distances inside the span whose mean is not above +0.9 %")
    P("map_gap_rng", ("%+.2f to %+.2f %%" % (min(e["mean"] for e in gap), max(e["mean"] for e in gap))) if gap else None, "map_3g", "by_distance: lowest and highest mean of these distances")
    band, run = [], []
    for e in sorted((mp or {}).get("by_distance", []), key=lambda e: e["distance"]):
        if e.get("w_mean") is not None and e["w_mean"] < -0.4:
            run.append(e)
            band = run if len(run) > len(band) else band
        else:
            run = []
    P("map_band_at", ranges([e["distance"] for e in band]) if band else None, "map_3g",
      "by_distance: the longest run of neighbouring offsets of W whose mean over the scans (w_mean) is below -0.4 %")
    P("map_band_rng", ("%.2f to %.2f %%" % (-max(e["w_mean"] for e in band), -min(e["w_mean"] for e in band))) if band else None, "map_3g",
      "by_distance.w_mean of these offsets: smallest and largest gain, sign dropped")
    m = re.search(r"tron showed the high level at fixed offsets ([\d,]+ to [\d,]+) of the softmax array", md)
    P("rec_tron_fixed", m.group(1) if m else None, "record", "state row \"kvhello chain 3g (map): result\": the fixed offsets of tron's own tests of 2026-12-01")

    # -- chain 3i: what the W effect needs from the memory, the area size, the kind of the small arrays and the walk
    for pre, tag in (("mh1g", "m-h1g-L3"), ("mthp", "m-thp-L3"), ("m4k", "m-4k-L3"), ("b1024", "b1024-L3"), ("b256", "b256-L3"), ("pstack", "p-stack-L3"),
                     ("pheap", "p-heap-L3"), ("near", "near-L3")):
        D[pre] = scan_numbers(pre, "amd", "scan-h3i-w.json", tag)
    NAMED = NAMED + ("mh1g", "pstack", "pheap", "near")
    tt = I.text("raw_thp") or ""
    rss, ahp = re.search(r"# map\s+Rss:\s+(\d+) kB", tt), re.search(r"# map\s+AnonHugePages:\s+(\d+) kB", tt)
    P("thp_share", ("%.0f %%" % (100.0 * int(ahp.group(1)) / int(rss.group(1)))) if rss and ahp and int(rss.group(1)) else None, "raw_thp",
      "lines \"# map AnonHugePages\" and \"# map Rss\": the share of the mapping that lies on 2 MiB pages")

    # -- the short program kvmini: one text file for each run of a run script, one build for each file
    KM = read_kvminis(I, md)
    D["kvmini"] = KM
    src = I.text("kvmini_src")
    P("kmini_lines", f_int(src.count("\n")) if src else None, "kvmini_src", "count of the lines of the file")
    by_build = {}
    for k in KM["amd"]:
        by_build.setdefault(k["build"], k)
    fin = next((k for k in KM["amd"] if k["path"] == I.path("kvmini_final_amd")), None)
    km = {"b1": km_pick(by_build.get("build 1")), "b2": km_pick(by_build.get("build 2")), "b3": km_pick(by_build.get("build 3")), "final": km_pick(fin),
          "intel": km_pick(KM["intel"][0] if KM["intel"] else None)}
    D["km"] = km
    if KM["amd"] and not km["b3"]:
        warn("No kvmini output file carries the binary that the record names as build 3. The numbers of item 5 read \"pending\".")

    def km_numbers(pre, key, pk):
        """The numbers that every kvmini output file gives (pre = prefix of the names)."""
        d = (pk or {}).get("default") or []
        how = "%s: " % (pk["file"]["file"] if pk else "the output file")
        dp = [x["diff_pct"] for x in d]
        P(pre + "_runs", f_int(len(d)) if d else None, key, how + "count of the sections with W at two offsets and 24 threads")
        P(pre + "_pcts", (", ".join("%+.2f" % v for v in dp[:-1]) + (" and " if len(dp) > 1 else "") + "%+.2f %%" % dp[-1]) if dp else None, key,
          how + "\"difference of the visit time\" in percent, the sections with 24 threads in file order")
        P(pre + "_rng", f_rng(min(dp), max(dp)) if dp else None, key, how + "\"difference of the visit time\" in percent, lowest and highest of the sections with 24 threads")
        P(pre + "_smv", (f_num(d[0]["slow"]["smv"]) + " ns") if d else None, key, how + "column softmax+V of the first section, first line")
        for name, role in (("control", "control"), ("req", "request"), ("t1", "t1"), ("t12", "t12")):
            x = (pk or {}).get(role)
            P("%s_%s" % (pre, name), f_pct(x["diff_pct"]) if x else None, key, how + "\"difference of the visit time\" of the section \"%s\"" % (x["title"] if x else role))
        t48 = (pk or {}).get("t48") or []
        P(pre + "_t48", " and ".join(f_pct(x["diff_pct"]) for x in t48) if t48 else None, key, how + "\"difference of the visit time\" of the sections with 48 threads")

    km_numbers("km", "kvmini_amd", km["b3"])
    km_numbers("kb1", "kvmini_amd", km["b1"])
    km_numbers("kb2", "kvmini_amd", km["b2"])
    km_numbers("kmf", "kvmini_final_amd", km["final"])
    km_numbers("kmi", "kvmini_intel", km["intel"])
    b3 = km["b3"]
    d3 = (b3 or {}).get("default") or []
    how3 = "%s: " % (b3["file"]["file"] if b3 else "the output file of build 3")
    x0 = d3[0] if d3 else None
    P("km_ns", (", ".join("%+.1f" % x["diff_ns"] for x in d3[:-1]) + " and %+.1f ns" % d3[-1]["diff_ns"]) if len(d3) > 1 else None, "kvmini_amd",
      how3 + "\"difference of the visit time\" in ns, the sections with 24 threads")
    P("km_se_rng", ("%.2f to %.2f %%" % (min(x["se_pct"] for x in d3), max(x["se_pct"] for x in d3))) if d3 else None, "kvmini_amd", how3 + "standard error of the sections with 24 threads")
    P("km_row", ("%s against %s ns" % (f_num(x0["slow"]["row"]), f_num(x0["fast"]["row"]))) if x0 else None, "kvmini_amd", how3 + "column \"row loop\" of the first section, both lines")
    P("km_row_pct", f_pct(100.0 * (x0["slow"]["row"] / x0["fast"]["row"] - 1.0), 1) if x0 else None, "kvmini_amd", how3 + "column \"row loop\" of the first section, first line against second line")
    P("km_smv2", ("%s against %s ns" % (f_num(x0["slow"]["smv"]), f_num(x0["fast"]["smv"]))) if x0 else None, "kvmini_amd", how3 + "column softmax+V of the first section, both lines")
    P("km_slow_w", f_int(x0["slow"]["w"]) if x0 else None, "kvmini_amd", how3 + "offset of W in the first line of the first section")
    P("km_fast_w", f_int(x0["fast"]["w"]) if x0 else None, "kvmini_amd", how3 + "offset of W in the second line of the first section")
    P("km_s_off", f_int(x0["s_off"]) if x0 and x0["s_off"] is not None else None, "kvmini_amd", how3 + "\"S and Q at offset\" of the first section")
    P("km_above", f_int(x0["slow"]["w"] - x0["s_off"]) if x0 and x0["s_off"] is not None else None, "kvmini_amd", how3 + "offset of W in the first line minus the offset of S")
    P("km_below", f_int(x0["s_off"] - x0["fast"]["w"]) if x0 and x0["s_off"] is not None else None, "kvmini_amd", how3 + "offset of S minus the offset of W in the second line")
    P("km_threads", f_int(x0["threads"]) if x0 else None, "kvmini_amd", how3 + "thread count of the first section")
    P("km_rounds", f_int(x0["rounds"]) if x0 else None, "kvmini_amd", how3 + "rounds of the first section")
    P("km_load", b3["file"]["loadavg"] if b3 else None, "kvmini_amd", how3 + "line \"load average\", first value")
    t48 = ((b3 or {}).get("t48") or [None])[0]
    P("km_t48_smv", ("%s against %s ns" % (f_num(t48["slow"]["smv"]), f_num(t48["fast"]["smv"]))) if t48 else None, "kvmini_amd", how3 + "column softmax+V of the section with 48 threads")
    P("km_t48_row_pct", f_pct(100.0 * (t48["slow"]["row"] / t48["fast"]["row"] - 1.0), 1) if t48 else None, "kvmini_amd", how3 + "column \"row loop\" of the section with 48 threads, first against second line")
    secs3 = ""
    if b3 and b3["file"]["start"] and b3["file"]["end"]:
        ts = lambda v: time.mktime(time.strptime(v, "%Y-%m-%dT%H:%M:%SZ"))
        secs3 = "%d s" % round(ts(b3["file"]["end"]) - ts(b3["file"]["start"]))
    P("km_secs", secs3 or None, "kvmini_amd", how3 + "line \"end\" minus line \"start\"")
    P("km_sections", f_int(len(b3["file"]["sections"])) if b3 else None, "kvmini_amd", how3 + "count of the sections")
    fin = km["final"]
    howf = "%s: " % (fin["file"]["file"] if fin else "the output file of the second set of runs")
    lab = (fin or {}).get("lab") or {}
    pcts = lambda ss: (", ".join("%+.2f" % x["diff_pct"] for x in ss[:-1]) + (" and " if len(ss) > 1 else "") + "%+.2f %%" % ss[-1]["diff_pct"]) if ss else None
    xs = [x for prog in sorted(lab) if re.match(r"kvmini\.x\d", prog) for x in lab[prog]]
    P("klab_builds", f_int(len([q for q in lab if re.match(r"kvmini\.x\d", q)])) if xs else None, "kvmini_final_amd", howf + "count of the programs kvmini.x1 to kvmini.x5 with sections")
    P("klab_runs", f_int(len(xs)) if xs else None, "kvmini_final_amd", howf + "count of the sections of these programs")
    P("klab_rng", f_rng(min(x["diff_pct"] for x in xs), max(x["diff_pct"] for x in xs)) if xs else None, "kvmini_final_amd",
      howf + "\"difference of the visit time\" of the sections of kvmini.x1 to kvmini.x5, lowest and highest")
    for prog in ("kvmini.v0", "kvmini.x1", "kvmini.x2", "kvmini.x3", "kvmini.x4", "kvmini.x5", "kvmini.wrev"):
        ss = lab.get(prog) or []
        short = prog.split(".")[1]
        P("k%s_pcts" % short, pcts(ss), "kvmini_final_amd", howf + "\"difference of the visit time\" of the sections of %s, in file order" % prog)
        P("k%s_runs" % short, f_int(len(ss)) if ss else None, "kvmini_final_amd", howf + "count of the sections of %s with W at two offsets" % prog)
        P("k%s_rng" % short, f_rng(min(x["diff_pct"] for x in ss), max(x["diff_pct"] for x in ss)) if ss else None, "kvmini_final_amd",
          howf + "\"difference of the visit time\" of the sections of %s, lowest and highest" % prog)
        P("k%s_smv" % short, ("%s to %s ns" % (f_num(min(x["slow"]["smv"] for x in ss)), f_num(max(x["slow"]["smv"] for x in ss)))) if ss else None, "kvmini_final_amd",
          howf + "column softmax+V of the sections of %s, first line, lowest and highest" % prog)
        P("k%s_row_ns" % short, ns_diffs(ss, "row"), "kvmini_final_amd", howf + "column row loop of the sections of %s: first line minus second line" % prog)
        P("k%s_smv_ns" % short, ns_diffs(ss, "smv"), "kvmini_final_amd", howf + "column softmax+V of the sections of %s: first line minus second line" % prog)
    fd = (fin or {}).get("default") or []
    P("kmf_row_ns", ns_diffs(fd, "row"), "kvmini_final_amd", howf + "column row loop of the sections of the final build: first line minus second line")
    P("kmf_smv_ns", ns_diffs(fd, "smv"), "kvmini_final_amd", howf + "column softmax+V of the sections of the final build: first line minus second line")
    it0 = ((km.get("intel") or {}).get("default") or [None])[0]
    P("kmi_visit", ("%s ns" % f_int(it0["fast"]["visit"])) if it0 else None, "kvmini_intel", "first section: column visit, second line (W at the fast offset)")
    P("kmf_visit", ("%s ns" % f_int(fd[0]["fast"]["visit"])) if fd else None, "kvmini_final_amd", howf + "first section of the final build: column visit, second line")
    P("kmi_visit_x", ("%.1f times" % (it0["fast"]["visit"] / fd[0]["fast"]["visit"])) if it0 and fd else None, "kvmini_intel",
      "column visit of the first section, second line, divided by the same value of the final build on the AMD machine")
    P("kmf_smv_rng", ("%s to %s ns" % (f_num(min(x["slow"]["smv"] for x in fd)), f_num(max(x["slow"]["smv"] for x in fd)))) if fd else None, "kvmini_final_amd",
      howf + "column softmax+V of the three sections of kvmini with 24 threads, first line, lowest and highest")
    P("kmf_se_rng", ("%.2f to %.2f %%" % (min(x["se_pct"] for x in fd), max(x["se_pct"] for x in fd))) if fd else None, "kvmini_final_amd", howf + "standard error of the three sections of kvmini")
    P("kmf_load", " ".join(fin["file"]["loadavg3"]) if fin and fin["file"]["loadavg3"] else None, "kvmini_final_amd", howf + "line \"load average\": 1, 5 and 15 minutes")
    P("kmf_load1", fin["file"]["loadavg"] if fin else None, "kvmini_final_amd", howf + "line \"load average\", first value")
    fsecs = ""
    if fin and fin["file"]["start"] and fin["file"]["end"]:
        ts = lambda v: time.mktime(time.strptime(v, "%Y-%m-%dT%H:%M:%SZ"))
        fsecs = "%d s" % round(ts(fin["file"]["end"]) - ts(fin["file"]["start"]))
    P("kmf_secs", fsecs or None, "kvmini_final_amd", howf + "line \"end\" minus line \"start\"")
    P("kmf_sections", f_int(len(fin["file"]["sections"])) if fin else None, "kvmini_final_amd", howf + "count of the sections")
    P("kmf_programs", f_int(len(fin["file"]["bins"])) if fin and fin["file"]["bins"] else None, "kvmini_final_amd", howf + "count of the lines \"binary\"")
    both = [x["diff_pct"] for x in d3 + fd]
    P("kmall_rng", f_rng(min(both), max(both)) if d3 and fd else None, "kvmini_amd", "the output files of build 3 and of the final build: \"difference of the visit time\" of the "
      "sections of kvmini with 24 threads, lowest and highest")
    P("kmall_runs", f_int(len(both)) if d3 and fd else None, "kvmini_amd", "the output files of build 3 and of the final build: count of these sections")
    # the scan of the final build over the offsets of W, each offset against W at the reference offset
    ksc = {x["slow"]["w"]: x for x in ((fin or {}).get("scan") or [])}
    wsc = {x["slow"]["w"]: x for x in ((fin or {}).get("wrev_scan") or [])}
    D["kscan"], D["wscan"] = ksc, wsc
    kc_curve, wc_curve = {o: x["diff_pct"] for o, x in ksc.items()}, {o: x["diff_pct"] for o, x in wsc.items()}
    P("kscan_n", f_int(len(ksc)) if ksc else None, "kvmini_final_amd", howf + "count of the sections \"kvmini scan\"")
    P("kscan_ref", f_int(next(iter(ksc.values()))["fast"]["w"]) if ksc else None, "kvmini_final_amd", howf + "offset of W in the second line of the sections \"kvmini scan\"")
    P("kscan_rng", f_rng(min(kc_curve.values()), max(kc_curve.values())) if ksc else None, "kvmini_final_amd", howf + "sections \"kvmini scan\": lowest and highest difference")
    high = sorted(o for o, v in kc_curve.items() if v > 1.0)
    P("kscan_high_at", ranges(high, step=128) if high else None, "kvmini_final_amd", howf + "sections \"kvmini scan\": the offsets of W with a difference above +1.0 %")
    P("kscan_high_n", f_int(len(high)) if ksc else None, "kvmini_final_amd", howf + "sections \"kvmini scan\": count of the offsets of W with a difference above +1.0 %")
    P("kscan_high_rng", f_rng(min(kc_curve[o] for o in high), max(kc_curve[o] for o in high)) if high else None, "kvmini_final_amd",
      howf + "sections \"kvmini scan\": lowest and highest difference of these offsets")
    P("kscan_se_rng", ("%.2f to %.2f %%" % (min(x["se_pct"] for x in ksc.values()), max(x["se_pct"] for x in ksc.values()))) if ksc else None, "kvmini_final_amd",
      howf + "sections \"kvmini scan\": lowest and highest standard error")
    P("kscan_ref_ns", ("%s to %s ns" % (f_int(min(x["fast"]["visit"] for x in ksc.values())), f_int(max(x["fast"]["visit"] for x in ksc.values())))) if ksc else None, "kvmini_final_amd",
      howf + "sections \"kvmini scan\": visit time of the second line (W at the reference offset), lowest and highest")
    cl = [(tag, corr(kc_curve, curve(D.get(k)))) for tag, k in (("run 1", "w24"), ("the repeat", "w24r")) if D.get(k) and ksc]
    cl = [(t, c) for t, c in cl if c is not None]
    D["kscan_corr"] = [c for _, c in cl]
    P("kscan_corr", (" and ".join("%.2f" % c for _, c in cl)) if cl else None, "scans_amd", "the two scans of kvhello with W moved alone (24 threads, S and Q at 2,304) against the "
      "sections \"kvmini scan\" of %s: Pearson correlation on the common offsets of W" % (fin["file"]["file"] if fin else "the output file"))
    P("kscan_common", f_int(len(set(kc_curve) & set(curve(D.get("w24r"))))) if ksc and D.get("w24r") else None, "scans_amd", "count of the offsets of W that both scans have")
    P("kwscan_n", f_int(len(wsc)) if wsc else None, "kvmini_final_amd", howf + "count of the sections \"kvmini.wrev scan\"")
    P("kwscan_rng", f_rng(min(wc_curve.values()), max(wc_curve.values())) if wsc else None, "kvmini_final_amd", howf + "sections \"kvmini.wrev scan\": lowest and highest difference")
    P("kwscan_neg", ("%d of %d" % (sum(1 for v in wc_curve.values() if v < 0), len(wsc))) if wsc else None, "kvmini_final_amd",
      howf + "sections \"kvmini.wrev scan\": count of the offsets with a difference below 0")
    P("kwscan_ref_ns", ("%s to %s ns" % (f_int(min(x["fast"]["visit"] for x in wsc.values())), f_int(max(x["fast"]["visit"] for x in wsc.values())))) if wsc else None, "kvmini_final_amd",
      howf + "sections \"kvmini.wrev scan\": visit time of the second line (W at the reference offset), lowest and highest")
    ev = [v for o, v in wc_curve.items() if o % 256 == 0]
    od = [v for o, v in wc_curve.items() if o % 256]
    P("kwscan_even", f_rng(min(ev), max(ev)) if ev else None, "kvmini_final_amd", howf + "sections \"kvmini.wrev scan\": the offsets that are a multiple of 256")
    P("kwscan_odd", f_rng(min(od), max(od)) if od else None, "kvmini_final_amd", howf + "sections \"kvmini.wrev scan\": the other offsets")
    cw = corr(kc_curve, wc_curve) if ksc and wsc else None
    P("kwscan_corr", ("%.2f" % cw) if cw is not None else None, "kvmini_final_amd", howf + "sections \"kvmini scan\" against sections \"kvmini.wrev scan\": Pearson correlation")
    fail = [x["diff_pct"] for key in ("b1", "b2") for x in ((km[key] or {}).get("default") or [])]
    P("kb12_rng", f_rng(min(fail), max(fail)) if fail else None, "kvmini_amd", "the output files of build 1 and build 2: \"difference of the visit time\", lowest and highest of the sections with 24 threads")
    vb = read_vendor_bit(I, "L1Stride")
    D["vendor_stride"] = vb
    P("msr_stride_bit", ("bit %d" % vb[0]) if vb else None, "vendor_amd", "section F.2, table of the bits of MSR C000_0108: the row of L1Stride")

    si = [s for s in S if s["machine"] == "intel"]
    P("hi_scans", f_int(len(si)) if si else None, "scans_intel", "count of scans")
    P("hi_slow", f_int(sum(len(s["slow"]) for s in si)) if si else None, "scans_intel", "rows with slow = true, all scans")
    big = [s for s in si if s["mem"] != "4k"]
    P("hi_max_big", f_pct(max(s["r"]["max_pct"] for s in big)) if big else None, "scans_intel", "highest max_pct of the scans on 1 GiB and 2 MiB pages")
    small = [s for s in si if s["mem"] == "4k"]
    P("hi_max_4k", f_pct(max(s["r"]["max_pct"] for s in small)) if small else None, "scans_intel", "highest max_pct of the scans on 4 KiB pages")
    sa = [s for s in S if s["machine"] == "amd"]
    P("ha_scans", f_int(len(sa)) if sa else None, "scans_amd", "count of scans")
    P("scan_limit", ("%.1f %%" % S[0]["r"]["limit_pct"]) if S else None, "scans_amd", "limit_pct of a scan (the limit of the rule)")
    P("scan_reps", f_int(S[0]["r"]["reps"]) if S else None, "scans_amd", "reps of a scan")
    P("scan_sets", f_int(S[0]["r"]["settings"]) if S else None, "scans_amd", "settings of a scan")
    # level 3 as tron main has it: the exp results are written in place (expsep = 0)
    l3 = [s for s in sa if s["cfg"].get("feat") == "0x7f" and s["cfg"].get("expsep") == "0"]
    D["l3_inplace"] = l3
    P("l3_scans", f_int(len(l3)) if l3 else None, "scans_amd", "scans with feat = 0x7f and expsep = 0: count")
    P("l3_slow", f_int(sum(len(s["slow"]) for s in l3)) if l3 else None, "scans_amd", "scans with feat = 0x7f and expsep = 0: rows with slow = true")
    P("l3_max", f_pct(max(s["r"]["max_pct"] for s in l3)) if l3 else None, "scans_amd", "scans with feat = 0x7f and expsep = 0: highest max_pct")
    P("l3_min", f_pct(min(s["r"]["min_pct"] for s in l3)) if l3 else None, "scans_amd", "scans with feat = 0x7f and expsep = 0: lowest min_pct")
    l3x = [s for s in sa if s["cfg"].get("feat") == "0x7f" and s["cfg"].get("expsep") == "1"]
    D["l3_sep"] = l3x
    with_slow = [s for s in l3x if s["slow"]]
    P("l3x_scans", f_int(len(l3x)) if l3x else None, "scans_amd", "scans with feat = 0x7f and expsep = 1: count")
    P("l3x_with_slow", f_int(len(with_slow)) if l3x else None, "scans_amd", "scans with feat = 0x7f and expsep = 1 that have a row with slow = true")
    P("l3x_max", f_pct(max(s["r"]["max_pct"] for s in l3x)) if l3x else None, "scans_amd", "scans with feat = 0x7f and expsep = 1: highest max_pct")
    known = {id(D[k]) for k in NAMED if D.get(k)}
    for s in with_slow:
        if id(s) not in known:
            warn("A newer scan of level 3 with the exp results in their own array has slow settings (%s, %s). The texts of item 5 do not name it yet." % (s["json"], s["tag"]))
    for s in l3:
        if s["slow"]:
            warn("A scan of level 3 with the exp results in place has slow settings (%s, %s). The texts of item 5 say that no such scan has one." % (s["json"], s["tag"]))
    for s in si:
        if s["slow"]:
            warn("A scan on the Intel CPU has slow settings (%s, %s). The texts of item 5 say that the Intel CPU has none." % (s["json"], s["tag"]))
    # ================= updates 3 and 4 =================================================================================
    # -- the capture on tron: values of each run, the 8 predictions, the est. upper bound of the TLB refill time
    kc = D.get("kc_a")
    kd = I.json("tron_capture_amd") or {}
    per = []
    for run, r in sorted((kd.get("runs") or {}).items()):
        k = ((((kd.get("per_run") or {}).get("ibsop") or {}).get(run) or {}).get("cls") or {}).get("k")
        if k and k.get("n"):
            per.append({"run": run, "side": r.get("side"), "n": k["n"], "miss": k["miss"], "l2miss": k.get("l2miss", 0), "l1tlb": k["l1tlb"], "l2tlb": k["l2tlb"]})
    if kc:
        kc["per_run"] = per
    for side in ("slow", "fast"):
        v = [100.0 * x["miss"] / x["n"] for x in per if x["side"] == side]
        P("kc_a_%s_runs_miss" % side, (" and ".join("%.2f" % x for x in v) + " %") if v else None, "tron_capture_amd", "per_run.ibsop, runs of the %s side: cls.k.miss / cls.k.n" % side)
        a = ((kc or {}).get("cls") or {}).get("k", {}).get(side)
        P("kc_a_%s_l2share" % side, ("%.1f %%" % (100.0 * a["l2miss"] / a["miss"])) if a and a.get("miss") and a.get("l2miss") is not None else None, "tron_capture_amd", "summary_op.k.%s: l2miss / miss" % side)
    ksl, kfa = (kc or {}).get("slow"), (kc or {}).get("fast")
    P("kc_a_ratio", ("%.2f" % ((ksl["miss"] / ksl["n"]) / (kfa["miss"] / kfa["n"]))) if kc and kfa["miss"] else None, "tron_capture_amd", "summary_op.k: miss / n, slow divided by fast")
    P("kc_a_k_loads", f_int(ksl["n"] + kfa["n"]) if kc else None, "tron_capture_amd", "summary_op.k: n of both sides, summed")
    vd = read_verdict(I)
    D["kc_verdict"] = vd
    pred = (vd or {}).get("pred") or {}
    fails = sorted(n for n, w in pred.items() if w == "fails")
    P("kc_pred_n", f_int(len(pred)) if pred else None, "tron_capture_amd_verdict", "lines \"prediction\": count")
    P("kc_tests_n", f_int(len(vd["tests"])) if vd and vd.get("tests") else None, "tron_capture_amd_verdict", "TLB tests of the rule (T1, T2, ...): count")
    P("kc_pred_hold", f_int(sum(1 for w in pred.values() if w == "holds")) if pred else None, "tron_capture_amd_verdict", "lines \"prediction\" that end with \"holds\": count")
    P("kc_pred_fail", f_int(len(fails)) if pred else None, "tron_capture_amd_verdict", "lines \"prediction\" that end with \"fails\": count")
    P("kc_pred_fail_list", (", ".join(str(n) for n in fails[:-1]) + " and %d" % fails[-1]) if len(fails) > 1 else (str(fails[0]) if fails else None), "tron_capture_amd_verdict",
      "lines \"prediction\" that end with \"fails\": their numbers")
    P("kc_p1_range", ("%s to %s" % vd["p1_range"]) if vd and vd["p1_range"] else None, "tron_capture_amd_verdict", "line \"prediction: ratio ... to ...\" of P1")
    P("kc_p1_ratio", vd["p1_ratio"] if vd and vd["p1_ratio"] else None, "tron_capture_amd_verdict", "P1, line ibsop: ratio of the pooled sides")
    P("kc_p7_range", ("%s to %s %%" % vd["p7_range"]) if vd and vd["p7_range"] else None, "tron_capture_amd_verdict", "line \"prediction 7 (... to ... % lower\"")
    ctx = [abs(float(x)) for x in (vd or {}).get("ctx") or []]
    P("kc_p8_ctx", ("%.1f to %.1f %%" % (min(ctx), max(ctx))) if ctx else None, "tron_capture_amd_verdict",
      "lines \"mean context length of the tokens of the window\": slow against fast, lowest and highest window")
    if kc and vd and sorted(k for k, w in (vd.get("tests") or {}).items() if w == "holds") != sorted(kc.get("tlb_tests") or []):
        warn("The TLB tests of verdict.txt and the tests that the generator computes from the read-out differ.")
    tb = read_tlbcheck(I)
    for side in ("slow", "fast"):
        P("kc_tlbtime_" + side, ("%.2f %%" % tb[side]) if tb and side in tb else None, "tron_capture_amd_tlbcheck", "section 2b, line \"%s\": share" % side)
    D["kc_pred_rows"] = kcap_pred_rows(I.text("capture_record_amd"))

    # -- positive control for the TLB columns of the sample read-out (kvhello level 3 on 4 KiB pages)
    ctl = I.json("samples_tlbctl")
    D["tlbctl"] = ctl
    c4k = (ctl or {}).get("ctl4k")
    big = [v for lab, v in (ctl or {}).items() if lab != "ctl4k"]
    row0 = ((c4k or {}).get("by_row") or {}).get("0") or {}
    blk0 = ((c4k or {}).get("by_block") or {}).get("0") or {}
    P("ctl_k_n", f_int(c4k["k"]["n"]) if c4k else None, "samples_tlbctl", "ctl4k.k.n")
    P("ctl_k_l1", ("%.2f %%" % c4k["k"]["l1tlb_pct"]) if c4k else None, "samples_tlbctl", "ctl4k.k.l1tlb_pct")
    P("ctl_k_l2", ("%.2f %%" % c4k["k"]["l2tlb_pct"]) if c4k else None, "samples_tlbctl", "ctl4k.k.l2tlb_pct")
    P("ctl_row0_l1", ("%.2f %%" % row0["l1tlb_pct"]) if row0 else None, "samples_tlbctl", "ctl4k.by_row.0.l1tlb_pct (row 0 of a 4 KiB page)")
    P("ctl_row0_l2", ("%.2f %%" % row0["l2tlb_pct"]) if row0 else None, "samples_tlbctl", "ctl4k.by_row.0.l2tlb_pct")
    P("ctl_b0_l1", ("%.2f %%" % blk0["l1tlb_pct"]) if blk0 else None, "samples_tlbctl", "ctl4k.by_block.0.l1tlb_pct (first block of 16 rows)")
    P("ctl_v_l1", ("%.2f %%" % c4k["v"]["l1tlb_pct"]) if c4k else None, "samples_tlbctl", "ctl4k.v.l1tlb_pct")
    P("ctl_1g_l1", ("%.4f %%" % max(max(v["k"]["l1tlb_pct"], v["k"]["l2tlb_pct"]) for v in big)) if big else None, "samples_tlbctl",
      "the captures on 1 GiB pages: highest k.l1tlb_pct and k.l2tlb_pct")
    P("ctl_1g_caps", f_int(len(big)) if big else None, "samples_tlbctl", "captures other than ctl4k: count")
    P("ctl_1g_n", f_int(sum(v["k"]["n"] for v in big)) if big else None, "samples_tlbctl", "the captures on 1 GiB pages: k.n, summed")

    # -- counters with all 8 prefetcher classes, by the place where the request found the line: chain 4 (level 3) and
    #    the capture of level 4 (c5p)
    D["pf"] = {}
    for pre, key, tkey in (("c4", "counters_L3c", "counters_L3c_txt"), ("c5", "counters_L4p", "counters_L4p_txt"),
                           ("p7a", "counters_p7a", "counters_p7a_txt"), ("p7n", "counters_p7n", "counters_p7n_txt"),
                           ("p8n", "counters_p8n", "counters_p8n_txt"), ("p8f", "counters_p8f", "counters_p8f_txt")):
        cnt4 = I.json(key)
        D["counters"][key] = (cnt4, counter_table(cnt4)) if cnt4 else None
        c4rows = []
        if cnt4:
            tab4, fo, so = D["counters"][key][1], str(cnt4["ref"]), next(str(o) for o in cnt4["offsets"] if str(o) != str(cnt4["ref"]))
            pair4 = lambda ev, tab4=tab4, fo=fo, so=so: ((tab4[ev]["mean"].get(fo), tab4[ev]["mean"].get(so), tab4[ev]["sep"].get(so)) if ev in tab4 else (None, None, None))
            for part, name in PF_CLASSES:
                c4rows.append((name, pair4("l2_pf_miss_l2_l3." + part), pair4("l2_pf_hit_l2." + part), pair4("l2_pf_miss_l2_hit_l3." + part)))
            c4rows = [r for r in c4rows if r[1][0] is not None or r[2][0] is not None]
            D["pf"][pre] = {"rows": c4rows, "fast": fo, "slow": so, "pair": pair4}
            memv, hitv = pair4("l2_pf_miss_l2_l3.all"), pair4("l2_pf_hit_l2.all")
            rdb = pair4("l2_cache_req_stat.ls_rd_blk_c")
            vs4, vf4 = cnt4["visit_ns"].get(so), cnt4["visit_ns"].get(fo)
        m = re.search(r"#\s*[cp]\d\w*[^\n]*?(\d+) runs, runs with a counter problem: (\d+)", I.text(tkey) or "")
        P(pre + "_runs", f_int(int(m.group(1))) if m else None, tkey, "head line: count of runs")
        P(pre + "_problems", f_int(int(m.group(2))) if m else None, tkey, "head line: runs with a counter problem")
        P(pre + "_classes", f_int(len(c4rows)) if c4rows else None, key, "events l2_pf_miss_l2_l3.<class>: count of the classes")
        P(pre + "_visit_pct", f_pct(100.0 * (vs4 / vf4 - 1.0), 1) if cnt4 and vs4 and vf4 else None, key, "visit_ns: slow offset against fast offset")
        P(pre + "_mem", ("%.2f against %.2f" % (memv[1], memv[0])) if cnt4 and memv[0] else None, key,
          "events.l2_pf_miss_l2_l3.all: mean of the passes for each 1,000 stores, slow offset against fast offset")
        P(pre + "_mem_pct", f_pct(100.0 * (memv[1] / memv[0] - 1.0), 1) if cnt4 and memv[0] else None, key, "events.l2_pf_miss_l2_l3.all: slow offset against fast offset")
        P(pre + "_hit_pct", f_pct(100.0 * (hitv[1] / hitv[0] - 1.0), 1) if cnt4 and hitv[0] else None, key, "events.l2_pf_hit_l2.all: slow offset against fast offset")
        P(pre + "_rdblk_pct", f_pct(100.0 * (rdb[1] / rdb[0] - 1.0), 1) if cnt4 and rdb[0] else None, key, "events.l2_cache_req_stat.ls_rd_blk_c: slow offset against fast offset")
        P(pre + "_rdblk_x", ("x %.2f" % (rdb[1] / rdb[0])) if cnt4 and rdb[0] else None, key, "events.l2_cache_req_stat.ls_rd_blk_c: slow offset divided by fast offset")
        big4 = [r for r in c4rows if r[1][0] and r[1][0] >= 1.0]            # classes with 1 or more requests to memory for each 1,000 stores
        low4 = min(big4, key=lambda r: r[1][1] / r[1][0]) if big4 else None
        P(pre + "_mem_low", ("%s: %s" % (low4[0], f_pct(100.0 * (low4[1][1] / low4[1][0] - 1.0), 1))) if low4 else None, key,
          "events.l2_pf_miss_l2_l3.<class> with 1 or more requests for each 1,000 stores: the class with the largest fall, slow against fast")
        fall = sorted([r for r in big4 if r[1][2] and r[1][1] < r[1][0]], key=lambda r: -r[1][0])[:3]
        P(pre + "_mem_falls", ", ".join("%s %s" % (r[0], f_pct(100.0 * (r[1][1] / r[1][0] - 1.0), 1)) for r in fall) if fall else None, key,
          "events.l2_pf_miss_l2_l3.<class>: the three classes with the most requests to memory whose count falls (runs separated), slow against fast")
        top4 = max(c4rows, key=lambda r: r[1][0] or 0.0) if c4rows else None
        P(pre + "_mem_top", ("%s (%.1f of %.1f)" % (top4[0], top4[1][0], memv[0])) if top4 and cnt4 and memv[0] else None, key,
          "events.l2_pf_miss_l2_l3.<class>: the class with the most requests that went to memory, fast offset, beside the sum of all classes")
        up4 = sorted([r for r in c4rows if r[2][0] and r[2][0] >= 1.0 and r[2][2] and r[2][1] / r[2][0] >= 1.2], key=lambda r: -r[2][1] / r[2][0])
        P(pre + "_up_n", f_int(len(up4)) if c4rows else None, key,
          "events.l2_pf_hit_l2.<class> with 1 or more requests for each 1,000 stores: classes with a separated ratio of 1.2 or more, slow against fast")
        P(pre + "_up", ", ".join("%s x %.2f" % (r[0], r[2][1] / r[2][0]) for r in up4) if up4 else None, key,
          "events.l2_pf_hit_l2.<class> with 1 or more requests for each 1,000 stores: slow divided by fast, for the classes with a separated ratio of 1.2 or more")

    # -- the capture of kvhello level 4 (perf5): samples, samples by array, counters
    smp5 = I.json("samples_L4")
    D["samples"]["L4"] = smp5
    i5 = pool_samples(smp5)
    D["i5"] = i5
    for side in ("slow", "fast"):
        a = i5.get(side)
        P("i5_all_runs_" + side, (" and ".join("%.2f" % x for x in a["runs_all"]) + " %") if a else None, "samples_L4", "%s side: k.miss_pct of each capture" % side)
        P("i5_first_runs_" + side, (" and ".join("%.2f" % x for x in a["runs_first"]) + " %") if a else None, "samples_L4", "%s side: by_block 0, miss_pct of each capture" % side)
        P("i5_later_rng_" + side, ("%.2f to %.2f %%" % (min(a["blocks_later"]), max(a["blocks_later"]))) if a else None, "samples_L4",
          "%s side: by_block 1 to 3 of each capture, miss_pct, lowest and highest" % side)
        P("i5_later_l2_" + side, ("%.0f to %.0f %%" % (min(a["blocks_l2"]), max(a["blocks_l2"]))) if a else None, "samples_L4",
          "%s side: by_block 1 to 3 of each capture, l2miss_pct_of_miss, lowest and highest" % side)
        P("i5_later_wait_" + side, ("%.0f to %.0f cycles" % (min(a["blocks_lat"]), max(a["blocks_lat"]))) if a else None, "samples_L4",
          "%s side: by_block 1 to 3 of each capture, miss_lat, lowest and highest" % side)
    both5 = "slow" in i5 and "fast" in i5
    P("i5_later_blocks", f_int(len(i5["slow"]["blocks_later"]) // i5["slow"]["caps"]) if both5 else None, "samples_L4", "by_block: count of the blocks of 16 rows after the first one")
    P("i5_later_ratio", ("%.1f times" % ((i5["slow"]["later"] / i5["slow"]["later_n"]) / (i5["fast"]["later"] / i5["fast"]["later_n"]))) if both5 else None, "samples_L4",
      "by_block 1 to 3 of the captures of one side, pooled: miss share of the slow side divided by that of the fast side")
    P("i5_tlb", ("%.4f %%" % max(max(v["k"]["l1tlb_pct"], v["k"]["l2tlb_pct"]) for v in smp5.values())) if smp5 else None, "samples_L4", "k.l1tlb_pct and k.l2tlb_pct: highest capture")
    P("i5_captures", f_int(len(smp5)) if smp5 else None, "samples_L4", "count of captures")
    P("i5_n", f_int(sum(v["k"]["n"] for v in smp5.values())) if smp5 else None, "samples_L4", "k.n of the captures, summed")
    cnt5 = I.json("counters_L4")
    D["counters"]["L4"] = (cnt5, counter_table(cnt5)) if cnt5 else None
    so5, fo5 = (next(str(o) for o in cnt5["offsets"] if str(o) != str(cnt5["ref"])), str(cnt5["ref"])) if cnt5 else (None, None)
    P("i5_slow_w", f_int(int(so5)) if so5 else None, "counters_L4", "offsets: the offset that is not the reference")
    P("i5_fast_w", f_int(int(fo5)) if fo5 else None, "counters_L4", "ref (the reference offset)")
    ev5 = lambda ev: ((D["counters"]["L4"][1][ev]["mean"].get(so5), D["counters"]["L4"][1][ev]["mean"].get(fo5)) if cnt5 and ev in D["counters"]["L4"][1] else (None, None))
    P("c5_visit", ("%s against %s ns" % (f_num(cnt5["visit_ns"][so5]), f_num(cnt5["visit_ns"][fo5]))) if cnt5 else None, "counters_L4", "visit_ns at the two offsets")
    P("c5_visit1_pct", f_pct(100.0 * (cnt5["visit_ns"][so5] / cnt5["visit_ns"][fo5] - 1.0), 1) if cnt5 else None, "counters_L4", "visit_ns: slow offset against fast offset")
    for name, ev, dec in (("c5_cycles", "cycles", 0), ("c5_wait", "ex_no_retire.load_not_complete", 1), ("c5_l2miss", "l2_cache_req_stat.ls_rd_blk_c", 2),
                          ("c5_tlb", "ls_l1_d_tlb_miss.all", 4)):
        v = ev5(ev)
        okv = v[0] is not None and v[1] is not None
        P(name, ("%s against %s" % (f_num(v[0], dec), f_num(v[1], dec))) if okv else None, "counters_L4",
          "events.%s: mean of the passes, slow offset against fast offset, for each 1,000 stores" % ev)
        P(name + "_pct", f_pct(100.0 * (v[0] / v[1] - 1.0), 1) if okv and v[1] else None, "counters_L4", "events.%s: slow offset against fast offset" % ev)
        P(name + "_x", ("x %.2f" % (v[0] / v[1])) if okv and v[1] else None, "counters_L4", "events.%s: slow offset divided by fast offset" % ev)
    arr5 = I.json("samples_arrays_L4")
    D["arrays5"] = arr5
    for pre, name, kind in (("arr5_w_st", "W", "st"), ("arr5_q_st", "Q", "st"), ("arr5_s_st", "S", "st"), ("arr5_o_st", "other", "st"), ("arr5_v_ld", "V rows", "ld")):
        for side in ("slow", "fast"):
            vals = [100.0 * v[name][kind + "_miss"] / v[name][kind] for lab, v in (arr5 or {}).items() if lab.startswith(side) and v.get(name) and v[name].get(kind)]
            P("%s_%s" % (pre, side), (" and ".join("%.2f" % x for x in vals) + " %") if vals else None, "samples_arrays_L4",
              "captures of the %s side, array %s: %s_miss / %s" % (side, name, kind, kind))

    # -- the decoy test of kvmini
    dp = I.path("kvmini_decoy_amd")
    dec = read_kvmini(dp) if dp else None
    D["decoy"] = dec
    dsec = lambda prog, th: [x for x in (dec or {}).get("sections", []) if x["program"] == prog and x["threads"] == th and x["kind"] == "pair"]
    kd_ns = lambda x: x["slow"]["row"] - x["fast"]["row"]
    ths = sorted({x["threads"] for x in (dec or {}).get("sections", []) if x["threads"]})
    D["decoy_threads"] = ths
    lo_t, hi_t = (ths[0], ths[-1]) if len(ths) > 1 else (None, None)
    f0lo = dsec("kvmini.f0", lo_t)
    P("dec_lo_threads", f_int(lo_t) if lo_t else None, "kvmini_decoy_amd", "section titles: the lower thread count")
    P("dec_hi_threads", f_int(hi_t) if hi_t else None, "kvmini_decoy_amd", "section titles: the higher thread count")
    P("dec_f0_lo", (", ".join("%+.2f" % x["diff_pct"] for x in f0lo) + " %") if f0lo else None, "kvmini_decoy_amd", "sections of kvmini.f0 with the lower thread count: difference of the visit time")
    P("dec_rule", rec(r"f0 shows (\+[\d.]+ to \+[\d.]+ %)"), "record", "state row \"Design of the decoy test\": the range that the build without a decoy pass must show")
    others_lo = [kd_ns(x) for q in DECOY if q != "kvmini.f0" for x in dsec(q, lo_t)]
    P("dec_lo_k_rng", ("%+.1f to %+.1f ns" % (min(others_lo), max(others_lo))) if others_lo else None, "kvmini_decoy_amd",
      "sections of the four decoy builds with the lower thread count: row loop time with W at the first offset minus the second")
    for q in DECOY:
        v = [kd_ns(x) for x in dsec(q, hi_t)]
        P("dec_%s_hi" % q.split(".")[1], (" and ".join("%+.1f" % x for x in v) + " ns") if v else None, "kvmini_decoy_amd",
          "sections of %s with the higher thread count: row loop time with W at the first offset minus the second, one value for each run" % q)
    P("dec_runs_hi", f_int(len(dsec("kvmini.aF", hi_t))) if dec else None, "kvmini_decoy_amd", "sections of kvmini.aF with the higher thread count: count")
    P("dec_runs_all", f_int(len([x for x in dec["sections"] if x["kind"] != "broken"])) if dec else None, "kvmini_decoy_amd", "sections with a difference line: count")
    grid = {}
    for q, (_, order, place) in DECOY.items():
        for x in (dsec(q, hi_t) if order else []):
            for real in ("slow", "fast"):
                key = (order, real, place) if order == "after" else (order, place, real)       # (build kind, place of the first pass, place of the last pass)
                grid.setdefault(key, []).append(x[real]["row"])
    D["decoy_grid"] = {k: sum(v) / len(v) for k, v in grid.items()}
    for order in ("after", "before"):
        for first in ("fast", "slow"):
            for last in ("fast", "slow"):
                v = D["decoy_grid"].get((order, first, last))
                P("dec_%s_%s_%s" % (order, first, last), ("%s ns" % f_int(v)) if v is not None else None, "kvmini_decoy_amd",
                  "decoy builds with the pass %s the real step, higher thread count: mean row loop time of the runs with the first pass at the %s place and the last pass at the %s place" % (order, first, last))

    # -- cache geometry of the AMD machine (state row of the record)
    m = re.search(r"First-level data cache: (\d+) KiB, (\d+) ways, (\d+) sets, line (\d+) bytes", md)
    P("geo_l1", ("%s KiB, %s ways, %s sets" % m.groups()[:3]) if m else None, "record", "state row \"Cache geometry of andoria-07\": first-level data cache")
    P("geo_way", ("%s bytes" % f_int(int(m.group(3)) * int(m.group(4)))) if m else None, "record", "state row \"Cache geometry of andoria-07\": sets times line size of the first-level data cache")
    mi = re.search(r"Caches of CPU \d+ \(sysfs\): L1 data (\d+) KiB, (\d+) ways, (\d+) sets \(one way holds ([\d,]+) bytes", md)
    P("geo_l1_intel", ("%s KiB, %s ways, %s sets" % mi.groups()[:3]) if mi else None, "record", "state row \"delphi-3b35, read-only look after the queue\": first-level data cache")
    P("geo_way_intel", ("%s bytes" % mi.group(4)) if mi else None, "record", "state row \"delphi-3b35, read-only look after the queue\": bytes that one way of the first-level data cache holds")
    P("geo_ways", m.group(2) if m else None, "record", "state row \"Cache geometry of andoria-07\": ways of the first-level data cache")
    P("geo_ways_intel", mi.group(2) if mi else None, "record", "state row \"delphi-3b35, read-only look after the queue\": ways of the first-level data cache")
    mp = re.search(r"kernel\.perf_event_paranoid = (\d+), so the Intel capture of item 4 does not run", md)
    P("paranoid_after", mp.group(1) if mp else None, "record", "state row \"delphi-3b35, read-only look after the queue\": kernel.perf_event_paranoid")

    # -- chain 4: kvhello with tron's exact step after the row loop, against tron's own scan ES
    es = read_es(I)
    es_loop, es_layer = {o: v["loop"] for o, v in es.items()}, {o: v["layer"] for o, v in es.items()}
    es_med = median(list(es_loop.values()))
    es_pct = {o: 100.0 * (v / es_med - 1.0) for o, v in es_loop.items()} if es_med else {}
    D["es"], D["es_pct"] = es, es_pct
    gm = re.search(r"--gap (\S+)", I.text("h4_list_used") or "")
    gap = gm.group(1) if gm else None
    H = {"l3": D.get("w24r"), "l4": find_scan(S, "amd", "", "h4-a-w-L4"), "l5": find_scan(S, "amd", "", "h4-b-w-L5"),
         "l6": find_scan(S, "amd", "", "h4-c%s-w-L6" % re.sub(r"us$", "", gap)) if gap else None, "stack": find_scan(S, "amd", "", "h4-d-w-L6"),
         "all4": find_scan(S, "amd", "", "h4-a-all-L4"), "all5": find_scan(S, "amd", "", "h4-b-all-L5")}
    D["h4"] = H
    D["h4_side"] = [(lab, find_scan(S, "amd", "", tag)) for lab, tag in (
        ("level 6 with 48 threads on neighbour CPUs", "h4-t48-w-L6"), ("level 6 with 71 threads on the CPUs of one tron engine", "h4-e71-w-L6"),
        ("level 6 with the read of the results after a job", "h4-cf-w-L6"), ("level 6 with a random walk", "h4-cr-w-L6"), ("level 6 with two calls for each job", "h4-c2s-w-L6"),
        ("level 6 without an idle gap", "h4-c0-w-L6"), ("level 6 with an idle gap of 200 us", "h4-c200-w-L6"),
        ("level 4 with tron's load order alone", "h4-bx-w-L4"), ("level 4 with the per-row code and the calls alone", "h4-bc-w-L4"))]
    l4 = H["l4"]
    k4, k3 = kcurve(l4), kcurve(H["l3"])
    own = corr(k4, es_loop) if k4 and es_loop else None
    stored = ((l4 or {}).get("r", {}).get("curve") or {}).get("corr_row_loop")
    if own is not None and stored is not None and abs(own - stored) > 0.002:
        warn("Chain 4: the correlation of level 4 with tron's scan that the generator computes (%.3f) differs from the value of the read-out (%.3f)." % (own, stored))
    ccorr = lambda s: ((s or {}).get("r", {}).get("curve") or {}).get("corr_row_loop")
    D["ccorr"] = ccorr
    n_common = len(set(k4) & set(es_loop))
    P("h4_corr", ("%.3f" % stored) if stored is not None else None, "h4_w", "scan ladder-h4-a-w-L4: curve.corr_row_loop (row loop part against the loop ticks of tron's scan ES)")
    P("h4_common", f_int(n_common) if n_common else None, "h4_w", "scan ladder-h4-a-w-L4 and tron's scan ES: count of the common offsets")
    P("h4_corr_layer", ("%.3f" % corr(k4, es_layer)) if k4 and es_layer else None, "h4_w", "scan ladder-h4-a-w-L4, rows.k_pct against the column \"layer us\" of tron's scan ES: Pearson correlation (computed by the generator)")
    P("h4_spear", ("%.3f" % spearman(k4, es_loop)) if k4 and es_loop else None, "h4_w", "scan ladder-h4-a-w-L4, rows.k_pct against the loop ticks of tron's scan ES: rank correlation (computed by the generator)")
    tm = re.search(r"tron's slow range\s+of\s+([\d,]+) to ([\d,]+)", md)
    t_lo, t_hi = (int(tm.group(1).replace(",", "")), int(tm.group(2).replace(",", ""))) if tm else (None, None)
    out_k = {o: v for o, v in k4.items() if tm and not (t_lo <= o <= t_hi)}
    c_out = corr(out_k, es_loop) if tm and out_k and es_loop else None
    D["tron_slow"] = (t_lo, t_hi) if tm else None
    P("tron_slow_rng", ("%s to %s" % (f_int(t_lo), f_int(t_hi))) if tm else None, "record", "section \"Chain 4\": \"tron's slow range of ... to ...\"")
    P("h4_corr_out", ("%.3f" % c_out) if c_out is not None else None, "h4_w", "as h4_corr, over the common offsets outside tron's slow range (computed by the generator)")
    P("h4_out_n", f_int(len(set(out_k) & set(es_loop))) if c_out is not None else None, "h4_w", "count of the common offsets outside tron's slow range")
    bs = best_shift(k4, es_loop) if k4 and es_loop else None
    P("h4_shift", ("%.3f" % bs[0]) if bs else None, "h4_w", "as h4_corr, with the curve of kvhello moved in a circle by 1 to 31 of the common offsets: the highest value (computed by the generator)")
    step_es = (sorted(es_loop)[1] - sorted(es_loop)[0]) if len(es_loop) > 1 else None
    P("es_step", ("%s bytes" % f_int(step_es)) if step_es else None, "tron_scan_es", "column offset: step between two rows")
    P("es_n", f_int(len(es_loop)) if es_loop else None, "tron_scan_es", "rows of the table: count")
    P("es_rng", f_rng(min(es_pct.values()), max(es_pct.values())) if es_pct else None, "tron_scan_es", "last column (loop ticks for each ready visit): lowest and highest row against the median of the rows")
    c3 = corr(k3, es_loop) if k3 and es_loop else None
    P("h3_corr", ("%.2f" % c3) if c3 is not None else None, "scans_amd", "scan ladder-r2-sp24-w-L3 (level 3, W alone, the repeat): rows.k_pct against the loop ticks of tron's scan ES (computed by the generator)")
    rl = re.search(r"common offsets, is ([\d.]+) or more\. Below ([\d.]+) the scan has no relation", re.sub(r"\s+", " ", md))
    P("h4_rule_like", rl.group(1) if rl else None, "record", "section \"Chain 4\", rule 2: the correlation from which a scan counts as \"like tron\"")
    P("h4_rule_none", rl.group(2) if rl else None, "record", "section \"Chain 4\", rule 2: the correlation below which a scan has no relation to tron's curve")
    if stored is not None and rl and stored < float(rl.group(1)):
        warn("Chain 4: the correlation of level 4 with tron's scan is below the limit of rule 2. The texts of item 5 say that level 4 is like tron.")
    r4 = (l4 or {}).get("r") or {}
    P("h4_max", f_pct(r4["max_pct"]) if r4 else None, "h4_w", "scan ladder-h4-a-w-L4: max_pct")
    P("h4_max_at", f_int(l4["max_row"]["w"]) if l4 else None, "h4_w", "scan ladder-h4-a-w-L4: w of the row with the highest tot_pct")
    P("h4_min", f_pct(r4["min_pct"]) if r4 else None, "h4_w", "scan ladder-h4-a-w-L4: min_pct")
    P("h4_median", ("%s ns" % f_num(r4["ref_tot_ns"])) if r4 else None, "h4_w", "scan ladder-h4-a-w-L4: ref_tot_ns (visit time of the median setting)")
    P("h4_slow", ranges(l4["slow"]) if l4 else None, "h4_w", "scan ladder-h4-a-w-L4: w of the rows with slow = true")
    P("h4_slow_n", f_int(len(l4["slow"])) if l4 else None, "h4_w", "scan ladder-h4-a-w-L4: rows with slow = true, count")
    P("h4_sets", f_int(r4["settings"]) if r4 else None, "h4_w", "scan ladder-h4-a-w-L4: settings")
    P("h4_threads", f_int(int(l4["cfg"]["threads"])) if l4 and l4["cfg"].get("threads") else None, "h4_w", "scan ladder-h4-a-w-L4: configuration line, threads")
    tk = re.search(r"\bTOK\s*=\s*(\d+)", I.text("hello_src") or "")
    P("h4_rows", f_int(int(tk.group(1))) if tk else None, "hello_src", "enum TOK: rows for each visit")
    row0 = next((e for e in r4.get("rows", []) if e["w"] == 0), None)
    P("h4_k0", f_pct(row0["k_pct"]) if row0 else None, "h4_w", "scan ladder-h4-a-w-L4, row with w = 0: k_pct (row loop part)")
    P("h4_tot0", f_pct(row0["tot_pct"]) if row0 else None, "h4_w", "scan ladder-h4-a-w-L4, row with w = 0: tot_pct (whole visit)")
    second = [o for o in (l4 or {}).get("slow", []) if tm and t_hi < o < max(k4) - 64 * 4] if l4 else []
    sec_tot = [e["tot_pct"] for e in r4.get("rows", []) if e["w"] in second]
    es_sec = [es_pct[o] for o in es_pct if second and min(second) <= o <= max(second)]
    D["h4_second"] = second
    P("h4_peak2_at", ranges(second) if second else None, "h4_w", "scan ladder-h4-a-w-L4: slow settings above tron's slow range and below the last 4 settings")
    P("h4_peak2", f_rng(min(sec_tot), max(sec_tot)) if sec_tot else None, "h4_w", "scan ladder-h4-a-w-L4: tot_pct of these settings, lowest and highest")
    P("es_peak2", f_rng(min(es_sec), max(es_sec)) if es_sec else None, "tron_scan_es", "loop ticks of the rows inside that range against the median of the rows, lowest and highest")
    P("es_peak2_n", f_int(len(es_sec)) if es_sec else None, "tron_scan_es", "rows inside that range: count")
    for pre, key in (("h5", "l5"), ("h6", "l6"), ("hstack", "stack")):
        s = H[key]
        P(pre + "_corr", ("%.3f" % ccorr(s)) if ccorr(s) is not None else None, "h4_w", "scan %s: curve.corr_row_loop" % (s["tag"] if s else key))
        P(pre + "_max", f_pct(s["r"]["max_pct"]) if s else None, "h4_w", "scan %s: max_pct" % (s["tag"] if s else key))
    P("h6_gap", re.sub(r"(\d)us$", r"\1 us", gap) if gap else None, "h4_list_used", "head line: the idle gap that the probe of the chain picked (--gap)")
    jm = (((H["l6"] or {}).get("r") or {}).get("jobs") or {}).get("metrics") or {}
    P("h6_layer_rng", f_rng(jm["layer"]["min_pct"], jm["layer"]["max_pct"]) if jm.get("layer") else None, "h4_w", "level 6 scan at the picked gap: jobs.metrics.layer min_pct and max_pct")
    P("h6_first_max", f_pct(jm["first"]["max_pct"]) if jm.get("first") else None, "h4_w", "level 6 scan at the picked gap: jobs.metrics.first.max_pct (first visit of a job)")
    P("h6_later_max", f_pct(jm["later"]["max_pct"]) if jm.get("later") else None, "h4_w", "level 6 scan at the picked gap: jobs.metrics.later.max_pct (later visits of a job)")
    P("h6_first_slow", f_int(len(jm["first"]["slow"])) if jm.get("first") else None, "h4_w", "level 6 scan at the picked gap: jobs.metrics.first.slow, count of settings")
    P("h6_later_slow", f_int(len(jm["later"]["slow"])) if jm.get("later") else None, "h4_w", "level 6 scan at the picked gap: jobs.metrics.later.slow, count of settings")
    side_c = [ccorr(s) for _, s in D["h4_side"] if ccorr(s) is not None]
    P("h4_side_rng", ("%.3f to %.3f" % (min(side_c), max(side_c))) if side_c else None, "h4_w", "the %d side scans of chain 4 (thread sets, job forms, gaps, halves of level 5): curve.corr_row_loop, lowest and highest" % len(side_c))
    P("h4_side_n", f_int(len(side_c)) if side_c else None, "h4_w", "side scans of chain 4 with a correlation: count")
    h4scans = [s for s in sa if s["tag"].startswith("h4-") and not re.match(r"h4-y", s["tag"])]
    P("h4_scans", f_int(len(h4scans)) if h4scans else None, "scans_amd", "scans of chain 4 (tags h4-a to h4-t48): count")
    a4 = H["all4"]
    high = [o for o in (a4 or {}).get("slow", []) if o > 1024]
    P("h4all_slow", ranges(a4["slow"]) if a4 else None, "h4_all", "scan ladder-h4-a-all-L4: s of the rows with slow = true")
    P("h4all_high", ranges(high) if high else None, "h4_all", "scan ladder-h4-a-all-L4: slow settings above 1,024")
    P("h4all_max", f_pct(a4["r"]["max_pct"]) if a4 else None, "h4_all", "scan ladder-h4-a-all-L4: max_pct")
    P("h5all_slow", ranges(H["all5"]["slow"]) if H["all5"] else None, "h4_all", "scan ladder-h4-b-all-L5: s of the rows with slow = true")
    P("h5all_max", f_pct(H["all5"]["r"]["max_pct"]) if H["all5"] else None, "h4_all", "scan ladder-h4-b-all-L5: max_pct")
    hm = re.search(r"sha256\s+`([0-9a-f]{64})`", md)
    P("h4_sha", hm.group(1)[:16] if hm else None, "record", "section \"Chain 4\": SHA-256 of the binary kvhello.h4, first 16 digits")

    h4i = find_scan(S, "intel", "", "h4-a-w-L4")
    D["h4i"] = h4i
    P("h4i_rng", f_rng(h4i["r"]["min_pct"], h4i["r"]["max_pct"]) if h4i else None, "h4_intel", "Intel scan ladder-h4-a-w-L4: min_pct and max_pct")
    P("h4i_max", f_pct(h4i["r"]["max_pct"]) if h4i else None, "h4_intel", "Intel scan ladder-h4-a-w-L4: max_pct")
    P("h4i_slow_n", f_int(len(h4i["slow"])) if h4i else None, "h4_intel", "Intel scan ladder-h4-a-w-L4: rows with slow = true, count")
    P("h4i_ci", ("±%.2f %%" % h4i["r"]["mean_ci_pct"]) if h4i else None, "h4_intel", "Intel scan ladder-h4-a-w-L4: mean_ci_pct")
    P("h4i_corr", ("%.3f" % ccorr(h4i)) if ccorr(h4i) is not None else None, "h4_intel", "Intel scan ladder-h4-a-w-L4: curve.corr_row_loop")
    P("h4i_median", ("%s ns" % f_num(h4i["r"]["ref_tot_ns"])) if h4i else None, "h4_intel", "Intel scan ladder-h4-a-w-L4: ref_tot_ns (visit time of the median setting)")
    P("h4i_visit_x", ("%.2f times" % (h4i["r"]["ref_tot_ns"] / r4["ref_tot_ns"])) if h4i and r4 else None, "h4_intel",
      "Intel scan ladder-h4-a-w-L4: ref_tot_ns divided by ref_tot_ns of the same scan on the AMD machine")
    P("h4i_sets", f_int(h4i["r"]["settings"]) if h4i else None, "h4_intel", "Intel scan ladder-h4-a-w-L4: settings")
    P("h4i_threads", f_int(int(h4i["cfg"]["threads"])) if h4i and h4i["cfg"].get("threads") else None, "h4_intel", "Intel scan ladder-h4-a-w-L4: configuration line, threads")
    h4i_all = [s for s in S if s["machine"] == "intel" and s["tag"].startswith("h4-")]
    D["h4i_all"] = h4i_all
    P("h4i_scans", f_int(len(h4i_all)) if h4i_all else None, "scans_intel", "Intel scans with a tag h4-...: count")
    P("h4i_slow_all", f_int(sum(len(s["slow"]) for s in h4i_all)) if h4i_all else None, "scans_intel", "Intel scans with a tag h4-...: rows with slow = true, summed")
    P("h4i_max_all", f_pct(max(s["r"]["max_pct"] for s in h4i_all)) if h4i_all else None, "scans_intel", "Intel scans with a tag h4-...: highest max_pct")
    em = re.search(r"\*\*Scan ES\*\*: tron's own scan of (\d{4}-\d\d-\d\d) on (\S+)", md)
    P("es_day", em.group(1) if em else None, "record", "section \"Chain 4\", words: the day of tron's scan ES")
    P("es_machine", em.group(2) if em else None, "record", "section \"Chain 4\", words: the machine of tron's scan ES")
    pk = [o for o in sorted(es_pct) if tm and t_lo <= o <= t_hi]
    tops = sorted([o for i, o in enumerate(pk) if (i == 0 or es_pct[o] > es_pct[pk[i - 1]]) and (i == len(pk) - 1 or es_pct[o] > es_pct[pk[i + 1]])], key=lambda o: -es_pct[o])[:2]
    tops.sort()
    dip = min([o for o in pk if tops[0] < o < tops[1]], key=lambda o: es_pct[o]) if len(tops) == 2 and tops[1] - tops[0] > step_es else None
    same = dip is not None and all(o in k4 for o in tops + [dip]) and k4[dip] < min(k4[tops[0]], k4[tops[1]]) - 1.0
    D["h4_shape"] = {"tops": tops, "dip": dip, "same": same}
    P("es_tops", (" and ".join(f_int(o) for o in tops)) if len(tops) == 2 else None, "tron_scan_es", "loop ticks inside tron's slow range: the offsets of the two highest local peaks")
    P("es_dip", f_int(dip) if dip is not None else None, "tron_scan_es", "loop ticks: the lowest offset between these two peaks")

    # -- chain 4b: what the level 4 effect needs
    mm = re.search(r"(\d+) MiB per thread", md)
    mib_ref = float(mm.group(1)) if mm else None
    B = {}
    for t in H4B_ORDER:
        B[t] = find_scan(S, "amd", "", "h4-%s-w-L4" % t)
    D["h4b"] = B
    D["h4b_ref"] = B.get("yt24")
    D["h4b_labels"] = {t: h4b_label(s, B.get("yt24"), mib_ref) for t, s in B.items() if s}
    for t in H4B_ORDER:
        s = B[t]
        P("h4b_%s_max" % t, f_pct(s["r"]["max_pct"]) if s else None, "h4b_w", "scan ladder-h4-%s-w-L4: max_pct" % t)
        P("h4b_%s_threads" % t, f_int(int(s["cfg"]["threads"])) if s and s["cfg"].get("threads") else None, "h4b_w", "scan ladder-h4-%s-w-L4: configuration line, threads" % t)
    refs = [B[t]["r"]["max_pct"] for t in ("yt24", "yt24b") if B[t]]
    P("h4b_ref_max", (" and ".join("%+.2f" % x for x in refs) + " %") if refs else None, "h4b_w", "scans ladder-h4-yt24-w-L4 and ladder-h4-yt24b-w-L4 (the reference and its repeat): max_pct")
    P("h4b_p8_cut", ("%.0f %%" % (100.0 * (1.0 - B["yP8"]["r"]["max_pct"] / (sum(refs) / len(refs))))) if refs and B["yP8"] else None, "h4b_w",
      "max_pct of the scan with the prefetch request against the mean max_pct of the two reference scans: the part that the request removes")
    P("h4b_scans", f_int(sum(1 for s in B.values() if s)) if any(B.values()) else None, "h4b_w", "scans of chain 4b with W alone: count")
    P("h4b_sets", f_int(B["yt24"]["r"]["settings"]) if B["yt24"] else None, "h4b_w", "scan ladder-h4-yt24-w-L4: settings")
    none_slow = [t for t in H4B_ORDER if B[t] and not B[t]["slow"]]
    P("h4b_none_slow", f_int(len(none_slow)) if any(B.values()) else None, "h4b_w", "scans of chain 4b with W alone that have no slow setting: count")
    t9 = I.json("test9_amd") or {}
    cells9 = [(t9[c]["users"], (t9[c].get("block_diff_ticks") or {}).get("word")) for c in t9.get("cells") or [] if c in t9]
    words9 = lambda v: ((", ".join(str(u) for u in v[:-1]) + " and %d" % v[-1]) if len(v) > 1 else (str(v[0]) if v else None))
    P("t9_none_users", words9(sorted(u for u, w in cells9 if w == "no block difference shows")), "test9_amd", "cells whose block_diff_ticks.word is \"no block difference shows\": users")
    P("t9_diff_users", words9(sorted(u for u, w in cells9 if w == "a block difference shows")), "test9_amd", "cells whose block_diff_ticks.word is \"a block difference shows\": users")

    # -- the short program of the level 4 form (kvmini4), first output file
    k4p = I.path("kvmini4_amd")
    k4f = read_kvmini(k4p) if k4p else None
    D["km4"] = k4f
    secs4 = [x for x in (k4f or {}).get("sections", []) if x["kind"] != "broken"]
    d4 = [x for x in secs4 if x["kind"] == "pair" and "default pair" in x["title"] and re.search(r"run \d+", x["title"])]
    pc = lambda ss: ((", ".join("%+.2f" % x["diff_pct"] for x in ss[:-1]) + (" and " if len(ss) > 1 else "") + "%+.2f %%" % ss[-1]["diff_pct"]) if ss else None)
    how4 = "%s: " % (k4f["file"] if k4f else "the output file of kvmini4")
    P("km4_pcts", pc(d4), "kvmini4_amd", how4 + "\"difference of the visit time\" of the sections \"run n: default pair\"")
    P("km4_rng", f_rng(min(x["diff_pct"] for x in d4), max(x["diff_pct"] for x in d4)) if d4 else None, "kvmini4_amd", how4 + "the same sections, lowest and highest")
    P("km4_runs", f_int(len(d4)) if d4 else None, "kvmini4_amd", how4 + "count of the sections \"run n: default pair\"")
    P("km4_se_rng", ("%.2f to %.2f %%" % (min(x["se_pct"] for x in d4), max(x["se_pct"] for x in d4))) if d4 else None, "kvmini4_amd", how4 + "the same sections: standard error")
    P("km4_slow_w", f_int(d4[0]["slow"]["w"]) if d4 else None, "kvmini4_amd", how4 + "first section: offset of W in the first line")
    P("km4_fast_w", f_int(d4[0]["fast"]["w"]) if d4 else None, "kvmini4_amd", how4 + "first section: offset of W in the second line")
    P("km4_s_off", f_int(d4[0]["s_off"]) if d4 and d4[0].get("s_off") is not None else None, "kvmini4_amd", how4 + "first section: offset of S and Q")
    P("km4_threads", f_int(d4[0]["threads"]) if d4 and d4[0].get("threads") else None, "kvmini4_amd", how4 + "first section: thread count")
    P("km4_row_ns", ns_diffs(d4, "row"), "kvmini4_amd", how4 + "column row loop of the same sections: first line minus second line")
    P("km4_smv_ns", ns_diffs(d4, "smv"), "kvmini4_amd", how4 + "column softmax+V of the same sections: first line minus second line")
    rq4 = [x for x in secs4 if x["kind"] == "request"]
    P("km4_req", pc(rq4), "kvmini4_amd", how4 + "section with the prefetch request: difference of the visit time")
    th4 = lambda n: [x for x in secs4 if x["kind"] == "pair" and x not in d4 and x.get("threads") == n]
    P("km4_t1", pc(th4(1)), "kvmini4_amd", how4 + "section with 1 thread: difference of the visit time")
    P("km4_t12", pc(th4(12)), "kvmini4_amd", how4 + "section with 12 threads: difference of the visit time")
    P("km4_t48", pc(th4(48)), "kvmini4_amd", how4 + "sections with 48 threads, in file order: difference of the visit time")
    sc4 = {x["slow"]["w"]: x for x in secs4 if x["kind"] == "scan"}
    D["km4_scan"] = sc4
    c4v = {o: x["diff_pct"] for o, x in sc4.items()}
    P("km4_scan_n", f_int(len(sc4)) if sc4 else None, "kvmini4_amd", how4 + "count of the sections \"scan\"")
    P("km4_scan_rng", f_rng(min(c4v.values()), max(c4v.values())) if sc4 else None, "kvmini4_amd", how4 + "sections \"scan\": lowest and highest difference of the visit time")
    high4 = sorted(o for o, v in c4v.items() if v > 1.0)
    P("km4_scan_high", ranges(high4, step=128) if high4 else None, "kvmini4_amd", how4 + "sections \"scan\": the offsets of W with a difference above +1.0 %")
    cq = corr(c4v, es_loop) if sc4 and es_loop else None
    P("km4_corr", ("%.3f" % cq) if cq is not None else None, "kvmini4_amd", how4 + "sections \"scan\": difference of the visit time against the loop ticks of tron's scan ES, Pearson correlation over the common offsets (computed by the generator)")
    v4 = curve(l4) if l4 else {}
    ch = corr(c4v, v4) if sc4 and v4 else None
    P("km4_corr_h4", ("%.3f" % ch) if ch is not None else None, "kvmini4_amd", how4 + "sections \"scan\" against the visit curve of the kvhello scan ladder-h4-a-w-L4, Pearson correlation over the common offsets (computed by the generator)")
    src4 = I.text("kvmini4_src")
    P("km4_lines", f_int(len(src4.splitlines())) if src4 else None, "kvmini4_src", "count of the lines of the file")
    P("km4_sha", (k4f["binaries"][0] if k4f and k4f["binaries"] else None), "kvmini4_amd", how4 + "head line \"binary\"")
    P("km4_load", k4f["loadavg"] if k4f else None, "kvmini4_amd", how4 + "head line \"load average\", first value")

    # -- lab runs of kvmini4: the two rate tests (AMD) and the query-row series (both machines)
    mean = lambda v: sum(v) / len(v)
    RT = {}
    for form, key in (("rate", "kvmini4_rate_amd"), ("rate2", "kvmini4_rate2_amd")):
        p = I.path(key)
        f = read_kvmini(p) if p else None
        RT[form] = {"file": f, "layouts": {}}
        if not f:
            continue
        secs = [x for x in f["sections"] if x["kind"] == "pair" and x.get("form") == form]
        refs = [x for x in f["sections"] if x["kind"] == "pair" and x.get("reference")]
        RT[form]["refs"] = refs
        for th in sorted({x["threads"] for x in secs}):
            ss = [x for x in secs if x["threads"] == th]
            ctl = [x for x in ss if x["delay"] == 0]
            if not ctl:
                continue
            c_row, c_diff = mean([x["fast"]["row"] for x in ctl]), mean([x["diff_ns"] for x in ctl])
            pts = []
            for dl in sorted({x["delay"] for x in ss}):
                g = [x for x in ss if x["delay"] == dl]
                pts.append({"delay": dl, "runs": g, "mult": mean([x["fast"]["row"] for x in g]) / c_row, "share": 100.0 * mean([x["diff_ns"] for x in g]) / c_diff,
                            "row": mean([x["fast"]["row"] for x in g]), "diff": mean([x["diff_ns"] for x in g])})
            RT[form]["layouts"][th] = {"ctl": ctl, "ctl_row": c_row, "ctl_diff": c_diff, "points": pts}
    D["rate"] = RT
    for form, key, short in (("rate", "kvmini4_rate_amd", "rt1"), ("rate2", "kvmini4_rate2_amd", "rt2")):
        f = RT[form]["file"]
        howr = "%s: " % (f["file"] if f else "the output file of the rate test")
        P(short + "_runs", f_int(len([x for x in f["sections"] if x["kind"] != "broken"])) if f else None, key, howr + "count of the sections")
        for th, lay in sorted(RT[form]["layouts"].items()):
            pre = "%s_%d" % (short, th)
            P(pre + "_ctl_ns", ns_list([x["diff_ns"] for x in lay["ctl"]]), key, howr + "sections with %d threads and delay 0: difference of the visit time" % th)
            P(pre + "_ctl_pct", pct_list([x["diff_pct"] for x in lay["ctl"]]), key, howr + "sections with %d threads and delay 0: difference of the visit time in percent" % th)
            P(pre + "_ctl_row", ("%s ns" % f_int(lay["ctl_row"])), key, howr + "sections with %d threads and delay 0: row loop time with W at the fast offset, mean" % th)
            for q in lay["points"]:
                if q["delay"] == 0:
                    continue
                P("%s_d%d_x" % (pre, q["delay"]), "%.2f times" % q["mult"], key, howr + "%d threads, delay %d: row loop time with W at the fast offset, divided by that of delay 0 (means of the runs)" % (th, q["delay"]))
                P("%s_d%d_share" % (pre, q["delay"]), "%.0f %%" % q["share"], key, howr + "%d threads, delay %d: difference of the visit time in percent of that of delay 0 (means of the runs)" % (th, q["delay"]))
                P("%s_d%d_ns" % (pre, q["delay"]), ns_list([x["diff_ns"] for x in q["runs"]]), key, howr + "%d threads, delay %d: difference of the visit time" % (th, q["delay"]))
        refs = RT[form].get("refs") or []
        P(short + "_ref_pct", pct_list([x["diff_pct"] for x in refs]), key, howr + "sections \"kvmini4 reference\" at the start and at the end: difference of the visit time")
    # the point of the first form nearest to the visit time ratio of the two CPUs, and the control rule of the design row
    cr = re.search(r"delay 0 must repeat kvmini4 \(\+([\d.]+) to \+([\d.]+) %", md)
    P("rt1_ctl_rule", ("+%s to +%s %%" % cr.groups()) if cr else None, "record", "state row \"Rate test, design fixed before the run\": the range that the control must repeat")
    lay1 = RT["rate"]["layouts"].get(24)
    if cr and lay1:
        lo_, hi_ = float(cr.group(1)), float(cr.group(2))
        inside = [x["diff_pct"] for x in lay1["ctl"] if lo_ <= x["diff_pct"] <= hi_]
        above = [x["diff_pct"] for x in lay1["ctl"] if x["diff_pct"] > hi_]
        P("rt1_ctl_inside", f_int(len(inside)), "kvmini4_rate_amd", "sections with 24 threads and delay 0: count of the values inside the range of the control rule")
        P("rt1_ctl_above", pct_list(above) if above else None, "kvmini4_rate_amd", "sections with 24 threads and delay 0: the values above the range of the control rule")
    r1 = re.search(r"\(R1\) if the lower rate alone hides the effect, the visit difference in ns at the target point is below (\d+) % of the difference of the control", md)
    P("rt_r1_limit", ("%s %%" % r1.group(1)) if r1 else None, "record", "state row \"Rate test, design fixed before the run\", prediction R1: the limit")

    QR = {"amd": {}, "intel": {}}
    qfiles = {"amd": [read_kvmini(I.path(k)) for k in ("kvmini4_heads_amd", "kvmini4_heads2_amd") if I.path(k)],
              "intel": [read_kvmini(I.path(k)) for k in ("kvmini4_heads_intel",) if I.path(k)]}
    D["qfiles"] = qfiles
    for mach, files in qfiles.items():
        for f in files:
            for x in f["sections"]:
                if x["kind"] == "broken" or not x.get("heads"):
                    continue
                e = QR[mach].setdefault(x["heads"], {"pairs": [], "p48": [], "scan": []})
                if x["kind"] == "scan":
                    e["scan"].append(x)
                elif x["threads"] == 24:
                    e["pairs"].append(x)
                else:
                    e["p48"].append(x)
    D["qrows"] = QR
    qkey = {"amd": "kvmini4_heads_amd", "intel": "kvmini4_heads_intel"}
    for mach in ("amd", "intel"):
        for n, e in sorted(QR[mach].items(), reverse=True):
            key = qkey[mach] if not (mach == "amd" and n < 4) else "kvmini4_heads2_amd"
            howq = "sections \"h%d default pair, 24 threads\": " % n
            P("qr_%s_%d_pcts" % (mach, n), pct_list([x["diff_pct"] for x in e["pairs"]]), key, howq + "difference of the visit time")
            P("qr_%s_%d_row" % (mach, n), ("%s ns" % f_int(mean([x["fast"]["row"] for x in e["pairs"]]))) if e["pairs"] else None, key, howq + "row loop time with W at the fast offset, mean of the runs")
            P("qr_%s_%d_p48" % (mach, n), pct_list([x["diff_pct"] for x in e["p48"]]), key, "section \"h%d default pair, 48 threads\": difference of the visit time" % n)
            P("qr_%s_%d_scan" % (mach, n), f_rng(min(x["diff_pct"] for x in e["scan"]), max(x["diff_pct"] for x in e["scan"])) if e["scan"] else None, key,
              "sections \"h%d scan\": difference of the visit time, lowest and highest offset" % n)
    vr = re.search(r"a build is a valid probe when its default pair shows \+([\d.]+) % or more with 24 threads in both runs", md)
    ir = re.search(r"it shows no effect when all pairs and all scan offsets are inside \+-([\d.]+) %", md)
    P("qr_rule_valid", ("+%s %%" % vr.group(1)) if vr else None, "record", "state row \"Test of the Intel CPU at the read rate of the AMD CPU, design\": the limit of a valid probe")
    P("qr_rule_none", ("±%s %%" % ir.group(1)) if ir else None, "record", "the same row: the band inside which the Intel CPU shows no effect")
    valid = sorted((n for n, e in QR["amd"].items() if vr and len(e["pairs"]) >= 2 and all(x["diff_pct"] >= float(vr.group(1)) for x in e["pairs"])), reverse=True)
    D["qr_valid"] = valid
    P("qr_valid", words_list(valid) if valid else None, "kvmini4_heads_amd", "builds whose default pair is at or above the limit of a valid probe in both runs with 24 threads: their numbers of query rows")
    vv = [x["diff_pct"] for n in valid for x in QR["amd"][n]["pairs"]]
    P("qr_amd_rng", f_rng(min(vv), max(vv)) if vv else None, "kvmini4_heads_amd", "default pairs with 24 threads of the valid builds: lowest and highest difference of the visit time")
    P("qr_amd_valid_span", ("%d to %d" % (min(valid), max(valid))) if valid else None, "kvmini4_heads_amd", "the valid builds: lowest and highest number of query rows")
    iv = [x for e in QR["intel"].values() for k in ("pairs", "p48", "scan") for x in e[k]]
    imax = max(iv, key=lambda x: abs(x["diff_pct"])) if iv else None
    P("qr_intel_maxabs", ("±%.2f %%" % abs(imax["diff_pct"])) if imax else None, "kvmini4_heads_intel", "every section of the file: the largest absolute difference of the visit time")
    P("qr_intel_max", f_pct(imax["diff_pct"]) if imax else None, "kvmini4_heads_intel", "every section of the file: the difference of the visit time with the largest absolute value")
    P("qr_intel_n", f_int(len(iv)) if iv else None, "kvmini4_heads_intel", "count of the sections with a difference of the visit time")
    D["qr_verdict"] = None
    if iv and ir and vr:
        hit_i = [n for n in valid if n in QR["intel"] and len(QR["intel"][n]["pairs"]) >= 2 and all(x["diff_pct"] >= float(vr.group(1)) for x in QR["intel"][n]["pairs"])]
        D["qr_verdict"] = "effect" if hit_i else ("none" if abs(imax["diff_pct"]) <= float(ir.group(1)) else "open")
    a16, i16, i8 = QR["amd"].get(16), QR["intel"].get(16), QR["intel"].get(8)
    P("qr_intel16_x", ("%.2f times" % (mean([x["fast"]["row"] for x in i16["pairs"]]) / mean([x["fast"]["row"] for x in a16["pairs"]]))) if a16 and i16 and a16["pairs"] and i16["pairs"] else None,
      "kvmini4_heads_intel", "sections \"h16 default pair, 24 threads\": row loop time with W at the fast offset, divided by the same value of the AMD machine (means of the runs)")
    D["qr_intel16_x"] = (mean([x["fast"]["row"] for x in i16["pairs"]]) / mean([x["fast"]["row"] for x in a16["pairs"]])) if a16 and i16 and a16["pairs"] and i16["pairs"] else None
    load_i = [f["loadavg"] for f in qfiles["intel"] if f.get("loadavg")]
    P("qr_intel_load", load_i[0] if load_i else None, "kvmini4_heads_intel", "head line \"load average\", first value")
    # Intel machine facts from the state row of the look after the queue
    mc = re.search(r"CPU: (Intel Xeon \w+), microcode (0x[0-9a-f]+)", md)
    P("intel_cpu", ("%s, microcode %s" % mc.groups()) if mc else None, "record", "state row \"delphi-3b35, read-only look after the queue\": CPU and microcode")
    m2 = re.search(r"L2 ([\d,]+) KiB, (\d+) ways, ([\d,]+) sets, per core\. L3 ([\d,]+) KiB \((\d+) MiB\), (\d+) ways, shared by the whole socket", md)
    P("intel_l2", ("%s KiB, %s ways, for each core" % m2.groups()[:2]) if m2 else None, "record", "the same row: second-level cache")
    P("intel_l3", ("%s MiB, %s ways, shared by the whole socket" % (m2.group(5), m2.group(6))) if m2 else None, "record", "the same row: third-level cache")
    am = re.search(r"with AMX on the loop that the probe switches move works on about ([\d.]+) % of the key tokens", md)
    P("amx_loop_share", ("%s %%" % am.group(1)) if am else None, "record", "state row \"Intel queue fq result\", limits of the test: share of the key tokens in the loop whose arrays the test moved, with AMX on")

    # -- lab runs of kvmini4 with one value for each thread (run 6 and later), and the memory read test membw
    ptf = []
    for p in sorted(I.files("kvmini4_pt_all") or []):
        try:
            f = read_pt(p)
        except OSError:
            continue
        if any(s["kind"] in ("pt", "membw") for s in f["sections"]):
            ptf.append(f)
    D["pt"] = ptf
    usual = [s for f in ptf for s in f["sections"] if s["kind"] == "pt" and s["title"].startswith("pt usual list (half A first), 24 threads")]
    for h in "AB":
        v = [half_pct(half_of(s, h)) for s in usual]
        P("pt_usual_" + h, pct_list([x for x in v if x is not None]) if usual else None, "kvmini4_pt_all",
          "sections \"pt usual list (half A first), 24 threads\" and their repeats: mean difference in ns of the threads on %s, divided by their mean visit with W "
          "at the reference place (the way of kvmini4_pt_read.py)" % ("the first 48 CPUs of the socket" if h == "A" else "the last 48 CPUs of the socket"))
    P("pt_files", words_list([f["file"].split("/")[-1] for f in ptf]) if ptf else None, "kvmini4_pt_all", "the files that hold one line for each thread or a section of membw")

    # -- update 6: the single program with lab threads and reading threads (run 9: first frame of the thread records,
    #    run 10: both frames), the runs 6 to 8 with one value for each thread, the matched-load test on the Intel CPU
    LDK = {"r6": "kvmini4_pt_amd", "r7": "kvmini4_run7_amd", "r8": "kvmini4_run8_amd", "r9": "kvmini4_run9_amd", "r10": "kvmini4_run10_amd", "i5": "kvmini4_run5_intel"}
    LD = {}
    for k, key in LDK.items():
        p = I.path(key)
        LD[k] = read_pt(p) if p else None
    D["ld"] = LD
    def PS(name, k, title, fn, fmt, what):
        """Registers a number of one section of an output file: fn(section), formatted. A missing section gives pending."""
        s = pt_sec(LD[k], title)
        try:
            v = fn(s) if s else None
        except (KeyError, IndexError, TypeError, ZeroDivisionError):
            v = None
        P(name, fmt(v) if v is not None else None, LDK[k], "section \"%s\": %s" % (title, what))
        return v
    def PL(name, k, titles, fn, fmt, what):
        """Registers a list of numbers, one for each of the sections."""
        ss = [pt_sec(LD[k], t) for t in titles]
        try:
            v = [fn(s) for s in ss] if all(ss) else None
        except (KeyError, IndexError, TypeError, ZeroDivisionError):
            v = None
        P(name, fmt(v) if v else None, LDK[k], "sections %s: %s" % (" and ".join("\"%s\"" % t for t in titles), what))
        return v
    us = lambda v: "%.1f us" % (v / 1000.0)
    sus = lambda v: "%+.1f us" % (v / 1000.0)
    pct0, pct1, pct2 = (lambda v: "%+.0f %%" % v), (lambda v: "%+.1f %%" % v), (lambda v: "%+.2f %%" % v)
    lst = lambda d: (lambda v: (", ".join("%+.*f" % (d, x) for x in v[:-1]) + (" and " if len(v) > 1 else "") + "%+.*f %%" % (d, v[-1])))
    dp = lambda s: s["diff_pct"]
    hA, hB = (lambda s: half_pct(half_of(s, "A"))), (lambda s: half_pct(half_of(s, "B")))
    wA = "difference of the visit time"
    wH = "mean difference of the threads of %s, divided by their mean visit with W at the reference place (the way of kvmini4_pt_read.py)"
    C6 = "clean frame, half A, 6 groups: "
    t_hl, t_rep, t_ctl, t_no, t_pf = (C6 + "12 lab threads, 24 stream threads", C6 + "12 lab threads, 24 stream threads, repeat", C6 + "control W 1088 against 1088",
                                      C6 + "12 lab threads, no stream threads", C6 + "prefetch request 8 rows ahead")
    D["ld_titles"] = {"hl": t_hl, "rep": t_rep, "ctl": t_ctl, "no": t_no, "pf": t_pf}
    for name, key in (("ld_lines", "kvmini4_load2_src"), ("ld1_lines", "kvmini4_load_src")):
        src_l = I.text(key)
        P(name, f_int(len(src_l.rstrip("\n").split("\n"))) if src_l else None, key, "count of the lines of the source file")
    PS("ld_lab_n", "r10", t_hl, lambda s: s["lab_n"], f_int, "count of the lab threads (line \"kvmini4: N threads\")")
    PS("ld_stream_n", "r10", t_hl, lambda s: s["stream_n"], f_int, "count of the reading threads (line \"stream threads: N\")")
    PS("ld_slow_w", "r10", t_hl, lambda s: s["w"][0]["off"], f_int, "offset of W in the first line \"W at offset\"")
    PS("ld_fast_w", "r10", t_hl, lambda s: s["w"][1]["off"], f_int, "offset of W in the second line \"W at offset\" (the reference place)")
    PS("ld_slow_us", "r10", t_hl, lambda s: s["w"][0]["visit"], us, "visit with W at the first place, ns divided by 1,000")
    PS("ld_fast_us", "r10", t_hl, lambda s: s["w"][1]["visit"], us, "visit with W at the reference place, ns divided by 1,000")
    hl_ns = PS("ld_diff_us", "r10", t_hl, lambda s: s["diff_ns"], sus, wA + ", ns divided by 1,000")
    PS("ld_row_us", "r10", t_hl, lambda s: s["w"][0]["row"] - s["w"][1]["row"], sus, "row loop with W at the first place minus row loop at the reference place, ns divided by 1,000")
    PS("ld_pct", "r10", t_hl, dp, pct0, wA + ", rounded to a whole percent")
    PS("ld_pct2", "r10", t_hl, dp, pct2, wA)
    PS("ld_rep_pct", "r10", t_rep, dp, pct0, wA + ", rounded to a whole percent")
    PS("ld_rep_pct2", "r10", t_rep, dp, pct2, wA)
    PS("ld_ctl_pct", "r10", t_ctl, dp, pct2, wA)
    PS("ld_ctl_us", "r10", t_ctl, lambda s: s["w"][1]["visit"], us, "visit with W at the reference place, ns divided by 1,000")
    PS("ld_no_pct", "r10", t_no, dp, pct2, wA)
    no_ns = PS("ld_no_us", "r10", t_no, lambda s: s["w"][1]["visit"], us, "visit with W at the reference place, ns divided by 1,000")
    PS("ld_pf_pct", "r10", t_pf, dp, pct2, wA)
    PS("ld_pf_pct0", "r10", t_pf, dp, pct0, wA + ", rounded to a whole percent")
    pf_ns = PS("ld_pf_slow_us", "r10", t_pf, lambda s: s["w"][0]["visit"], us, "visit with W at the first place, ns divided by 1,000")
    PS("ld_pf_fast_us", "r10", t_pf, lambda s: s["w"][1]["visit"], us, "visit with W at the reference place, ns divided by 1,000")
    s_pf, s_hl, s_no = pt_sec(LD["r10"], t_pf), pt_sec(LD["r10"], t_hl), pt_sec(LD["r10"], t_no)
    P("ld_pf_cut", ("%.0f %%" % (100.0 * (1.0 - s_pf["diff_ns"] / s_hl["diff_ns"]))) if s_pf and s_hl else None, "kvmini4_run10_amd",
      "1 minus the difference in ns of the section \"%s\", divided by the difference in ns of the section \"%s\"" % (t_pf, t_hl))
    P("ld_fac", ("%.1f times" % (s_hl["w"][1]["visit"] / s_no["w"][1]["visit"])) if s_hl and s_no else None, "kvmini4_run10_amd",
      "visit with W at the reference place: section \"%s\" divided by section \"%s\"" % (t_hl, t_no))
    PS("ld_halfB_pct", "r10", "clean frame, half B, 6 groups: 12 lab threads, 24 stream threads", dp, pct0, wA + ", rounded to a whole percent")
    PS("ld_g5_pct", "r10", "clean frame, half A, 5 groups: 10 lab threads, 20 stream threads", dp, pct0, wA + ", rounded to a whole percent")
    PS("ld_g5_pct2", "r10", "clean frame, half A, 5 groups: 10 lab threads, 20 stream threads", dp, pct2, wA)
    PS("ld_g4_pct", "r10", "clean frame, half A, 4 groups: 8 lab threads, 16 stream threads", dp, pct1, wA + ", one decimal")
    PS("ld_g4_pct2", "r10", "clean frame, half A, 4 groups: 8 lab threads, 16 stream threads", dp, pct2, wA)
    t_us = ["clean frame, usual list of 24 lab threads, no stream threads", "clean frame, usual list of 24 lab threads, no stream threads, repeat"]
    PL("ld_usual_pcts", "r10", t_us, dp, lst(2), wA)
    PL("ld_usual_A", "r10", t_us, hA, lst(2), wH % "the first CPU half")
    PL("ld_usual_B", "r10", t_us, hB, lst(2), wH % "the second CPU half")
    t_ff = ["first frame, half A, 6 groups: 12 lab threads, 24 stream threads", "first frame, half A, 6 groups: 12 lab threads, 24 stream threads, repeat"]
    PL("ld_first_pcts", "r10", t_ff, dp, lst(0), wA + ", rounded to whole percent")
    PS("ld_first_usual", "r10", "first frame, usual list of 24 lab threads, no stream threads", dp, pct2, wA)
    PS("ld_ctl24_pct", "r10", "clean frame, usual list of 24 lab threads, control W 1088 against 1088", dp, pct2, wA)
    # run 9: the first frame, the number of loaded cache groups, the other socket, other places of W
    G9 = ["half A, 6 groups: 12 lab threads, no stream threads", "half A, 1 group: 2 lab threads, 4 stream threads", "half A, 2 groups: 4 lab threads, 8 stream threads",
          "half A, 3 groups: 6 lab threads, 12 stream threads", "half A, 4 groups: 8 lab threads, 16 stream threads", "half A, 5 groups: 10 lab threads, 20 stream threads"]
    for n, t in enumerate(G9):
        PS("ld1_g%d_pct" % n, "r9", t, dp, pct2, wA)
    t_96 = ["half A, 6 groups: 12 lab threads, 24 stream threads", "half A, 6 groups: 12 lab threads, 24 stream threads, repeat"]
    PL("ld1_g6_pcts", "r9", t_96, dp, lst(2), wA)
    PL("ld1_g6_pcts0", "r9", t_96, dp, lst(0), wA + ", rounded to whole percent")
    t_all = "all 12 groups of socket 1: 24 lab threads, 48 stream threads"
    PS("ld1_all12_A", "r9", t_all, hA, pct2, wH % "the first CPU half")
    PS("ld1_all12_B", "r9", t_all, hB, pct2, wH % "the second CPU half")
    PS("ld1_all12_A0", "r9", t_all, hA, pct0, wH % "the first CPU half" + ", rounded to a whole percent")
    PS("ld1_all12_B1", "r9", t_all, hB, pct1, wH % "the second CPU half" + ", one decimal")
    PS("ld1_s0a_pct", "r9", "socket 0, first 6 groups: 12 lab threads, 24 stream threads", dp, pct0, wA + ", rounded to a whole percent")
    PS("ld1_s0b_pct", "r9", "socket 0, last 6 groups: 12 lab threads, 24 stream threads", dp, pct0, wA + ", rounded to a whole percent")
    PS("ld1_w2560_pct", "r9", "half A, 6 groups: W 2560 against 1088 (second peak)", dp, pct0, wA + ", rounded to a whole percent")
    PS("ld1_w1600_pct", "r9", "half A, 6 groups: W 1600 against 1088 (a fast place)", dp, pct1, wA + ", one decimal")
    PS("ld1_halfB_pct", "r9", "half B, 6 groups: 12 lab threads, 24 stream threads", dp, pct0, wA + ", rounded to a whole percent")
    s94, s90, s9p, s9h = pt_sec(LD["r9"], G9[4]), pt_sec(LD["r9"], G9[0]), pt_sec(LD["r9"], "half A, 6 groups: prefetch request 8 rows ahead"), pt_sec(LD["r9"], t_96[0])
    P("ld1_g4_fac", ("%.1f times" % (s94["w"][1]["visit"] / s90["w"][1]["visit"])) if s94 and s90 else None, "kvmini4_run9_amd",
      "visit with W at the reference place: section \"%s\" divided by section \"%s\"" % (G9[4], G9[0]))
    P("ld1_pf_cut", ("%.0f %%" % (100.0 * (1.0 - s9p["diff_ns"] / s9h["diff_ns"]))) if s9p and s9h else None, "kvmini4_run9_amd",
      "1 minus the difference in ns of the section with the prefetch request, divided by the difference in ns of the section \"%s\"" % t_96[0])
    six = [s["diff_pct"] for k in ("r9", "r10") for s in (LD[k] or {}).get("sections", [])
           if s["kind"] == "pt" and s["lab_n"] == 12 and s["stream_n"] == 24 and s["prefetch"] == 0 and len(s["w"]) == 2 and (s["w"][0]["off"], s["w"][1]["off"]) == (64, 1088)
           and re.search(r"6 groups", s["title"])]
    P("ld6_rng", ("%+.0f to %+.0f %%" % (min(six), max(six))) if six else None, "kvmini4_run10_amd",
      "run 9 and run 10: the %d sections with 6 loaded cache groups (12 lab threads, 24 reading threads) and W at 64 against 1,088: lowest and highest difference" % len(six))
    P("ld6_n", f_int(len(six)) if six else None, "kvmini4_run10_amd", "run 9 and run 10: count of the sections with 6 loaded cache groups and W at 64 against 1,088")
    # run 8: whose array place slows a thread, and the number of reading threads in the cache groups of the lab threads
    t_b = ["p1 only half B moves, half A keeps 1088", "p1 only half B moves, half A keeps 1088, repeat"]
    t_a = ["p1 only half A moves, half B keeps 1088", "p1 only half A moves, half B keeps 1088, repeat"]
    PL("r8_onlyB", "r8", t_b, hB, lst(2), wH % "the second CPU half")
    PL("r8_onlyB1", "r8", t_b, hB, lst(1), wH % "the second CPU half" + ", one decimal")
    PL("r8_onlyB_A", "r8", t_b, hA, lst(2), wH % "the first CPU half")
    PL("r8_onlyA", "r8", t_a, hA, lst(2), wH % "the first CPU half")
    PL("r8_onlyA_B", "r8", t_a, hB, lst(2), wH % "the second CPU half")
    PS("r8_s6", "r8", "p2 W 64 against 1088, 6 stream threads (1 per cache group)", dp, pct1, wA + ", one decimal")
    PS("r8_s12", "r8", "p2 W 64 against 1088, 12 stream threads (2 per cache group)", dp, pct0, wA + ", rounded to a whole percent")
    t_24 = ["p2 W 64 against 1088, 24 stream threads (4 per cache group)", "p2 W 64 against 1088, 24 stream threads, repeat"]
    v24 = PL("r8_s24", "r8", t_24, dp, lambda v: "%+.0f to %+.0f %%" % (min(v), max(v)), wA + ", rounded to whole percent")
    PL("r8_s24_2", "r8", t_24, dp, lst(2), wA)
    PS("r8_one_lab", "r8", "p2 1 lab thread CPU 98, 7 stream threads on the other cores of its cache group", dp, pct2, wA)
    # run 7: reading threads in the other CPU half, and in the cache groups of the lab threads
    oth = [s["diff_pct"] for s in (LD["r7"] or {}).get("sections", []) if re.match(r"half ([AB]) 12 lab threads, \d+ stream threads in half [AB]", s["title"]) and s["diff_pct"] is not None]
    P("r7_other_rng", f_rng(min(oth), max(oth), 1) if oth else None, "kvmini4_run7_amd",
      "the %d sections \"half X 12 lab threads, N stream threads in half Y\" (reading threads in the other CPU half): lowest and highest difference" % len(oth))
    same = [s["diff_pct"] for s in (LD["r7"] or {}).get("sections", []) if re.match(r"half ([AB]) 12 lab threads, 24 stream threads on other cores of half \1", s["title"])]
    P("r7_same", (", ".join("%+.0f" % x for x in same[:-1]) + " and %+.0f %%" % same[-1]) if len(same) > 1 else None, "kvmini4_run7_amd",
      "the sections \"half X 12 lab threads, 24 stream threads on other cores of half X\": difference, rounded to whole percent")
    both = same + (v24 or [])
    P("same_rng", ("%+.0f to %+.0f %%" % (min(both), max(both))) if both else None, "kvmini4_run8_amd",
      "run 7 (reading threads on other cores of the half of the lab threads) and run 8 (24 reading threads in the cache groups of the lab threads): lowest and highest difference")
    # run 6: small layouts, the halves alone, the memory read test membw
    t_hb = ["pt half B alone, 2 per group, 12 threads", "pt half B alone, 2 per group, 12 threads, repeat"]
    PL("r6_halfB_alone", "r6", t_hb, dp, lst(2), wA)
    mbw = {}
    for s in (LD["r6"] or {}).get("sections", []):
        m = re.match(r"membw half ([AB]) alone, \d per group, (\d+) threads", s["title"])
        if m and s["kind"] == "membw" and s["cpus"]:
            mbw.setdefault(int(m.group(2)), []).append(sum(g for _, _, g in s["cpus"]) / len(s["cpus"]))
    D["mbw_amd"] = mbw
    for n in (12, 24, 48):
        v = mbw.get(n)
        P("mb_a%d" % n, (" and ".join("%.2f" % x for x in v) + " GB/s") if v else None, "kvmini4_pt_amd",
          "sections \"membw half A alone\" and \"membw half B alone\" with %d threads: mean of the values of the threads" % n)
        P("mb_a%d_0" % n, ("%.0f GB/s" % (sum(v) / len(v))) if v else None, "kvmini4_pt_amd",
          "sections \"membw half A alone\" and \"membw half B alone\" with %d threads: mean of the two half values, rounded" % n)
    # the matched-load test on the Intel CPU
    il = il_steps(LD["i5"])
    D["il"] = il
    ilp = [s["diff_pct"] for s, _ in il]
    P("il_n", f_int(len(il)) if il else None, "kvmini4_run5_intel", "count of the sections with a pair of two places of W")
    P("il_rng", f_rng(min(ilp), max(ilp)) if il else None, "kvmini4_run5_intel", "difference of the visit time: lowest and highest of all sections with a pair")
    f72 = [f for s, f in il if f and s["stream_n"] == max(x["stream_n"] for x, _ in il)]
    fall = [f for _, f in il if f]
    P("il_fac_rng", ("%.2f to %.2f" % (min(f72), max(f72))) if f72 else None, "kvmini4_run5_intel",
      "load factor (visit with W at the reference place divided by the visit of the section without reading threads with the same query rows and lab threads) of the "
      "sections with the most reading threads: lowest and highest")
    P("il_fac_max", ("%.2f" % max(fall)) if fall else None, "kvmini4_run5_intel", "load factor: the highest of all sections")
    P("il_fac_all_rng", ("%.2f to %.2f" % (min(fall), max(fall))) if fall else None, "kvmini4_run5_intel", "load factor: lowest and highest of all sections with reading threads")
    P("il_stream_max", f_int(max(s["stream_n"] for s, _ in il)) if il else None, "kvmini4_run5_intel", "the largest count of reading threads of a section")
    heavy = [s for s, _ in il if s["stream_n"] == 72 and s["qrows"] == 16]
    hs = [s["diff_pct"] for s in heavy if s["w"][0]["off"] != s["w"][1]["off"]]
    hc = [s["diff_pct"] for s in heavy if s["w"][0]["off"] == s["w"][1]["off"]]
    P("il_heavy_rng", f_rng(min(hs), max(hs)) if hs else None, "kvmini4_run5_intel",
      "sections with 72 reading threads and 16 query rows, W at 64, 2,560 or 0 against 1,088: lowest and highest difference")
    P("il_heavy_ctl", (lst(2)(hc)) if hc else None, "kvmini4_run5_intel", "section with 72 reading threads, W at 1,088 against 1,088 (control): difference")
    tot = [s["stream_total"] for s, _ in il if s["stream_total"]]
    P("il_total_max", ("%.0f GB/s" % max(tot)) if tot else None, "kvmini4_run5_intel", "lines \"stream load on ...: total\": the highest value")
    P("il_totals", (", ".join("%.1f" % x for x in sorted(set(tot))) + " GB/s") if tot else None, "kvmini4_run5_intel", "lines \"stream load on ...: total\": every value")
    mbi = {}
    for s in (LD["i5"] or {}).get("sections", []):
        if s["kind"] == "membw":
            mbi[("alone", s.get("membw_n"))] = s["per"]
    for s, _ in il:
        if s["stream_per"] is not None and s["stream_n"] in (24, 36) and s["qrows"] == 16:
            mbi[("beside", s["stream_n"])] = s["stream_per"]
    D["mbw_intel"] = mbi
    for kind, n, name in (("alone", 24, "mb_i24"), ("alone", 48, "mb_i48"), ("beside", 24, "mb_i24b"), ("beside", 36, "mb_i36b")):
        P(name, ("%.2f GB/s" % mbi[(kind, n)]) if (kind, n) in mbi else None, "kvmini4_run5_intel",
          ("section \"membw alone, %d threads\": GB/s for each thread" % n) if kind == "alone" else ("section with %d reading threads on %d cores beside the lab threads: line \"stream load per thread\"" % (n, n)))
    core = [v for (kind, n), v in mbi.items() if n in (24, 36)]
    P("mb_i_rng", ("%.1f to %.1f GB/s" % (min(core), max(core))) if core else None, "kvmini4_run5_intel",
      "GB/s for each reading thread with 24 or 36 reading threads on as many cores (alone and beside the lab threads): lowest and highest")
    # the first program kvmini4 itself: every run of the default pair with 24 threads
    k4a = []
    for p in sorted(I.files("kvmini4_pt_all") or []):
        try:
            fx = read_pt(p)
        except OSError:
            continue
        k4a += [s["diff_pct"] for s in fx["sections"] if s["diff_pct"] is not None and re.match(r"kvmini4 (run \d+: default pair, 24 threads|reference at the (start|end)(: default pair, 24 threads|: 24 threads))$", s["title"])]
    P("km4_all_rng", f_rng(min(k4a), max(k4a), 1) if k4a else None, "kvmini4_pt_all",
      "every section of the plain binary kvmini4 with the default pair and 24 threads (titles \"kvmini4 run n: default pair, 24 threads\" and \"kvmini4 reference at the start / at the end\"): lowest and highest difference")
    P("km4_all_n", f_int(len(k4a)) if k4a else None, "kvmini4_pt_all", "count of these sections")
    # the memory read test of 2026-11-28 on two AMD machines
    D["mb1128"] = {"andoria-07": read_mb1128(I.text("membw_1128")), "andoria-11": read_mb1128(I.text("membw_1128_a11"))}
    for m, key, pre in (("andoria-07", "membw_1128", "mb07"), ("andoria-11", "membw_1128_a11", "mb11")):
        e = D["mb1128"][m]
        al, bo = [x["total"] for x in e if x["kind"] == "alone"], [x for x in e if x["kind"] == "both"]
        P(pre + "_alone", ("%.0f to %.0f GB/s" % (min(al), max(al))) if al else None, key, "lines \"socket n, half X alone\": lowest and highest total")
        P(pre + "_both", ("%.0f to %.0f GB/s" % (min(x["total"] for x in bo), max(x["total"] for x in bo))) if bo else None, key, "lines \"socket n, both halves\": lowest and highest value \"together\"")
        P(pre + "_both_A", ("%.0f to %.0f GB/s" % (min(x["A"] for x in bo), max(x["A"] for x in bo))) if bo else None, key, "lines \"socket n, both halves\": lowest and highest value of the first half")
        P(pre + "_both_B", ("%.0f to %.0f GB/s" % (min(x["B"] for x in bo), max(x["B"] for x in bo))) if bo else None, key, "lines \"socket n, both halves\": lowest and highest value of the second half")
    # the capture of the C program with the reading threads (perf6): IBS samples
    smp6 = I.json("samples_i6")
    D["samples"]["i6"] = smp6
    i6 = pool_samples(smp6)
    D["i6"] = i6
    ld6 = [v for lab, v in (smp6 or {}).items() if not lab.startswith("noload")]
    cap = lambda lab: (smp6 or {}).get(lab)
    ns_, nf_ = cap("noload-slow"), cap("noload-fast")
    P("i6n_store_x", ("%.1f times" % (ns_["store"]["miss_pct"] / nf_["store"]["miss_pct"])) if (ns_ and nf_ and nf_["store"]["miss_pct"]) else None, "samples_i6",
      "noload-slow.store.miss_pct / noload-fast.store.miss_pct")
    P("i6_k_n", f_int(sum(v["k"]["n"] for v in ld6)) if ld6 else None, "samples_i6", "k.n of the captures with the reading threads, summed")
    P("i6_tlb_n", f_int(round(sum(v["k"]["n"] * v["k"]["l1tlb_pct"] / 100.0 for v in ld6))) if ld6 else None, "samples_i6",
      "k.n x k.l1tlb_pct / 100 of the captures with the reading threads, summed")
    for side in ("slow", "fast"):
        a = i6.get(side)
        cs = [v for lab, v in (smp6 or {}).items() if lab.startswith(side)]
        P("i6_miss_" + side, (" and ".join("%.2f" % v["k"]["miss_pct"] for v in cs) + " %") if cs else None, "samples_i6", "%s captures: k.miss_pct" % side)
        P("i6_miss1_" + side, ("%.1f %%" % (100.0 * a["all"] / a["n"])) if a else None, "samples_i6", "%s captures, pooled: share of the K-row loads that missed the first-level cache" % side)
        P("i6_wait_" + side, ("%.0f cycles" % (sum(v["k"]["wait_per_load"] * v["k"]["n"] for v in cs) / sum(v["k"]["n"] for v in cs))) if cs else None, "samples_i6",
          "%s captures: k.wait_per_load, weighted by k.n" % side)
        P("i6_waits_" + side, (" and ".join("%.1f" % v["k"]["wait_per_load"] for v in cs) + " cycles") if cs else None, "samples_i6", "%s captures: k.wait_per_load" % side)
        P("i6_store_" + side, (" and ".join("%.2f" % v["store"]["miss_pct"] for v in cs) + " %") if cs else None, "samples_i6", "%s captures: store.miss_pct" % side)
        n_ = cap("noload-" + side)
        P("i6n_miss_" + side, ("%.2f %%" % n_["k"]["miss_pct"]) if n_ else None, "samples_i6", "noload-%s.k.miss_pct" % side)
        P("i6n_miss1_" + side, ("%.1f %%" % n_["k"]["miss_pct"]) if n_ else None, "samples_i6", "noload-%s.k.miss_pct, one decimal" % side)
        P("i6n_wait_" + side, ("%.1f cycles" % n_["k"]["wait_per_load"]) if n_ else None, "samples_i6", "noload-%s.k.wait_per_load" % side)
        P("i6n_store_" + side, ("%.1f %%" % n_["store"]["miss_pct"]) if n_ else None, "samples_i6", "noload-%s.store.miss_pct, one decimal" % side)
        P("i6n_store2_" + side, ("%.2f %%" % n_["store"]["miss_pct"]) if n_ else None, "samples_i6", "noload-%s.store.miss_pct" % side)
        rows0 = [v["by_row"]["0"] for v in cs if "0" in v.get("by_row", {})]
        P("i6_row0_miss_" + side, f_rng(min(x["miss_pct"] for x in rows0), max(x["miss_pct"] for x in rows0), 0).replace("+", "") if rows0 else None, "samples_i6",
          "%s captures: by_row 0 (the first K row of a 4 KiB page), miss_pct" % side)
        P("i6_row0_wait_" + side, ("%.0f to %.0f cycles" % (min(x["wait_per_load"] for x in rows0), max(x["wait_per_load"] for x in rows0))) if rows0 else None, "samples_i6",
          "%s captures: by_row 0, wait_per_load" % side)
        bl = [v["by_block"][b] for v in cs for b in sorted(v["by_block"]) if (b != "0" or side == "slow")]
        P("i6_blk_miss_" + side, ("%.1f to %.1f %%" % (min(x["miss_pct"] for x in bl), max(x["miss_pct"] for x in bl))) if bl else None, "samples_i6",
          "%s captures: by_block %s, miss_pct" % (side, "0 to 3 (all blocks of 16 rows)" if side == "slow" else "1 to 3 (the blocks after the first one)"))
        P("i6_blk_wait_" + side, ("%.0f to %.0f cycles" % (min(x["wait_per_load"] for x in bl), max(x["wait_per_load"] for x in bl))) if bl else None, "samples_i6",
          "%s captures: by_block %s, wait_per_load" % (side, "0 to 3" if side == "slow" else "1 to 3"))
    sl6 = [v for lab, v in (smp6 or {}).items() if lab.startswith("slow")]
    P("i6_lat_slow", ("%s cycles" % f_int(round(sum(v["k"]["miss_lat"] for v in sl6) / len(sl6)))) if sl6 else None, "samples_i6", "slow captures: k.miss_lat (wait of a K-row load that missed), mean of the captures")
    P("i6_lat_b0", ("%s to %s cycles" % (f_int(round(min(v["by_block"]["0"]["miss_lat"] for v in sl6))), f_int(round(max(v["by_block"]["0"]["miss_lat"] for v in sl6))))) if sl6 else None,
      "samples_i6", "slow captures: by_block 0 (the first 16 rows of a visit), miss_lat")
    m6 = re.search(r"K loads (\d+)", I.text("samples_i6_txt") or "")
    P("i6_captures", f_int(len(smp6)) if smp6 else None, "samples_i6", "count of captures")
    # tron for each CPU half (by-half.txt): the pooled lines
    bh = re.findall(r"engine (\S+) half ([AB]): L1 miss ([\d.]+) % \(slow, (\d+) reads\) against ([\d.]+) % \(fast, (\d+) reads\); wait per read ([\d.]+) against ([\d.]+) cycles", I.text("tron_by_half") or "")
    D["by_half"] = [{"eng": e, "half": h, "miss_s": float(a), "n_s": int(b), "miss_f": float(c), "n_f": int(d), "wait_s": float(x), "wait_f": float(y)} for e, h, a, b, c, d, x, y in bh]
    B = D["by_half"]
    P("bh_slow_rng", ("%.1f to %.1f %%" % (min(x["miss_s"] for x in B), max(x["miss_s"] for x in B))) if B else None, "tron_by_half", "pooled lines, slow side: L1 miss, lowest and highest of the 4 groups (2 engines, 2 CPU halves)")
    P("bh_fast_rng", ("%.1f to %.1f %%" % (min(x["miss_f"] for x in B), max(x["miss_f"] for x in B))) if B else None, "tron_by_half", "pooled lines, fast side: L1 miss, lowest and highest of the 4 groups")
    P("bh_wait_slow", ("%.1f to %.1f" % (min(x["wait_s"] for x in B), max(x["wait_s"] for x in B))) if B else None, "tron_by_half", "pooled lines, slow side: wait per read in cycles, lowest and highest of the 4 groups")
    P("bh_wait_fast", ("%.1f to %.1f" % (min(x["wait_f"] for x in B), max(x["wait_f"] for x in B))) if B else None, "tron_by_half", "pooled lines, fast side: wait per read in cycles, lowest and highest of the 4 groups")
    # the counter block with and without the reading threads (perf7)
    for lev in ("c7a", "c7n"):
        d7 = I.json("counters_" + lev)
        D["counters"][lev] = (d7, counter_table(d7)) if d7 else None
        m = re.search(r"#\s*\w+ level \d+: (\d+) runs, runs with a counter problem: (\d+)", I.text("counters_%s_txt" % lev) or "")
        P(lev + "_runs", f_int(int(m.group(1))) if m else None, "counters_%s_txt" % lev, "head line: count of runs")
        P(lev + "_problems", f_int(int(m.group(2))) if m else None, "counters_%s_txt" % lev, "head line: runs with a counter problem")
    def p7(pre, ev):
        c = (D.get("pf") or {}).get(pre)
        return c["pair"](ev) if c else (None, None, None)       # (fast, slow, separated)
    for pre in ("p7a", "p7n", "p8n", "p8f"):
        mem, dem = p7(pre, "l2_pf_miss_l2_l3.all"), p7(pre, "ls_dmnd_fills_from_sys.dram_io_near")
        ok = mem[0] is not None and dem[0] is not None
        P(pre + "_mem_slow", ("%.0f" % mem[1]) if ok else None, "counters_" + pre, "events.l2_pf_miss_l2_l3.all, W at the slow place: mean of the passes for each 1,000 stores, rounded")
        P(pre + "_mem_fast", ("%.0f" % mem[0]) if ok else None, "counters_" + pre, "events.l2_pf_miss_l2_l3.all, W at the fast place: mean of the passes for each 1,000 stores, rounded")
        P(pre + "_dem_slow", ("%.0f %%" % (100.0 * dem[1] / (dem[1] + mem[1]))) if ok else None, "counters_" + pre,
          "W at the slow place: events.ls_dmnd_fills_from_sys.dram_io_near divided by its sum with events.l2_pf_miss_l2_l3.all")
        P(pre + "_dem_fast", ("%.0f %%" % (100.0 * dem[0] / (dem[0] + mem[0]))) if ok else None, "counters_" + pre,
          "W at the fast place: events.ls_dmnd_fills_from_sys.dram_io_near divided by its sum with events.l2_pf_miss_l2_l3.all")
        st = re.search(r"stores per run \(work counter\): (\d+): ([\d.e+]+) \(spread [\d.]+ %\), (\d+): ([\d.e+]+)", I.text("counters_%s_txt" % pre) or "")
        ratio = (float(st.group(2)) / float(st.group(4))) if st else None
        D[pre + "_stores_ratio"] = ratio
        P(pre + "_stores_pct", ("%.1f %%" % (100.0 * (ratio - 1.0))) if ratio else None, "counters_%s_txt" % pre,
          "head line \"stores per run (work counter)\": the value of the slow place divided by the value of the fast place, minus 1")
        P(pre + "_fewer", ("%.0f %%" % (100.0 * (1.0 - mem[1] * ratio / mem[0]))) if ok and ratio else None, "counters_" + pre,
          "est.: 1 minus events.l2_pf_miss_l2_l3.all at the slow place times the ratio of the stores for each run, divided by the value at the fast place")
        for cls in ("l2_burst", "l2_stream", "l1_stream"):
            v = p7(pre, "l2_pf_miss_l2_l3." + cls)
            P("%s_%s" % (pre, cls), ("%.1f against %.1f" % (v[1], v[0])) if v[0] is not None else None, "counters_" + pre,
              "events.l2_pf_miss_l2_l3.%s: slow place against fast place, for each 1,000 stores" % cls)
            P("%s_%s_pct" % (pre, cls), ("%.0f %%" % (100.0 * (1.0 - v[1] / v[0]))) if v[0] else None, "counters_" + pre,
              "events.l2_pf_miss_l2_l3.%s: 1 minus slow place divided by fast place" % cls)
    for name, pre, ev in (("p7n_updown", "p7n", "l2_pf_hit_l2.l2_up_down"), ("p7n_stride", "p7n", "l2_pf_hit_l2.l1_stride")):
        v = p7(pre, ev)
        P(name, ("%.1f against %.1f" % (v[1], v[0])) if v[0] is not None else None, "counters_" + pre, "events.%s: slow place against fast place, for each 1,000 stores" % ev)
    c7n = D["counters"].get("c7n")
    l2f = (c7n[1].get("ls_dmnd_fills_from_sys.local_l2") or {}).get("mean") if c7n else None
    P("c7n_l2fill", ("%.1f against %.1f" % (l2f["64"], l2f[str(c7n[0]["ref"])])) if l2f and "64" in l2f else None, "counters_c7n",
      "events.ls_dmnd_fills_from_sys.local_l2: slow place against fast place, for each 1,000 stores")
    # the earlier lead of the root-cause work: the state row of 2026-12-01 18:19 UTC
    mrec = I.text("mech_record") or ""
    mrow = re.search(r"^\| (2026-12-01 18:19) \| (C1, [^|]*) \| (.*) \|\s*$", mrec, re.M)
    D["mech_row"] = mrow.groups() if mrow else None
    ms = re.search(r"(Requests of the first-level stream prefetcher that find the line in L2: ([\d. e+]+) against ([\d. e+]+) \(([-+][\d.]+ %)\))", mrow.group(3)) if mrow else None
    D["mech_sentence"] = ms.group(1) if ms else None
    if ms:
        va, vb = [float(x) for x in ms.group(2).split()], [float(x) for x in ms.group(3).split()]
    P("mech_stream", ("%.0f against %.0f" % (sum(va) / len(va), sum(vb) / len(vb))) if ms else None, "mech_record",
      "state row of 2026-12-01 18:19 UTC, sentence \"Requests of the first-level stream prefetcher that find the line in L2\": mean of the 4 values of each side")
    P("mech_stream_pct", ms.group(4).replace("-", "").replace("+", "") if ms else None, "mech_record", "the same sentence: the percent value in brackets, without its sign")

    # -- update 6, second block: values for the two-panel figures, the command of the headline run, the rule values
    grp = {"first": {}, "clean": {}, "all12": {}}
    for form, k, pre in (("first", "r9", ""), ("clean", "r10", "clean frame, ")):
        for s in (LD[k] or {}).get("sections", []):
            if s["diff_pct"] is None or len(s["w"]) != 2 or (s["w"][0]["off"], s["w"][1]["off"]) != (64, 1088) or s["prefetch"]:
                continue
            m = re.match(r"^%shalf A, (\d+) groups?: \d+ lab threads, \d+ stream threads(, repeat)?$" % pre, s["title"])
            if m:
                grp[form].setdefault(int(m.group(1)), []).append(s)
            elif re.match(r"^%shalf A, \d+ groups: \d+ lab threads, no stream threads$" % pre, s["title"]):
                grp[form].setdefault(0, []).append(s)
    s_all = pt_sec(LD["r9"], t_all)
    if s_all:
        grp["all12"] = {"A": half_pct(half_of(s_all, "A")), "B": half_pct(half_of(s_all, "B")), "s": s_all}
    D["grp"] = grp
    flat = [s["diff_pct"] for form in ("first", "clean") for n, ss in grp[form].items() if n <= 4 for s in ss]
    P("grp_flat_rng", f_rng(min(flat), max(flat), 1) if flat else None, "kvmini4_run9_amd",
      "run 9 and run 10: the steps with 0 to 4 loaded cache groups in the first CPU half, W at 64 against 1,088: lowest and highest difference")
    for h in "AB":
        s_u = pt_sec(LD["r10"], t_us[0])
        P("ld_usual_n" + h, f_int(len(half_of(s_u, h))) if s_u else None, "kvmini4_run10_amd",
          "section \"%s\": count of the lab threads on %s" % (t_us[0], "the first CPU half" if h == "A" else "the second CPU half"))
    # every step with 1 to 12 lab threads and no reading threads, all output files of the C programs on andoria-07
    small = []
    for p in sorted(I.files("kvmini4_pt_all") or []):
        try:
            fx = read_pt(p)
        except OSError:
            continue
        small += [(os.path.basename(p), s) for s in fx["sections"] if s["kind"] in ("pt", "pair") and s["lab_n"] is not None and s["lab_n"] <= 12 and not s["stream_n"]
                  and s["diff_pct"] is not None and len(s["w"]) == 2 and s["w"][0]["off"] != s["w"][1]["off"] and not s["prefetch"] and s["qrows"] == 16]
    D["small"] = small
    sm = [s["diff_pct"] for _, s in small]
    P("small_rng", f_rng(min(sm), max(sm), 2) if sm else None, "kvmini4_pt_all",
      "every step with 1 to 12 lab threads, 16 query rows and no reading threads in the output files of the C programs on andoria-07: lowest and highest difference")
    P("small_n", f_int(len(sm)) if sm else None, "kvmini4_pt_all", "count of these steps")
    P("small_files", words_list(sorted({f for f, _ in small}, key=lambda x: int(re.search(r"run(\d+)", x).group(1)))) if small else None, "kvmini4_pt_all", "the files that hold these steps")
    one8 = [s["diff_pct"] for _, s in small if re.search(r"8 threads in one group", s["title"])]
    P("small_8", (lst(2)(one8)) if one8 else None, "kvmini4_pt_all", "sections \"pt half X, 8 threads in one group\": difference")
    # the rule of the matched-load test (record row of the design), and the cores behind the largest count of reading threads
    mrule = re.search(r"'matched load' = under the stream load the Intel lab visit with W at 1,088 is at least ([\d.]+) times the visit without load", md)
    P("il_rule_x", ("%s times" % mrule.group(1)) if mrule else None, "record", "state row \"Design of the matched-load test on delphi-3b35\": the factor of the rule 'matched load'")
    mc2 = [int(m.group(1)) for s, _ in il for m in [re.search(r"both hardware threads of (\d+) cores", s["title"])] if m]
    P("il_cores_max", f_int(max(mc2)) if mc2 else None, "kvmini4_run5_intel", "section titles \"(both hardware threads of N cores)\": the largest N")
    P("il_lab_ns", words_list(sorted({str(s["lab_n"]) for s, _ in il}, key=int)).replace(" and ", " or ") if il else None, "kvmini4_run5_intel", "the counts of lab threads of the sections")
    for name, key in (("r6_load", "kvmini4_pt_amd"), ("r7_load", "kvmini4_run7_amd"), ("r8_load", "kvmini4_run8_amd"), ("r9_load", "kvmini4_run9_amd"), ("r10_load", "kvmini4_run10_amd"),
                      ("i5_load", "kvmini4_run5_intel")):
        fx = next((v for k2, v in LD.items() if LDK[k2] == key), None)
        ml = re.search(r"^load average ([\d.]+)", "\n".join((fx or {}).get("head", [])), re.M)
        P(name, ml.group(1) if ml else None, key, "head of the file: first value of the line \"load average\" (before the run)")
    # the two binaries, the usage line, the build line of the source head, and the command of the headline run
    head10 = "\n".join((LD["r10"] or {}).get("head", []))
    mb2 = re.search(r"binaries kvmini4\.load (\w+) kvmini4\.load2 (\w+)", head10)
    P("ld1_sha", mb2.group(1) if mb2 else None, "kvmini4_run10_amd", "head line \"binaries\": the value behind kvmini4.load (first 16 digits of the sha256)")
    P("ld_sha", mb2.group(2) if mb2 else None, "kvmini4_run10_amd", "head line \"binaries\": the value behind kvmini4.load2 (first 16 digits of the sha256)")
    src2 = I.text("kvmini4_load2_src") or ""
    mu = re.search(r'"usage: ([^"\\]+)', src2)
    D["ld_usage"] = mu.group(1) if mu else None
    mbl = re.search(r"build: (gcc [^\n]*)", src2)
    D["ld_build_head"] = mbl.group(1).strip() if mbl else None
    scr10 = I.text("kvmini4_run10_script") or ""
    msl = re.search(r'^\s*(full "%s" (\S+) "\$\(lab (\d+) (\d+) (\d+)\)" "\$\(str (\d+) (\d+) (\d+)\)")\s*$' % re.escape(t_hl), scr10, re.M)
    D["ld_cmd"] = None
    if msl and s_hl:
        shell_list = lambda a, n, c0, lo_, hi_: ",".join("%d-%d" % (c0 + 8 * g + lo_, c0 + 8 * g + hi_) for g in range(a, a + n))
        lab_l = shell_list(int(msl.group(3)), int(msl.group(4)), int(msl.group(5)), 2, 3)       # the function lab() of the script: CPUs b+2 and b+3 of every cache group
        str_l = shell_list(int(msl.group(6)), int(msl.group(7)), int(msl.group(8)), 4, 7)       # the function str() of the script: CPUs b+4 to b+7
        seen = cpu_ranges([t["cpu"] for t in s_hl["threads"]])
        if seen != lab_l:
            warn("The command of the headline run: the lab CPU list computed from the script (%s) differs from the CPUs of the thread lines (%s)." % (lab_l, seen))
        D["ld_cmd"] = {"line": msl.group(1), "prog": msl.group(2), "lab": lab_l, "str": str_l, "seen": seen}
    # tron for each CPU half: the ranges of the wait with one decimal, rounded half up from the text of the file
    r1 = lambda x: str(decimal.Decimal(repr(x)).quantize(decimal.Decimal("0.1"), rounding=decimal.ROUND_HALF_UP))
    P("bh_wait_slow1", ("%s to %s cycles" % (r1(min(x["wait_s"] for x in B)), r1(max(x["wait_s"] for x in B)))) if B else None, "tron_by_half",
      "pooled lines, slow side: wait per read, lowest and highest of the 4 groups (2 engines, 2 CPU halves), one decimal")
    P("bh_wait_fast1", ("%s to %s cycles" % (r1(min(x["wait_f"] for x in B)), r1(max(x["wait_f"] for x in B)))) if B else None, "tron_by_half",
      "pooled lines, fast side: wait per read, lowest and highest of the 4 groups, one decimal")
    P("bh_groups", f_int(len(B)) if B else None, "tron_by_half", "count of the pooled lines (engine and CPU half)")
    # the first K row of a 4 KiB page in the capture of the C program
    for side in ("slow", "fast"):
        rows0 = [v["by_row"]["0"] for lab, v in (smp6 or {}).items() if lab.startswith(side) and "0" in v.get("by_row", {})]
        P("i6_row0_miss1_" + side, ("%.1f to %.1f %%" % (min(x["miss_pct"] for x in rows0), max(x["miss_pct"] for x in rows0))) if rows0 else None, "samples_i6",
          "%s captures: by_row 0 (the first K row of a 4 KiB page), miss_pct, one decimal" % side)
    P("i6_noload_k_n", f_int(sum(v["k"]["n"] for lab, v in (smp6 or {}).items() if lab.startswith("noload"))) if smp6 else None, "samples_i6", "k.n of the two captures without the reading threads, summed")
    nomab = [v["k"]["nomab_pct_of_miss"] for v in ld6 if v["k"].get("nomab_pct_of_miss") is not None]
    P("i6_nomab", ("%.0f to %.0f %%" % (min(nomab), max(nomab))) if nomab else None, "samples_i6",
      "captures with the reading threads: k.nomab_pct_of_miss (misses of K-row loads for which the line was already requested), lowest and highest")
    l2m = [v["k"]["l2miss_pct_of_miss"] for lab, v in (smp6 or {}).items() if lab.startswith("slow")]
    P("i6_l2share_slow", ("%.0f to %.0f %%" % (min(l2m), max(l2m))) if l2m else None, "samples_i6", "slow captures: k.l2miss_pct_of_miss")

    # ---- update 7: the lab copy whose stream threads can write (kvmini4_load3.c), kinds of stream load on the AMD CPU,
    #      scans under load, the heavy-load tests on the Intel CPU, the counter block perf8 ----------------------------
    L3K = {"a11": "load3_run11_amd", "a12": "load3_run12_amd", "i6": "load3_run6_intel", "i7": "load3_run7_intel"}
    L3 = {k: I.json(v) for k, v in L3K.items()}
    D["l3"], D["l3_keys"] = L3, L3K
    for k, v in L3K.items():
        bad = [s["label"] for s in (L3[k] or {}).get("steps", []) if s.get("problem")]
        if bad:
            warn("The read-out %s marks %d steps with a problem: %s." % (v, len(bad), "; ".join(bad[:4])))

    def l3s(k, label):
        return next((s for s in (L3.get(k) or {}).get("steps", []) if s["label"] == label), None)

    def l3m(k, rx):
        return [s for s in (L3.get(k) or {}).get("steps", []) if re.search(rx, s["label"])]

    def P3(name, k, label, fn, fmt, what):
        s = l3s(k, label)
        P(name, fmt(fn(s)) if s else None, L3K[k], "step \"%s\": %s" % (label, what))

    def PM(name, k, rx, fn, fmt, what):
        v = [fn(s) for s in l3m(k, rx)]
        P(name, fmt(v) if v else None, L3K[k], "steps whose label matches \"%s\": %s" % (rx, what))

    dp = lambda s: s["d_pct"]
    p0, p1_, p2_ = (lambda v: "%+.0f %%" % v), (lambda v: "%+.1f %%" % v), (lambda v: "%+.2f %%" % v)
    and2 = lambda v: (", ".join("%+.2f" % x for x in v[:-1]) + (" and " if len(v) > 1 else "") + "%+.2f %%" % v[-1])
    rng_ = lambda d: (lambda v: f_rng(min(v), max(v), d))
    for k, v in L3K.items():
        f = L3.get(k) or {}
        P(k + "_steps", f_int(len(f["steps"])) if f else None, v, "count of the steps")
        m = re.search(r"^load average ([\d.]+)", I.text(v + "_txt") or "", re.M)
        P(k + "_load", m.group(1) if m else None, v + "_txt", "head line \"load average\": the first value")
        m = re.search(r"^start (\S+) host", I.text(v + "_txt") or "", re.M)
        P(k + "_start", (m.group(1)[11:19] + " UTC") if m else None, v + "_txt", "head line \"start\": the time")
        for mode, r in sorted(((f.get("solo_rate_gbs")) or {}).items()):
            P("%s_solo_%s" % (k, mode), "%.2f GB/s" % r, v, "solo_rate_gbs.%s: rate of ONE stream thread alone in this mode" % mode)
        for n, r in sorted(((f.get("reference_visit_ns")) or {}).items()):
            P("%s_ref_%s" % (k, n), f_int(r) + " ns", v, "reference_visit_ns.%s: visit of %s lab threads without stream threads, W at the reference place" % (n, n))
    m = re.search(r"kvmini4\.load3 ([0-9a-f]{16})", I.text("load3_run11_amd_txt") or "")
    P("ld3_sha", m.group(1) if m else None, "load3_run11_amd_txt", "head line \"binaries\": the hash after kvmini4.load3")
    src3 = I.text("kvmini4_load3_src")
    P("ld3_lines", f_int(len(src3.rstrip("\n").split("\n"))) if src3 else None, "kvmini4_load3_src", "count of the lines of the source")
    srcw = I.text("streamw_src")
    P("streamw_lines", f_int(len(srcw.rstrip("\n").split("\n"))) if srcw else None, "streamw_src", "count of the lines of the source")

    # the AMD CPU: kinds of stream load (run 11)
    A6 = "load3 %s, 6 groups: 12 lab threads, 24 stream threads"
    PM("a11_read6_rng", "a11", r"^load3 read, 6 groups: 12 lab threads, 24 stream threads(, repeat)?$|^load2 \(reference program\), 6 groups", dp, rng_(0),
       "pair value, lowest and highest (the two starts of kvmini4.load3 and the start of kvmini4.load2 in the same block)")
    PM("a11_read6_starts", "a11", r"^load3 read, 6 groups: 12 lab threads, 24 stream threads(, repeat)?$", dp, and2, "pair value of each start")
    P3("a11_read6_ld2", "a11", "load2 (reference program), 6 groups: 12 lab threads, 24 stream threads", dp, p2_, "pair value")
    P3("a11_read6_ctl", "a11", "load3 read, 6 groups: control W 1088 against 1088", dp, p2_, "pair value")
    P3("a11_none", "a11", "load3, 6 groups: 12 lab threads, no stream threads", dp, p2_, "pair value")
    D["a11_modes"] = {}
    for mode in ("read", "fill", "nt", "copy"):
        for g in (3, 4, 5, 6):
            s = l3s("a11", "load3 %s, %d groups: %d lab threads, %d stream threads" % (mode, g, 2 * g, 4 * g))
            if s:
                D["a11_modes"].setdefault(mode, {})[g] = s
            P("a11_%s%d" % (mode, g), p0(s["d_pct"]) if s else None, "load3_run11_amd", "step \"load3 %s, %d groups: ...\": pair value, rounded" % (mode, g))
            P("a11_%s%d_2" % (mode, g), p2_(s["d_pct"]) if s else None, "load3_run11_amd", "step \"load3 %s, %d groups: ...\": pair value" % (mode, g))
    P3("a11_read4_1", "a11", "load3 read, 4 groups: 8 lab threads, 16 stream threads", dp, p1_, "pair value, one decimal")
    PM("a11_nt_rng", "a11", r"^load3 nt, \d groups: ", dp, lambda v: "%+.1f to %+.1f %%" % (max(v), min(v)), "pair value: the value nearest to zero and the lowest")
    P3("a11_nt_m1", "a11", A6 % "nt", lambda s: s["M1"], lambda v: "%.2f times" % v, "M1 (lab visit with W at the reference place divided by the visit without stream threads)")
    P3("a11_nt_m2", "a11", A6 % "nt", lambda s: s["M2"], lambda v: "%.2f" % v, "M2 (rate of a stream thread divided by the rate of one stream thread alone)")
    P3("a11_read_m1", "a11", A6 % "read", lambda s: s["M1"], lambda v: "%.2f" % v, "M1")
    P3("a11_read_m2", "a11", A6 % "read", lambda s: s["M2"], lambda v: "%.2f" % v, "M2")
    P3("a11_copy4_m1", "a11", "load3 copy, 4 groups: 8 lab threads, 16 stream threads", lambda s: s["M1"], lambda v: "%.2f times" % v, "M1")
    P3("a11_copy4_m2", "a11", "load3 copy, 4 groups: 8 lab threads, 16 stream threads", lambda s: s["M2"], lambda v: "%.2f" % v, "M2")
    PM("a11_one_rng", "a11", r"ONE stream thread", dp, rng_(2), "pair value with one stream thread, lowest and highest")
    cp11 = [s["d_pct"] for s in l3m("a11", r"^load3 copy, \d groups: ")]

    # the scans of 34 offsets under load: the AMD CPU (run 12) and the Intel CPU (run 7 under the copy load, run 6 under
    # the load of non-temporal stores)
    SC = {"amd_R": {s["s_off"]: s for s in l3m("a12", r"^R: scan ")}, "amd_C": {s["s_off"]: s for s in l3m("a12", r"^C: scan ")},
          "intel_C": {s["s_off"]: s for s in l3m("i7", r"^J: scan ")}, "intel_N": {s["s_off"]: s for s in l3m("i6", r"^E: scan ")}}
    D["scan"] = SC
    SCK = {"amd_R": "load3_run12_amd", "amd_C": "load3_run12_amd", "intel_C": "load3_run7_intel", "intel_N": "load3_run6_intel"}
    SCW = {"amd_R": "steps \"R: scan ...\"", "amd_C": "steps \"C: scan ...\"", "intel_C": "steps \"J: scan ...\"", "intel_N": "steps \"E: scan ...\""}
    for name, sc in SC.items():
        v = {o: s["d_pct"] for o, s in sc.items()}
        P("sc_%s_n" % name, f_int(len(v)) if v else None, SCK[name], SCW[name] + ": count")
        one = next(iter(sc.values()), None)
        P("sc_%s_lab" % name, f_int(one["lab"]) if one else None, SCK[name], SCW[name] + ": count of the lab threads")
        P("sc_%s_str" % name, f_int(one["str"]) if one else None, SCK[name], SCW[name] + ": count of the stream threads")
        P("sc_%s_rng" % name, f_rng(min(v.values()), max(v.values())) if v else None, SCK[name], SCW[name] + ": lowest and highest pair value")
        hi_at = max(v, key=lambda o: v[o]) if v else None
        lo_at = min(v, key=lambda o: v[o]) if v else None
        P("sc_%s_max" % name, p0(v[hi_at]) if v else None, SCK[name], SCW[name] + ": highest pair value, rounded")
        P("sc_%s_max2" % name, p2_(v[hi_at]) if v else None, SCK[name], SCW[name] + ": highest pair value")
        P("sc_%s_max_at" % name, f_int(hi_at) if v else None, SCK[name], SCW[name] + ": offset of W with the highest pair value")
        P("sc_%s_min2" % name, p2_(v[lo_at]) if v else None, SCK[name], SCW[name] + ": lowest pair value")
        P("sc_%s_min_at" % name, f_int(lo_at) if v else None, SCK[name], SCW[name] + ": offset of W with the lowest pair value")
        for mk in ("M1", "M2"):
            mv = [s[mk] for s in sc.values() if s.get(mk)]
            P("sc_%s_%s" % (name, mk.lower()), ("%.2f to %.2f" % (min(mv), max(mv))) if mv else None, SCK[name], SCW[name] + ": %s, lowest and highest" % mk)
    for name, lab_ in (("a12_R_ctl", "R: read 6 groups, control W 1088 against 1088"), ("a12_C_ctl", "C: copy 4 groups, control W 1088 against 1088"),
                       ("a12_R_end", "R: read 6 groups, W 64 against 1088, at the end"), ("a12_C_end", "C: copy 4 groups, W 64 against 1088, at the end")):
        P3(name, "a12", lab_, dp, p2_, "pair value")
    for name, off in (("amd_R", 0), ("amd_R", 64), ("amd_C", 0), ("amd_C", 64), ("intel_C", 64), ("intel_C", 0), ("intel_C", 2560), ("intel_C", 384), ("intel_C", 128)):
        s = SC[name].get(off)
        P("sc_%s_at%d" % (name, off), p2_(s["d_pct"]) if s else None, SCK[name], SCW[name] + ", W at %d: pair value" % off)
    cmp_ = I.json("scan_compare") or {}
    D["scan_compare"] = cmp_
    for a, b in (("amd_R", "amd_C"), ("amd_R", "intel_C"), ("amd_C", "intel_C"), ("amd_R", "amd_0"), ("amd_C", "amd_0"), ("amd_R", "tron"), ("amd_C", "tron"),
                 ("amd_0", "tron"), ("intel_C", "intel_N")):
        c = (cmp_.get("correlations") or {}).get("%s~%s" % (a, b)) or (cmp_.get("correlations") or {}).get("%s~%s" % (b, a))
        P("cor_%s_%s_rank" % (a, b), ("%.2f" % c["rank"]) if c else None, "scan_compare", "correlations.%s~%s.rank (rank correlation over the shared offsets)" % (a, b))
        P("cor_%s_%s_pearson" % (a, b), ("%.2f" % c["pearson"]) if c else None, "scan_compare", "correlations.%s~%s.pearson" % (a, b))
        P("cor_%s_%s_n" % (a, b), f_int(c["n"]) if c else None, "scan_compare", "correlations.%s~%s.n (count of the shared offsets)" % (a, b))
    a0 = ((cmp_.get("scans") or {}).get("amd_0") or {})
    a0v = {int(o): x[0] for o, x in a0.items()}
    P("sc_amd_0_rng", f_rng(min(a0v.values()), max(a0v.values())) if a0v else None, "scan_compare", "scans.amd_0 (the scan without stream threads): lowest and highest value")
    r0, n0 = SC["amd_R"].get(0), a0v.get(0)
    P("sc_load_x", ("about %.0f times" % (5 * round(r0["d_pct"] / n0 / 5.0))) if r0 and n0 else None, "scan_compare",
      "W at 0: the value of the scan under the read load (run 12) divided by the value of the scan without stream threads, rounded to a multiple of 5")
    P("sc_load_pair", ("%+.2f %% against %+.2f %%" % (r0["d_pct"], n0)) if r0 and n0 else None, "scan_compare", "W at 0: scan under the read load against the scan without stream threads")

    # the Intel CPU under the copy load (run 7) and under the other loads (run 6, run 7, and the earlier test run 5)
    W64 = ["F: copy 72, W 64 against 1088", "F: copy 72, W 64 against 1088, repeat", "F: copy 72, W 64 against 1088, second repeat", "J: scan copy 72, W 64 against 1088",
           "F: copy 72, W 64 against 1088, at the end"]
    s64 = [s for s in (l3s("i7", x) for x in W64) if s]
    how64 = "steps \"F: copy 72, W 64 against 1088\" (first, repeat, second repeat, at the end) and \"J: scan copy 72, W 64 against 1088\""
    P("i7_w64", and2([s["d_pct"] for s in s64]) if s64 else None, "load3_run7_intel", how64 + ": pair value of each start")
    P("i7_w64_n", ("five" if len(s64) == 5 else str(len(s64))) if s64 else None, "load3_run7_intel", how64 + ": count")
    P("i7_w64_rng", f_rng(min(s["d_pct"] for s in s64), max(s["d_pct"] for s in s64)) if s64 else None, "load3_run7_intel", how64 + ": lowest and highest pair value")
    thr64 = [x[1] for s in s64 for x in s["thr"]]
    P("i7_w64_thr", f_rng(min(thr64), max(thr64)) if thr64 else None, "load3_run7_intel", how64 + ": field thr, lowest and highest pair value of a lab thread")
    P("i7_w64_slower", ("%d of %d" % (sum(1 for x in thr64 if x > 0), len(thr64))) if thr64 else None, "load3_run7_intel", how64 + ": field thr, count of the values above zero")
    D["i7_all_slower"] = bool(thr64) and all(x > 0 for x in thr64)
    for name, labs in (("i7_w0", ["F: copy 72, W 0 against 1088", "J: scan copy 72, W 0 against 1088"]),
                       ("i7_w2560", ["F: copy 72, W 2560 against 1088", "J: scan copy 72, W 2560 against 1088"]),
                       ("i7_ctl", ["F: copy 72, control W 1088 against 1088", "F: copy 72, control W 1088 against 1088, repeat"]),
                       ("i7_fill", ["G: fill 72, W 64 against 1088", "G: fill 72, W 64 against 1088, repeat"])):
        ss = [s for s in (l3s("i7", x) for x in labs) if s]
        P(name, and2([s["d_pct"] for s in ss]) if ss else None, "load3_run7_intel", "steps \"%s\": pair value" % "\" and \"".join(labs))
    P3("i7_ctl1", "i7", "F: copy 72, control W 1088 against 1088", dp, p2_, "pair value")
    P3("i7_w512", "i7", "F: copy 72, W 512 against 1088", dp, p2_, "pair value")
    P3("i7_w1600", "i7", "F: copy 72, W 1600 against 1088 (a fast place on the AMD CPU)", dp, p2_, "pair value")
    P3("i7_fill_ctl", "i7", "G: fill 72, control W 1088 against 1088", dp, p2_, "pair value")
    c72 = [s for s in l3m("i7", r"^(F: copy 72, W|J: scan copy 72, W) ")]
    P("i7_max1", p1_(max(s["d_pct"] for s in c72)) if c72 else None, "load3_run7_intel", "steps with 72 copy threads (parts F and J): highest pair value, one decimal")
    P("i7_lo1", p1_(min(s["d_pct"] for s in s64)) if s64 else None, "load3_run7_intel", how64 + ": lowest pair value, one decimal")
    P("i7_rng1", ("%+.1f to %+.1f %%" % (min(s["d_pct"] for s in s64), max(s["d_pct"] for s in c72))) if s64 and c72 else None, "load3_run7_intel",
      "lowest pair value of the five starts with W at 64, and the highest pair value of all steps with 72 copy threads (parts F and J)")
    big7 = [s for s in (L3.get("i7") or {}).get("steps", []) if (s["s_visit"] - s["f_visit"]) > 100.0]
    share7 = [100.0 * (s["s_row"] - s["f_row"]) / (s["s_visit"] - s["f_visit"]) for s in big7]
    P("i7_row_share", ("%.0f to %.0f %%" % (min(share7), max(share7))) if share7 else None, "load3_run7_intel",
      "steps with a visit difference above 100 ns: (s_row - f_row) / (s_visit - f_visit), lowest and highest")
    P("i7_row_share_n", f_int(len(share7)) if share7 else None, "load3_run7_intel", "steps with a visit difference above 100 ns: count")
    grow = [l3s("i7", x) for x in ("I: copy 12 (CPUs 132-143), W 64 against 1088", "I: copy 24 (CPUs 120-143), W 64 against 1088", "I: copy 36 (CPUs 108-143), W 64 against 1088",
                                   "F: copy 72, W 64 against 1088")]
    P("i7_grow", and2([s["d_pct"] for s in grow]) if all(grow) else None, "load3_run7_intel",
      "steps \"I: copy 12 ...\", \"I: copy 24 ...\", \"I: copy 36 ...\" and \"F: copy 72, W 64 against 1088\": pair value")
    f72 = [s for s in l3m("i7", r"^F: copy 72, ")]
    P("i7_m1_rng", ("%.2f to %.2f" % (min(s["M1"] for s in f72), max(s["M1"] for s in f72))) if f72 else None, "load3_run7_intel", "steps \"F: copy 72, ...\": M1, lowest and highest")
    P3("i7_m1", "i7", "F: copy 72, W 64 against 1088", lambda s: s["M1"], lambda v: "%.2f times" % v, "M1")
    P3("i7_m2", "i7", "F: copy 72, W 64 against 1088", lambda s: s["M2"], lambda v: "%.2f" % v, "M2")
    P3("i7_copy_threads", "i7", "F: copy 72, W 64 against 1088", lambda s: s["str"], f_int, "count of the stream threads")
    P3("i7_lab", "i7", "F: copy 72, W 64 against 1088", lambda s: s["lab"], f_int, "count of the lab threads")
    R72 = "B: 12 lab threads, 72 stream threads (both hardware threads of 36 cores), mode %s"
    for mode in ("read", "fill", "nt", "copy"):
        s36, s72 = l3s("i6", "B: 12 lab threads, 36 stream threads, mode %s" % mode), l3s("i6", R72 % mode)
        P("i6_B_" + mode, and2([s36["d_pct"], s72["d_pct"]]) if s36 and s72 else None, "load3_run6_intel",
          "steps \"B: 12 lab threads, 36 stream threads, mode %s\" and \"B: ... 72 stream threads ..., mode %s\": pair value" % (mode, mode))
        P("i6_B72_%s_m1" % mode, ("%.2f" % s72["M1"]) if s72 else None, "load3_run6_intel", "step \"%s\": M1" % (R72 % mode))
        P("i6_B72_%s_m2" % mode, ("%.2f" % s72["M2"]) if s72 else None, "load3_run6_intel", "step \"%s\": M2" % (R72 % mode))
    rd72 = l3s("i6", R72 % "read")
    rdv = ([rd72["d_pct"]] if rd72 else []) + list(hs or [])
    D["i_read_vals"] = list(rdv)
    P("i_read_rng", f_rng(min(rdv), max(rdv)) if rd72 and hs else None, "load3_run6_intel",
      "the step with 72 reading threads of run 6 (\"%s\") and the sections with 72 reading threads and 16 query rows of the earlier test (kvmini4_run5_intel): lowest "
      "and highest pair value" % (R72 % "read"))
    ntm = [s["M1"] for s in SC["intel_N"].values()]
    P("i6_nt_m1", ("%.1f to %.1f times" % (min(ntm), max(ntm))) if ntm else None, "load3_run6_intel", "steps \"E: scan ...\": M1, lowest and highest, one decimal")
    dnt = l3s("i6", "D: 6 lab threads, 84 stream threads (both hardware threads of 42 cores), mode nt")
    bnt = l3s("i6", R72 % "nt")
    P("i6_nt_reach", ("%.1f to %.1f times" % (bnt["M1"], dnt["M1"])) if bnt and dnt else None, "load3_run6_intel",
      "M1 of the step \"%s\" and of the step \"D: 6 lab threads, 84 stream threads ..., mode nt\"" % (R72 % "nt"))
    P("i6_nt_m2s", ("%.2f and %.2f" % (bnt["M2"], dnt["M2"])) if bnt and dnt else None, "load3_run6_intel", "M2 of the same two steps")
    P("i6_nt_m1s", ("%.2f and %.2f" % (bnt["M1"], dnt["M1"])) if bnt and dnt else None, "load3_run6_intel", "M1 of the same two steps")

    # like for like under the copy load, and the size ratio of the two CPUs
    peaks = sorted(o for o, s in SC["amd_C"].items() if s["d_pct"] > 50.0 and o in SC["intel_C"])
    D["ll_peaks"] = peaks
    xp = [SC["amd_C"][o]["d_pct"] / SC["intel_C"][o]["d_pct"] for o in peaks]
    ta = [SC["amd_C"][o]["s_visit"] - SC["amd_C"][o]["f_visit"] for o in peaks]
    ti = [SC["intel_C"][o]["s_visit"] - SC["intel_C"][o]["f_visit"] for o in peaks]
    xt = [a / b for a, b in zip(ta, ti)]
    howp = "offsets where the AMD scan under the copy load (run 12, steps \"C: scan ...\") is above +50 %%: %s" % ", ".join(f_int(o) for o in peaks)
    P("ll_peaks", ", ".join(f_int(o) for o in peaks) if peaks else None, "load3_run12_amd", "offsets where the scan under the copy load is above +50 %")
    P("ll_intel_us", ("+%.2f to +%.2f us" % (min(ti) / 1000.0, max(ti) / 1000.0)) if ti else None, "load3_run7_intel", howp + ": Intel s_visit - f_visit, lowest and highest")
    P("ll_amd_us", ("+%.1f to +%.1f us" % (min(ta) / 1000.0, max(ta) / 1000.0)) if ta else None, "load3_run12_amd", howp + ": AMD s_visit - f_visit, lowest and highest")
    amd_cp = cp11 + [s["d_pct"] for s in SC["amd_C"].values()]
    rmax = max((s["d_pct"] for s in SC["amd_R"].values()), default=None)
    P("amd_delay_rng", ("%+.0f to %+.0f %%" % (min(cp11), rmax)) if cp11 and rmax else None, "load3_run12_amd",
      "the lowest pair value of the copy states of run 11 (3 to 6 loaded cache groups), and the highest value of the scan under the read load of run 12")
    P("amd_copy_rng", ("%+.0f to %+.0f %%" % (min(cp11), max(cp11))) if cp11 else None, "load3_run11_amd", "copy states of run 11 (3 to 6 loaded cache groups): lowest and highest pair value")

    # the counter block perf8 and the table of the four load states
    for lev in ("c8n", "c8f"):
        d8 = I.json("counters_" + lev)
        D["counters"][lev] = (d8, counter_table(d8)) if d8 else None
        m = re.search(r"#\s*\w+ level \d+: (\d+) runs, runs with a counter problem: (\d+)", I.text("counters_%s_txt" % lev) or "")
        P(lev + "_runs", f_int(int(m.group(1))) if m else None, "counters_%s_txt" % lev, "head line: count of runs")
        P(lev + "_problems", f_int(int(m.group(2))) if m else None, "counters_%s_txt" % lev, "head line: runs with a counter problem")
    for tag, key in (("n", "perf8_streamw_n"), ("f", "perf8_streamw_f")):
        m = re.search(r"streamw: mode (\w+), (\d+) threads, [\d.]+ s: mean ([\d.]+) GB/s per thread", I.text(key) or "")
        P("p8%s_streamw" % tag, ("%s threads, %s GB/s each" % (m.group(2), m.group(3))) if m else None, key, "head line of the load program: count of threads and mean rate")
    ST4 = (("none", "none", "c7n", "p7n"), ("nt", "threads that write with non-temporal stores", "c8n", "p8n"), ("read", "reading threads", "c7a", "p7a"),
           ("fill", "threads that write with ordinary stores", "c8f", "p8f"))
    fr = lambda r: ("%.3f" % r) if abs(r - 1.0) < 0.05 else ("%.2f" % r)
    D["states4"] = []
    for key, label, c, pfx in ST4:
        cd = D["counters"].get(c)
        vis = None
        if cd:
            vn, ref = cd[0]["visit_ns"], str(cd[0]["ref"])
            so = next(str(o) for o in cd[0]["offsets"] if str(o) != ref)
            vis = (vn.get(so), vn.get(ref))
        req, dem = p7(pfx, "l2_pf_miss_l2_l3.all"), p7(pfx, "ls_dmnd_fills_from_sys.dram_io_near")
        ok = bool(vis and vis[0] and vis[1] and req[0] and dem[0])
        D["states4"].append({"key": key, "label": label, "c": c, "p": pfx, "visit": vis, "req": (req[1], req[0]), "dem": (dem[1], dem[0]), "ok": ok})
        P("s4_%s_visit" % key, fr(vis[0] / vis[1]) if ok else None, "counters_" + c, "visit_ns: W at the slow place divided by W at the fast place")
        P("s4_%s_visit_ns" % key, ("%s against %s ns" % (f_int(vis[0]), f_int(vis[1]))) if ok else None, "counters_" + c, "visit_ns: W at the slow place against W at the fast place")
        P("s4_%s_req" % key, fr(req[1] / req[0]) if ok else None, "counters_" + pfx, "events.l2_pf_miss_l2_l3.all for each 1,000 stores: slow place divided by fast place")
        P("s4_%s_req_v" % key, ("%.1f against %.1f" % (req[1], req[0])) if ok else None, "counters_" + pfx, "events.l2_pf_miss_l2_l3.all for each 1,000 stores: slow against fast")
        P("s4_%s_dem" % key, fr(dem[1] / dem[0]) if ok else None, "counters_" + pfx, "events.ls_dmnd_fills_from_sys.dram_io_near for each 1,000 stores: slow place divided by fast place")
        P("s4_%s_dem_v" % key, ("%.1f against %.1f" % (dem[1], dem[0])) if ok else None, "counters_" + pfx, "events.ls_dmnd_fills_from_sys.dram_io_near for each 1,000 stores: slow against fast")
    rf, rr = D.get("p8f_stores_ratio"), p7("p8f", "l2_pf_miss_l2_l3.all")
    P("p8f_req_visit", ("est. %.2f" % (rr[1] * rf / rr[0])) if rf and rr[0] else None, "counters_p8f",
      "est.: events.l2_pf_miss_l2_l3.all at the slow place times the ratio of the stores for each run, divided by the value at the fast place")

    # ---- update 7b: the two control runs of the effect under the copy load (Intel run 8, AMD run 13), and the size of
    #      the effect on the two CPUs over the full scans ---------------------------------------------------------------
    for k, v in (("i8", "load3_run8_intel"), ("a13", "load3_run13_amd")):
        L3K[k] = v
        L3[k] = I.json(v)
        f = L3.get(k) or {}
        bad = [s["label"] for s in f.get("steps", []) if s.get("problem")]
        if bad:
            warn("The read-out %s marks %d steps with a problem: %s." % (v, len(bad), "; ".join(bad[:4])))
        P(k + "_steps", f_int(len(f["steps"])) if f else None, v, "count of the steps")
        m = re.search(r"^load average ([\d.]+)", I.text(v + "_txt") or "", re.M)
        P(k + "_load", m.group(1) if m else None, v + "_txt", "head line \"load average\": the first value")
        m = re.search(r"^start (\S+) host", I.text(v + "_txt") or "", re.M)
        P(k + "_start", (m.group(1)[11:19] + " UTC") if m else None, v + "_txt", "head line \"start\": the time")
        for n, r in sorted(((f.get("reference_visit_ns")) or {}).items()):
            P("%s_ref_%s" % (k, n), f_int(r) + " ns", v, "reference_visit_ns.%s: visit of %s lab threads without stream threads, W at the reference place" % (n, n))
    dn = lambda s: s["s_visit"] - s["f_visit"]
    us2 = lambda v: "%+.2f us" % (v / 1000.0)
    us1 = lambda v: "%+.1f us" % (v / 1000.0)
    W2560 = [("i7", "F: copy 72, W 2560 against 1088"), ("i7", "J: scan copy 72, W 2560 against 1088"), ("i8", "K: copy 72, W 2560 against 1088"),
             ("i8", "K: copy 72, W 2560 against 1088, repeat")]
    s2560 = [s for s in (l3s(k, x) for k, x in W2560) if s]
    how2560 = ("steps \"F: copy 72, W 2560 against 1088\" and \"J: scan copy 72, W 2560 against 1088\" of run 7 (load3_run7_intel), and \"K: copy 72, W 2560 against 1088\" "
               "with its repeat of run 8")
    full = len(s2560) == 4
    P("i_w2560", and2([s["d_pct"] for s in s2560]) if full else None, "load3_run8_intel", how2560 + ": pair value of each start")
    P("i_w2560_n", "four" if full else None, "load3_run8_intel", how2560 + ": count")
    P("i_w2560_rng", f_rng(min(s["d_pct"] for s in s2560), max(s["d_pct"] for s in s2560)) if full else None, "load3_run8_intel", how2560 + ": lowest and highest pair value")
    P("i_w2560_us", ("+%.2f to +%.2f us" % (min(dn(s) for s in s2560) / 1000.0, max(dn(s) for s in s2560) / 1000.0)) if full else None, "load3_run8_intel",
      how2560 + ": s_visit - f_visit, lowest and highest")
    P("i_max_us", us2(max(dn(s) for s in s2560)) if full else None, "load3_run8_intel", how2560 + ": s_visit - f_visit, the highest")
    thr2560 = [x[1] for s in s2560 for x in s["thr"]]
    P("i_w2560_thr", f_rng(min(thr2560), max(thr2560)) if thr2560 else None, "load3_run8_intel", how2560 + ": field thr, lowest and highest pair value of a lab thread")
    D["i_all_slower"] = bool(thr2560) and bool(thr64) and all(x > 0 for x in thr2560 + thr64)
    P("i_slower", ("%d of %d" % (sum(1 for x in thr2560 + thr64 if x > 0), len(thr2560 + thr64))) if thr2560 and thr64 else None, "load3_run8_intel",
      "the four starts with W at 2,560 and the five starts with W at 64 (run 7 and run 8): field thr, count of the thread values above zero")
    c3 = [s for s in (l3s("i7", "F: copy 72, control W 1088 against 1088"), l3s("i7", "F: copy 72, control W 1088 against 1088, repeat"),
                      l3s("i8", "K: copy 72, control W 1088 against 1088")) if s]
    P("i_ctl3", and2([s["d_pct"] for s in c3]) if len(c3) == 3 else None, "load3_run8_intel",
      "steps \"F: copy 72, control W 1088 against 1088\" and its repeat of run 7, and \"K: copy 72, control W 1088 against 1088\" of run 8: pair value")
    big8 = [s for k in ("i7", "i8") for s in (L3.get(k) or {}).get("steps", []) if dn(s) > 100.0]
    sh8 = [100.0 * (s["s_row"] - s["f_row"]) / dn(s) for s in big8]
    P("i_row_share", ("%.0f to %.0f %%" % (min(sh8), max(sh8))) if sh8 else None, "load3_run8_intel",
      "steps of run 7 and run 8 with a visit difference above +100 ns: (s_row - f_row) / (s_visit - f_visit), lowest and highest")
    P("i_row_share_n", f_int(len(sh8)) if sh8 else None, "load3_run8_intel", "steps of run 7 and run 8 with a visit difference above +100 ns: count")
    none8 = [s for s in (l3s("i8", x) for x in ("K: 12 lab threads, no stream threads", "K: no stream threads, W 0 against 1088", "K: no stream threads, W 2560 against 1088",
                                               "K: 12 lab threads, no stream threads, at the end")) if s]
    P("i8_none_rng", f_rng(min(s["d_pct"] for s in none8), max(s["d_pct"] for s in none8)) if none8 else None, "load3_run8_intel",
      "steps without stream threads (W at 64 at the start and at the end, W at 0, W at 2,560, each against 1,088): lowest and highest pair value")
    P("i8_none_n", f_int(len(none8)) if none8 else None, "load3_run8_intel", "the same steps: count")
    P3("i8_none_ctl", "i8", "K: no stream threads, control W 1088 against 1088", dp, p2_, "pair value")
    P3("i8_swap", "i8", "K: copy 72, pair swapped, W 1088 against 2560", dp, p2_, "pair value")
    sw8 = l3s("i8", "K: copy 72, pair swapped, W 1088 against 2560")
    neg8 = [x for x in (sw8["thr"] if sw8 else []) if x[1] < 0]
    pos8 = [x for x in (sw8["thr"] if sw8 else []) if x[1] >= 0]
    P("i8_swap_neg", ("%d of the %d lab threads give %.2f to %.2f %%" % (len(neg8), len(sw8["thr"]), max(x[1] for x in neg8), min(x[1] for x in neg8))) if neg8 else None,
      "load3_run8_intel", "step \"K: copy 72, pair swapped, W 1088 against 2560\": field thr, the values below zero")
    P("i8_swap_pos", ("; ".join("the thread on CPU %d gives %+.2f %%" % (x[0], x[1]) for x in pos8)) if pos8 else None, "load3_run8_intel",
      "the same step: field thr, the values that are not below zero")
    PF = ", prefetch request 8 rows ahead"
    pf8 = [s for s in (l3s("i8", "K: copy 72, W 2560 against 1088" + PF), l3s("i8", "K: copy 72, W 2560 against 1088" + PF + ", repeat")) if s]
    P("i8_pf_w2560", and2([s["d_pct"] for s in pf8]) if len(pf8) == 2 else None, "load3_run8_intel", "steps \"K: copy 72, W 2560 against 1088, prefetch request 8 rows ahead\" and its repeat: pair value")
    P3("i8_pf_w0", "i8", "K: copy 72, W 0 against 1088" + PF, dp, p2_, "pair value")
    P3("i8_pf_w64", "i8", "K: copy 72, W 64 against 1088" + PF, dp, p2_, "pair value")
    P3("i8_pf_ctl", "i8", "K: copy 72, control W 1088 against 1088" + PF, dp, p2_, "pair value")
    np8 = [s for s in (l3s("i8", "K: copy 72, W 2560 against 1088"), l3s("i8", "K: copy 72, W 2560 against 1088, repeat")) if s]
    P("i8_pf_ratio", (" and ".join("%.2f" % (a["d_pct"] / b["d_pct"]) for a, b in zip(pf8, np8))) if len(pf8) == 2 and len(np8) == 2 else None, "load3_run8_intel",
      "W at 2,560 against 1,088: pair value with the prefetch request divided by the pair value without it, first start and repeat")
    c8a, c8b = l3s("i8", "K: copy 72, control W 1088 against 1088" + PF), l3s("i8", "K: copy 72, control W 1088 against 1088")
    P("i8_pf_us", ("%.1f us" % (c8a["f_visit"] / 1000.0)) if c8a else None, "load3_run8_intel", "step \"K: copy 72, control W 1088 against 1088, prefetch request 8 rows ahead\": f_visit")
    P("i8_nopf_us", ("%.1f us" % (c8b["f_visit"] / 1000.0)) if c8b else None, "load3_run8_intel", "step \"K: copy 72, control W 1088 against 1088\": f_visit")
    P("i8_pf_less", ("%.1f %%" % (100.0 * (1.0 - c8a["f_visit"] / c8b["f_visit"]))) if c8a and c8b else None, "load3_run8_intel",
      "1 minus f_visit of the control step with the prefetch request divided by f_visit of the control step without it")
    P("i8_pf_row_less", ("%.1f %%" % (100.0 * (1.0 - c8a["f_row"] / c8b["f_row"]))) if c8a and c8b else None, "load3_run8_intel", "the same for f_row (the row loop)")
    cp8 = [s for s in l3m("i8", r"^K: copy 72, ") if "prefetch" not in s["label"]]
    cpp8 = [s for s in l3m("i8", r"^K: copy 72, ") if "prefetch" in s["label"]]
    P("i8_m1_rng", ("%.2f to %.2f" % (min(s["M1"] for s in cp8), max(s["M1"] for s in cp8))) if cp8 else None, "load3_run8_intel", "steps \"K: copy 72, ...\" without the prefetch request: M1")
    P("i8_pf_m1_rng", ("%.2f to %.2f" % (min(s["M1"] for s in cpp8), max(s["M1"] for s in cpp8))) if cpp8 else None, "load3_run8_intel", "steps \"K: copy 72, ...\" with the prefetch request: M1")
    P3("i8_none_pf", "i8", "K: no stream threads, W 2560 against 1088" + PF, dp, p2_, "pair value")
    # the AMD control run 13
    a13 = [s for s in (l3s("a13", "C: copy 4 groups, W 2560 against 1088"), l3s("a13", "C: copy 4 groups, W 2560 against 1088, repeat")) if s]
    a13p = [s for s in (l3s("a13", "C: copy 4 groups, W 2560 against 1088" + PF), l3s("a13", "C: copy 4 groups, W 2560 against 1088" + PF + ", repeat")) if s]
    ok13 = len(a13) == 2 and len(a13p) == 2
    P("a13_w2560", and2([s["d_pct"] for s in a13]) if ok13 else None, "load3_run13_amd", "steps \"C: copy 4 groups, W 2560 against 1088\" and its repeat: pair value")
    P("a13_w2560_1", p1_(a13[0]["d_pct"]) if ok13 else None, "load3_run13_amd", "step \"C: copy 4 groups, W 2560 against 1088\": pair value, one decimal")
    P("a13_pf_w2560", and2([s["d_pct"] for s in a13p]) if ok13 else None, "load3_run13_amd", "steps \"C: copy 4 groups, W 2560 against 1088, prefetch request 8 rows ahead\" and its repeat: pair value")
    P("a13_pf_w2560_1", p1_(a13p[0]["d_pct"]) if ok13 else None, "load3_run13_amd", "the first of these steps: pair value, one decimal")
    P("a13_pf_cut", ("%.0f %%" % (100.0 * (1.0 - a13p[0]["d_pct"] / a13[0]["d_pct"]))) if ok13 else None, "load3_run13_amd",
      "W at 2,560 against 1,088, first start: 1 minus the pair value with the prefetch request divided by the pair value without it")
    P("a13_pf_cut_rng", ("%.0f to %.0f %%" % tuple(sorted(100.0 * (1.0 - a["d_pct"] / b["d_pct"]) for a, b in zip(a13p, a13)))) if ok13 else None, "load3_run13_amd",
      "the same for the first start and for the repeat")
    P("a13_pf_ratio", (" and ".join("%.2f" % (a["d_pct"] / b["d_pct"]) for a, b in zip(a13p, a13))) if ok13 else None, "load3_run13_amd",
      "W at 2,560 against 1,088: pair value with the prefetch request divided by the pair value without it, first start and repeat")
    w64a, w64p = l3s("a13", "C: copy 4 groups, W 64 against 1088"), l3s("a13", "C: copy 4 groups, W 64 against 1088" + PF)
    P("a13_w64", p2_(w64a["d_pct"]) if w64a else None, "load3_run13_amd", "step \"C: copy 4 groups, W 64 against 1088\": pair value")
    P("a13_pf_w64", p2_(w64p["d_pct"]) if w64p else None, "load3_run13_amd", "step \"C: copy 4 groups, W 64 against 1088, prefetch request 8 rows ahead\": pair value")
    P("a13_pf_w64_cut", ("%.0f %%" % (100.0 * (1.0 - w64p["d_pct"] / w64a["d_pct"]))) if w64a and w64p else None, "load3_run13_amd", "W at 64: 1 minus the value with the request divided by the value without it")
    P("a13_pf_w64_ratio", ("%.2f" % (w64p["d_pct"] / w64a["d_pct"])) if w64a and w64p else None, "load3_run13_amd", "W at 64: the value with the request divided by the value without it")
    P3("a13_pf_w0", "a13", "C: copy 4 groups, W 0 against 1088" + PF, dp, p2_, "pair value")
    P3("a13_swap", "a13", "C: copy 4 groups, pair swapped, W 1088 against 2560", dp, p2_, "pair value")
    P3("a13_ctl", "a13", "C: copy 4 groups, control W 1088 against 1088", dp, p2_, "pair value")
    P3("a13_pf_ctl", "a13", "C: copy 4 groups, control W 1088 against 1088" + PF, dp, p2_, "pair value")
    c13a, c13b = l3s("a13", "C: copy 4 groups, control W 1088 against 1088" + PF), l3s("a13", "C: copy 4 groups, control W 1088 against 1088")
    P("a13_pf_us", ("%.1f us" % (c13a["f_visit"] / 1000.0)) if c13a else None, "load3_run13_amd", "step \"C: copy 4 groups, control W 1088 against 1088, prefetch request 8 rows ahead\": f_visit")
    P("a13_nopf_us", ("%.1f us" % (c13b["f_visit"] / 1000.0)) if c13b else None, "load3_run13_amd", "step \"C: copy 4 groups, control W 1088 against 1088\": f_visit")
    P("a13_pf_less", ("%.1f %%" % (100.0 * (1.0 - c13a["f_visit"] / c13b["f_visit"]))) if c13a and c13b else None, "load3_run13_amd",
      "1 minus f_visit of the control step with the prefetch request divided by f_visit of the control step without it")
    PM("a13_none", "a13", r"^C: 8 lab threads, no stream threads", dp, and2, "pair value (W at 64 against 1,088 without stream threads, at the start and at the end)")
    P3("a13_none_w2560", "a13", "C: no stream threads, W 2560 against 1088", dp, p2_, "pair value")
    P3("a13_none_pf", "a13", "C: no stream threads, W 2560 against 1088" + PF, dp, p2_, "pair value")
    P3("a13_m1", "a13", "C: copy 4 groups, W 2560 against 1088", lambda s: s["M1"], lambda v: "%.2f times" % v, "M1")
    P3("a13_m2", "a13", "C: copy 4 groups, W 2560 against 1088", lambda s: s["M2"], lambda v: "%.2f" % v, "M2")
    P3("a13_pf_m1", "a13", "C: copy 4 groups, W 2560 against 1088" + PF, lambda s: s["M1"], lambda v: "%.2f" % v, "M1")
    P3("i_m1", "i7", "F: copy 72, W 2560 against 1088", lambda s: s["M1"], lambda v: "%.1f times" % v, "M1, one decimal")
    P3("i8_m2", "i8", "K: copy 72, W 2560 against 1088", lambda s: s["M2"], lambda v: "%.2f" % v, "M2")
    # the size of the effect on the two CPUs under the copy load: largest loss and mean over the scans
    cpa = [s for s in l3m("a13", r"^C: copy 4 groups, W (64|2560) against 1088(, repeat)?$")]
    scC, scJ = SC["amd_C"], SC["intel_C"]
    a_lo = max((dn(s) for s in scC.values()), default=None)                # largest loss of the scan
    a_hi = max([dn(s) for s in cpa] + ([a_lo] if a_lo else []), default=None)
    i_hi = max((dn(s) for s in s2560), default=None)
    i_lo = min((dn(s) for s in s2560), default=None)
    okx = bool(a_lo and a_hi and i_hi and i_lo and full)
    P("a_max_us", ("+%.1f to +%.1f us" % (a_lo / 1000.0, a_hi / 1000.0)) if okx else None, "load3_run13_amd",
      "the largest s_visit - f_visit of the scan under the copy load (run 12, steps \"C: scan ...\"), and the largest of the steps with W at 2,560 and at 64 under the copy "
      "load of run 13")
    apc = [s["d_pct"] for s in cpa] + [s["d_pct"] for s in scC.values()]
    P("a_max_pct", ("%+.0f to %+.0f %%" % (max(s["d_pct"] for s in scC.values()), max(apc))) if okx else None, "load3_run13_amd",
      "the highest pair value of the scan under the copy load (run 12), and the highest of the steps with W at 2,560 and at 64 under the copy load of run 13")
    P("x_time", ("%.0f to %.0f times" % (a_lo / i_hi, a_hi / i_lo)) if okx else None, "load3_run13_amd",
      "largest loss in time: the AMD value of the scan divided by the highest Intel value, and the highest AMD value of run 13 divided by the lowest Intel value of the four starts "
      "with W at 2,560")
    P("x20", ("about %d times" % (10 * round(a_lo / i_hi / 10.0))) if okx else None, "load3_run13_amd",
      "largest loss in time for each visit: the AMD value of the scan under the copy load divided by the highest Intel value, rounded to a multiple of 10")
    ipc = [s["d_pct"] for s in s2560]
    P("x_pct", ("%.0f to %.0f times" % (max(s["d_pct"] for s in scC.values()) / max(ipc), max(apc) / min(ipc))) if okx else None, "load3_run13_amd",
      "largest loss in percent of the visit: the AMD scan maximum divided by the highest Intel value, and the highest AMD value of run 13 divided by the lowest Intel value")
    am, im = (mean([dn(s) for s in scC.values()]) if scC else None), (mean([dn(s) for s in scJ.values()]) if scJ else None)
    amp, imp = (mean([s["d_pct"] for s in scC.values()]) if scC else None), (mean([s["d_pct"] for s in scJ.values()]) if scJ else None)
    P("a_mean_us", us2(am) if am else None, "load3_run12_amd", "steps \"C: scan ...\": mean of s_visit - f_visit over the offsets")
    P("i_mean_us", us2(im) if im else None, "load3_run7_intel", "steps \"J: scan ...\": mean of s_visit - f_visit over the offsets")
    P("x_mean", ("%.0f times" % (am / im)) if am and im else None, "load3_run7_intel", "mean of s_visit - f_visit over the offsets: AMD scan under the copy load divided by the Intel scan")
    P("a_mean_pct", p1_(amp) if amp else None, "load3_run12_amd", "steps \"C: scan ...\": mean pair value over the offsets")
    P("i_mean_pct", p2_(imp) if imp else None, "load3_run7_intel", "steps \"J: scan ...\": mean pair value over the offsets")
    P("x_mean_pct", ("%.0f times" % (amp / imp)) if amp and imp else None, "load3_run7_intel", "mean pair value over the offsets: AMD divided by Intel")
    o40 = sorted(o for o, s in scC.items() if s["d_pct"] > 40.0 and o in scJ)
    D["o40"] = o40
    P("o40_n", f_int(len(o40)) if o40 else None, "load3_run12_amd", "steps \"C: scan ...\": count of the offsets with a pair value above +40 %")
    P("o40_amd_us", ("+%.1f to +%.1f us" % (min(dn(scC[o]) for o in o40) / 1000.0, max(dn(scC[o]) for o in o40) / 1000.0)) if o40 else None, "load3_run12_amd",
      "the offsets with more than +40 % in the scan under the copy load: s_visit - f_visit, lowest and highest")
    P("o40_intel_us", ("+%.2f to +%.2f us" % (min(dn(scJ[o]) for o in o40) / 1000.0, max(dn(scJ[o]) for o in o40) / 1000.0)) if o40 else None, "load3_run7_intel",
      "the same offsets in the Intel scan under the copy load: s_visit - f_visit, lowest and highest")
    P("o40_x", ("%.0f to %.0f times" % (min(dn(scC[o]) / dn(scJ[o]) for o in o40), max(dn(scC[o]) / dn(scJ[o]) for o in o40))) if o40 else None, "load3_run7_intel",
      "the same offsets: AMD s_visit - f_visit divided by the Intel value, lowest and highest")
    P("x_visit", ("%.1f us against %.1f us (%.1f times)" % (c8b["f_visit"] / 1000.0, c13b["f_visit"] / 1000.0, c8b["f_visit"] / c13b["f_visit"])) if c8b and c13b else None,
      "load3_run8_intel", "f_visit of the control step under the copy load on the Intel CPU (run 8) against f_visit of the control step under the copy load on the AMD CPU "
      "(run 13), W at 1,088 on both sides")

    row28 = next((d_ for _, t_, d_ in (D.get("record_rows") or []) if t_.startswith("Design: control runs of the copy-load effect")), "")
    m = re.search(r"Ed \(AMD\):.*?The swapped pair gives (-\d+ to -\d+ %)", row28)
    P("a13_swap_rule", m.group(1) if m else None, "record", "state row \"Design: control runs of the copy-load effect ...\", expectation Ed: the range of the swapped pair")

    sw13 = l3s("a13", "C: copy 4 groups, pair swapped, W 1088 against 2560")
    mr = re.match(r"(-?\d+) to (-?\d+) %", N.get("a13_swap_rule") or "")
    lo_hi = sorted(float(x) for x in mr.groups()) if mr else None
    P("a13_swap_out", ("%.2f points" % max(lo_hi[0] - sw13["d_pct"], sw13["d_pct"] - lo_hi[1])) if sw13 and lo_hi and not (lo_hi[0] <= sw13["d_pct"] <= lo_hi[1]) else
      ("inside the range" if sw13 and lo_hi else None), "load3_run13_amd", "step \"C: copy 4 groups, pair swapped, W 1088 against 2560\": distance of the pair value from "
      "the nearer end of the range of expectation Ed (state row of the record)")

    D["corrections"] = record_corrections(D.get("record_rows") or [])

    t10a = (((I.json("test10_amd") or {}).get("cells") or {}).get("T") or {}).get("contrasts") or {}
    d0, d8 = ((t10a.get("D0") or {}).get("layer_us") or {}).get("mean"), ((t10a.get("D8") or {}).get("layer_us") or {}).get("mean")
    P("t10a_cut", ("%.0f %%" % (100.0 * (1.0 - d8 / d0))) if d0 and d8 else None, "test10_amd", "cells.T.contrasts.D0.layer_us.mean and D8.layer_us.mean: the part of the layer time loss that the request removes in tron")

    # -- the offsets that the kvmini source fixes (marks of the scan chart)
    ksrc = I.text("kvmini_src") or ""
    m1, m2 = re.search(r"S_OFF\s*=\s*(\d+)", ksrc), re.search(r"scr\s*=\s*place\([^;]*?,\s*(\d+)\)", ksrc)
    D["kmini_marks"] = [(int(m.group(1)), lab) for m, lab in ((m2, "scratch row"), (m1, "S and Q")) if m]
    P("kmini_s_off", f_int(int(m1.group(1))) if m1 else None, "kvmini_src", "S_OFF (offset of S and of Q)")
    P("kmini_scr_off", f_int(int(m2.group(1))) if m2 else None, "kvmini_src", "the offset in the place() call of the scratch row")

    D["facts"] = read_facts(I)
    D["looks"], D["snaps"] = read_looks(I)
    D["fq_key"] = fq_key
    D["record_rows"] = D.get("record_rows") or []
    load_text("part7c").numbers(P, N, I, D, sys.modules[__name__])
    load_text("part8").numbers(P, N, I, D, sys.modules[__name__])
    load_text("part10").numbers(P, N, I, D, sys.modules[__name__])
    load_text("part11").numbers(P, N, I, D, sys.modules[__name__])
    return N, D


# ---- charts --------------------------------------------------------------------------------------------------------
def chart_fix(D, width=W1):
    """Figure 1: fix build minus base build on the Intel CPU. Two panels on one percent scale each: layer time and
    decode rate. Four rows: AMX on and off, 4 and 16 users. The shaded side of a panel is the loss side of its
    yardstick."""
    fq = D["fq"] or {}
    rows = [("T_on", "AMX on, 4 users"), ("X_on", "AMX on, 16 users"), ("T_off", "AMX off, 4 users"), ("X_off", "AMX off, 16 users")]
    panels = [("layer", "Layer time: fix minus base, % of base", D["t_layer"], 1), ("rate", "Decode rate: fix minus base, % of base", D["t_rate"], -1)]
    ends = [abs(c[q][e]) for key, _ in rows for q in ("layer", "rate") for c in [fq.get("part1", {}).get(key, {})] if "mean" in c.get(q, {}) for e in ("lo", "hi")]
    span = 2.5 if not ends or max(ends) <= 2.3 else float(math.ceil(max(ends) + 0.3))
    step = 1.0 if span <= 3.0 else 2.0
    label_w, gap, top, row_h = 104.0, 16.0, 28.0, 13.0
    pw = (width - label_w - gap) / 2.0
    plot_w = pw - 118.0
    h = top + len(rows) * row_h + 16
    b = ['<rect x="0" y="0" width="%d" height="%d" fill="#ffffff"/>' % (width, h)]
    planned = D["fq_pairs_planned"] or 0
    for i, (q, title, limit, sign) in enumerate(panels):
        x0 = label_w + i * (pw + gap) + 4
        x1 = x0 + plot_w
        X = lambda v: x0 + (x1 - x0) * (max(-span, min(span, v)) + span) / (2 * span)
        b.append(text(x0, 10, title, 10.4, "start", INK, 600))
        if limit:
            xa, xb = (X(limit), x1) if sign > 0 else (x0, X(-limit))
            b.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (xa, top - 6, xb - xa, len(rows) * row_h + 6, BAND))
            edge = X(sign * limit)
            b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1" stroke-dasharray="4 3"/>' % (edge, top - 6, edge, top + len(rows) * row_h, INK))
            b.append(text(x1 if sign > 0 else x0, 21, "loss side: beyond %+.2f %%" % (sign * limit), 9.4, "end" if sign > 0 else "start", MUTED))
        v = -math.floor(span / step) * step
        while v <= span + 1e-9:
            b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (X(v), top - 2, X(v), top + len(rows) * row_h, MUTED if abs(v) < 1e-9 else RULE))
            b.append(text(X(v), top + len(rows) * row_h + 11, ("%+.0f" % v) if abs(v) > 1e-9 else "0", 9.4, "middle", MUTED))
            v += step
        for k, (key, label) in enumerate(rows):
            cy = top + k * row_h + row_h / 2
            if i == 0:
                b.append(text(4, cy + 3.5, label, 10.4))
            c = fq.get("part1", {}).get(key, {})
            r = c.get(q, {})
            pairs = c.get("pairs", 0)
            if "mean" not in r:
                note = NO_READOUT + ((" (%d of %d pairs done)" % (pairs, planned)) if pairs else "")
                b.append(text(x0 + 4, cy + 3.5, note, 9.8, "start", MUTED))
                continue
            b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (X(r["lo"]), cy, X(r["hi"]), cy, BLUE))
            for e in (r["lo"], r["hi"]):
                if -span <= e <= span:
                    b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (X(e), cy - 4, X(e), cy + 4, BLUE))
            b.append('<circle cx="%.1f" cy="%.1f" r="4.2" fill="%s" stroke="#ffffff" stroke-width="1.6"/>' % (X(r["mean"]), cy, BLUE))
            b.append(text(x1 + 8, cy + 3.5, "%+.2f %%" % r["mean"], 10.4, "start", INK, 600))
            final = D["fq_valid"] and c.get("complete")
            word = {"no loss of the yardstick size": "no loss", "open": "undecided"}.get(r.get("word", ""), r.get("word", "")) if final else "interim, %d of %d" % (pairs, planned)
            b.append(text(x1 + 56, cy + 3.5, word, 9.8, "start", INK if final else MUTED))
            b.append(hit(x0 - 4, cy - row_h / 2, pw, row_h, "%s, %s: fix build minus base build %+.3f %% (%+.3f to %+.3f %%), %d pairs%s" % (
                label, "layer time" if q == "layer" else "decode rate", r["mean"], r["lo"], r["hi"], r["n"], "" if final else ". Interim: not a verdict")))
    return svg(h, b, "Fix build minus base build on the Intel CPU: layer time and decode rate in percent of the base build, for AMX on and off and for 4 and 16 users, "
                     "with the interval of the rule and the loss side of each yardstick", width)


def chart_krow(D, width=W1):
    """Figure 2: sampled K-row reads of tron on two AMD machines. One row for each machine and each kind of event.
    Ring = fast offset, dot = slow offset. One axis: percent of the sampled K-row reads."""
    kinds = [("miss", "missed the first-level cache"), ("l2tlb", "needed the second-level TLB"), ("walks", "needed a page walk")]
    rows = []
    for host in ("andoria-07", "andoria-11"):
        a, f = D["krow"].get((host, "slow")), D["krow"].get((host, "fast"))
        for key, label in kinds:
            rows.append((host, key, label, a, f))
    vals = [100.0 * s[key] / s["n"] for _, key, _, a, f in rows for s in (a, f) if s]
    hi = 10.0 if not vals or max(vals) <= 9.5 else float(math.ceil(max(vals) / 5.0) * 5 + 5)
    x0, x1, top, row_h = 268.0, 548.0, 20.0, 16.0
    X = lambda v: x0 + (x1 - x0) * max(0.0, min(hi, v)) / hi
    h = top + len(rows) * row_h + 26
    b = ['<rect x="0" y="0" width="%d" height="%d" fill="#ffffff"/>' % (width, h)]
    step = 2.0 if hi <= 10 else 5.0
    v = 0.0
    while v <= hi + 1e-9:
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (X(v), top - 4, X(v), top + len(rows) * row_h, MUTED if v == 0 else RULE))
        b.append(text(X(v), top + len(rows) * row_h + 11, "%.0f" % v, 9.4, "middle", MUTED))
        v += step
    b.append(text((x0 + x1) / 2, top + len(rows) * row_h + 22, "percent of the sampled K-row reads", 9.4, "middle", MUTED))
    # the key of the two marks, in the free corner above the plot
    kx = x1 + 16
    b.append('<circle cx="%.1f" cy="8" r="4.2" fill="#ffffff" stroke="%s" stroke-width="1.8"/>' % (kx, ORANGE))
    b.append(text(kx + 8, 11.5, "fast offset", 9.8))
    b.append('<circle cx="%.1f" cy="8" r="4.2" fill="%s" stroke="#ffffff" stroke-width="1.4"/>' % (kx + 70, ORANGE))
    b.append(text(kx + 78, 11.5, "slow offset", 9.8))
    for i, (host, key, label, a, f) in enumerate(rows):
        cy = top + i * row_h + row_h / 2
        if i and rows[i - 1][0] != host:
            b.append('<line x1="0" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="1"/>' % (cy - row_h / 2, width, cy - row_h / 2, RULE))
        b.append(text(4, cy + 3.5, "%s: %s" % (host, label), 10.4))
        if not a or not f:
            b.append(text(x0 + 4, cy + 3.5, NO_READOUT, 9.8, "start", MUTED))
            continue
        va, vf = 100.0 * a[key] / a["n"], 100.0 * f[key] / f["n"]
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (X(vf), cy, X(va), cy, ORANGE))
        b.append('<circle cx="%.1f" cy="%.1f" r="4.2" fill="#ffffff" stroke="%s" stroke-width="1.8"/>' % (X(vf), cy, ORANGE))
        b.append('<circle cx="%.1f" cy="%.1f" r="4.2" fill="%s" stroke="#ffffff" stroke-width="1.4"/>' % (X(va), cy, ORANGE))
        if abs(X(va) - X(vf)) > 50:
            lo, hi_v = sorted((vf, va))
            b.append(text(X(lo) - 8, cy + 3.5, "%.2f %%" % lo, 9.8, "end"))
            b.append(text(X(hi_v) + 8, cy + 3.5, "%.2f %%" % hi_v, 9.8, "start"))
            note = "slow offset: %+.2f points" % (va - vf)
        else:
            b.append(text(X(max(va, vf)) + 9, cy + 3.5, "%.3f %% and %.3f %%" % (vf, va), 9.8, "start"))
            note = "%s and %s of about %s reads" % (f_int(f[key]), f_int(a[key]), f_int(round((a["n"] + f["n"]) / 2.0, -3)))
        b.append(text(x1 + 16, cy + 3.5, note, 10.4, "start", INK, 600))
        b.append(hit(0, cy - row_h / 2, width, row_h, "%s, %s: fast offset %s of %s reads (%.3f %%), slow offset %s of %s reads (%.3f %%)" % (
            host, label, f_int(f[key]), f_int(f["n"]), vf, f_int(a[key]), f_int(a["n"]), va)))
    return svg(h, b, "Sampled K-row reads of tron on two machines with the AMD CPU: share that missed the first-level cache, that needed the second-level TLB and "
                     "that needed a page walk, at the fast offset and at the slow offset", width)


def chart_scans(panels, width=W1, lo=-5.0, hi=5.0, limit=1.0, plot_h=84.0, aria="", limit_label=None, zero_label="median"):
    """Small multiples of offset scans on one shared y axis (difference to the median setting in percent of the
    median visit time) and one shared x axis (offset of the moved arrays, 0 to 4,032 bytes).
    panels = [dict(title=[line, line], series=[(machine, {offset: percent}, {offset: interval})], notes=[(machine, text)])]."""
    n = len(panels)
    left, gap, top = 34.0, 9.0, 28.0
    pw = (width - left - gap * (n - 1)) / n
    y0 = top + plot_h
    note_lines = max([len(p.get("notes", ())) for p in panels] + [1])
    h = y0 + 13 + 11.5 * note_lines + 3
    Y = lambda v: y0 - plot_h * (max(lo, min(hi, v)) - lo) / (hi - lo)
    b = ['<rect x="0" y="0" width="%d" height="%.0f" fill="#ffffff"/>' % (width, h)]
    for i, p in enumerate(panels):
        x0 = left + i * (pw + gap)
        X = lambda off, x0=x0: x0 + pw * off / 4032.0
        for k, line in enumerate(p["title"][:2]):
            b.append(text(x0, 9.5 + 10.5 * k, line, 9.4, "start", INK, 600 if k == 0 else 400))
        v = math.ceil(lo / 2.0) * 2.0
        while v <= hi + 1e-9:
            b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (x0, Y(v), x0 + pw, Y(v), MUTED if abs(v) < 1e-9 else RULE))
            if i == 0:
                b.append(text(x0 - 5, Y(v) + 3.2, ("%+.0f %%" % v) if abs(v) > 1e-9 else zero_label, 8.6, "end", MUTED))
            v += 2.0
        for s in ((limit, -limit) if limit else ()):
            b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="0.9" stroke-dasharray="3 3"/>' % (x0, Y(s), x0 + pw, Y(s), INK))
        if limit_label and i == 0:
            b.append(text(x0 + 3, Y(limit) - 3, limit_label, 8.6, "start", MUTED))
        for off in (0, 2048, 4032):
            b.append(text(X(off), y0 + 10, f_int(off), 8.6, "start" if off == 0 else ("end" if off == 4032 else "middle"), MUTED))
        if not p["series"]:
            b.append(text(x0 + pw / 2, top + plot_h / 2, NO_READOUT, 9.4, "middle", MUTED))
        for off, lab in p.get("marks", ()):
            b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1" stroke-dasharray="2 3"/>' % (X(off), top + 9, X(off), y0, INK))
            b.append(text(X(off) + 3, top + 8, "%s at %s" % (lab, f_int(off)), 8.6, "start", INK))
        for machine, pts, _ in p["series"]:
            offs = sorted(pts)
            b.append('<polyline fill="none" stroke="%s" stroke-width="1.7" stroke-linejoin="round" points="%s"/>' % (
                COLOR[machine], " ".join("%.1f,%.1f" % (X(o), Y(pts[o])) for o in offs)))
        for k, (machine, note) in enumerate(p.get("notes", ())):
            yy = y0 + 22 + 11.5 * k
            b.append('<circle cx="%.1f" cy="%.1f" r="3" fill="%s"/>' % (x0 + 3.5, yy - 3, COLOR[machine]))
            b.append(text(x0 + 10, yy, note, 9.0, "start", INK, 600 if p.get("bold") == machine else 400))
        offs = sorted(set().union(*[set(pts) for _, pts, _ in p["series"]])) if p["series"] else []
        for o in offs:
            tip = "%s, offset %s: " % (" ".join(p["title"]), f_int(o)) + ", ".join(
                "%s %+.2f %% (±%.2f)" % (CPU[m], pts[o], ci.get(o, 0.0)) for m, pts, ci in p["series"] if o in pts)
            b.append(hit(X(o) - pw / 128.0, top, pw / 64.0, plot_h, tip))
    return svg(h, b, aria, width)


def scan_series(s):
    return (s["machine"], {e[s["by"]]: e["tot_pct"] for e in s["r"]["rows"]}, {e[s["by"]]: e["tot_ci_pct"] for e in s["r"]["rows"]})


def scan_note(s):
    return (s["machine"], "%s %+.2f to %+.2f %%" % ("AMD" if s["machine"] == "amd" else "Intel", s["r"]["min_pct"], s["r"]["max_pct"]))


def chart_ladder(D, width=W1):
    """Figure 3: the four levels of kvhello on both CPUs (all arrays moved together), and the two single-array scans
    of level 2 on the AMD CPU."""
    titles = {"0": ["Level 0", "one sum for each row"], "1": ["Level 1", "16 results for each row"], "2": ["Level 2", "bf16 dot products"],
              "3": ["Level 3", "softmax step and V sums"]}
    panels = []
    for lev in "0123":
        ss = [D["ladder"].get((m, lev)) for m in ("intel", "amd")]
        panels.append({"title": titles[lev], "series": [scan_series(s) for s in ss if s], "notes": [scan_note(s) for s in reversed(ss) if s]})
    for key, title in (("s2", ["Level 2, AMD CPU", "score array S alone"]), ("q2", ["Level 2, AMD CPU", "query copies Q alone"])):
        s = D.get(key)
        panels.append({"title": title, "series": [scan_series(s)] if s else [], "notes": [scan_note(s)] if s else []})
    return chart_scans(panels, width, aria="Visit time of kvhello for each of 64 array offsets against the median setting, in percent: the levels 0 to 3 on the "
                                         "Intel CPU and the AMD CPU with all arrays moved together, and level 2 on the AMD CPU with one array moved alone")


def chart_level3(D, width=W):
    """Part 2: level 3 on the AMD CPU with the exp results in their own array, that array moved alone, by thread count,
    and the scan with all arrays together at 48 threads."""
    spec = (("w12", ["12 threads", "W alone"]), ("w24", ["24 threads", "W alone"]), ("w36", ["36 threads", "W alone"]), ("w48", ["48 threads", "W alone"]),
            ("d211x", ["48 threads", "S, Q and W together"]), ("a24", ["24 threads, exp in place", "S, Q and W together"]))
    panels = []
    for key, title in spec:
        s = D.get(key)
        panels.append({"title": title, "series": [scan_series(s)] if s else [], "notes": ([scan_note(s), ("amd", "slow: %s" % ranges(s["slow"]))] if s else [])})
    return chart_scans(panels, width, lo=-3.0, hi=3.0, plot_h=110.0,
                       aria="Level 3 of kvhello on the AMD CPU with the far walk: visit time for each of 64 offsets against the median setting, by thread count")


def mark_rows(D, chart=False):
    """The rows of Figure 2 and of its table: (group, label, machine, fast (events, loads), slow (events, loads), source key).
    A pair of None means that the read-out does not exist yet."""
    rows = []
    kr = D["krow"]
    kc = D.get("kc_a")
    lab = ("tron, capture of %s (andoria-07)" % kc["day"]) if kc and kc.get("day") else "tron, new capture (andoria-07)"
    rows.append((0, lab + ": cache miss", "amd", (kc["fast"]["miss"], kc["fast"]["n"]) if kc else None, (kc["slow"]["miss"], kc["slow"]["n"]) if kc else None, "tron_capture_amd"))
    if kc:
        rows.append((0, lab + ": TLB miss", "amd", (kc["fast"]["l1tlb"], kc["fast"]["n"]), (kc["slow"]["l1tlb"], kc["slow"]["n"]), "tron_capture_amd"))
    for host in (("andoria-07",) if chart else ("andoria-07", "andoria-11")):
        a, f = kr.get((host, "slow")), kr.get((host, "fast"))
        rows.append((0, "tron, %s, stored: cache miss" % host, "amd", (f["miss"], f["n"]) if f else None, (a["miss"], a["n"]) if a else None, "krow"))
    a, f = kr.get(("andoria-07", "slow")), kr.get(("andoria-07", "fast"))
    rows.append((0, "tron, andoria-07, stored: TLB miss", "amd", (f["l2tlb"] + f["walks"], f["n"]) if f else None, (a["l2tlb"] + a["walks"], a["n"]) if a else None, "krow"))
    i2 = D.get("i2") or {}
    a, f = i2.get("slow"), i2.get("fast")
    rows.append((1, "kvhello, later 3 blocks: cache miss", "amd", (f["later"], f["later_n"]) if f else None, (a["later"], a["later_n"]) if a else None, "samples_L3b"))
    if not chart:
        rows.append((1, "kvhello, first block: cache miss", "amd", (f["first"], f["first_n"]) if f else None, (a["first"], a["first_n"]) if a else None, "samples_L3b"))
    rows.append((1, "kvhello, all K rows: TLB miss", "amd", (f["tlb"], f["n"]) if f else None, (a["tlb"], a["n"]) if a else None, "samples_L3b"))
    # The capture on the Intel CPU has its own read-out layout and its own section (part11.py). The placeholder row
    # of the old layout stays only while that read-out does not exist.
    for short, machine, label, key in ((("kc_i", "intel", "tron, capture on the Intel CPU", "tron_capture_intel"),) if (D.get("p11") or {}).get("state") in (None, "none") else ()):
        kc = D.get(short)
        rows.append((2, label + ": cache miss", machine, (kc["fast"]["miss"], kc["fast"]["n"]) if kc else None, (kc["slow"]["miss"], kc["slow"]["n"]) if kc else None, key))
        if kc and not chart:
            rows.append((2, label + ": TLB miss", machine, (kc["fast"]["l1tlb"], kc["fast"]["n"]), (kc["slow"]["l1tlb"], kc["slow"]["n"]), key))
    return rows


def mark_sources(D):
    """The rows of Figure 2: (group, label, machine, cache fast, cache slow, TLB fast, TLB slow, read-out key). Every value
    is a pair (loads with the event, sampled loads). None means that the read-out does not exist yet."""
    rows = []
    kc = D.get("kc_a")
    lab = ("tron, capture of %s (andoria-07)" % kc["day"]) if kc and kc.get("day") else "tron, new capture (andoria-07)"
    pairs = lambda k: ((k["fast"]["miss"], k["fast"]["n"]), (k["slow"]["miss"], k["slow"]["n"]), (k["fast"]["l1tlb"], k["fast"]["n"]), (k["slow"]["l1tlb"], k["slow"]["n"])) if k else (None,) * 4
    rows.append((0, lab, "amd") + pairs(kc) + ("tron_capture_amd",))
    a, f = D["krow"].get(("andoria-07", "slow")), D["krow"].get(("andoria-07", "fast"))
    rows.append((1, "tron, samples of 2026-11-29 (andoria-07)", "amd", (f["miss"], f["n"]) if f else None, (a["miss"], a["n"]) if a else None,
                 (f["l2tlb"] + f["walks"], f["n"]) if f else None, (a["l2tlb"] + a["walks"], a["n"]) if a else None, "krow"))
    i2 = D.get("i2") or {}
    a, f = i2.get("slow"), i2.get("fast")
    rows.append((2, "simple program kvhello, later 3 blocks", "amd", (f["later"], f["later_n"]) if f else None, (a["later"], a["later_n"]) if a else None,
                 (f["tlb"], f["n"]) if f else None, (a["tlb"], a["n"]) if a else None, "samples_L3b"))
    if (D.get("p11") or {}).get("state") in (None, "none"):
        rows.append((3, "tron, capture on the Intel CPU", "intel") + pairs(D.get("kc_i")) + ("tron_capture_intel",))
    return rows


def chart_marks(D, width=W1):
    """Figure 2: the sampled K-row loads at the fast setting (ring) and at the slow setting (dot): the share that missed
    the first-level data cache. One row for each source of samples. The share that missed the first-level TLB is too
    small to draw on this axis, so it stands as text at the right. One axis: percent of the sampled loads."""
    rows = mark_sources(D)
    vals = [100.0 * q[0] / q[1] for r in rows for q in (r[3], r[4]) if q and q[1]]
    hi = 10.0 if not vals or max(vals) <= 9.6 else float(math.ceil(max(vals) / 5.0) * 5 + 5)
    x0, x1, xt, top, row_h = 232.0, 432.0, 572.0, 18.0, 12.6
    X = lambda v: x0 + (x1 - x0) * max(0.0, min(hi, v)) / hi
    y_end = top + len(rows) * row_h
    h = y_end + 25
    b = ['<rect x="0" y="0" width="%d" height="%.0f" fill="#ffffff"/>' % (width, h)]
    step = 2.0 if hi <= 10 else 5.0
    v = 0.0
    while v <= hi + 1e-9:
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (X(v), top - 4, X(v), y_end, MUTED if v == 0 else RULE))
        b.append(text(X(v), y_end + 11, "%.0f" % v, 9.4, "middle", MUTED))
        v += step
    b.append(text((x0 + x1) / 2, y_end + 22, "missed the first-level cache, percent of the sampled K-row loads", 9.4, "middle", MUTED))
    b.append('<circle cx="5" cy="8" r="3" fill="%s"/>' % ORANGE)
    b.append(text(12, 11.5, "AMD CPU", 9.8))
    b.append('<circle cx="72" cy="8" r="3" fill="%s"/>' % BLUE)
    b.append(text(79, 11.5, "Intel CPU", 9.8))
    b.append('<circle cx="%.1f" cy="8" r="4" fill="#ffffff" stroke="%s" stroke-width="1.8"/>' % (x0 + 6, INK))
    b.append(text(x0 + 14, 11.5, "fast setting", 9.8))
    b.append('<circle cx="%.1f" cy="8" r="4" fill="%s" stroke="#ffffff" stroke-width="1.4"/>' % (x0 + 78, INK))
    b.append(text(x0 + 86, 11.5, "slow setting", 9.8))
    b.append(text(xt, 11.5, "missed the TLB: fast, slow", 9.8, "start", INK, 600))
    for i, (grp, label, machine, cf, ca, tf, ta, _) in enumerate(rows):
        cy = top + i * row_h + row_h / 2
        col = COLOR[machine]
        if i:
            b.append('<line x1="0" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="1"/>' % (cy - row_h / 2, width, cy - row_h / 2, RULE))
        b.append('<circle cx="5" cy="%.1f" r="3" fill="%s"/>' % (cy, col))
        b.append(text(12, cy + 3.5, label, 10.2))
        if not cf or not ca or not cf[1] or not ca[1]:
            b.append(text(x0 + 4, cy + 3.5, NO_READOUT, 9.8, "start", MUTED))
            continue
        vf, va = 100.0 * cf[0] / cf[1], 100.0 * ca[0] / ca[1]
        times = (" (%.1f times)" % (va / vf)) if vf > 0 else ""
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (X(vf), cy, X(va), cy, col))
        b.append('<circle cx="%.1f" cy="%.1f" r="4" fill="#ffffff" stroke="%s" stroke-width="1.8"/>' % (X(vf), cy, col))
        b.append('<circle cx="%.1f" cy="%.1f" r="4" fill="%s" stroke="#ffffff" stroke-width="1.4"/>' % (X(va), cy, col))
        if abs(X(va) - X(vf)) > 44 and va > vf and X(vf) - x0 > 50:
            b.append(text(X(vf) - 8, cy + 3.5, "%.2f %%" % vf, 9.8, "end"))
            b.append(text(X(va) + 8, cy + 3.5, "%.2f %%%s" % (va, times), 9.8, "start", INK, 600))
        else:
            b.append(text(X(max(va, vf)) + 9, cy + 3.5, "%.2f %% and %.2f %%%s" % (vf, va, times), 9.8, "start", INK, 600))
        tip = "%s. Missed the first-level cache: fast setting %s of %s loads (%.3f %%), slow setting %s of %s loads (%.3f %%)." % (
            label, f_int(cf[0]), f_int(cf[1]), vf, f_int(ca[0]), f_int(ca[1]), va)
        if tf and ta and tf[1] and ta[1]:
            b.append(text(xt, cy + 3.5, "%.3f %% and %.3f %%" % (100.0 * tf[0] / tf[1], 100.0 * ta[0] / ta[1]), 9.8))
            tip += " Missed the first-level TLB: fast setting %s of %s loads, slow setting %s of %s loads." % (f_int(tf[0]), f_int(tf[1]), f_int(ta[0]), f_int(ta[1]))
        b.append(hit(0, cy - row_h / 2, width, row_h, tip))
    return svg(h, b, "Sampled K-row loads at the fast setting and at the slow setting: the share that missed the first-level data cache, as marks, and the share that "
                     "missed the first-level TLB, as text, for the capture on tron, for the stored samples of tron, for the simple program kvhello and for the "
                     "capture on the Intel CPU", width)


def table_marks(D):
    rows = []
    for _, label, machine, f, a, key in mark_rows(D):
        if not f or not a or not f[1] or not a[1]:
            rows.append([esc(label), CPU[machine], NO_READOUT, NO_READOUT, NO_READOUT, NO_READOUT, NO_READOUT, code(key)])
            continue
        vf, va = 100.0 * f[0] / f[1], 100.0 * a[0] / a[1]
        rows.append([esc(label), CPU[machine], "%s of %s" % (f_int(f[0]), f_int(f[1])), "%.3f %%" % vf, "%s of %s" % (f_int(a[0]), f_int(a[1])), "%.3f %%" % va,
                     "%+.3f points" % (va - vf), code(key)])
    return table(["Source of the K-row samples", "CPU", "Fast setting: loads with the event", "Share", "Slow setting: loads with the event", "Share", "Slow minus fast", "Read-out key"], rows)


def lead_series(D, key, machine=None):
    s = D.get(key)
    if not s:
        return None
    m, pts, ci = scan_series(s)
    return (machine or m, pts, ci)


def chart_lead(D, width=W1):
    """Figure 3: the test program with 24 threads. Left: the array W alone is moved on the AMD CPU, two runs, and the
    same scan with a prefetch request. Middle: the layout of tron main (all arrays at one common offset), three runs,
    and with the request. Right: the mirror of the left panel on the Intel CPU."""
    panels = []
    two = [D[k] for k in ("w24", "w24r") if D.get(k)]
    notes = []
    if two:
        notes.append(("amd", "%d runs: up to %s" % (len(two), " and ".join("%+.2f %%" % x["r"]["max_pct"] for x in two))))
    if D.get("w24p"):
        notes.append(("req", "with the request: %+.2f to %+.2f %%" % (D["w24p"]["r"]["min_pct"], D["w24p"]["r"]["max_pct"])))
    panels.append({"title": ["AMD CPU, 24 threads: W alone is moved", "S and Q stay at offset 2,304"],
                   "series": [x for x in (lead_series(D, "w24"), lead_series(D, "w24r"), lead_series(D, "w24p", "req")) if x], "notes": notes})
    lay = D.get("layout_runs") or []
    notes = []
    if lay:
        notes.append(("amd", "%d runs: highest at %s, %+.2f to %+.2f %%" % (len(lay), ", ".join(f_int(o) for o in sorted({x["max_row"][x["by"]] for x in lay})),
                                                                      min(x["r"]["max_pct"] for x in lay), max(x["r"]["max_pct"] for x in lay))))
    if D.get("a24p"):
        notes.append(("req", "with the request: %+.2f to %+.2f %%" % (D["a24p"]["r"]["min_pct"], D["a24p"]["r"]["max_pct"])))
    panels.append({"title": ["AMD CPU, 24 threads: layout of tron main", "S, Q and exp results at one common offset"],
                   "series": [x for x in (lead_series(D, "a24"), lead_series(D, "a24r"), lead_series(D, "a24r3"), lead_series(D, "a24p", "req")) if x], "notes": notes})
    si = D.get("iw24")
    panels.append({"title": ["Intel CPU, 24 threads: W alone is moved", "mirror of the left panel"], "series": [scan_series(si)] if si else [],
                   "notes": [scan_note(si)] if si else []})
    return chart_scans(panels, width, lo=-2.0, hi=2.5, plot_h=70.0, limit_label="rule: slow above +1.0 %",
                       aria="Visit time of the test program kvhello with 24 threads for each of 64 offsets against the median setting, in percent: the array W moved alone "
                            "on the AMD CPU in two runs and with a prefetch request, the layout of tron main on the AMD CPU in three runs and with a prefetch request, "
                            "and the array W moved alone on the Intel CPU")


# Diverging scale of the heat map: the diverging pair of the reference palette (blue and red) with its neutral gray
# midpoint, mixed in OKLab, so the lightness falls evenly on both arms.
GRAY_MID, BLUE_POLE, RED_POLE = "#efefef", "#257de0", "#ec4647"


def to_oklab(hx):
    lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(int(hx[i:i + 2], 16) / 255.0) for i in (1, 3, 5))
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3.0)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3.0)
    q = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3.0)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * q, 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * q,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * q)


def from_oklab(L, a, b):
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    q = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    gam = lambda v: 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055
    rgb = (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * q, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * q,
           -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * q)
    return "#%02x%02x%02x" % tuple(int(round(255 * gam(max(0.0, min(1.0, v))))) for v in rgb)


def div_color(v, lim):
    """Colour of a signed value: gray at 0, the blue pole at -lim or lower, the red pole at +lim or higher."""
    t = max(-1.0, min(1.0, v / lim))
    a, b = to_oklab(GRAY_MID), to_oklab(RED_POLE if t >= 0 else BLUE_POLE)
    return from_oklab(*[x + (y - x) * abs(t) for x, y in zip(a, b)])


def chart_map(D, width=W):
    """Part 2: the map of chain 3g as a heat map. Rows: the offset of S and Q (one scan each). Columns: the offset of W.
    Colour: visit time against the median setting of the scan, diverging around 0 (blue = faster, red = slower, gray =
    equal). A dot marks a setting that is slow by the rule, a ring one that is fast by the rule. The framed cell of
    a row is the place where W has the offset of S."""
    maps = D.get("maps") or []
    if not maps:
        return svg(40, [text(10, 24, NO_READOUT, 11, "start", MUTED)], "The map of chain 3g: no read-out yet", width)
    lim = 2.0
    left, top, right, ch = 62.0, 34.0, 6.0, 13.0
    cw = (width - left - right) / 64.0
    y_end = top + len(maps) * ch
    h = y_end + 58
    b = ['<rect x="0" y="0" width="%d" height="%.0f" fill="#ffffff"/>' % (width, h)]
    b.append(text(left - 6, 10, "offset of", 9.4, "end", MUTED))
    b.append(text(left - 6, 21, "S and Q", 9.4, "end", MUTED))
    b.append(text(left, 10, "offset of W in bytes: 64 settings in steps of 64 bytes", 9.4, "start", MUTED))
    for wv in range(0, 4033, 512):
        b.append(text(left + (wv / 64.0 + 0.5) * cw, top - 5, f_int(wv), 9.0, "middle", MUTED))
    best, marks = None, []
    for i, x in enumerate(maps):
        y = top + i * ch
        b.append(text(left - 6, y + ch / 2 + 3.2, f_int(x["s"]), 9.4, "end", INK))
        for e in x["rows"]:
            c, v = e["w"] // 64, e["tot_pct"]
            word = ", slow by the rule" if e["slow"] else (", fast by the rule" if e["fast"] else "")
            tip = "S and Q at %s, W at %s (%s bytes above S, modulo 4,096): %+.2f %% (±%.2f)%s" % (
                f_int(x["s"]), f_int(e["w"]), f_int((e["w"] - x["s"]) % 4096), v, e["tot_ci_pct"], word)
            b.append('<rect class="cell" x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" data-tip="%s"/>' % (
                left + c * cw, y, cw - 1, ch - 1, div_color(v, lim), esc(tip)))
            cx, cy = left + c * cw + (cw - 1) / 2, y + (ch - 1) / 2
            if e["slow"]:
                marks.append('<circle cx="%.1f" cy="%.1f" r="1.7" fill="%s" pointer-events="none"/>' % (cx, cy, INK))
            elif e["fast"]:
                marks.append('<circle cx="%.1f" cy="%.1f" r="1.9" fill="#ffffff" stroke="%s" stroke-width="1" pointer-events="none"/>' % (cx, cy, INK))
            if best is None or v > best[0]:
                best = (v, cx, cy, c)
        marks.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="%s" stroke-width="1.3" pointer-events="none"/>' % (
            left + (x["s"] // 64) * cw - 0.5, y - 0.5, cw, ch, INK))
    b += marks
    if best:
        anchor, dx = ("start", cw) if best[3] < 50 else ("end", -cw)
        b.append('<text x="%.1f" y="%.1f" font-size="9.8" font-weight="600" text-anchor="%s" fill="%s" stroke="#ffffff" stroke-width="3" paint-order="stroke" '
                 'pointer-events="none">%s</text>' % (best[1] + dx, best[2] + 3.4, anchor, INK, esc("highest: %+.2f %%" % best[0])))
    ly, sw, sh = y_end + 14, 26.0, 10.0
    steps = [-2.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0]
    b.append(text(left, ly + 8.5, "faster", 9.4, "start", MUTED))
    lx = left + 36
    for k, v in enumerate(steps):
        b.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (lx + k * sw, ly, sw - 1, sh, div_color(v, lim)))
        if k % 2 == 0:
            b.append(text(lx + k * sw + (sw - 1) / 2, ly + sh + 10.5, "0" if v == 0 else ("%+.0f %%" % v), 9.0, "middle", MUTED))
    b.append(text(lx + len(steps) * sw + 6, ly + 8.5, "slower than the median setting of the row (the colour ends at -%.0f %% and +%.0f %%)" % (lim, lim), 9.4, "start", MUTED))
    my, mx = ly + sh + 28, left
    b.append('<circle cx="%.1f" cy="%.1f" r="1.7" fill="%s"/>' % (mx + 4, my - 3.2, INK))
    b.append(text(mx + 11, my, "slow by the rule (whole interval above +1.0 %)", 9.4))
    mx += 252
    b.append('<circle cx="%.1f" cy="%.1f" r="1.9" fill="#ffffff" stroke="%s" stroke-width="1"/>' % (mx + 4, my - 3.2, INK))
    b.append(text(mx + 11, my, "fast by the rule", 9.4))
    mx += 104
    b.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="%s" stroke-width="1.3"/>' % (mx, my - 10, cw, ch - 2, INK))
    b.append(text(mx + cw + 6, my, "W at the offset of S (distance 0)", 9.4))
    return svg(h, b, "Heat map of the visit time of the test program kvhello for 16 offsets of the arrays S and Q (rows) and 64 offsets of the array W (columns), "
                     "in percent against the median setting of each row: red is slower, blue is faster", width)


def chart_map_means(D, width=W):
    """Part 2: the two parts of the map of chain 3g. Left: the mean of the 16 scans by the distance of W above S,
    modulo 4,096 bytes. Right: the mean of the 16 scans by the offset of W. Shade: lowest to highest scan."""
    by = D.get("map_by") or []
    if not by:
        return svg(40, [text(10, 24, NO_READOUT, 11, "start", MUTED)], "The means of the map of chain 3g: no read-out yet", width)
    panels = [("Mean of the 16 scans by the distance of W above S", "x: (offset of W - offset of S) modulo 4,096, bytes", "distance", "mean", "min", "max"),
              ("Mean of the 16 scans by the offset of W", "x: offset of W, bytes", "offset of W", "w_mean", "w_min", "w_max")]
    lo = math.floor(min(min(e["min"], e["w_min"]) for e in by))
    hi = math.ceil(max(max(e["max"], e["w_max"]) for e in by))
    left, gap, top, plot_h = 40.0, 26.0, 30.0, 120.0
    pw = (width - left - gap) / 2.0
    y0 = top + plot_h
    h = y0 + 30
    Y = lambda v: y0 - plot_h * (v - lo) / float(hi - lo)
    b = ['<rect x="0" y="0" width="%d" height="%.0f" fill="#ffffff"/>' % (width, h)]
    for i, (title, sub, what, km, kn, kx) in enumerate(panels):
        x0 = left + i * (pw + gap)
        X = lambda off, x0=x0: x0 + pw * off / 4032.0
        b.append(text(x0, 10, title, 10.4, "start", INK, 600))
        b.append(text(x0, 22, sub, 9.4, "start", MUTED))
        for v in range(int(lo), int(hi) + 1):
            b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (x0, Y(v), x0 + pw, Y(v), MUTED if v == 0 else RULE))
            b.append(text(x0 - 5, Y(v) + 3.2, ("%+d %%" % v) if v else "median", 8.8, "end", MUTED))
        for off in range(0, 4033, 512):
            b.append(text(X(off), y0 + 11, f_int(off), 8.8, "middle", MUTED))
        es = sorted(by, key=lambda e: e["distance"])
        poly = ["%.1f,%.1f" % (X(e["distance"]), Y(e[kx])) for e in es] + ["%.1f,%.1f" % (X(e["distance"]), Y(e[kn])) for e in reversed(es)]
        b.append('<polygon points="%s" fill="%s" fill-opacity="0.18"/>' % (" ".join(poly), ORANGE))
        b.append('<polyline fill="none" stroke="%s" stroke-width="2" stroke-linejoin="round" points="%s"/>' % (
            ORANGE, " ".join("%.1f,%.1f" % (X(e["distance"]), Y(e[km])) for e in es)))
        top_e, low_e = max(es, key=lambda e: e[km]), min(es, key=lambda e: e[km])
        for e, dy in ((top_e, -7), (low_e, 13)):
            b.append('<circle cx="%.1f" cy="%.1f" r="3.4" fill="%s" stroke="#ffffff" stroke-width="2"/>' % (X(e["distance"]), Y(e[km]), ORANGE))
            near_right = X(e["distance"]) > x0 + pw - 90
            b.append('<text x="%.1f" y="%.1f" font-size="9.6" font-weight="600" text-anchor="%s" fill="%s" stroke="#ffffff" stroke-width="3" paint-order="stroke">%s</text>' % (
                X(e["distance"]) + (-6 if near_right else 6), Y(e[km]) + dy, "end" if near_right else "start", INK, esc("%+.2f %% at %s" % (e[km], f_int(e["distance"])))))
        for e in es:
            b.append(hit(X(e["distance"]) - pw / 128.0, top, pw / 64.0, plot_h, "%s %s: mean %+.2f %%, lowest scan %+.2f %%, highest scan %+.2f %%" % (
                what, f_int(e["distance"]), e[km], e[kn], e[kx])))
    return svg(h, b, "The map of chain 3g as two curves: the mean visit time difference of the 16 scans by the distance of the array W above the array S, and by the "
                     "offset of W, each with the range from the lowest to the highest scan", width)


LAB_WORDS = (("kvmini.v0", "lab copy without a change"), ("kvmini.x1", "lab: W read after the softmax step, rising"), ("kvmini.x3", "lab: W read after it, falling"),
             ("kvmini.x2", "lab: W flushed after the softmax step"), ("kvmini.x4", "lab: S read after the softmax step"),
             ("kvmini.x5", "lab: a private buffer read after it"), ("kvmini.wrev", "W written in the reverse row order"))


def kvmini_rows(D, part=1):
    """The rows of the kvmini chart: (group, label, machine, sections or None). None means that no read-out exists yet.
    part = 1: the short list of Figure 3. part = 2: one row for each condition and each program."""
    km = D.get("km") or {}
    b3, b2, b1, fin, it = (km.get(k) for k in ("b3", "b2", "b1", "final", "intel"))
    one = lambda pk, role: ([pk[role]] if pk and pk.get(role) else None)
    many = lambda pk, role: ((pk.get(role) or None) if pk else None)
    lab = (fin or {}).get("lab") or {}
    fails = ((many(b1, "default") or []) + (many(b2, "default") or [])) or None
    if part == 1:
        xn = [q for q in sorted(lab) if re.match(r"kvmini\.x\d", q)]
        xs = [x for q in xn for x in lab[q]]
        few = [x for x in ((one(b3, "t12") or []) + (one(b3, "t1") or []))] or None
        return [(0, "build 3: 24 threads, 2 for each cache group", "amd", many(b3, "default")),
                (0, "final build (the same code)", "amd", many(fin, "default")),
                (0, "control: W at one offset on both sides", "amd", one(b3, "control")),
                (0, "prefetch request 8 rows ahead", "amd", one(b3, "request")),
                (0, "12 threads (1 for each group), and 1 thread", "amd", few),
                (1, "builds 1 and 2: V sums kept in memory", "amd", fails),
                (1, ("%d lab builds: cache content changed" % len(xn)) if xn else "lab builds: cache content changed", "amd", xs or None),
                (1, "W written in the reverse row order", "amd", lab.get("kvmini.wrev") or None),
                (2, "Intel CPU, 24 threads", "intel", many(it, "default"))]
    rows = [(0, "build 3: 24 threads, 2 for each cache group", "amd", many(b3, "default")),
            (0, "control: W at one offset on both sides", "amd", one(b3, "control")),
            (0, "prefetch request 8 rows ahead", "amd", one(b3, "request")),
            (0, "12 threads, 1 for each cache group", "amd", one(b3, "t12")),
            (0, "1 thread", "amd", one(b3, "t1")),
            (0, "48 threads on neighbouring CPUs", "amd", many(b3, "t48")),
            (1, "builds 1 and 2: V sums kept in memory", "amd", fails),
            (2, "final build (the same code as build 3)", "amd", many(fin, "default"))]
    rows += [(2, words, "amd", lab.get(prog) or None) for prog, words in LAB_WORDS]
    rows.append((3, "Intel CPU, 24 threads", "intel", many(it, "default")))
    return rows


def chart_kvmini(D, width=W1, part=1):
    """Figure 3: the short program kvmini. One row for each condition: the visit time with W at the first offset minus
    the visit time with W at the second offset, in percent (one dot for each run). One axis."""
    rows = kvmini_rows(D, part)
    vals = [x["diff_pct"] for _, _, _, ss in rows if ss for x in ss]
    lo = min(-1.5, math.floor(min(vals) * 2) / 2.0) if vals else -1.5
    hi = max(2.5, math.ceil(max(vals) * 2) / 2.0) if vals else 2.5
    x0, x1, top, row_h = 246.0, 430.0, 15.0, 12.0
    X = lambda v: x0 + (x1 - x0) * (max(lo, min(hi, v)) - lo) / (hi - lo)
    y_end = top + len(rows) * row_h
    h = y_end + 24
    b = ['<rect x="0" y="0" width="%d" height="%.0f" fill="#ffffff"/>' % (width, h)]
    b.append('<circle cx="5" cy="6" r="3" fill="%s"/>' % ORANGE)
    b.append(text(12, 9.5, "AMD CPU (andoria-07)", 9.6))
    b.append('<circle cx="136" cy="6" r="3" fill="%s"/>' % BLUE)
    b.append(text(143, 9.5, "Intel CPU (delphi-3b35)", 9.6))
    b.append(text(x1 + 8, 9.5, "visit", 9.6, "start", INK, 600))
    b.append(text(x1 + 148, 9.5, "row loop, softmax step", 9.6, "start", MUTED))
    v = math.ceil(lo * 2) / 2.0
    while v <= hi + 1e-9:
        whole = abs(v - round(v)) < 1e-9
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (X(v), top - 2, X(v), y_end, MUTED if abs(v) < 1e-9 else RULE))
        if whole:
            b.append(text(X(v), y_end + 10, "0" if abs(v) < 1e-9 else ("%+.0f %%" % v), 9.2, "middle", MUTED))
        v += 0.5
    b.append(text((x0 + x1) / 2, y_end + 21, "visit time, W at the first offset minus W at the second offset", 9.2, "middle", MUTED))
    for i, (grp, label, machine, ss) in enumerate(rows):
        cy = top + i * row_h + row_h / 2
        col = COLOR[machine]
        if i and rows[i - 1][0] != grp:
            b.append('<line x1="0" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="1"/>' % (cy - row_h / 2, width, cy - row_h / 2, RULE))
        b.append('<circle cx="5" cy="%.1f" r="3" fill="%s"/>' % (cy, col))
        b.append(text(12, cy + 3.4, label, 9.9))
        if not ss:
            b.append(text(x0 + 4, cy + 3.4, NO_READOUT, 9.6, "start", MUTED))
            continue
        dp = [x["diff_pct"] for x in ss]
        for d in dp:
            b.append('<circle cx="%.1f" cy="%.1f" r="3.6" fill="%s" stroke="#ffffff" stroke-width="1.4"/>' % (X(d), cy, col))
        val = ("%+.2f %%" % dp[0]) if len(dp) == 1 else ("%+.2f to %+.2f %%, %d runs" % (min(dp), max(dp), len(dp)))
        b.append(text(x1 + 8, cy + 3.4, val, 9.9, "start", INK, 600))
        row_d = sum(100.0 * (x["slow"]["row"] / x["fast"]["row"] - 1.0) for x in ss) / len(ss)
        smv_d = sum(100.0 * (x["slow"]["smv"] / x["fast"]["smv"] - 1.0) for x in ss) / len(ss)
        b.append(text(x1 + 148, cy + 3.4, "%+.1f %%, %+.1f %%" % (row_d, smv_d), 9.4, "start", MUTED))
        tip = "%s: W at %s minus W at %s. " % (label, f_int(ss[0]["slow"]["w"]), f_int(ss[0]["fast"]["w"])) + "; ".join(
            "visit %+.2f %% (%+.1f ns, standard error %.2f %%), row loop %s against %s ns, softmax step with the V sums %s against %s ns" % (
                x["diff_pct"], x["diff_ns"], x["se_pct"], f_num(x["slow"]["row"]), f_num(x["fast"]["row"]), f_num(x["slow"]["smv"]), f_num(x["fast"]["smv"])) for x in ss)
        b.append(hit(0, cy - row_h / 2, width, row_h, tip))
    return svg(h, b, "The short program kvmini: the visit time with the array W at the slow offset minus the visit time with W at the fast offset, in percent, for each "
                     "condition and build on the AMD CPU, and for the Intel CPU", width)


def chart_kscan(D, width=W):
    """Part 2: the scan of the final build of kvmini over the offsets of W, with the scan of the long program kvhello at
    the same settings moved to the same zero, and the scan of the build that writes W in the reverse row order.
    One y axis: visit time against the visit time with W at the reference offset, in percent."""
    ksc, wsc = D.get("kscan") or {}, D.get("wscan") or {}
    fin = (D.get("km") or {}).get("final") or {}
    ref_off = next(iter(ksc.values()))["fast"]["w"] if ksc else (next(iter(wsc.values()))["fast"]["w"] if wsc else None)
    s_off = next((x["s_off"] for x in fin.get("default") or [] if x.get("s_off") is not None), None)
    where = ("S and Q stay at offset %s" % f_int(s_off)) if s_off is not None else "S and Q stay at one offset"
    s1, n1 = [], []
    long = D.get("w24r")
    if long and ksc and ref_off in curve(long):
        m, pts, ci = scan_series(long)
        s1.append(("ref", {o: v - pts[ref_off] for o, v in pts.items()}, ci))
        n1.append(("ref", "kvhello (repeat run), moved to 0 at W = %s" % f_int(ref_off)))
    if ksc:
        s1.append(("amd", {o: x["diff_pct"] for o, x in ksc.items()}, {o: 1.96 * x["se_pct"] for o, x in ksc.items()}))
        n1.insert(0, ("amd", "kvmini: %+.2f to %+.2f %%" % (min(x["diff_pct"] for x in ksc.values()), max(x["diff_pct"] for x in ksc.values()))))
    s2, n2 = [], []
    if wsc:
        s2.append(("amd", {o: x["diff_pct"] for o, x in wsc.items()}, {o: 1.96 * x["se_pct"] for o, x in wsc.items()}))
        n2.append(("amd", "reverse row order: %+.2f to %+.2f %%" % (min(x["diff_pct"] for x in wsc.values()), max(x["diff_pct"] for x in wsc.values()))))
    marks = D.get("kmini_marks") or []
    panels = [{"title": ["kvmini, final build: W alone is moved", where], "series": s1, "notes": n1, "marks": marks},
              {"title": ["kvmini.wrev: the softmax step writes W in the reverse row order", where], "series": s2, "notes": n2, "marks": marks}]
    return chart_scans(panels, width, lo=-3.5, hi=4.0, limit=None, plot_h=120.0, zero_label="0",
                       aria="The short program kvmini on the AMD CPU: visit time for each of 32 offsets of the array W against the visit time with W at the reference "
                            "offset, in percent, for the final build with the scan of the long program kvhello as a comparison, and for the build that writes W in the "
                            "reverse row order")


def table_klab(D):
    """Part 2: the programs of the second set of kvmini runs with W at the two default offsets, in file order."""
    fin = (D.get("km") or {}).get("final")
    if not fin:
        return "<p>%s</p>" % NO_READOUT
    words = dict(LAB_WORDS)
    groups, order = {}, []
    for x in fin["file"]["sections"]:
        if x["kind"] == "pair":
            if x["program"] not in groups:
                order.append(x["program"])
            groups.setdefault(x["program"], []).append(x)
    rows = []
    for prog in order:
        ss = groups[prog]
        rows.append([code(prog) + '<span class="sub">%s</span>' % esc("the final build" if prog == "kvmini" else words.get(prog, "")), code(fin["file"]["bins"].get(prog, "?")), str(len(ss)),
                     ", ".join("%+.2f %%" % x["diff_pct"] for x in ss), ", ".join("±%.2f" % x["se_pct"] for x in ss),
                     "%s and %s" % (f_num(sum(x["slow"]["row"] for x in ss) / len(ss)), f_num(sum(x["fast"]["row"] for x in ss) / len(ss))),
                     "%s and %s" % (f_num(sum(x["slow"]["smv"] for x in ss) / len(ss)), f_num(sum(x["fast"]["smv"] for x in ss) / len(ss)))])
    return table(["Program", "Binary", "Runs", "Difference of the visit, each run", "Standard error, %", "Row loop, ns: mean of the runs, W at line 1 and line 2",
                  "Softmax step with the V sums, ns: mean of the runs"], rows, num_from=2)


def cpu_half(c):
    """The CPU half of a socket of the AMD machine: A = the first 48 CPUs of the socket (0-47, 96-143), B = the last 48."""
    return "A" if (c % 96) < 48 else "B"


def read_pt(path):
    """One output file of kvmini4 or of one of its lab copies, by its sections ("== title"). A section holds a pair of
    two places of the softmax array W (two lines "W at offset ..."), their difference with its standard error, one line
    for each thread in the lab copies that print them, the count and the throughput of the reading threads (called
    stream threads in the files), or a step of the memory read test membw. Returns {"file", "path", "head": [lines
    before the first section], "sections": [{"title", "kind": pt (thread lines) / pair (no thread lines) / membw /
    plain, "lab_n", "qrows", "prefetch", "w": [{"off", "row", "smv", "visit"} for the moved place and for the reference
    place], "diff_ns", "diff_pct", "se_pct", "rounds", "threads", "stream_n", "stream_total", "stream_per", "cpus",
    "total", "per"}]}."""
    secs, cur, head = [], None, []
    for line in open(path, errors="replace"):
        line = line.rstrip("\n")
        if line.startswith("== "):
            cur = {"title": line[3:].strip(), "threads": [], "cpus": [], "total": None, "per": None, "diff_ns": None, "diff_pct": None, "se_pct": None, "rounds": None,
                   "lab_n": None, "qrows": 16, "prefetch": None, "w": [], "stream_n": 0, "stream_total": None, "stream_per": None}
            m = re.search(r"(\d+) stream threads?", cur["title"])
            if m:
                cur["stream_n"] = int(m.group(1))
            secs.append(cur)
            continue
        if cur is None:
            head.append(line)
            continue
        m = re.match(r"kvmini4: (?:(\d+) query rows, )?(\d+) threads?, .*?prefetch request (\d+) rows ahead", line)
        if m:
            cur["qrows"], cur["lab_n"], cur["prefetch"] = int(m.group(1) or 16), int(m.group(2)), int(m.group(3))
            continue
        m = re.match(r"W at offset\s+(\d+) \([^)]*\)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)", line)
        if m:
            cur["w"].append({"off": int(m.group(1)), "row": float(m.group(2)), "smv": float(m.group(3)), "visit": float(m.group(4))})
            continue
        m = re.match(r"T\s+(\d+) cpu\s+(\d+) slice\s+(\d+) :\s+([\d.]+)\s+([\d.]+) :\s+([\d.]+)\s+([\d.]+) :\s+([+-]?[\d.]+) ns\s+([+-]?[\d.]+) %", line)
        if m:
            cur["threads"].append({"t": int(m.group(1)), "cpu": int(m.group(2)), "slice": int(m.group(3)), "row_s": float(m.group(4)), "smv_s": float(m.group(5)),
                                   "row_f": float(m.group(6)), "smv_f": float(m.group(7)), "ns": float(m.group(8)), "pct": float(m.group(9))})
            continue
        m = re.match(r"difference of the visit time:\s+([+-]?[\d.]+) ns = ([+-]?[\d.]+) %(?: \(standard error ([\d.]+) %, (\d+) rounds\))?", line)
        if m:
            cur["diff_ns"], cur["diff_pct"] = float(m.group(1)), float(m.group(2))
            cur["se_pct"], cur["rounds"] = (float(m.group(3)), int(m.group(4))) if m.group(3) else (None, None)
            continue
        m = re.match(r"stream threads: (\d+)", line)
        if m:
            cur["stream_n"] = int(m.group(1))
            continue
        m = re.match(r"stream load on [^:]*: total ([\d.]+) GB/s for (\d+) threads", line)
        if m:
            cur["stream_total"], cur["stream_n"] = float(m.group(1)), int(m.group(2))
            continue
        m = re.match(r"stream load per thread ([\d.]+) GB/s", line)
        if m:
            cur["stream_per"] = float(m.group(1))
            continue
        m = re.match(r"cpu (\d+) node (\d+) ([\d.]+)\s*$", line)
        if m:
            cur["cpus"].append((int(m.group(1)), int(m.group(2)), float(m.group(3))))
            continue
        m = re.match(r"total ([\d.]+) GB/s for (\d+) threads(?:, ([\d.]+) GB/s per thread)?", line)
        if m:
            cur["total"] = float(m.group(1))
            cur["per"] = float(m.group(3)) if m.group(3) else float(m.group(1)) / int(m.group(2))
            cur["membw_n"] = int(m.group(2))
    for s in secs:
        s["kind"] = "pt" if s["threads"] else ("membw" if s["total"] is not None else ("pair" if len(s["w"]) == 2 and s["diff_pct"] is not None else "plain"))
    return {"file": show_path(path), "path": path, "head": head, "sections": secs}


def table_pt(D):
    """Part 2: every section of the lab runs of kvmini4 that print one value for each thread: the difference of all
    threads, and the mean of the threads of each CPU half."""
    rows = []
    for f in D.get("pt") or []:
        for s in f["sections"]:
            if s["kind"] != "pt":
                continue
            cells = [esc(f["file"].split("/")[-1]), esc(s["title"]), str(len(s["threads"])), ("%+.2f %%" % s["diff_pct"]) if s["diff_pct"] is not None else ""]
            for h in "AB":
                hv = half_of(s, h)
                v = [t["pct"] for t in hv]
                cells.append(("%d: %+.2f %% (%+.2f to %+.2f)" % (len(v), half_pct(hv), min(v), max(v))) if v else "none")
            rows.append(cells)
    if not rows:
        return "<p>%s</p>" % NO_READOUT
    return table(["File", "Section", "Threads", "Visit difference, all threads", "First CPU half: threads, difference of the half (lowest to highest thread)",
                  "Second CPU half: threads, difference of the half (lowest to highest thread)"], rows, num_from=2)


def table_membw(D):
    """Part 2: the sections of the memory read test membw: the throughput of one thread, as the mean of each CPU half."""
    rows = []
    for f in D.get("pt") or []:
        for s in f["sections"]:
            if s["kind"] != "membw":
                continue
            cells = [esc(f["file"].split("/")[-1]), esc(s["title"]), str(len(s["cpus"]))]
            for h in "AB":
                v = [g for c, _, g in s["cpus"] if cpu_half(c) == h]
                cells.append(("%d: %.2f" % (len(v), sum(v) / len(v))) if v else "none")
            cells.append(("%.1f" % s["total"]) if s["total"] is not None else "")
            rows.append(cells)
    if not rows:
        return "<p>%s</p>" % NO_READOUT
    return table(["File", "Section", "Threads", "First CPU half: threads, GB/s for each thread (mean)", "Second CPU half: threads, GB/s for each thread (mean)",
                  "All threads, GB/s"], rows, num_from=2)


def md_numbered(md, phrase):
    """The numbered list that follows the line with the phrase in a markdown text: the item texts, word for word."""
    lines = md.split("\n")
    i = next((k for k, l in enumerate(lines) if phrase in l), None)
    if i is None:
        return []
    k = i + 1
    while k < len(lines) and not re.match(r"\d+\. ", lines[k]):
        if k - i > 6:
            return []
        k += 1
    out = []
    while k < len(lines):
        l = lines[k]
        if re.match(r"\d+\. ", l):
            out.append(re.sub(r"^\d+\. ", "", l).strip())
        elif l.startswith("   ") and out:
            out[-1] += " " + l.strip()
        elif not l.strip():
            if not (k + 1 < len(lines) and re.match(r"\d+\. ", lines[k + 1])):
                break
        else:
            break
        k += 1
    return out


def half_pct(threads):
    """Visit difference of a group of threads in percent, in the way of the read-out script kvmini4_pt_read.py: the
    mean difference in ns divided by the mean visit time with W at the reference place."""
    if not threads:
        return None
    fast = sum(t["row_f"] + t["smv_f"] for t in threads) / len(threads)
    return 100.0 * (sum(t["ns"] for t in threads) / len(threads)) / fast


def half_of(s, h):
    """The threads of a section on one CPU half (A = the first 48 CPUs of a socket, B = the last 48)."""
    return [t for t in s["threads"] if cpu_half(t["cpu"]) == h]


def pt_sec(f, title):
    """The section of a parsed output file with exactly this title."""
    return next((s for s in (f or {}).get("sections", []) if s["title"] == title), None)


def cpu_ranges(cpus):
    """A CPU list in the form of the command line: 98-99,106-107."""
    out, cpus, i = [], sorted(cpus), 0
    while i < len(cpus):
        j = i
        while j + 1 < len(cpus) and cpus[j + 1] == cpus[j] + 1:
            j += 1
        out.append("%d-%d" % (cpus[i], cpus[j]) if j > i else str(cpus[i]))
        i = j + 1
    return ",".join(out)


def f_sns(v, d=1):
    """A signed time in ns with thousands separators."""
    return ("+" if v >= 0 else "-") + f_num(abs(v), d)


def table_ld(D, key):
    """Part 2: every step of one output file of the single program (lab threads and reading threads in one program)."""
    f = (D.get("ld") or {}).get(key)
    if not f:
        return "<p>%s</p>" % NO_READOUT
    rows = []
    for s in f["sections"]:
        if s["kind"] not in ("pt", "pair"):
            continue
        w = s["w"]
        tp = [t["pct"] for t in s["threads"]]
        halves = []
        for h, name in (("A", "first half"), ("B", "second half")):
            v = half_of(s, h)
            if v:
                halves.append("%s %+.2f %% (%d threads)" % (name, half_pct(v), len(v)))
        rows.append([esc(s["title"]), str(s["lab_n"] if s["lab_n"] is not None else ""), str(s["stream_n"]),
                     ("%s against %s" % (f_int(w[0]["off"]), f_int(w[1]["off"]))) if len(w) == 2 else "",
                     ("%s (row loop %s)" % (f_num(w[1]["visit"]), f_num(w[1]["row"]))) if len(w) == 2 else "",
                     f_sns(s["diff_ns"]) if s["diff_ns"] is not None else "", ("%+.2f %%" % s["diff_pct"]) if s["diff_pct"] is not None else "",
                     ("%.2f %%" % s["se_pct"]) if s["se_pct"] is not None else "", ("%+.1f to %+.1f %%" % (min(tp), max(tp))) if tp else "", ", ".join(halves)])
    return table(["Step (its title in the output file)", "Lab threads", "Reading threads", "Places of W: moved against reference",
                  "Visit with W at the reference place, ns", "Visit difference, ns", "Visit difference", "Standard error", "Lowest and highest thread",
                  "By CPU half: difference (threads)"], rows)


def il_steps(f):
    """Steps of the matched-load test on the Intel CPU with their load factor: the visit with W at the reference place
    divided by the visit of the steps without reading threads that have the same query rows and lab threads (their mean
    when there are several)."""
    secs = [s for s in (f or {}).get("sections", []) if s["kind"] in ("pt", "pair")]
    refs = {}
    for s in secs:
        if not s["stream_n"]:
            refs.setdefault((s["qrows"], s["lab_n"]), []).append(s["w"][1]["visit"])
    out = []
    for s in secs:
        r = refs.get((s["qrows"], s["lab_n"]))
        out.append((s, (s["w"][1]["visit"] / (sum(r) / len(r))) if (s["stream_n"] and r) else None))
    return out


def table_il(D):
    """Part 2: every step of the matched-load test on the Intel CPU."""
    f = (D.get("ld") or {}).get("i5")
    if not f:
        return "<p>%s</p>" % NO_READOUT
    rows = []
    for s, fac in il_steps(f):
        w = s["w"]
        rows.append([esc(s["title"]), str(s["qrows"]), str(s["lab_n"]), str(s["stream_n"]), "%s against %s" % (f_int(w[0]["off"]), f_int(w[1]["off"])), f_num(w[1]["visit"]),
                     ("%.3f" % fac) if fac else "reference", "%+.2f %% (%.2f %%)" % (s["diff_pct"], s["se_pct"]),
                     ("%.2f (%s in all)" % (s["stream_per"], f_num(s["stream_total"]))) if s["stream_per"] is not None else "-"])
    for s in f["sections"]:
        if s["kind"] == "membw":
            rows.append([esc(s["title"]), "-", "-", str(s.get("membw_n", "")), "-", "-", "-", "-", "%.2f (%s in all)" % (s["per"], f_num(s["total"]))])
    return table(["Step (its title in the output file)", "Query rows", "Lab threads", "Reading threads", "Places of W: moved against reference",
                  "Visit with W at the reference place, ns", "Load factor (visit under the load / visit without it)", "Pair difference (standard error)",
                  "GB/s for each reading thread"], rows)


def read_mb1128(text):
    """Memory read test of 2026-11-28 (one file for each machine): its steps as {"label", "kind": one / alone / both /
    cross, "total", "n", "A", "B"} (GB/s; A and B are the two CPU halves of the step)."""
    out = []
    for line in (text or "").split("\n"):
        m = re.match(r"(socket \d, (?:one core|half [AB] alone)): total ([\d.]+) GB/s for (\d+) threads", line)
        if m:
            out.append({"label": m.group(1), "kind": "alone" if "alone" in m.group(1) else "one", "total": float(m.group(2)), "n": int(m.group(3)), "A": None, "B": None})
            continue
        m = re.match(r"(socket \d, both halves|socket 0 half A and socket 1 half A): half A ([\d.]+) GB/s \((\d+) threads\), half B ([\d.]+) GB/s \((\d+) threads\), together ([\d.]+) GB/s", line)
        if m:
            out.append({"label": m.group(1), "kind": "both" if "both" in m.group(1) else "cross", "total": float(m.group(6)), "n": int(m.group(3)) + int(m.group(5)),
                        "A": float(m.group(2)), "B": float(m.group(4))})
    return out


def table_mb1128(D):
    """Part 2: the memory read test of 2026-11-28 on the two AMD machines, step by step."""
    mb = D.get("mb1128") or {}
    labels = []
    for m in ("andoria-07", "andoria-11"):
        for e in mb.get(m) or []:
            if e["label"] not in labels:
                labels.append(e["label"])
    if not labels:
        return "<p>%s</p>" % NO_READOUT
    rows = []
    for lab in labels:
        cells = [esc(lab)]
        for m in ("andoria-07", "andoria-11"):
            e = next((x for x in mb.get(m) or [] if x["label"] == lab), None)
            cells += ([str(e["n"]), "%.1f" % e["total"], ("%.1f and %.1f" % (e["A"], e["B"])) if e["A"] is not None else "-"] if e else ["-", "-", "-"])
        rows.append(cells)
    return table(["Step of the memory read test", "andoria-07: threads", "andoria-07: GB/s in all", "andoria-07: the two halves of the step, GB/s",
                  "andoria-11: threads", "andoria-11: GB/s in all", "andoria-11: the two halves of the step, GB/s"], rows)


LINE_ROWS = (("Requests of the hardware prefetcher that went to memory, all classes", "l2_pf_miss_l2_l3.all"), ("Of these: class L2 burst", "l2_pf_miss_l2_l3.l2_burst"),
             ("Of these: class L2 stream", "l2_pf_miss_l2_l3.l2_stream"), ("Of these: class L1 stream", "l2_pf_miss_l2_l3.l1_stream"),
             ("Demand fills from memory", "ls_dmnd_fills_from_sys.dram_io_near"))


def table_lines(D):
    """Part 2: lines from memory for each 1,000 stores, with and without the reading threads, slow and fast place."""
    pf = D.get("pf") or {}
    a, n = pf.get("p7a"), pf.get("p7n")
    if not (a and n):
        return "<p>%s</p>" % NO_READOUT
    rows, tot = [], {}
    for label, ev in LINE_ROWS:
        cells = [esc(label) + '<span class="sub">%s</span>' % code(ev)]
        for tag, c in (("a", a), ("n", n)):
            fast, slow, _ = c["pair"](ev)
            cells += ["%.1f" % slow, "%.1f" % fast]
            if ev in ("l2_pf_miss_l2_l3.all", "ls_dmnd_fills_from_sys.dram_io_near"):
                tot.setdefault(tag, {})[ev] = (slow, fast)
        rows.append(cells)
    sums, shares = ["Sum: requests of the hardware prefetcher to memory and demand fills from memory"], ["Share of this sum that a demand read fetched"]
    for tag in ("a", "n"):
        p, d = tot[tag]["l2_pf_miss_l2_l3.all"], tot[tag]["ls_dmnd_fills_from_sys.dram_io_near"]
        for i in (0, 1):
            sums.append("%.1f" % (p[i] + d[i]))
            shares.append("%.0f %%" % (100.0 * d[i] / (p[i] + d[i])))
    rows += [sums, shares]
    sw, fw = f_int(int(a["slow"])), f_int(int(a["fast"]))
    return table(["Lines from memory for each 1,000 stores", "With the reading threads: W at %s (slow)" % sw, "W at %s (fast)" % fw,
                  "Without the reading threads: W at %s (slow)" % sw, "W at %s (fast)" % fw], rows)


def md_part(md, head_rx, stop_rx=r"^#{2,3} "):
    """The lines of a markdown text under the heading that matches head_rx, up to the next heading: a list of blocks
    ("p" or "li", text). The text of a block is kept word for word, with its line breaks taken out."""
    lines = (md or "").split("\n")
    i = next((k for k, l in enumerate(lines) if re.search(head_rx, l)), None)
    if i is None:
        return []
    out, cur = [], None
    for l in lines[i + 1:]:
        if re.search(stop_rx, l):
            break
        if not l.strip():
            cur = None
            continue
        m = re.match(r"^(\s*)- (.*)", l)
        if m:
            cur = ["li2" if len(m.group(1)) >= 2 else "li", m.group(2).strip()]
            out.append(cur)
        elif cur is not None and (l.startswith(" ") or cur[0] == "p"):
            cur[1] += " " + l.strip()
        else:
            cur = ["p", l.strip()]
            out.append(cur)
    return [(k, t) for k, t in out]


def l3_steps(D, k):
    """The steps of one read-out of the lab copy whose stream threads can write (tool hello/load3_read.py)."""
    return ((D.get("l3") or {}).get(k) or {}).get("steps", [])


def l3_ref_note(D, k):
    """The reference visits and the rates of one stream thread alone, as the read-out file gives them."""
    f = (D.get("l3") or {}).get(k) or {}
    ref = ", ".join("%s lab threads %s ns" % (n, f_num(v)) for n, v in sorted((f.get("reference_visit_ns") or {}).items(), key=lambda x: int(x[0])))
    solo = ", ".join("%s %.2f GB/s" % (m, v) for m, v in sorted((f.get("solo_rate_gbs") or {}).items()))
    return "Reference visit without stream threads: %s. Rate of one stream thread alone: %s." % (ref or "none in the file", solo or "none in the file")


def table_l3(D, k, times=False):
    """Part 2: every step of one read-out of the lab copy with stream threads. M1 = visit with W at the reference place
    under the load divided by the visit without stream threads. M2 = rate of a stream thread divided by the rate of one
    stream thread alone in that mode."""
    steps = l3_steps(D, k)
    if not steps:
        return "<p>%s</p>" % NO_READOUT
    rows = []
    for s in steps:
        thr = [x[1] for x in s.get("thr") or []]
        swapped = s["f_off"] != 1088 and s["s_off"] == 1088
        v10 = s.get("visit_1088") or (s["s_visit"] if swapped else s["f_visit"])
        ref = ((D["l3"].get(k) or {}).get("reference_visit_ns") or {}).get(str(s["lab"]))
        m1 = (v10 / ref) if (swapped and s.get("M1") and ref) else s.get("M1")
        row = [esc(s["label"]) + ('<span class="sub">problem: %s</span>' % esc(str(s["problem"])) if s.get("problem") else ""), str(s["lab"]),
               ("%d, %s" % (s["str"], s["mode"])) if s.get("str") else "none", "%s against %s" % (f_int(s["s_off"]), f_int(s["f_off"])), f_num(v10),
               "%+.2f %% (%.2f %%)" % (s["d_pct"], s["se"]), ("%+.2f to %+.2f %%" % (min(thr), max(thr))) if thr else "-",
               ("%.2f" % m1) if m1 else "-",
               ("%.2f (%.2f to %.2f)" % (s["rate"], s["rate_lo"], s["rate_hi"])) if s.get("str") and s.get("rate") else "-",
               ("%.2f" % s["M2"]) if s.get("M2") else "-"]
        if times:
            row += ["%s and %s" % (f_num(s["s_row"]), f_num(s["f_row"])), "%s and %s" % (f_num(s["s_soft"]), f_num(s["f_soft"]))]
        rows.append(row)
    head = ["Step (its label in the read-out)", "Lab threads", "Stream threads, mode", "Places of W: first side against second side", "Visit of the side with W at 1,088, ns",
            "Pair value (standard error)", "Lowest and highest lab thread", "M1", "GB/s of a stream thread (lowest to highest)", "M2"]
    if times:
        head += ["Row loop, ns: W moved and W at the reference place", "Softmax step with the V sums, ns: W moved and W at the reference place"]
    return table(head, rows)


def table_thr(D, k, label):
    """Part 2: the pair value of every lab thread of one step."""
    s = next((x for x in l3_steps(D, k) if x["label"] == label), None)
    if not s or not s.get("thr"):
        return "<p>%s</p>" % NO_READOUT
    return table(["CPU of the lab thread"] + [str(c) for c, _ in s["thr"]], [["Pair value, %"] + ["%+.2f" % v for _, v in s["thr"]]])


SCAN_NAMES = {"amd_R": "AMD CPU, read load (run 12, state R)", "amd_C": "AMD CPU, copy load (run 12, state C)", "amd_0": "AMD CPU without stream threads (first program)",
              "tron": "tron's own scan", "intel_C": "Intel CPU, copy load (run 7, part J)", "intel_N": "Intel CPU, non-temporal stores (run 6, part E)"}


def table_scan34(D):
    """Part 2: the scans of the softmax array W over its offsets, side by side."""
    SC = D.get("scan") or {}
    ext = (D.get("scan_compare") or {}).get("scans") or {}
    get = lambda d, o: (d or {}).get(o, (d or {}).get(str(o)))
    offs = sorted({int(o) for n in ("amd_R", "amd_C", "intel_C", "intel_N") for o in (SC.get(n) or {})})
    if not offs:
        return "<p>%s</p>" % NO_READOUT
    cell = lambda n, o: ("%+.2f (%.2f)" % (get(SC.get(n), o)["d_pct"], get(SC.get(n), o)["se"])) if get(SC.get(n), o) else "-"
    base = lambda o: ("%+.2f (%.2f)" % tuple(get(ext.get("amd_0"), o)[:2])) if get(ext.get("amd_0"), o) else "-"
    tron = lambda o: f_num(get(ext.get("tron"), o)[0]) if get(ext.get("tron"), o) else "-"
    rows = [[f_int(o), cell("amd_R", o), cell("amd_C", o), base(o), tron(o), cell("intel_C", o), cell("intel_N", o)] for o in offs]
    return table(["Offset of W, bytes", "AMD CPU, reading threads (run 12, state R): pair value in % (standard error)",
                  "AMD CPU, copy threads (run 12, state C): pair value in % (standard error)",
                  "AMD CPU without stream threads (first program, 24 lab threads): pair value in % (standard error)", "tron's own scan: loop ticks of the row loop",
                  "Intel CPU, 72 copy threads (run 7, part J): pair value in % (standard error)",
                  "Intel CPU, 72 threads that write with non-temporal stores (run 6, part E): pair value in % (standard error)"], rows)


def table_cor(D):
    """Part 2: the correlations of the scans (file scan-compare.json)."""
    c = (D.get("scan_compare") or {}).get("correlations") or {}
    if not c:
        return "<p>%s</p>" % NO_READOUT
    rows = []
    for key, v in sorted(c.items()):
        a, b = key.split("~")
        rows.append([esc(SCAN_NAMES.get(a, a)), esc(SCAN_NAMES.get(b, b)), "%.3f" % v["pearson"], "%.3f" % v["rank"], str(v["n"])])
    return table(["Scan", "Scan", "Pearson correlation", "Rank correlation", "Shared offsets"], rows, num_from=2)


def table_like(D):
    """Part 2: the load states of the two machines side by side for each stream mode (defined after the results were
    seen). Pair values are those of W at 64 against 1,088 unless the cell says otherwise."""
    many = lambda k, rx: [s for s in l3_steps(D, k) if re.search(rx, s["label"])]
    f = (D.get("l3") or {}).get("a11") or {}
    ref8 = (f.get("reference_visit_ns") or {}).get("8")

    def rng(v, fmt="%.2f"):
        v = [x for x in v if x is not None]
        if not v:
            return "-"
        lo, hi = fmt % min(v), fmt % max(v)
        return lo if lo == hi else "%s to %s" % (lo, hi)

    def m1(ss):
        v = [s.get("M1") for s in ss]
        if any(x is not None for x in v):
            return rng(v)
        if ss and ref8:
            return "%.2f (est.: the read-out has no reference for %d lab threads, so the visit of 8 lab threads without stream threads is used)" % (
                ss[0]["f_visit"] / ref8, ss[0]["lab"])
        return "-"

    def pairs(ss):
        by = {}
        for s in ss:
            by.setdefault(s["s_off"], []).append(s["d_pct"])
        if set(by) == {64}:
            return rng(by[64], "%+.2f") + " %"
        return ", ".join("W at %s: %s %%" % (f_int(o), rng(v, "%+.2f")) for o, v in sorted(by.items(), key=lambda x: -x[0]))

    PF = r", prefetch request 8 rows ahead"
    spec = [("reading threads (read)", "6 loaded cache groups", many("a11", r"^load3 read, 6 groups: 12 lab threads, 24 stream threads(, repeat)?$|^load2 \(reference program\), 6 groups"),
             many("i6", r"^B: 12 lab threads, 72 stream threads .*mode read$")),
            ("ordinary stores (fill)", "3 loaded cache groups", many("a11", r"^load3 fill, 3 groups"),
             many("i6", r"^B: 12 lab threads, 72 stream threads .*mode fill$") + many("i7", r"^G: fill 72, W 64 against 1088")),
            ("copy by memcpy (AMD: non-temporal stores; Intel: rep movsb)", "4 loaded cache groups", many("a11", r"^load3 copy, 4 groups"), many("i7", r"^(F: copy 72|J: scan copy 72), W 64 against 1088")),
            ("non-temporal stores (nt)", "6 loaded cache groups", many("a11", r"^load3 nt, 6 groups"),
             many("i6", r"^B: 12 lab threads, 72 stream threads .*mode nt$") + many("i6", r"^C: heaviest state, W 64 against 1088")),
            ("copy by memcpy, with the prefetch request (M1 against the visit without stream threads and without the request)", "4 loaded cache groups", many("a13", r"^C: copy 4 groups, W (2560|64) against 1088" + PF),
             many("i8", r"^K: copy 72, W (2560|64) against 1088" + PF))]
    rows = []
    for mode, a_state, a, i in spec:
        cnt = lambda ss: ("%d lab + %d stream" % (ss[0]["lab"], ss[0]["str"])) if ss else "-"
        rows.append([esc(mode), "%s, %s" % (a_state, cnt(a)), m1(a), rng([s.get("M2") for s in a]), pairs(a) if a else "-",
                     cnt(i), m1(i), rng([s.get("M2") for s in i]), pairs(i) if i else "-"])
    return table(["Stream mode", "AMD state", "AMD M1", "AMD M2", "AMD pair value", "Intel state", "Intel M1", "Intel M2", "Intel pair value"], rows)


LOOKS7 = (("andoria-07", "before the kinds of stream load (run 11)", "look_run11"), ("andoria-07", "before the scans under load (run 12)", "look_run12"),
          ("andoria-07", "before the counter block perf8", "look_perf8"), ("andoria-07", "before the control run (run 13)", "look_run13"),
          ("andoria-07", "after the control run (run 13)", "look_after_run13"), ("delphi-3b35", "before the first heavy-load test (run 6)", "cpus_check_m6"),
          ("delphi-3b35", "before the second heavy-load test (run 7)", "cpus_check_m7"), ("delphi-3b35", "before the control run (run 8)", "cpus_check_m8"),
          ("delphi-3b35", "after the control run (run 8)", "look_after_m8"))


def looks_all():
    """The looks of updates 7 and 7b, then those of updates 7c and 7d."""
    return LOOKS7 + tuple(load_text("part2_7cd").LOOKS_NEW)


def table_looks7(I):
    """Part 2, section 8: the looks at the two machines before and after the runs of updates 7 to 7d, read from the
    look files and the check files."""
    rows = []
    for machine, what, key in looks_all():
        t = I.text(key)
        if not t:
            rows.append([machine, esc(what), code(I.name(key)), NO_READOUT, "", ""])
            continue
        g = lambda rx: (re.search(rx, t) or [None, None])[1]
        la = g(r"load average:? ([\d.]+)")
        facts = []
        v = g(r"busy processes of other accounts \(not root\): (\d+)")
        if v is not None:
            facts.append("busy processes of other accounts: %s" % v)
        v = g(r"kvhello and perf processes of ours: (\d+)")
        if v is not None:
            facts.append("processes of ours: %s" % v)
        v = g(r"programs of other accounts on the set: ([\d.]+) CPUs")
        if v is not None:
            facts.append("programs of other accounts on our CPU set: %s CPUs" % v)
        v = g(r"verdict: ([A-Z ]+)")
        if v is not None:
            facts.append("check verdict: %s" % v.strip())
        sizes = re.findall(r"^/dev/hugepages/\S+ (\d+) bcraig", t, re.M)
        pages = []
        if sizes:
            pages.append("%d files of bcraig, %s bytes each" % (len(sizes), " and ".join(sorted({f_int(int(x)) for x in sizes}))))
        m = re.search(r"HugePages_Total:\s+(\d+)\s+HugePages_Free:\s+(\d+)", t)
        if m:
            pages.append("%s of %s pages of 1 GiB free" % (m.group(2), m.group(1)))
        m = re.search(r"free 1 GiB pages: node 0 (\d+), node 1 (\d+)", t)
        if m:
            pages.append("free pages of 1 GiB: %s and %s" % (m.group(1), m.group(2)))
        rows.append([machine, esc(what), code(I.name(key)), la or "not in the file", esc(". ".join(facts)) or "-", esc(". ".join(pages)) or "-"])
    return table(["Machine", "Look", "File", "Load average (1 minute)", "Processes", "Huge pages"], rows, num_from=99)


def row_part(rows, title, start=None, end=None):
    """The text of the state row of the record whose title holds this phrase, from the first match of start (or from
    its begin) up to the first later match of end (or to its end): word for word, or None when the row or start is not
    found."""
    d = next((x for _, t, x in rows if title in t), None)
    if d is None:
        return None
    a = 0
    if start:
        m = re.search(start, d)
        if not m:
            return None
        a = m.start()
    b = len(d)
    if end:
        m = re.search(end, d[a + 1:])
        if m:
            b = a + 1 + m.start()
    return d[a:b].strip()


def table_km_file(k):
    """Part 2: every section of one output file of a short program (kvmini, kvmini4)."""
    if not k:
        return "<p>%s</p>" % NO_READOUT
    rows = []
    for x in k["sections"]:
        if x["kind"] == "broken":
            rows.append([esc(x["title"]), "", "", "", "lines missing", "", "", ""])
            continue
        rows.append([esc(x["title"]), str(x["threads"] or ""), "%s and %s" % (f_int(x["slow"]["w"]), f_int(x["fast"]["w"])), str(x["prefetch"] or 0), "%+.2f %%" % x["diff_pct"],
                     "±%.2f" % x["se_pct"], "%s and %s" % (f_num(x["slow"]["row"]), f_num(x["fast"]["row"])), "%s and %s" % (f_num(x["slow"]["smv"]), f_num(x["fast"]["smv"]))])
    return table(["Section of %s" % k["file"], "Threads", "Offset of W, line 1 and line 2", "Prefetch request, rows ahead", "Difference of the visit", "Standard error, %",
                  "Row loop, ns, line 1 and line 2", "Softmax step with the V sums, ns"], rows, num_from=1)


def table_kcap(D, short="kc_a"):
    """Part 2: every access class of a capture on tron, window that counts operations, the runs of a side pooled."""
    kc = D.get(short)
    if not kc:
        return "<p>%s</p>" % NO_READOUT
    rows = []
    for c, words in KCAP_CLASSES:
        v = kc["cls"].get(c)
        if not v or not v["slow"]["n"] or not v["fast"]["n"]:
            continue
        a, f = v["slow"], v["fast"]
        store = c in ("s", "ss", "fill")
        rows.append([esc(words) + ('<span class="sub">counts for the rule: small array</span>' if c in KCAP_SMALL else ""), "%s and %s" % (f_int(a["n"]), f_int(f["n"])),
                     "%.4f %% and %.4f %%" % (100.0 * a["l1tlb"] / a["n"], 100.0 * f["l1tlb"] / f["n"]), "%s and %s" % (f_int(a["l1tlb"]), f_int(f["l1tlb"])),
                     "%s and %s" % (f_int(a["l2tlb"]), f_int(f["l2tlb"])), "%.4f and %.4f" % (a.get("tlblat", 0) / a["n"], f.get("tlblat", 0) / f["n"]),
                     "%.2f %% and %.2f %%" % (100.0 * a["miss"] / a["n"], 100.0 * f["miss"] / f["n"]),
                     "not given for stores" if store else "%.2f and %.2f" % (a["lat"] / a["n"], f["lat"] / f["n"])])
    return table(["Accesses", "Sampled accesses, slow and fast", "Missed the first-level TLB, share", "Missed the first-level TLB, count", "Also missed the second-level TLB, count",
                  "TLB refill, cycles for each access", "Missed the first-level cache", "Cache-miss wait, cycles for each access"], rows)


def table_kcap_counters(D, short="kc_a"):
    """Part 2: the counters of a capture on tron, events for each million bf16 operations, one value for each run and engine."""
    kc = D.get(short)
    if not kc or not kc["counters"]:
        return "<p>%s</p>" % NO_READOUT
    rows = []
    for ev, c in kc["counters"].items():
        counted = ("%.0f %%" % min(c["counted"])) if c.get("counted") else "?"
        rows.append([code(ev) + ('<span class="sub">TLB counter of the rule</span>' if "tlb" in ev else ""), " ".join("%.4g" % x for x in c["slow"]),
                     " ".join("%.4g" % x for x in c["fast"]), "%.3f" % c["ratio"], "yes" if c["sep"] else "no", counted + (" (est.)" if c.get("counted") and min(c["counted"]) < 100 else "")])
    return table(["Event", "Slow side: one value for each run and engine", "Fast side", "Mean slow divided by mean fast", "Values of the two sides do not overlap",
                  "Share of the window in which the counter ran"], rows, num_from=3)


def table_arrays(D, key="arrays"):
    """Part 2: a sample chain sorted by small array: sampled loads and stores of every array, each capture."""
    arr = D.get(key)
    if not arr:
        return "<p>%s</p>" % NO_READOUT
    names = []
    for v in arr.values():
        for n in v:
            if n not in names:
                names.append(n)
    rows = []
    for n in names:
        for lab, v in arr.items():
            a = v.get(n)
            if not a:
                continue
            rows.append([esc(n), esc(lab), f_int(a["ld"]), ("%.2f %%" % (100.0 * a["ld_miss"] / a["ld"])) if a["ld"] else "-", f_int(a["st"]),
                         ("%.2f %%" % (100.0 * a["st_miss"] / a["st"])) if a["st"] else "-"])
    return table(["Array", "Capture", "Sampled loads", "Loads that missed the first-level cache", "Sampled stores", "Stores that missed the first-level cache"], rows, num_from=2)


def table_kvmini(D, I):
    """Part 2: every section of every kvmini output file, and the files that do not exist yet."""
    KM = D.get("kvmini") or {"amd": [], "intel": []}
    rows = []
    for machine in ("amd", "intel"):
        for k in KM[machine]:
            head = code(k["file"]) + '<span class="sub">%s (binary %s), %s</span><span class="sub">start %s, load average %s</span>' % (
                esc(k["build"]), esc(k["sha"] or "?"), CPU[machine], esc((k["start"] or "?").replace("T", " ").replace("Z", " UTC")), esc(" ".join(k.get("loadavg3") or []) or "?"))
            if len(k.get("bins") or {}) > 1:
                head += '<span class="sub">programs: %s</span>' % esc(", ".join("%s %s" % (n, h) for n, h in k["bins"].items()))
            for n, x in enumerate(k["sections"]):
                first = head if n == 0 else ""
                a, f = x["slow"], x["fast"]
                if x["kind"] == "broken":
                    rows.append([first, esc(x["title"])] + ["lines missing"] + [""] * 8)
                    continue
                title = esc(x["title"]) + ('<span class="sub">%s</span>' % esc("; ".join(x["notes"])) if x["notes"] else "")
                rows.append([first, title, str(x["threads"]) if x["threads"] is not None else "-", "%s and %s" % (f_int(a["w"]), f_int(f["w"])),
                             str(x["prefetch"]) if x["prefetch"] is not None else "-", "%s and %s" % (f_num(a["row"]), f_num(f["row"])),
                             "%s and %s" % (f_num(a["smv"]), f_num(f["smv"])), "%s and %s" % (f_num(a["visit"]), f_num(f["visit"])),
                             "%+.1f" % x["diff_ns"], "%+.2f %%" % x["diff_pct"], "±%.2f" % x["se_pct"]])
    have = {k["path"] for m in ("amd", "intel") for k in KM[m]}
    for key in ("kvmini_final_amd", "kvmini_intel"):
        if not I.path(key) or I.path(key) not in have:
            rows.append([code(I.name(key)), NO_READOUT] + [""] * 9)
    if not rows:
        return "<p>%s</p>" % NO_READOUT
    return '<div class="scans">%s</div>' % table(["Output file, build, start", "Section of the run script", "Threads", "Offset of W, line 1 and line 2", "Prefetch request, rows ahead",
                                                  "Row loop, ns", "Softmax step with the V sums, ns", "Visit, ns", "Difference of the visit, ns", "Difference", "Standard error, %"],
                                                 rows, num_from=2)


def chart_kcap_runs(D, width=W1):
    """Figure 2 (part 1): the capture on tron, one mark for each run. Share of the sampled K-row loads that missed the
    first-level cache and the first-level TLB, on ONE axis, so that the sizes can be compared.
    Last row: the control of the read-out, the simple program with its K rows on 4 KiB pages (gray)."""
    kc = D.get("kc_a") or {}
    runs = kc.get("per_run") or []
    c4k = (D.get("tlbctl") or {}).get("ctl4k")
    rows = [("tron: missed the first-level cache", "miss"), ("tron: missed the first-level TLB", "l1tlb")]
    vals = [100.0 * r["miss"] / r["n"] for r in runs]
    hi = float(max(8, 2 * math.ceil((max(vals) + 0.6) / 2.0))) if vals else 8.0
    x0, x1, top, row_h = 212.0, 430.0, 19.0, 14.6
    n_rows = len(rows) + 1
    X = lambda v: x0 + (x1 - x0) * max(0.0, min(hi, v)) / hi
    y_end = top + n_rows * row_h
    h = y_end + 25
    b = ['<rect x="0" y="0" width="%d" height="%.0f" fill="#ffffff"/>' % (width, h)]
    v = 0.0
    while v <= hi + 1e-9:
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (X(v), top - 3, X(v), y_end, MUTED if v == 0 else RULE))
        b.append(text(X(v), y_end + 11, "%.0f" % v, 9.4, "middle", MUTED))
        v += 2.0
    b.append(text((x0 + x1) / 2, y_end + 22, "percent of the sampled K-row loads (one axis for all rows)", 9.4, "middle", MUTED))
    b.append('<circle cx="%.1f" cy="8" r="4" fill="#ffffff" stroke="%s" stroke-width="1.8"/>' % (x0 + 6, ORANGE))
    b.append(text(x0 + 14, 11.5, "run at the fast offset", 9.8))
    b.append('<circle cx="%.1f" cy="8" r="4" fill="%s" stroke="#ffffff" stroke-width="1.2"/>' % (x0 + 124, ORANGE))
    b.append(text(x0 + 132, 11.5, "run at the slow offset", 9.8))
    b.append('<circle cx="%.1f" cy="8" r="4" fill="%s" stroke="#ffffff" stroke-width="1.2"/>' % (x0 + 246, GRAY))
    b.append(text(x0 + 254, 11.5, "control of the read-out (other program)", 9.8))
    for i, (label, f) in enumerate(rows):
        cy = top + i * row_h + row_h / 2
        if i:
            b.append('<line x1="0" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="1"/>' % (cy - row_h / 2, width, cy - row_h / 2, RULE))
        b.append(text(4, cy + 3.5, label, 10.2, "start", INK, 600 if i == 0 else 400))
        if not runs:
            b.append(text(x0 + 4, cy + 3.5, NO_READOUT, 9.8, "start", MUTED))
            continue
        for side in ("fast", "slow"):
            for r in [r for r in runs if r["side"] == side]:
                xx = X(100.0 * r[f] / r["n"])
                if side == "fast":
                    b.append('<circle cx="%.1f" cy="%.1f" r="4" fill="#ffffff" stroke="%s" stroke-width="1.8"/>' % (xx, cy, ORANGE))
                else:
                    b.append('<circle cx="%.1f" cy="%.1f" r="4" fill="%s" stroke="#ffffff" stroke-width="1.2"/>' % (xx, cy, ORANGE))
        sl, fa = [r for r in runs if r["side"] == "slow"], [r for r in runs if r["side"] == "fast"]
        ps = lambda rs, d: ", ".join("%.*f" % (d, 100.0 * r[f] / r["n"]) for r in rs)
        tot = lambda rs: (sum(r[f] for r in rs), sum(r["n"] for r in rs))
        (es_, ns_), (ef_, nf_) = tot(sl), tot(fa)
        if f == "miss":
            lab = "slow %s %% against fast %s %%" % (ps(sl, 2), ps(fa, 2))
            if ef_ and nf_ and ns_:
                lab += " (%.2f times)" % ((es_ / ns_) / (ef_ / nf_))
            b.append(text(X(max(vals)) + 10, cy + 3.5, lab, 9.8, "start", INK, 600))
        else:
            b.append(text(X(0.0) + 12, cy + 3.5, "slow %.3f %% and fast %.3f %% (%s of %s and %s of %s loads)" % (
                100.0 * es_ / ns_, 100.0 * ef_ / nf_, f_int(es_), f_int(ns_), f_int(ef_), f_int(nf_)), 9.8))
        more = (" Missed the second-level TLB too: %s of %s loads of all runs." % (f_int(sum(r["l2tlb"] for r in runs)), f_int(sum(r["n"] for r in runs)))) if f == "l1tlb" else ""
        b.append(hit(0, cy - row_h / 2, width, row_h, "%s. %s.%s" % (label, "; ".join("run %s (%s offset): %s of %s loads, %.3f %%" % (
            r["run"], r["side"], f_int(r[f]), f_int(r["n"]), 100.0 * r[f] / r["n"]) for r in runs), more)))
    cy = top + len(rows) * row_h + row_h / 2
    b.append('<line x1="0" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="1"/>' % (cy - row_h / 2, width, cy - row_h / 2, RULE))
    b.append(text(4, cy + 3.5, "control: simple program, 4 KiB pages", 10.2))
    if c4k:
        v = c4k["k"]["l1tlb_pct"]
        b.append('<circle cx="%.1f" cy="%.1f" r="4" fill="%s" stroke="#ffffff" stroke-width="1.2"/>' % (X(v), cy, GRAY))
        b.append(text(X(v) + 10, cy + 3.5, "%.2f %% missed the first-level TLB: the read-out can see a TLB miss" % v, 9.8))
        b.append(hit(0, cy - row_h / 2, width, row_h, "Control: the simple program kvhello with its K and V rows on 4 KiB pages. %s sampled K-row loads, %.4f %% missed the "
                     "first-level TLB and %.4f %% also the second-level TLB." % (f_int(c4k["k"]["n"]), v, c4k["k"]["l2tlb_pct"])))
    else:
        b.append(text(x0 + 4, cy + 3.5, NO_READOUT, 9.8, "start", MUTED))
    return svg(h, b, "The capture on tron on the AMD CPU, one mark for each run: share of the sampled K-row loads that missed the first-level cache and the first-level "
                     "TLB, on one axis, with the control of the read-out on 4 KiB pages", width)


def chart_h4(D, width=W1, plot_h=112.0):
    """Main chart of item 5. x: offset of the softmax array inside a 4 KiB page. One percent axis. Dark line with dots:
    tron's own scan (row loop time against its median over the offsets). Orange: the plain C program at level 4 (row
    loop part of the visit against the median setting). Thin gray: the same program at level 3, which did not match."""
    H = D.get("h4") or {}
    es = D.get("es_pct") or {}
    k4, k3 = kcurve(H.get("l4")), kcurve(H.get("l3"))
    allv = list(es.values()) + list(k4.values()) + list(k3.values())
    lo = float(math.floor(min(allv + [-2.0]) / 2.0) * 2)
    hi = float(math.ceil(max(allv + [6.0]) / 2.0) * 2)
    left, right, top = 40.0, 6.0, 21.0
    pw = width - left - right
    y0 = top + plot_h
    h = y0 + 27
    X = lambda off: left + pw * off / 4096.0
    Y = lambda v: y0 - plot_h * (max(lo, min(hi, v)) - lo) / (hi - lo)
    b = ['<rect x="0" y="0" width="%d" height="%.0f" fill="#ffffff"/>' % (width, h)]
    v = lo
    while v <= hi + 1e-9:
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (left, Y(v), left + pw, Y(v), MUTED if abs(v) < 1e-9 else RULE))
        b.append(text(left - 5, Y(v) + 3.2, ("%+.0f %%" % v) if abs(v) > 1e-9 else "median", 8.8, "end", MUTED))
        v += 2.0
    for off in range(0, 4097, 512):
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (X(off), y0, X(off), y0 + 3, MUTED))
        b.append(text(X(off), y0 + 12, f_int(off), 8.8, "start" if off == 0 else ("end" if off == 4096 else "middle"), MUTED))
    b.append(text(left + pw / 2, y0 + 24, "offset of the softmax array inside a 4 KiB page, bytes (the score array stays at one offset)", 9.2, "middle", MUTED))
    if not (es and k4):
        b.append(text(left + pw / 2, top + plot_h / 2, NO_READOUT, 9.8, "middle", MUTED))
        return svg(h, b, "tron's own scan against the plain C program: no read-out yet", width)
    line = lambda pts, col, wd: '<polyline fill="none" stroke="%s" stroke-width="%.1f" stroke-linejoin="round" points="%s"/>' % (
        col, wd, " ".join("%.1f,%.1f" % (X(o), Y(pts[o])) for o in sorted(pts)))
    if k3:
        b.append(line(k3, GRAY, 1.1))
    ki = kcurve(D.get("h4i"))
    if ki:
        b.append(line(ki, BLUE, 1.8))
    b.append(line(k4, ORANGE, 2.0))
    b.append(line(es, INK, 1.5))
    for o in sorted(es):
        b.append('<circle cx="%.1f" cy="%.1f" r="2.1" fill="%s" stroke="#ffffff" stroke-width="0.7"/>' % (X(o), Y(es[o]), INK))
    # legend row above the plot; the key number stands in the plot
    cc, c3 = (D.get("ccorr") or (lambda s: None))(H.get("l4")), corr(k3, {o: v for o, v in es.items()}) if k3 else None
    items = [(INK, 1.5, True, "tron itself", 600),
             (ORANGE, 2.0, False, "C program, level 4" + (", AMD CPU" if ki else ""), 600),
             (GRAY, 1.1, False, "level 3" + ((" (correlation %.2f, no match)" % c3) if c3 is not None else ""), 400)]
    if not k3:
        items = items[:2]
    if ki:
        items.append((BLUE, 1.8, False, "level 4, Intel CPU: %+.2f to %+.2f %%" % (min(ki.values()), max(ki.values())), 400))
    lx = left + 2.0
    for col, wd, dot, lab, wt in items:
        b.append('<line x1="%.1f" y1="6" x2="%.1f" y2="6" stroke="%s" stroke-width="%.1f"/>' % (lx, lx + 18, col, wd))
        if dot:
            b.append('<circle cx="%.1f" cy="6" r="2.1" fill="%s"/>' % (lx + 9, col))
        b.append(text(lx + 23, 9.4, lab, 9.6, "start", INK, wt))
        lx += 23 + (5.7 if wt == 600 else 5.3) * len(lab) + 16
    if cc is not None:
        b.append(text(X(830), top + 9.0, "level 4 follows tron's curve: correlation %.3f" % cc, 9.6, "start", INK, 600))
    second = D.get("h4_second") or []
    if second:
        px, py = X(max(second)) + 8, Y(max(k4[o] for o in second)) + 2
        b.append(text(px, py, "second peak: in the program only", 9.4, "start", INK, 600))
    for o in sorted(k4):
        tip = "softmax array at offset %s: plain C program, level 4 %+.2f %% (row loop part of the visit)" % (f_int(o), k4[o])
        if o in es:
            tip += "; tron %+.2f %% (row loop time)" % es[o]
        if o in k3:
            tip += "; level 3 %+.2f %%" % k3[o]
        if o in ki:
            tip += "; level 4 on the Intel CPU %+.2f %%" % ki[o]
        b.append(hit(X(o) - pw / 128.0, top, pw / 64.0, plot_h, tip))
    return svg(h, b, "Time of the row loop for each offset of the softmax array, in percent of the median: tron's own scan on the AMD CPU, the plain C program kvhello at "
                     "level 4, which follows tron's curve, the same program at level 3, which does not, and the level 4 program on the Intel CPU when its read-out exists", width)


def r_half(x, d=1):
    """A number rounded half up to d decimals, as a text (17.95 gives 18.0)."""
    return str(decimal.Decimal(repr(x)).quantize(decimal.Decimal(1).scaleb(-d), rounding=decimal.ROUND_HALF_UP))


def mark(x, y, kind, col=ORANGE, r=3.8):
    """A dot of the charts of part 1. hollow: the softmax array at the fast place. filled: at the slow place.
    ring: a second mark around a dot."""
    if kind == "hollow":
        return '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#ffffff" stroke="%s" stroke-width="1.8"/>' % (x, y, r - 0.5, col)
    if kind == "ring":
        return '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="1.3"/>' % (x, y, r + 2.0, col)
    return '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="#ffffff" stroke-width="1.2"/>' % (x, y, r, col)


def seg(x1, y1, x2, y2, col=RULE, wd=1.0, dash=None):
    return '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.1f"%s/>' % (x1, y1, x2, y2, col, wd, (' stroke-dasharray="%s"' % dash) if dash else "")


def curves_panel(D, b, ox, right, top, y_end):
    """The offset curves of tron, of the first C program kvmini4 and of the long program kvhello (level 4), drawn into
    the body b between x = ox and x = right. One percent axis, against the median over the offsets."""
    es = D.get("es_pct") or {}
    sc = D.get("km4_scan") or {}
    b.append(text(ox, 9.5, "Time for each offset of W against the median", 9.6, "start", INK, 600))
    if not (es and sc):
        b.append(text(ox + 4, top + 30, NO_READOUT, 9.6, "start", MUTED))
        return
    raw = {o: x["diff_pct"] for o, x in sc.items()}
    med = median(list(raw.values()))
    k4m = {o: v - med for o, v in raw.items()}
    kh = kcurve((D.get("h4") or {}).get("l4"))
    allv = list(es.values()) + list(k4m.values()) + list(kh.values())
    lo = float(math.floor(min(allv + [-2.0]) / 2.0) * 2)
    hi = float(math.ceil(max(allv + [6.0]) / 2.0) * 2)
    left = ox + 36.0
    pw = right - left
    X = lambda off: left + pw * off / 4096.0
    Y = lambda v: y_end - (y_end - top) * (max(lo, min(hi, v)) - lo) / (hi - lo)
    v = lo
    while v <= hi + 1e-9:
        b.append(seg(left, Y(v), right, Y(v), MUTED if abs(v) < 1e-9 else RULE))
        b.append(text(left - 4, Y(v) + 3.0, ("%+.0f %%" % v) if abs(v) > 1e-9 else "median", 8.6, "end", MUTED))
        v += 2.0
    for off in range(0, 4097, 1024):
        b.append(seg(X(off), y_end, X(off), y_end + 3, MUTED))
        b.append(text(X(off), y_end + 10, f_int(off), 8.8, "start" if off == 0 else ("end" if off == 4096 else "middle"), MUTED))
    b.append(text(left + pw / 2, y_end + 21, "offset of W inside a 4 KiB page, bytes", 9.0, "middle", MUTED))
    line = lambda pts, col, wd: '<polyline fill="none" stroke="%s" stroke-width="%.1f" stroke-linejoin="round" points="%s"/>' % (
        col, wd, " ".join("%.1f,%.1f" % (X(o), Y(pts[o])) for o in sorted(pts)))
    if kh:
        b.append(line(kh, GRAY, 1.0))
    b.append(line(k4m, ORANGE, 1.8))
    for o in sorted(k4m):
        b.append('<circle cx="%.1f" cy="%.1f" r="1.7" fill="%s" stroke="#ffffff" stroke-width="0.5"/>' % (X(o), Y(k4m[o]), ORANGE))
    b.append(line(es, INK, 1.4))
    for o in sorted(es):
        b.append('<circle cx="%.1f" cy="%.1f" r="1.8" fill="%s" stroke="#ffffff" stroke-width="0.6"/>' % (X(o), Y(es[o]), INK))
    for lx, col, wd, dot_, lab in ((ox, INK, 1.4, True, "tron"), (ox + 54, ORANGE, 1.8, True, "first C program"), (ox + 158, GRAY, 1.0, False, "long C program")):
        if col == GRAY and not kh:
            continue
        b.append(seg(lx, 18.5, lx + 16, 18.5, col, wd))
        if dot_:
            b.append('<circle cx="%.1f" cy="18.5" r="1.9" fill="%s"/>' % (lx + 8, col))
        b.append(text(lx + 20, 21.8, lab, 9.2))
    tm = D.get("tron_slow") or None
    if tm:
        xa, xb = X(tm[0]), X(tm[1])
        yb = top + 3.0
        b.append('<path d="M%.1f %.1f V%.1f H%.1f V%.1f" fill="none" stroke="%s" stroke-width="1"/>' % (xa, yb + 4, yb, xb, yb + 4, MUTED))
        b.append(text(xb + 5, yb + 5, "slow in tron and in the C programs", 9.0, "start", INK, 600))
    second = sorted(o for o in k4m if tm and o > tm[1] and k4m[o] > 1.0 and es.get(o, 0.0) < 1.0 and o < 2816)
    if second:
        b.append(text(X(max(second)) + 6, Y(max(k4m[o] for o in second)) + 5, "C programs only", 9.0, "start", INK, 600))
    for o in sorted(k4m):
        tip = "W at offset %s: first C program kvmini4 %+.2f %% (visit against the fast place %+.2f %%)" % (f_int(o), k4m[o], raw[o])
        if o in es:
            tip += "; tron %+.2f %% (row loop time)" % es[o]
        if o in kh:
            tip += "; long program kvhello, level 4 %+.2f %%" % kh[o]
        b.append(hit(X(o) - pw / 64.0, top, pw / 32.0, y_end - top, tip))


def chart_fig1(D, width=W1, curves=True, big=False):
    """Figure 1 of part 1, two panels in one drawing. Left: one row for each condition of the single program (run with
    both forms of the thread records; the rows show the form with separate cache lines for each record): a dot for W
    at the fast place and a dot for W at the slow place on one time axis, the gap labeled. Right: the offset curves of
    tron, of the first C program and of the long program."""
    f = (D.get("ld") or {}).get("r10")
    T = D.get("ld_titles") or {}
    S = {k: pt_sec(f, t) for k, t in T.items()}
    top, row_h = (29.0, 23.5) if big else (27.0, 20.5)   # big: the labels print at 7 pt or more in the column of part 1
    y_end = top + 4 * row_h
    h = y_end + (28 if big else 25)
    lw = 420.0                       # right end of the left panel
    if not curves:
        width = int(lw)
    b = ['<rect x="0" y="0" width="%d" height="%.0f" fill="#ffffff"/>' % (width, h)]
    x0, x1 = (180.0, 374.0) if big else (162.0, 372.0)
    vis = [w["visit"] / 1000.0 for s in S.values() if s for w in s["w"]]
    hi = float(10 * math.ceil((max(vis) + 0.5) / 10.0)) if vis else 30.0
    X = lambda us: x0 + (x1 - x0) * max(0.0, min(hi, us)) / hi
    hl = S.get("hl")
    b.append(text(2, 9.5, "AMD CPU: time of one visit%s" % ((", %d lab threads" % hl["lab_n"]) if hl else ""), 9.6, "start", INK, 600))
    b.append(mark(8, 18.5, "hollow"))
    b.append(text(15, 21.8, "W at the fast place%s" % ((" (offset %s)" % f_int(hl["w"][1]["off"])) if hl else ""), 9.2))
    b.append(mark(212 if big else 178, 18.5, "filled"))
    b.append(text(219 if big else 185, 21.8, "W at the slow place%s" % ((" (offset %s)" % f_int(hl["w"][0]["off"])) if hl else ""), 9.2))
    v = 0.0
    while v <= hi + 1e-9:
        b.append(seg(X(v), top - 1, X(v), y_end, MUTED if v == 0 else RULE))
        b.append(text(X(v), y_end + (11 if big else 10), "0" if v == 0 else "%.0f us" % v, 8.8, "middle", MUTED))
        v += 10.0
    b.append(text((x0 + x1) / 2 - (20 if big else 0), y_end + (23 if big else 21), "time of one visit of a data block, us (microseconds)", 9.0, "middle", MUTED))

    def labels(key, s):
        if key == "no":
            return "%d lab threads alone" % s["lab_n"], ""
        if key == "hl":
            return "with %d reading threads on other" % s["stream_n"], "cores of the same cache groups"
        if key == "ctl":
            return "the same, W at the fast place", "on both sides (control)"
        return "the same, with a prefetch", "request %d rows ahead" % s["prefetch"]

    rep = pt_sec(f, T.get("rep", ""))
    for i, key in enumerate(("no", "hl", "ctl", "pf")):
        s = S.get(key)
        cy = top + i * row_h + row_h / 2
        if i:
            b.append(seg(0, cy - row_h / 2, lw - 6, cy - row_h / 2))
        if not s or len(s["w"]) != 2:
            b.append(text(4, cy + 3.3, NO_READOUT, 9.4, "start", MUTED))
            continue
        l1, l2 = labels(key, s)
        if l2:
            b.append(text(2, cy - (2.2 if big else 1.4), l1, 9.2, "start", INK, 600 if key == "hl" else 400))
            b.append(text(2, cy + (9.0 if big else 8.4), l2, 9.2, "start", INK, 600 if key == "hl" else 400))
        else:
            b.append(text(2, cy + 3.3, l1, 9.2))
        slow, fast = s["w"][0]["visit"] / 1000.0, s["w"][1]["visit"] / 1000.0
        xs, xf = X(slow), X(fast)
        same_place = s["w"][0]["off"] == s["w"][1]["off"]
        if abs(xs - xf) > 9:
            b.append(seg(xf, cy, xs, cy, ORANGE, 2.2))
        b.append(mark(xf, cy, "hollow"))
        b.append(mark(xs, cy, "hollow" if same_place else "filled"))
        if key == "hl":
            b.append(text(xf - 7, cy + 3.3, "%.1f us" % fast, 9.2, "end"))
            b.append(text(xs + 7, cy + 3.3, "%.1f us" % slow, 9.2, "start", INK, 600))
            b.append(text((xf + xs) / 2, cy - 4.2, "%+.0f %%" % s["diff_pct"], 10.4, "middle", INK, 700))
        elif key == "pf":
            b.append(text(xf - 7, cy + 3.3, "%.1f us" % fast, 9.2, "end"))
            b.append(text(xs + 7, cy - (2.2 if big else 1.4), "%.1f us (%+.0f %%)" % (slow, s["diff_pct"]), 9.2))
            if hl and hl["diff_ns"]:
                b.append(text(xs + 7, cy + (9.0 if big else 8.4), "%.0f %% of the loss removed" % (100.0 * (1.0 - s["diff_ns"] / hl["diff_ns"])), 9.2, "start", INK, 600))
        else:
            b.append(text(max(xs, xf) + 7, cy + 3.3, "%.1f us, %+.2f %%" % (fast, s["diff_pct"]), 9.2))
        tip = "%s%s: W at %s: %s ns; W at %s: %s ns; difference %s ns = %+.2f %%" % (l1, (" " + l2) if l2 else "", f_int(s["w"][1]["off"]), f_num(s["w"][1]["visit"]),
                                                                                   f_int(s["w"][0]["off"]), f_num(s["w"][0]["visit"]), f_sns(s["diff_ns"]), s["diff_pct"])
        if s["se_pct"] is not None:
            tip += " (standard error %.2f %%, %d rounds)" % (s["se_pct"], s["rounds"])
        if key == "hl" and rep:
            tip += "; repeat %+.2f %%" % rep["diff_pct"]
        b.append(hit(0, cy - row_h / 2, lw - 6, row_h, tip))
    if big:
        b = [re.sub(r'font-size="([\d.]+)"', lambda m: 'font-size="%.1f"' % max(10.3, float(m.group(1)) * 1.12), x) for x in b]
    if not curves:
        return svg(h, b, "Time of one visit of the C program on the AMD CPU for four conditions, with the softmax array W at the fast place and at the slow place. Only "
                         "the condition with reading threads and W at the slow place is slow", width)
    b.append(seg(lw + 4, 2, lw + 4, h - 2, RULE))
    curves_panel(D, b, lw + 14, width - 6.0, top + 4, y_end)
    return svg(h, b, "Left: time of one visit of the C program on the AMD CPU for four conditions, with the softmax array W at the fast place and at the slow place. Only "
                     "the condition with reading threads and W at the slow place is slow. Right: time for each offset of W against the median, for tron, the first C "
                     "program and the long C program", width)


def chart_loadscans(D, width=W1):
    """Figure 2 of part 1, two panels in one drawing: the visit difference for each offset of the softmax array W
    against W at the reference place, from the scans under a load of the other cores. Left: both CPUs on one percent
    axis (AMD CPU under reading threads and under copy threads, Intel CPU under copy threads). Right: the Intel CPU
    alone on a finer axis: the scan under copy threads with its standard errors, the control, and in gray the scan
    under threads that write with non-temporal stores."""
    SC = D.get("scan") or {}
    aR, aC, iC, iN = SC.get("amd_R") or {}, SC.get("amd_C") or {}, SC.get("intel_C") or {}, SC.get("intel_N") or {}
    top, y_end = 31.0, 111.0
    h = y_end + 25
    b = ['<rect x="0" y="0" width="%d" height="%.0f" fill="#ffffff"/>' % (width, h)]
    lw = 366.0
    xmax = 4096.0
    # ---- left: both CPUs on one scale
    px0, px1 = 38.0, lw - 8.0
    pad = 40.0                                     # room left of offset 0 for the labels of the peaks at offset 0
    X = lambda off: px0 + pad + (px1 - px0 - pad) * off / xmax
    allv = [s["d_pct"] for sc in (aR, aC, iC) for s in sc.values()]
    lhi = float(max(180, 20 * math.ceil(((max(allv) if allv else 180) + 8) / 20.0)))
    Y = lambda v: y_end - (y_end - top) * max(0.0, min(lhi, v)) / lhi
    b.append(text(2, 9.5, "Both CPUs on one scale: visit difference against W at %s" % f_int(next(iter(aR.values()))["f_off"] if aR else 1088), 9.6, "start", INK, 600))
    lx = 4.0
    for col, dash, lab in ((ORANGE, None, "AMD, cores read"), (ORANGE, "3 2", "AMD, memcpy copy"), (BLUE, None, "Intel, memcpy copy")):
        b.append(seg(lx, 18.6, lx + 15, 18.6, col, 1.8 if not dash else 1.3, dash))
        b.append(text(lx + 19, 21.8, lab, 9.0))
        lx += 19 + 5.3 * len(lab) + 14
    v = 0.0
    while v <= lhi + 1e-9:
        b.append(seg(px0, Y(v), px1, Y(v), MUTED if v == 0 else RULE))
        if not (aC and abs(v - max(s["d_pct"] for s in aC.values())) < 8):          # the direct label of the copy peak stands there
            b.append(text(px0 - 4, Y(v) + 3.0, "0" if v == 0 else "%+.0f %%" % v, 8.6, "end", MUTED))
        v += 50.0
    for off in range(0, 4097, 1024):
        b.append(seg(X(off), y_end, X(off), y_end + 3, MUTED))
        b.append(text(X(off), y_end + 10, f_int(off), 8.6, "end" if off == 4096 else "middle", MUTED))
    b.append(text((X(0) + px1) / 2, y_end + 21, "offset of W inside its 4 KiB page, bytes", 9.0, "middle", MUTED))
    line = lambda sc, XX, YY, col, wd, dash=None: '<polyline fill="none" stroke="%s" stroke-width="%.1f" stroke-linejoin="round"%s points="%s"/>' % (
        col, wd, (' stroke-dasharray="%s"' % dash) if dash else "", " ".join("%.1f,%.1f" % (XX(o), YY(sc[o]["d_pct"])) for o in sorted(sc)))
    if not (aR and aC and iC):
        b.append(text(px0 + 8, top + 30, NO_READOUT, 9.6, "start", MUTED))
    if aC:
        b.append(line(aC, X, Y, ORANGE, 1.3, "3 2"))
    if aR:
        b.append(line(aR, X, Y, ORANGE, 1.8))
        for o in sorted(aR):
            b.append('<circle cx="%.1f" cy="%.1f" r="1.6" fill="%s" stroke="#ffffff" stroke-width="0.5"/>' % (X(o), Y(aR[o]["d_pct"]), ORANGE))
    if iC:
        b.append(line(iC, X, Y, BLUE, 1.8))
    if aR:
        om = max(aR, key=lambda o: aR[o]["d_pct"])
        b.append(text(X(om) - 6, Y(aR[om]["d_pct"]) + 5.5, "%+.0f %%" % aR[om]["d_pct"], 9.6, "end", INK, 700))
        b.append(text(X(om) - 6, Y(aR[om]["d_pct"]) + 15.5, "W at %s" % f_int(om), 8.8, "end", MUTED))
    if aC:
        om = max(aC, key=lambda o: aC[o]["d_pct"])
        b.append(text(X(om) - 5, Y(aC[om]["d_pct"]) + 3.2, "%+.0f %%" % aC[om]["d_pct"], 9.6, "end", INK, 700))
    if iC:
        iv = [s["d_pct"] for s in iC.values()]
        b.append(text(X(1600), Y(0) - 28.5, "Intel CPU:", 9.6, "middle", INK, 700))
        b.append(text(X(1600), Y(0) - 18.0, "%+.1f to %+.1f %%" % (min(iv), max(iv)), 9.6, "middle", INK, 700))
        b.append(text(X(1600), Y(0) - 7.5, "at its true height", 8.8, "middle", MUTED))
    for o in sorted(set(aR) | set(aC) | set(iC)):
        parts = []
        for sc, name in ((aR, "AMD CPU under reading threads"), (aC, "AMD CPU under copy threads"), (iC, "Intel CPU under copy threads")):
            if o in sc:
                parts.append("%s %+.2f %% (standard error %.2f %%, %+.0f ns for each visit)" % (name, sc[o]["d_pct"], sc[o]["se"], sc[o]["s_visit"] - sc[o]["f_visit"]))
        b.append(hit(X(o) - 2.6, top, 5.2, y_end - top, "W at offset %s against %s: %s" % (f_int(o), f_int(1088), "; ".join(parts))))
    b.append(seg(lw + 2, 2, lw + 2, h - 2, RULE))
    # ---- right: the Intel CPU alone
    ox = lw + 12.0
    rx0, rx1 = ox + 36.0, width - 8.0
    rlo, rhi = -0.9, 2.6
    finer = (lhi - 0.0) / (rhi - rlo)
    D["scan_finer"] = finer
    RX = lambda off: rx0 + 6 + (rx1 - rx0 - 12) * off / xmax
    RY = lambda v: y_end - (y_end - top) * (max(rlo, min(rhi, v)) - rlo) / (rhi - rlo)
    b.append(text(ox, 9.5, "The Intel CPU alone, scale %.0f times finer" % finer, 9.6, "start", INK, 600))
    lx = ox + 4
    b.append(mark(lx, 18.6, "filled", BLUE, 2.9))
    b.append(text(lx + 7, 21.8, "memcpy copy", 9.0))
    lx += 7 + 5.3 * 11 + 14
    b.append(mark(lx, 18.6, "hollow", BLUE, 3.4))
    b.append(text(lx + 7, 21.8, "control", 9.0))
    lx += 7 + 5.3 * 7 + 14
    b.append(mark(lx, 18.6, "filled", GRAY, 2.5))
    b.append(text(lx + 7, 21.8, "only write, non-temporal stores", 9.0))
    for v in (0.0, 1.0, 2.0):
        b.append(seg(rx0, RY(v), rx1, RY(v), MUTED if v == 0 else RULE))
        b.append(text(rx0 - 4, RY(v) + 3.0, "0" if v == 0 else "%+.0f %%" % v, 8.6, "end", MUTED))
    for off in range(0, 4097, 1024):
        b.append(seg(RX(off), y_end, RX(off), y_end + 3, MUTED))
        b.append(text(RX(off), y_end + 10, f_int(off), 8.6, "end" if off == 4096 else "middle", MUTED))
    b.append(text((rx0 + rx1) / 2, y_end + 21, "offset of W inside its 4 KiB page, bytes", 9.0, "middle", MUTED))
    if not iC:
        b.append(text(rx0 + 8, top + 30, NO_READOUT, 9.6, "start", MUTED))
    if iN:
        b.append(line(iN, RX, RY, GRAY, 0.9))
        for o in sorted(iN):
            b.append(mark(RX(o), RY(iN[o]["d_pct"]), "filled", GRAY, 1.9))
    if iC:
        b.append(line(iC, RX, RY, BLUE, 1.2))
        for o in sorted(iC):
            s = iC[o]
            b.append(seg(RX(o), RY(s["d_pct"] - s["se"]), RX(o), RY(s["d_pct"] + s["se"]), BLUE, 1.0))
            b.append(mark(RX(o), RY(s["d_pct"]), "filled", BLUE, 2.5))
    ctl = [s for s in ((D.get("l3") or {}).get("i7") or {}).get("steps", []) if re.match(r"^F: copy 72, control W 1088 against 1088", s["label"])]
    band = RY(-0.62) + 3.0                              # base line of the labels under the zero line
    if ctl:
        cy_ = RY(sum(s["d_pct"] for s in ctl) / len(ctl))
        b.append(mark(RX(1088), cy_, "hollow", BLUE, 3.6))
        b.append(seg(RX(1088), cy_ + 4.5, RX(1088), band - 9.0, MUTED, 0.8))
        b.append(text(RX(1088) - 3, band, "control: " + " and ".join("%+.2f" % s["d_pct"] for s in ctl) + " %", 9.0, "start", INK, 600))
    if iC:
        om, ol = max(iC, key=lambda o: iC[o]["d_pct"]), min(iC, key=lambda o: iC[o]["d_pct"])
        b.append(text(RX(om) + 6, RY(iC[om]["d_pct"]) - 3.0, "%+.2f %% (W at %s)" % (iC[om]["d_pct"], f_int(om)), 9.4, "start", INK, 700))
        if 64 in iC:
            ytop = RY(2.32)
            b.append(seg(RX(64), RY(iC[64]["d_pct"]) - 4.0, RX(64), ytop - 2.0, MUTED, 0.8))
            b.append(text(RX(64) + 4, ytop + 2.0, "%+.2f %% (W at 64)" % iC[64]["d_pct"], 9.0, "start", INK, 600))
        b.append(seg(RX(ol), RY(iC[ol]["d_pct"]) + 4.0, RX(ol), band - 9.0, MUTED, 0.8))
        b.append(text(RX(ol) + 3, band, "%+.2f %%" % iC[ol]["d_pct"], 9.0, "end", INK, 600))
    for o in sorted(set(iC) | set(iN)):
        parts = []
        if o in iC:
            parts.append("under %d copy threads %+.2f %% (standard error %.2f %%, %+.0f ns for each visit, the load slows the visit %.2f times)" % (
                iC[o]["str"], iC[o]["d_pct"], iC[o]["se"], iC[o]["s_visit"] - iC[o]["f_visit"], iC[o]["M1"]))
        if o in iN:
            parts.append("under %d threads that write with non-temporal stores %+.2f %% (standard error %.2f %%, the load slows the visit %.2f times)" % (
                iN[o]["str"], iN[o]["d_pct"], iN[o]["se"], iN[o]["M1"]))
        b.append(hit(RX(o) - 2.6, top, 5.2, y_end - top, "Intel CPU, W at offset %s against %s: %s" % (f_int(o), f_int(1088), "; ".join(parts))))
    return svg(h, b, "Visit difference of the C program for 34 offsets of the softmax array W against the reference place, under a load of the other cores. Left: AMD CPU "
                     "under reading threads and under copy threads with peaks above 100 percent, and the Intel CPU under copy threads, which stays near zero on this "
                     "scale. Right: the Intel CPU alone on a finer scale, with values from 0.1 to 2.1 percent under copy threads, the control near zero, and the scan "
                     "under threads that write with non-temporal stores near zero", width)


def chart_groups(D, width=W1):
    """Figure 2 of part 1, two panels in one drawing. Left: the visit difference of the lab threads on the AMD CPU (W
    at the slow place against the fast place) for each number of loaded cache groups, for both forms of the program,
    and for all 12 groups by CPU half. Right: the memory read test, GB/s for each reading thread against the number of
    reading threads, AMD CPU (one CPU half alone) and Intel CPU (alone, and beside the lab threads)."""
    g = D.get("grp") or {"first": {}, "clean": {}, "all12": {}}
    top, y_end = 27.0, 113.0
    h = y_end + 25
    b = ['<rect x="0" y="0" width="%d" height="%.0f" fill="#ffffff"/>' % (width, h)]
    lw = 424.0
    # ---- left: loaded cache groups
    vals = [s["diff_pct"] for form in ("first", "clean") for ss in g[form].values() for s in ss] + [v for k, v in g["all12"].items() if k in "AB"]
    lo, hi = -10.0, float(max(150, 10 * math.ceil(((max(vals) if vals else 150) + 6) / 10.0)))
    px0 = 40.0
    X = lambda n: px0 + 20 + 33.0 * (n if n <= 6 else 7.3)
    Y = lambda v: y_end - (y_end - top) * (max(lo, min(hi, v)) - lo) / (hi - lo)
    b.append(text(2, 9.5, "AMD CPU: visit difference, W at the slow place against the fast place", 9.6, "start", INK, 600))
    b.append(mark(8, 18.5, "filled", ORANGE, 3.4))
    b.append(text(15, 21.8, "first form of the program", 9.2))
    b.append(mark(140, 18.5, "ring", INK, 2.4))
    b.append(text(149, 21.8, "form with each thread record on its own cache lines", 9.2))
    for v in (0.0, 50.0, 100.0, 150.0):
        if v > hi:
            continue
        b.append(seg(px0, Y(v), X(12) + 14, Y(v), MUTED if v == 0 else RULE))
        b.append(text(px0 - 4, Y(v) + 3.0, "0" if v == 0 else "%+.0f %%" % v, 8.8, "end", MUTED))
    for n in list(range(0, 7)) + [12]:
        b.append(text(X(n), y_end + 10, str(n), 8.8, "middle", MUTED))
    b.append(text((X(6) + X(12)) / 2, y_end + 10, "...", 8.8, "middle", MUTED))
    b.append(text((px0 + X(12)) / 2, y_end + 21, "loaded cache groups (0 = lab threads alone)", 9.0, "middle", MUTED))
    if not vals:
        b.append(text(px0 + 8, top + 30, NO_READOUT, 9.6, "start", MUTED))
    first = g["first"]
    means = [(n, sum(s["diff_pct"] for s in first[n]) / len(first[n])) for n in sorted(first)]
    if len(means) > 1:
        b.append('<polyline fill="none" stroke="%s" stroke-width="1.6" stroke-linejoin="round" points="%s"/>' % (ORANGE, " ".join("%.1f,%.1f" % (X(n), Y(v)) for n, v in means)))
    for n in sorted(first):
        for s in first[n]:
            b.append(mark(X(n), Y(s["diff_pct"]), "filled", ORANGE, 3.4))
    for n in sorted(g["clean"]):
        for s in g["clean"][n]:
            b.append(mark(X(n), Y(s["diff_pct"]), "ring", INK, 2.4))
    both = lambda n: [s["diff_pct"] for form in ("first", "clean") for s in g[form].get(n, [])]
    flat = [v for n in range(0, 5) for v in both(n)]
    if flat:
        b.append(text(X(0) - 6, Y(0) - 8, "0 to 4 groups: %+.1f to %+.1f %%" % (min(flat), max(flat)), 9.2))
    if both(5):
        b.append(text(X(5) + 9, Y(min(both(5))) + 5, " and ".join("%+.0f" % v for v in both(5)) + " %", 9.2, "start", INK, 600))
    if both(6):
        b.append(text(X(6) - 10, Y(max(both(6))) + 6, "%+.0f to %+.0f %%" % (min(both(6)), max(both(6))), 9.2, "end", INK, 600))
    if both(4) and both(5):
        xm = (X(4) + X(5)) / 2
        b.append(seg(xm, y_end, xm, top + 22, MUTED, 1.0, "3 2"))
        b.append(text(xm - 5, top + 30, "the delay starts between", 9.2, "end", INK, 600))
        b.append(text(xm - 5, top + 40, "4 and 5 loaded cache groups", 9.2, "end", INK, 600))
    a12 = g["all12"]
    if a12:
        for hk, name in (("A", "first CPU half"), ("B", "second CPU half")):
            b.append(mark(X(12), Y(a12[hk]), "filled", ORANGE, 3.4))
            b.append(text(X(12) + 8, Y(a12[hk]) + (3.2 if hk == "A" else -5.0), "%s: %+.*f %%" % (name, 0 if abs(a12[hk]) >= 10 else 1, a12[hk]), 9.2))
        b.append(text(X(12) + 8, Y(a12["A"]) - 7.5, "all 12 groups of the socket", 9.2, "start", MUTED))
    for n in list(range(0, 7)) + [12]:
        tips = []
        for form, name in (("first", "first form of the program"), ("clean", "form with separate thread records")):
            if n in g[form]:
                tips.append("%s: %s" % (name, ", ".join("%+.2f %% (%d lab threads, %d reading threads, visit with W at the fast place %s ns)" % (
                    s["diff_pct"], s["lab_n"], s["stream_n"], f_num(s["w"][1]["visit"])) for s in g[form][n])))
        if n == 12 and a12:
            tips.append("first form of the program, all 12 cache groups of the socket (24 lab threads, 48 reading threads): the 12 lab threads on the first CPU half %+.2f %%, "
                        "the 12 on the second half %+.2f %%, all threads %+.2f %%" % (a12["A"], a12["B"], a12["s"]["diff_pct"]))
        if tips:
            b.append(hit(X(n) - 16, top, 32, y_end - top, "%d loaded cache groups. %s" % (n, ". ".join(tips))))
    b.append(seg(lw + 4, 2, lw + 4, h - 2, RULE))
    # ---- right: the memory read test
    ox = lw + 14
    rx0, rx1 = ox + 30.0, width - 10.0
    ma, mi = D.get("mbw_amd") or {}, D.get("mbw_intel") or {}
    gv = [v for vv in ma.values() for v in vv] + list(mi.values())
    ghi = float(max(30, 10 * math.ceil(((max(gv) if gv else 30) + 3.0) / 10.0)))
    xn = float(max([50] + [n + 2 for n in ma] + [n + 2 for _, n in mi]))
    RX = lambda n: rx0 + (rx1 - rx0) * n / xn
    RY = lambda v: y_end - (y_end - top) * max(0.0, min(ghi, v)) / ghi
    b.append(text(ox, 9.5, "Memory read test: GB/s for each reading thread", 9.6, "start", INK, 600))
    for lx, kind, col, lab in ((ox + 4, "filled", ORANGE, "AMD CPU"), (ox + 66, "filled", BLUE, "Intel CPU"), (ox + 130, "hollow", BLUE, "Intel CPU beside the lab threads")):
        b.append(mark(lx, 18.5, kind, col, 3.4))
        b.append(text(lx + 7, 21.8, lab, 9.2))
    for v in (0.0, 10.0, 20.0):
        b.append(seg(rx0, RY(v), rx1, RY(v), MUTED if v == 0 else RULE))
        b.append(text(rx0 - 4, RY(v) + 3.0, "%.0f" % v, 8.8, "end", MUTED))
    ticks = sorted(set(ma) | {n for _, n in mi})
    for n in ticks:
        b.append(seg(RX(n), y_end, RX(n), y_end + 3, MUTED))
        b.append(text(RX(n), y_end + 10, str(n), 8.8, "middle", MUTED))
    b.append(text((rx0 + rx1) / 2, y_end + 21, "reading threads, one for each core", 9.0, "middle", MUTED))
    if not gv:
        b.append(text(rx0 + 8, top + 30, NO_READOUT, 9.6, "start", MUTED))
    am = [(n, sum(ma[n]) / len(ma[n])) for n in sorted(ma)]
    if len(am) > 1:
        b.append('<polyline fill="none" stroke="%s" stroke-width="1.6" stroke-linejoin="round" points="%s"/>' % (ORANGE, " ".join("%.1f,%.1f" % (RX(n), RY(v)) for n, v in am)))
    ia = sorted((n, v) for (kind, n), v in mi.items() if kind == "alone")
    if len(ia) > 1:
        b.append('<polyline fill="none" stroke="%s" stroke-width="1.6" stroke-linejoin="round" points="%s"/>' % (BLUE, " ".join("%.1f,%.1f" % (RX(n), RY(v)) for n, v in ia)))
    for n in sorted(ma):
        for v in ma[n]:
            b.append(mark(RX(n), RY(v), "filled", ORANGE, 3.4))
    for (kind, n), v in sorted(mi.items()):
        b.append(mark(RX(n), RY(v), "filled" if kind == "alone" else "hollow", BLUE, 3.4 if kind == "alone" else 4.6))
    for i, (n, v) in enumerate(am):
        if i == 0:
            b.append(text(RX(n) + 8, RY(v) + 3.2, "%.1f GB/s" % v, 9.2, "start", INK, 600))
        elif i == len(am) - 1:
            b.append(text(RX(n) - 1, RY(v) - 7, "%.1f" % v, 9.2, "end", INK, 600))
        else:
            b.append(text(RX(n) - 7, RY(v) + 9.5, "%.1f" % v, 9.2, "end", INK, 600))
    for i, (n, v) in enumerate(ia):
        b.append(text(RX(n) + (6 if i == 0 else -1), RY(v) - 8, "%.1f" % v, 9.2, "start" if i == 0 else "end", INK, 600))
    for n in sorted(set(ma) | {x for _, x in mi}):
        tips = []
        if n in ma:
            tips.append("AMD CPU, one CPU half alone: %s GB/s for each thread (the two CPU halves of the socket)" % " and ".join("%.2f" % v for v in ma[n]))
        if ("alone", n) in mi:
            tips.append("Intel CPU, memory read test alone: %.2f GB/s for each thread" % mi[("alone", n)])
        if ("beside", n) in mi:
            tips.append("Intel CPU, reading threads beside the lab threads: %.2f GB/s for each thread" % mi[("beside", n)])
        b.append(hit(RX(n) - 14, top, 28, y_end - top, "%d reading threads. %s" % (n, ". ".join(tips))))
    return svg(h, b, "Left: visit difference of the lab threads on the AMD CPU against the number of loaded cache groups. The delay starts between 4 and 5 loaded cache "
                     "groups. Right: memory read test, GB/s for each reading thread against the number of reading threads. One AMD thread reads less when more threads "
                     "read. One Intel core nearly keeps its rate", width)


def chart_late(D, width=W1):
    """Figure 3 of part 1: sampled K-row reads on the AMD CPU, slow place against fast place, two measures side by
    side. Left: share of the K-row reads that missed the first-level cache (percent, linear). Right: mean wait of a
    K-row read in cycles (log scale). Rows: tron, the C program with the reading threads, the C program without."""
    kc = D.get("kc_a") or {}
    runs = kc.get("per_run") or []
    bh = D.get("by_half") or []
    s6 = (D.get("samples") or {}).get("i6") or {}
    cap = lambda pre: [v for lab, v in s6.items() if lab.startswith(pre)]
    rows = [("tron (the capture of item 4)",
             [100.0 * r["miss"] / r["n"] for r in runs if r["side"] == "slow"], [100.0 * r["miss"] / r["n"] for r in runs if r["side"] == "fast"],
             [x["wait_s"] for x in bh], [x["wait_f"] for x in bh], False,
             "one mark for each run (left) and for each engine and CPU half (right)", "range"),
            ("C program with the reading threads",
             [v["k"]["miss_pct"] for v in cap("slow")], [v["k"]["miss_pct"] for v in cap("fast")],
             [v["k"]["wait_per_load"] for v in cap("slow")], [v["k"]["wait_per_load"] for v in cap("fast")], True, "one mark for each capture", "mean"),
            ("C program without the reading threads",
             [v["k"]["miss_pct"] for v in cap("noload-slow")], [v["k"]["miss_pct"] for v in cap("noload-fast")],
             [v["k"]["wait_per_load"] for v in cap("noload-slow")], [v["k"]["wait_per_load"] for v in cap("noload-fast")], False, "one capture for each place", "mean")]
    top, row_h = 26.0, 15.0
    y_end = top + len(rows) * row_h
    h = y_end + 14
    b = ['<rect x="0" y="0" width="%d" height="%.0f" fill="#ffffff"/>' % (width, h)]
    xa0, xa1, xb0, xb1 = 204.0, 308.0, 456.0, 572.0
    allm = [v for r in rows for v in r[1] + r[2]]
    mhi = float(max(25, 5 * math.ceil(((max(allm) if allm else 25) + 0.5) / 5.0)))
    XA = lambda v: xa0 + (xa1 - xa0) * max(0.0, min(mhi, v)) / mhi
    allw = [v for r in rows for v in r[3] + r[4]]
    dec = float(max(3, math.ceil(math.log10(max(allw) + 1.0)))) if allw else 3.0
    XB = lambda v: xb0 + (xb1 - xb0) * max(0.0, min(dec, math.log10(max(1.0, v)))) / dec
    b.append(text(2, 9.5, "Sampled K-row reads, AMD CPU", 9.6, "start", INK, 600))
    b.append(mark(8, 18.5, "hollow"))
    b.append(text(15, 21.8, "at the fast place", 9.2))
    b.append(mark(98, 18.5, "filled"))
    b.append(text(105, 21.8, "at the slow place", 9.2))
    b.append(text(xa0, 9.5, "share that missed the first-level cache", 9.6, "start", INK, 600))
    b.append(text(xb0, 9.5, "mean wait of a read, cycles (log scale)", 9.6, "start", INK, 600))
    v = 0.0
    while v <= mhi + 1e-9:
        b.append(seg(XA(v), top - 2, XA(v), y_end, MUTED if v == 0 else RULE))
        b.append(text(XA(v), y_end + 10, "%.0f %%" % v if v else "0", 8.8, "middle", MUTED))
        v += 10.0
    for e in range(0, int(dec) + 1):
        b.append(seg(XB(10.0 ** e), top - 2, XB(10.0 ** e), y_end, MUTED if e == 0 else RULE))
        b.append(text(XB(10.0 ** e), y_end + 10, f_int(10 ** e), 8.8, "middle", MUTED))
    def rng(vv, d, form):
        if form == "mean" or len(vv) == 1:
            return r_half(sum(vv) / len(vv), d)
        lo_, hi_ = r_half(min(vv), d), r_half(max(vv), d)
        return lo_ if lo_ == hi_ else ("%s and %s" % (lo_, hi_) if len(vv) == 2 else "%s to %s" % (lo_, hi_))
    for i, (label, ms, mf, ws, wf, bold, how, form) in enumerate(rows):
        cy = top + i * row_h + row_h / 2
        if i:
            b.append(seg(0, cy - row_h / 2, width, cy - row_h / 2))
        b.append(text(2, cy + 3.4, label, 9.6, "start", INK, 600 if bold else 400))
        wt = 600 if bold else 400
        if not (ms and mf):
            b.append(text(xa0 + 4, cy + 3.4, NO_READOUT, 9.4, "start", MUTED))
        else:
            if abs(XA(max(ms)) - XA(min(mf))) > 9:
                b.append(seg(XA(sum(mf) / len(mf)), cy, XA(sum(ms) / len(ms)), cy, ORANGE, 2.0))
            for v in mf:
                b.append(mark(XA(v), cy, "hollow"))
            for v in ms:
                b.append(mark(XA(v), cy, "filled"))
            b.append(text(XA(max(ms + mf)) + 8, cy + 3.4, "%s %% against %s %%" % (rng(ms, 1, form), rng(mf, 1, form)), 9.4, "start", INK, wt))
        if not (ws and wf):
            b.append(text(xb0 + 4, cy + 3.4, NO_READOUT, 9.4, "start", MUTED))
        else:
            if abs(XB(max(ws)) - XB(min(wf))) > 9:
                b.append(seg(XB(sum(wf) / len(wf)), cy, XB(sum(ws) / len(ws)), cy, ORANGE, 2.0))
            for v in wf:
                b.append(mark(XB(v), cy, "hollow"))
            for v in ws:
                b.append(mark(XB(v), cy, "filled"))
            d = 0 if max(ws + wf) >= 100 else 1
            b.append(text(XB(max(ws + wf)) + 8, cy + 3.4, "%s against %s cycles" % (rng(ws, d, form), rng(wf, d, form)), 9.4, "start", INK, wt))
        b.append(hit(0, cy - row_h / 2, width, row_h, "%s, %s. Missed the first-level cache: %s %% of the K-row reads at the slow place against %s %% at the fast place. "
                     "Mean wait of a K-row read: %s cycles against %s cycles." % (label, how, ", ".join("%.2f" % v for v in ms) or "no value", ", ".join("%.2f" % v for v in mf) or "no value",
                                                                                ", ".join("%.2f" % v for v in ws) or "no value", ", ".join("%.2f" % v for v in wf) or "no value")))
    return svg(h, b, "Sampled K-row reads on the AMD CPU at the slow place against the fast place, for tron, for the C program with the reading threads and for the C "
                     "program without them: the share that missed the first-level cache, and the mean wait of a read in cycles on a log scale", width)


def chart_main(D, width=W1, plot_h=80.0):
    """Main chart of part 1. x: offset of the softmax array inside a 4 KiB page. One percent axis. Dark line with dots:
    tron's own scan (row loop time against its median over the offsets). Orange: the short C program kvmini4 (visit
    difference against W at its fast place, moved so that the median of its offsets is 0). Thin gray: the long program
    kvhello at level 4 (row loop part of the visit against the median setting)."""
    es = D.get("es_pct") or {}
    sc = D.get("km4_scan") or {}
    if not (es and sc):
        return chart_h4(D, width, plot_h)
    raw = {o: x["diff_pct"] for o, x in sc.items()}
    med = median(list(raw.values()))
    k4m = {o: v - med for o, v in raw.items()}
    kh = kcurve((D.get("h4") or {}).get("l4"))
    allv = list(es.values()) + list(k4m.values()) + list(kh.values())
    lo = float(math.floor(min(allv + [-2.0]) / 2.0) * 2)
    hi = float(math.ceil(max(allv + [6.0]) / 2.0) * 2)
    left, right, top = 40.0, 6.0, 21.0
    pw = width - left - right
    y0 = top + plot_h
    h = y0 + 27
    X = lambda off: left + pw * off / 4096.0
    Y = lambda v: y0 - plot_h * (max(lo, min(hi, v)) - lo) / (hi - lo)
    b = ['<rect x="0" y="0" width="%d" height="%.0f" fill="#ffffff"/>' % (width, h)]
    v = lo
    while v <= hi + 1e-9:
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (left, Y(v), left + pw, Y(v), MUTED if abs(v) < 1e-9 else RULE))
        b.append(text(left - 5, Y(v) + 3.2, ("%+.0f %%" % v) if abs(v) > 1e-9 else "median", 8.8, "end", MUTED))
        v += 2.0
    for off in range(0, 4097, 512):
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (X(off), y0, X(off), y0 + 3, MUTED))
        b.append(text(X(off), y0 + 12, f_int(off), 8.8, "start" if off == 0 else ("end" if off == 4096 else "middle"), MUTED))
    b.append(text(left + pw / 2, y0 + 24, "offset of the softmax array inside a 4 KiB page, bytes (the score array stays at one offset)", 9.2, "middle", MUTED))
    line = lambda pts, col, wd: '<polyline fill="none" stroke="%s" stroke-width="%.1f" stroke-linejoin="round" points="%s"/>' % (
        col, wd, " ".join("%.1f,%.1f" % (X(o), Y(pts[o])) for o in sorted(pts)))
    if kh:
        b.append(line(kh, GRAY, 1.1))
    b.append(line(k4m, ORANGE, 2.0))
    for o in sorted(k4m):
        b.append('<circle cx="%.1f" cy="%.1f" r="2.0" fill="%s" stroke="#ffffff" stroke-width="0.6"/>' % (X(o), Y(k4m[o]), ORANGE))
    b.append(line(es, INK, 1.5))
    for o in sorted(es):
        b.append('<circle cx="%.1f" cy="%.1f" r="2.1" fill="%s" stroke="#ffffff" stroke-width="0.7"/>' % (X(o), Y(es[o]), INK))
    c4, ch = corr(raw, {o: v for o, v in es.items()}), (D.get("ccorr") or (lambda s: None))((D.get("h4") or {}).get("l4"))
    items = [(INK, 1.5, True, "tron itself", 600),
             (ORANGE, 2.0, True, "short C program kvmini4" + ((": correlation %.3f with tron" % c4) if c4 is not None else ""), 600)]
    if kh:
        items.append((GRAY, 1.1, False, "long program kvhello, level 4" + ((": correlation %.3f" % ch) if ch is not None else ""), 400))
    lx = left + 2.0
    for col, wd, dot, lab, wt in items:
        b.append('<line x1="%.1f" y1="6" x2="%.1f" y2="6" stroke="%s" stroke-width="%.1f"/>' % (lx, lx + 18, col, wd))
        if dot:
            b.append('<circle cx="%.1f" cy="6" r="2.1" fill="%s"/>' % (lx + 9, col))
        b.append(text(lx + 23, 9.4, lab, 9.6, "start", INK, wt))
        lx += 23 + (5.7 if wt == 600 else 5.3) * len(lab) + 16
    # direct labels: the slow band that both have, and the second peak that tron lacks
    tm = D.get("tron_slow") or None
    if tm:
        xa, xb = X(tm[0]), X(tm[1])
        yb = top + 3.0
        b.append('<path d="M%.1f %.1f V%.1f H%.1f V%.1f" fill="none" stroke="%s" stroke-width="1"/>' % (xa, yb + 4, yb, xb, yb + 4, MUTED))
        b.append(text(xb + 6, yb + 4, "slow band %s to %s: in tron and in the program" % (f_int(tm[0]), f_int(tm[1])), 9.4, "start", INK, 600))
    second = sorted(o for o in k4m if tm and o > tm[1] and k4m[o] > 1.0 and es.get(o, 0.0) < 1.0 and o < 2816)
    if second:
        b.append(text(X(max(second)) + 8, Y(max(k4m[o] for o in second)) + 4, "second peak at %s: in the program only" % ranges(second, step=128), 9.4, "start", INK, 600))
    for o in sorted(k4m):
        tip = "softmax array at offset %s: kvmini4 %+.2f %% (visit against the fast place %+.2f %%)" % (f_int(o), k4m[o], raw[o])
        if o in es:
            tip += "; tron %+.2f %% (row loop time)" % es[o]
        if o in kh:
            tip += "; kvhello level 4 %+.2f %%" % kh[o]
        b.append(hit(X(o) - pw / 64.0, top, pw / 32.0, plot_h, tip))
    return svg(h, b, "Time for each offset of the softmax array, in percent against the median over the offsets: tron's own scan on the AMD CPU, the short C program kvmini4, "
                     "which follows tron's curve, and the long C program kvhello at level 4", width)


def chart_qrows(D, width=W1):
    """Part 1: left, one row for each number of query rows: the visit difference between the slow and the fast place of
    W on the AMD CPU and on the Intel CPU (one dot for each run, one axis), with the mean and the row loop time at the
    fast place written beside it. Right: the two rate tests on the AMD CPU, the part of the effect that is left
    against the row loop time as a multiple of the control."""
    QR, RT = D.get("qrows") or {"amd": {}, "intel": {}}, D.get("rate") or {}
    heads = sorted(set(QR["amd"]) | set(QR["intel"]), reverse=True)
    top, row_h = 24.0, 14.6
    y_end = top + max(5, len(heads)) * row_h
    h = y_end + 25
    b = ['<rect x="0" y="0" width="%d" height="%.0f" fill="#ffffff"/>' % (width, h)]
    # ---- left: one row for each number of query rows
    x0, x1 = 82.0, 200.0
    vals = [x["diff_pct"] for m in ("amd", "intel") for e in QR[m].values() for x in e["pairs"]]
    lo, hi = -2.0, float(max(12, 2 * math.ceil(((max(vals) if vals else 12) + 0.5) / 2.0)))
    X = lambda v: x0 + (x1 - x0) * (max(lo, min(hi, v)) - lo) / (hi - lo)
    v = lo
    while v <= hi + 1e-9:
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (X(v), top - 2, X(v), y_end, MUTED if abs(v) < 1e-9 else RULE))
        if abs(v) < 1e-9 or abs(v % 4) < 1e-9:
            b.append(text(X(v), y_end + 10, "0" if abs(v) < 1e-9 else ("%+.0f %%" % v), 8.8, "middle", MUTED))
        v += 2.0
    b.append(text((x0 + x1) / 2, y_end + 21, "visit time, slow place minus fast place", 9.0, "middle", MUTED))
    ca, ci = x1 + 9, x1 + 132
    left_end = ci + 119
    b.append('<circle cx="%.1f" cy="8" r="3.6" fill="%s"/>' % (ca + 4, ORANGE))
    b.append(text(ca + 12, 11.4, "AMD CPU", 9.6, "start", INK, 600))
    b.append('<circle cx="%.1f" cy="8" r="3.6" fill="%s"/>' % (ci + 4, BLUE))
    b.append(text(ci + 12, 11.4, "Intel CPU", 9.6, "start", INK, 600))
    b.append(text(4, 11.4, "the same 5 binaries, 24 threads", 9.6, "start", MUTED))
    if not heads:
        b.append(text(x0 + 4, top + 30, NO_READOUT, 9.8, "start", MUTED))
    mean = lambda vv: sum(vv) / len(vv)
    a16 = mean([x["fast"]["row"] for x in QR["amd"][16]["pairs"]]) if QR["amd"].get(16) and QR["amd"][16]["pairs"] else None
    match = None
    if a16:
        cand = [(abs(mean([x["fast"]["row"] for x in e["pairs"]]) - a16), n) for n, e in QR["intel"].items() if e["pairs"]]
        match = min(cand)[1] if cand else None
    D["qr_match"] = match
    for i, n in enumerate(heads):
        cy = top + i * row_h + row_h / 2
        if i:
            b.append('<line x1="0" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (cy - row_h / 2, left_end, cy - row_h / 2, RULE))
        b.append(text(4, cy + 3.5, "%d query row%s" % (n, "" if n == 1 else "s"), 10.0))
        tips = []
        for m, col, cx in (("intel", BLUE, ci), ("amd", ORANGE, ca)):
            e = QR[m].get(n)
            if not e or not e["pairs"]:
                b.append(text(cx, cy + 3.5, NO_READOUT, 9.4, "start", MUTED))
                continue
            for x in e["pairs"]:
                b.append('<circle cx="%.1f" cy="%.1f" r="3.6" fill="%s" stroke="#ffffff" stroke-width="1.2"/>' % (X(x["diff_pct"]), cy, col))
            row = mean([x["fast"]["row"] for x in e["pairs"]])
            bold = (m == "amd" and n == 16 and match is not None) or (m == "intel" and n == match)
            b.append(text(cx, cy + 3.5, "%+.2f %%, loop %s ns" % (mean([x["diff_pct"] for x in e["pairs"]]), f_int(row)), 9.6, "start", INK, 600 if bold else 400))
            tips.append("%s CPU: %s; row loop with W at the fast place %s ns" % ("AMD" if m == "amd" else "Intel", "; ".join(
                "run %d %+.2f %% (%+.1f ns)" % (j + 1, x["diff_pct"], x["diff_ns"]) for j, x in enumerate(e["pairs"])), " and ".join(f_num(x["fast"]["row"]) for x in e["pairs"])))
        b.append(hit(0, cy - row_h / 2, left_end, row_h, "%d query rows, 24 threads. %s" % (n, ". ".join(reversed(tips)))))
    # ---- right: the two rate tests
    rx0, rx1 = left_end + 40.0, width - 8.0
    ry0, ry1 = top + 12.0, y_end
    xm, ym = 4.5, 120.0
    RX = lambda m: rx0 + (rx1 - rx0) * (max(1.0, min(xm, m)) - 1.0) / (xm - 1.0)
    RY = lambda s: ry1 - (ry1 - ry0) * max(0.0, min(ym, s)) / ym
    b.append(text(rx0 - 28, 11.4, "AMD CPU, row loop slowed: effect left", 9.6, "start", INK, 600))
    for s in (0, 50, 100):
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (rx0, RY(s), rx1, RY(s), MUTED if s == 0 else RULE))
        b.append(text(rx0 - 4, RY(s) + 3, "%d %%" % s, 8.8, "end", MUTED))
    for m in (1, 2, 3, 4):
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (RX(m), ry1, RX(m), ry1 + 3, MUTED))
        b.append(text(RX(m), y_end + 10, "%d" % m, 8.8, "middle", MUTED))
    b.append(text((rx0 + rx1) / 2, y_end + 21, "row loop time, multiple of the control (1)", 9.0, "middle", MUTED))
    lays = sorted({th for f in RT.values() for th in f.get("layouts", {})})
    cols = {24: ORANGE, 48: AQUA}
    names = {24: "2 threads per cache group", 48: "4 threads"}
    lx = rx0 - 28
    any_pt = False
    for th in lays:
        col = cols.get(th, GRAY)
        pts = []
        for form in ("rate", "rate2"):
            lay = (RT.get(form) or {}).get("layouts", {}).get(th)
            for q in (lay or {}).get("points", []):
                if q["mult"] <= xm:
                    pts.append((q["mult"], q["share"], form, q))
        pts.sort(key=lambda p: p[0])
        if not pts:
            continue
        any_pt = True
        lab = names.get(th, "%d threads" % th)
        b.append('<line x1="%.1f" y1="21.5" x2="%.1f" y2="21.5" stroke="%s" stroke-width="2"/>' % (lx, lx + 16, col))
        b.append(text(lx + 20, 24.6, lab, 9.2, "start", INK))
        lx += 20 + 4.9 * len(lab) + 12
        b.append('<polyline fill="none" stroke="%s" stroke-width="1.4" stroke-linejoin="round" points="%s"/>' % (col, " ".join("%.1f,%.1f" % (RX(p[0]), RY(p[1])) for p in pts)))
        for mlt, sh, form, q in pts:
            if form == "rate":
                b.append('<circle cx="%.1f" cy="%.1f" r="3.0" fill="%s" stroke="#ffffff" stroke-width="1"/>' % (RX(mlt), RY(sh), col))
            else:
                b.append('<rect x="%.1f" y="%.1f" width="5.4" height="5.4" fill="%s" stroke="#ffffff" stroke-width="1"/>' % (RX(mlt) - 2.7, RY(sh) - 2.7, col))
            b.append(hit(RX(mlt) - 4, RY(sh) - 4, 8, 8, "%d threads, %s, delay %d: row loop %s ns = %.2f times the control, visit difference %s = %.0f %% of the control difference" % (
                th, "pause after every K row" if form == "rate" else "busy work inside every row", q["delay"], f_int(q["row"]), mlt, ns_list([x["diff_ns"] for x in q["runs"]]), sh)))
    if not any_pt:
        b.append(text(rx0 + 8, (ry0 + ry1) / 2, NO_READOUT, 9.8, "start", MUTED))
    gx = rx1 - 136
    b.append('<circle cx="%.1f" cy="%.1f" r="2.6" fill="%s"/>' % (gx, ry0 + 1, MUTED))
    b.append(text(gx + 7, ry0 + 4, "pause after each K row", 8.6, "start", INK))
    b.append('<rect x="%.1f" y="%.1f" width="5" height="5" fill="%s"/>' % (gx - 2.5, ry0 + 8.5, MUTED))
    b.append(text(gx + 7, ry0 + 14, "work inside each row", 8.6, "start", INK))
    ix = D.get("qr_intel16_x")
    if ix and ix <= xm:
        b.append('<path d="M%.1f %.1f l-4 7 h8 z" fill="%s"/>' % (RX(ix), ry1 - 7.5, BLUE))
        b.append('<path d="M%.1f %.1f l-3.4 6 h6.8 z" fill="%s"/>' % (gx, ry0 + 18.4, BLUE))
        b.append(text(gx + 7, ry0 + 24, "Intel CPU, 16 query rows: %.2f" % ix, 8.6, "start", INK))
    return svg(h, b, "Left: the visit time difference between the slow and the fast place of the array W for 16, 8, 4, 2 and 1 query rows, on the AMD CPU and on the Intel CPU, "
                     "with the row loop time. Right: the two rate tests on the AMD CPU, the part of the effect that is left when the row loop is slowed", width)


def table_rate(D):
    """Part 2: every point of the two rate tests."""
    RT = D.get("rate") or {}
    rows = []
    for form, name in (("rate", "pause after every K row"), ("rate2", "busy work after the dot products of every query row")):
        for th, lay in sorted((RT.get(form) or {}).get("layouts", {}).items()):
            for q in lay["points"]:
                rows.append([esc(name), str(th), str(q["delay"]), str(len(q["runs"])), " and ".join(f_num(x["fast"]["row"]) for x in q["runs"]), "%.2f" % q["mult"],
                             ns_list([x["diff_ns"] for x in q["runs"]]), pct_list([x["diff_pct"] for x in q["runs"]]), "%.0f %%" % q["share"]])
    if not rows:
        return "<p>%s</p>" % NO_READOUT
    return table(["Form of the busy work", "Threads", "Delay (iterations)", "Runs", "Row loop with W at the fast place, ns", "Multiple of the control", "Visit difference",
                  "Visit difference, %", "Share of the control difference"], rows, num_from=1)


def table_qrows(D):
    """Part 2: the query-row series of both machines."""
    QR = D.get("qrows") or {"amd": {}, "intel": {}}
    rows = []
    for n in sorted(set(QR["amd"]) | set(QR["intel"]), reverse=True):
        for m, name in (("amd", "AMD CPU (andoria-07)"), ("intel", "Intel CPU (delphi-3b35)")):
            e = QR[m].get(n)
            if not e:
                rows.append([str(n), name, NO_READOUT, "", "", "", "", ""])
                continue
            sc = e["scan"]
            rows.append([str(n), name, pct_list([x["diff_pct"] for x in e["pairs"]]) or "", ns_list([x["diff_ns"] for x in e["pairs"]]) or "",
                         " and ".join(f_num(x["fast"]["row"]) for x in e["pairs"]), " and ".join(f_num(x["slow"]["row"]) for x in e["pairs"]),
                         ("%s: %s" % (len(sc), f_rng(min(x["diff_pct"] for x in sc), max(x["diff_pct"] for x in sc)))) if sc else "none",
                         "; ".join("%s (row loop %s against %s ns)" % (pct_list([x["diff_pct"]]), f_num(x["slow"]["row"]), f_num(x["fast"]["row"])) for x in e["p48"]) or "none"])
    if not rows:
        return "<p>%s</p>" % NO_READOUT
    return table(["Query rows", "Machine", "Visit difference, 24 threads, each run", "The same in ns", "Row loop with W at the fast place, ns", "Row loop with W at the slow place, ns",
                  "Short scan: offsets, lowest and highest difference", "48 threads"], rows, num_from=2)


def chart_h4b(D, width=W):
    """Part 2: chain 4b. One row for each condition: the highest visit time difference over the offsets of W, in percent
    of the median setting. One axis. The count of slow settings by the rule stands at the right."""
    B, labels = D.get("h4b") or {}, D.get("h4b_labels") or {}
    tags = [t for t in H4B_ORDER if B.get(t)]
    vals = [B[t]["r"]["max_pct"] for t in tags]
    hi = float(2 * math.ceil((max(vals + [6.0]) + 0.5) / 2.0))
    x0, x1, top, row_h = 420.0, 640.0, 8.0, 15.0
    X = lambda v: x0 + (x1 - x0) * max(0.0, min(hi, v)) / hi
    y_end = top + max(1, len(tags)) * row_h
    h = y_end + 26
    b = ['<rect x="0" y="0" width="%d" height="%.0f" fill="#ffffff"/>' % (width, h)]
    v = 0.0
    while v <= hi + 1e-9:
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (X(v), top, X(v), y_end, MUTED if v == 0 else RULE))
        if int(round(v / 2.0)) % 2 == 0:
            b.append(text(X(v), y_end + 11, "%+.0f %%" % v if v else "0", 9.2, "middle", MUTED))
        v += 2.0
    b.append(text((x0 + x1) / 2, y_end + 22, "highest visit time over the offsets of W, against the median setting", 9.2, "middle", MUTED))
    if not tags:
        b.append(text(x0 + 4, top + 11, NO_READOUT, 9.8, "start", MUTED))
    for i, t in enumerate(tags):
        s = B[t]
        cy = top + i * row_h + row_h / 2
        ref = t in ("yt24", "yt24b")
        if i:
            b.append('<line x1="0" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="1"/>' % (cy - row_h / 2, width, cy - row_h / 2, RULE))
        b.append(text(4, cy + 3.5, labels.get(t, t) + (" (reference)" if t == "yt24" else (" (reference, repeat)" if t == "yt24b" else "")), 9.8, "start", INK, 600 if ref else 400))
        mx = s["r"]["max_pct"]
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (X(0), cy, X(mx), cy, ORANGE))
        b.append('<circle cx="%.1f" cy="%.1f" r="4" fill="%s" stroke="#ffffff" stroke-width="1.2"/>' % (X(mx), cy, ORANGE))
        note = "%+.2f %%, %s" % (mx, ("slow by the rule at %d offsets" % len(s["slow"])) if s["slow"] else "no slow offset")
        b.append(text(X(mx) + 9, cy + 3.5, note, 9.8, "start", INK, 600 if s["slow"] else 400))
        b.append(hit(0, cy - row_h / 2, width, row_h, "%s: median visit %s ns, lowest %+.2f %%, highest %+.2f %% at W = %s, slow settings: %s" % (
            labels.get(t, t), f_num(s["r"]["ref_tot_ns"]), s["r"]["min_pct"], mx, f_int(s["max_row"]["w"]), ranges(s["slow"], 128) if s["slow"] else "none")))
    return svg(h, b, "Chain 4b on the AMD CPU: the highest visit time over the offsets of the softmax array for each condition of the plain C program at level 4, in percent "
                     "of the median setting", width)


def table_h4_ladder(D):
    """The ladder of the plain C program: one row for each step, with the correlation of its row loop part with tron's scan."""
    H, cc = D.get("h4") or {}, D.get("ccorr") or (lambda s: None)
    es = {o: v["loop"] for o, v in (D.get("es") or {}).items()}
    spec = [("Level 3 (earlier chains): softmax step, V sums and result update in the form of the first program", H.get("l3")),
            ("Level 4: the step after the row loop makes tron's exact memory accesses", H.get("l4")),
            ("Level 5: level 4 plus tron's per-row code of the row loop", H.get("l5")),
            ("Level 6: level 5 in jobs that all threads start together, with the picked idle gap", H.get("l6")),
            ("Level 6 with tron's stack block (slot block, S and Q on the stack)", H.get("stack"))] + [("Side scan: " + lab, s) for lab, s in D.get("h4_side") or []]
    rows = []
    for label, s in spec:
        if not s:
            rows.append([esc(label), NO_READOUT, "-", "-", "-", "-"])
            continue
        c = cc(s)
        if c is None and es:
            c = corr(kcurve(s), es)
        rows.append([esc(label) + '<span class="sub">%s</span>' % code(s["tag"]), ("%.3f" % c) if c is not None else "-", f_num(s["r"]["ref_tot_ns"]),
                     "%+.2f" % s["r"]["min_pct"], "%+.2f" % s["r"]["max_pct"], esc(ranges(s["slow"]) if s["slow"] else "none")])
    return table(["Step (W moves alone, the exp results go to W)", "Correlation of the row loop part with tron's scan", "Median visit, ns", "Lowest, %", "Highest, %",
                  "Slow offsets of W by the rule"], rows)


def table_h4_curve(D):
    """Exact numbers of the main chart, for the offsets that tron's scan has."""
    H, es, raw = D.get("h4") or {}, D.get("es_pct") or {}, D.get("es") or {}
    l4, l3 = H.get("l4"), H.get("l3")
    if not es or not l4:
        return "<p>%s</p>" % NO_READOUT
    r4 = {e["w"]: e for e in l4["r"]["rows"]}
    k3 = kcurve(l3)
    rows = []
    for o in sorted(es):
        e = r4.get(o)
        rows.append([f_int(o), f_num(raw[o]["loop"]), "%+.2f" % es[o], "%.2f" % raw[o]["layer"], ("%+.2f" % e["k_pct"]) if e else "-", ("%+.2f" % e["tot_pct"]) if e else "-",
                     ("yes" if e["slow"] else "no") if e else "-", ("%+.2f" % k3[o]) if o in k3 else "-"])
    return table(["Offset of the softmax array", "tron: loop ticks for each visit", "tron: against the median, %", "tron: layer time, us", "Level 4: row loop part, %",
                  "Level 4: whole visit, %", "Level 4: slow by the rule", "Level 3: row loop part, %"], rows, 0)


def table_h4b(D):
    B, labels, cc = D.get("h4b") or {}, D.get("h4b_labels") or {}, D.get("ccorr") or (lambda s: None)
    rows = []
    for t in H4B_ORDER:
        s = B.get(t)
        if not s:
            rows.append([code(t), NO_READOUT, "-", "-", "-", "-", "-"])
            continue
        ref = (s["r"].get("ref") or {}).get("corr")
        rows.append([esc(labels.get(t, t)) + '<span class="sub">%s</span>' % code(s["tag"]), f_num(s["r"]["ref_tot_ns"]), "%+.2f" % s["r"]["min_pct"], "%+.2f" % s["r"]["max_pct"],
                     "%.2f" % s["r"]["mean_ci_pct"], esc(ranges(s["slow"], 128) if s["slow"] else "none"), ("%.3f" % ref) if ref is not None else "-"])
    return table(["Condition", "Median visit, ns", "Lowest, %", "Highest, %", "Mean interval, ± %", "Slow offsets of W by the rule", "Correlation with the level 4 scan of chain 4"], rows)


def table_pf(D, pre="c4"):
    c = (D.get("pf") or {}).get(pre)
    if not c:
        return "<p>%s</p>" % NO_READOUT
    cell = lambda p: ("%.2f" % p[0], "%.2f" % p[1], ("x %.2f%s" % (p[1] / p[0], "" if p[2] else " (runs overlap)")) if p[0] else "-") if p[0] is not None else ("-", "-", "-")
    rows = []
    for name, mem, hit2, hit3 in c["rows"]:
        rows.append([esc(name)] + list(cell(mem)) + list(cell(hit2)))
    for label, ev in (("All classes", "all"),):
        rows.append(["<b>%s</b>" % label] + list(cell(c["pair"]("l2_pf_miss_l2_l3." + ev))) + list(cell(c["pair"]("l2_pf_hit_l2." + ev))))
    for label, ev in (("Data reads that missed the second-level cache", "l2_cache_req_stat.ls_rd_blk_c"), ("Demand fills from memory", "ls_dmnd_fills_from_sys.dram_io_near"),
                      ("Prefetch fills of the first-level cache from memory", "ls_hw_pf_dc_fills.dram_io_near"), ("CPU cycles", "cycles")):
        rows.append([esc(label)] + list(cell(c["pair"](ev))) + ["-", "-", "-"])
    f, s = f_int(int(c["fast"])), f_int(int(c["slow"]))
    return table(["Prefetcher class (counts for each 1,000 stores)", "Requests that went to memory: W at %s (fast)" % f, "W at %s (slow)" % s, "slow / fast",
                  "Requests that found the line in the second-level cache: W at %s (fast)" % f, "W at %s (slow)" % s, "slow / fast"], rows)


def table_tlbctl(D):
    ctl = D.get("tlbctl")
    if not ctl:
        return "<p>%s</p>" % NO_READOUT
    words = {"ctl4k": "control: K and V rows on 4 KiB pages, W at the slow offset", "slow1g": "1 GiB pages, W at the slow offset", "fast1g": "1 GiB pages, W at the fast offset",
             "slow1g_b": "1 GiB pages, W at the slow offset (second capture)", "fast1g_b": "1 GiB pages, W at the fast offset (second capture)"}
    rows = []
    for lab, v in ctl.items():
        r0, b0 = (v.get("by_row") or {}).get("0") or {}, (v.get("by_block") or {}).get("0") or {}
        rows.append([esc(words.get(lab, lab)) + '<span class="sub">%s</span>' % code(os.path.basename(v.get("file", ""))), f_int(v["k"]["n"]), "%.4f" % v["k"]["l1tlb_pct"],
                     "%.4f" % v["k"]["l2tlb_pct"], ("%.2f" % b0["l1tlb_pct"]) if b0 else "-", ("%.2f" % r0["l1tlb_pct"]) if r0 else "-", ("%.2f" % r0["l2tlb_pct"]) if r0 else "-",
                     "%.4f" % v["v"]["l1tlb_pct"], "%.2f" % v["k"]["miss_pct"]])
    return table(["Capture of the simple program (level 3, 24 threads)", "Sampled K-row loads", "Missed the first-level TLB, %", "Also the second-level TLB, %",
                  "First block of 16 rows: first-level TLB, %", "Row 0 of a 4 KiB page: first-level TLB, %", "Row 0: second-level TLB, %", "V-row loads: first-level TLB, %",
                  "K-row loads that missed the first-level cache, %"], rows)


def table_decoy(D):
    """The decoy test: every build and thread count, with the row loop time at the two places of the real W."""
    dec = D.get("decoy")
    if not dec:
        return "<p>%s</p>" % NO_READOUT
    rows = []
    for th in D.get("decoy_threads") or []:
        for q, (words, order, place) in DECOY.items():
            secs = [x for x in dec["sections"] if x["program"] == q and x["threads"] == th and x["kind"] == "pair"]
            if not secs:
                continue
            what = words + ((", decoy array at the %s place" % place) if place else "")
            rows.append([esc(what) + '<span class="sub">%s %s</span>' % (code(q), esc(dec["bins"].get(q, ""))), str(th), str(len(secs)),
                         ", ".join(f_num(x["slow"]["row"]) for x in secs), ", ".join(f_num(x["fast"]["row"]) for x in secs),
                         ", ".join("%+.1f" % (x["slow"]["row"] - x["fast"]["row"]) for x in secs), ", ".join("%+.2f" % x["diff_pct"] for x in secs)])
    sl = next((x["slow"]["w"] for x in dec["sections"] if x.get("slow")), None)
    fa = next((x["fast"]["w"] for x in dec["sections"] if x.get("fast")), None)
    return table(["Build", "Threads", "Runs", "Row loop with the real W at %s, ns" % (f_int(sl) if sl is not None else "the slow place"),
                  "Row loop with the real W at %s, ns" % (f_int(fa) if fa is not None else "the fast place"), "Difference of the row loop, ns", "Difference of the visit, %"], rows)


def table_decoy_grid(D):
    """The 8 row loop times of the decoy builds with the higher thread count, by the place of the first and of the last softmax pass."""
    g = D.get("decoy_grid") or {}
    if not g:
        return "<p>%s</p>" % NO_READOUT
    rows = []
    for order, words in (("after", "Decoy pass after the real step (the decoy pass is the last one)"), ("before", "Decoy pass before the real step (the real step is the last one)")):
        cells = [f_num(g[(order, a, c)]) if (order, a, c) in g else "-" for a, c in (("fast", "fast"), ("slow", "fast"), ("slow", "slow"), ("fast", "slow"))]
        rows.append([esc(words)] + cells)
    return table(["Mean row loop time of 2 runs, ns", "first pass fast, last pass fast", "first pass slow, last pass fast", "first pass slow, last pass slow",
                  "first pass fast, last pass slow"], rows)


def table_kcap_runs(D):
    kc = D.get("kc_a") or {}
    runs = kc.get("per_run") or []
    if not runs:
        return "<p>%s</p>" % NO_READOUT
    rows = [[code(r["run"]), esc(r["side"] or "-"), f_int(r["n"]), f_int(r["miss"]), "%.3f" % (100.0 * r["miss"] / r["n"]), ("%.1f" % (100.0 * r["l2miss"] / r["miss"])) if r["miss"] else "-",
             f_int(r["l1tlb"]), "%.4f" % (100.0 * r["l1tlb"] / r["n"]), f_int(r["l2tlb"])] for r in runs]
    return table(["Run", "Side", "Sampled K-row loads", "Missed the first-level cache", "Share, %", "Of these: also missed the second-level cache, %", "Missed the first-level TLB",
                  "Share, %", "Missed the second-level TLB"], rows)


def table_kcap_pred(D):
    rows = D.get("kc_pred_rows") or []
    if not rows:
        return "<p>%s</p>" % NO_READOUT
    words = (D.get("kc_verdict") or {}).get("pred") or {}
    return table(["No.", "Prediction, in short (text of the capture record)", "Measured", "Verdict of the record", "Word of verdict.txt"],
                 [[r[0], md_inline(esc(r[1])), md_inline(esc(r[2])), md_inline(esc(r[3])), esc(words.get(int(r[0]), "-"))] for r in rows], 9)


def scan_panels(D, spec):
    panels = []
    for key, title in spec:
        x = D.get(key)
        panels.append({"title": title, "series": [scan_series(x)] if x else [], "notes": ([scan_note(x), (x["machine"], "slow: %s" % ranges(x["slow"]))] if x else [])})
    return panels


def chart_depends(D, width=W):
    """Part 2: what the effect of 24 threads depends on (chain 3e)."""
    spec = (("s24", ["S alone", "W and Q at 2,304"]), ("q24", ["Q alone", "S and W at 2,304"]), ("w24s512", ["W alone", "S and Q at 512"]),
            ("six4", ["W alone, 4 for each group", "24 threads on 6 cache groups"]), ("sw24", ["S moved, exp in place", "Q at 2,304"]))
    return chart_scans(scan_panels(D, spec), width, lo=-3.0, hi=3.0, plot_h=100.0,
                       aria="Level 3 of kvhello on the AMD CPU with 24 threads: visit time for each of 64 offsets against the median setting, for five choices of the moved array")


def chart_steps(D, width=W):
    """Part 2: one step of level 3 taken out for each scan (chain 3f), W alone, and the layout of tron main with the request."""
    spec = (("w24f3f", ["W alone", "no result update"]), ("w24f1f", ["W alone", "no V sums, no result update"]), ("w24f77", ["W alone", "no build of Q"]),
            ("w24f7b", ["W alone", "no fill of S with -inf"]), ("a24p", ["Layout of tron main", "with the prefetch request"]))
    return chart_scans(scan_panels(D, spec), width, lo=-3.0, hi=3.0, plot_h=100.0,
                       aria="Level 3 of kvhello on the AMD CPU with 24 threads: visit time for each of 64 offsets against the median setting, with one step taken out for each scan")


def chart_intervals(groups, unit, limit, lo, hi, step, aria, fmt="%+.2f", band_text=None, short="%", tick_fmt="%+.1f", verdict_dx=78, axis_text=""):
    """Interval chart (copy of the earlier generator, with the axis text as an argument). groups = [(title, [row])],
    row = dict(label, machine, mean, lo, hi, verdict, tip). The band from -limit to +limit is the range in which the
    rule says "same"."""
    x0, x1, row_h, top = 330.0, 640.0, 26, 46
    X = lambda v: x0 + (x1 - x0) * (max(lo, min(hi, v)) - lo) / (hi - lo)
    n = sum(len(rows) + 1 for _, rows in groups)
    h = top + n * row_h + 34
    b = ['<rect x="0" y="0" width="%d" height="%d" fill="#ffffff"/>' % (W, h)]
    if limit:
        b.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="%s"/>' % (X(-limit), top - 8, X(limit) - X(-limit), n * row_h + 8, BAND))
        b.append(text((X(-limit) + X(limit)) / 2, top - 14, band_text or ("inside %s %s: no difference of the size that counts" % (("±" + (fmt % limit).lstrip("+")), unit)), 10, "middle", MUTED))
    v = lo
    while v <= hi + 1e-9:
        b.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s" stroke-width="1"/>' % (X(v), top - (8 if limit else 0), X(v), top + n * row_h, RULE if abs(v) > 1e-9 else MUTED))
        b.append(text(X(v), top + n * row_h + 14, (tick_fmt % v) if abs(v) > 1e-9 else "0", 10, "middle", MUTED))
        v += step
    b.append(text((x0 + x1) / 2, top + n * row_h + 29, axis_text, 10, "middle", MUTED))
    y = top
    for title, rows in groups:
        b.append('<rect x="0" y="%d" width="%d" height="%d" fill="#ffffff"/>' % (y, W, row_h))
        b.append(text(8, y + 16, title, 11, "start", INK, 600))
        y += row_h
        for r in rows:
            c, cy = COLOR[r["machine"]], y + row_h / 2
            b.append(text(20, cy + 4, r["label"], 11))
            if r.get("mean") is None:
                b.append(text(x0 + 4, cy + 4, r.get("verdict", NO_READOUT), 11, "start", MUTED))
            else:
                b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (X(r["lo"]), cy, X(r["hi"]), cy, c))
                for e in (r["lo"], r["hi"]):
                    if lo <= e <= hi:
                        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (X(e), cy - 5, X(e), cy + 5, c))
                b.append('<circle cx="%.1f" cy="%.1f" r="5" fill="%s" stroke="#ffffff" stroke-width="2"/>' % (X(r["mean"]), cy, c))
                b.append(text(x1 + 12, cy + 4, (fmt % r["mean"]) + " " + short, 11, "start", INK, 600))
                b.append(text(x1 + verdict_dx, cy + 4, r["verdict"], 11, "start", INK))
                b.append(hit(0, y, W, row_h, r["tip"]))
            y += row_h
    return svg(h, b, aria)


# ---- tables and sections of part 2 ---------------------------------------------------------------------------------
def code(s):
    return "<code>%s</code>" % esc(s)


# The words of the read-out rule. The record and the read-out files write the left word, the page writes the right one.
VERDICT = {"open": "undecided", "same": "no difference of the size that counts", "no loss of the yardstick size": "no loss of the size that counts"}
VSHORT = {"open": "undecided", "same": "no difference", "no loss of the yardstick size": "no loss"}


def vword(w):
    return VERDICT.get(w, w)


def table_fix(D):
    fq = D["fq"] or {}
    rows = []
    for key, label in (("T_on", "AMX on, 4 users"), ("X_on", "AMX on, 16 users"), ("T_off", "AMX off, 4 users"), ("X_off", "AMX off, 16 users")):
        c = fq.get("part1", {}).get(key, {})
        final = D["fq_valid"] and c.get("complete")
        cells = [esc(label), "%d of %d" % (c.get("pairs", 0), D["fq_pairs_planned"] or 0)]
        for q in ("layer", "rate"):
            r = c.get(q, {})
            if "mean" in r:
                cells += ["%.3f against %.3f" % (r["mean_first"], r["mean_second"]), f_ival(r), esc(vword(r.get("word", ""))) if final else "interim: not a verdict"]
            else:
                cells += [NO_READOUT, NO_READOUT, NO_READOUT]
        rows.append(cells)
    return table(["Condition", "Pairs done", "Layer time, fix against base (us)", "Difference", "Word of the rule", "Decode rate, fix against base (tokens/s for each user)",
                  "Difference", "Word of the rule"], rows)


def table_desk(D):
    d = D["desk"]
    v = lambda side, f: f(d[side]) if d.get(side) else NO_READOUT

    def safe(f):
        def g(x):
            try:
                return f(x)
            except (TypeError, KeyError, IndexError):
                return NO_READOUT
        return g
    rows = [
        ["Program checksum (sha256, first 16 digits)", safe(lambda x: code(x["sha"][0])), None],
        ["Thread-local block", safe(lambda x: f_int(int(x["tls"][0])) + " bytes"), None],
        ["Attention kernel of the Muse Glimmer model", safe(lambda x: "%s bytes, %s instructions" % (f_int(int(x["kernel"][0])), f_int(int(x["kernel"][1])))), None],
        ["Stack frame of the kernel", safe(lambda x: f_int(int(x["kernel"][2])) + " bytes"), None],
        ["Score array and query copies, bytes above the stack pointer", safe(lambda x: "%s and %s" % (f_int(int(x["at"][0])), f_int(int(x["at"][1])))), None],
        ["Predicted offset of both arrays (from the frame and the thread-local block)", safe(lambda x: "%s and %s" % (f_int(int(x["pred"][0])), f_int(int(x["pred"][1])))), None],
        ["Measured offset of both arrays (one position run, stack pointers of the worker threads)",
         safe(lambda x: "%s and %s (%s samples in the loop, %s threads)" % (", ".join(f_int(int(k)) for k in x["pos"]["s_pages_offset"]), ", ".join(f_int(int(k)) for k in x["pos"]["dot_q_offset"]),
                                                                              f_int(x["pos"]["loop_lines"]), f_int(x["pos"]["loop_threads"]))), None],
        ["Prefetch instructions in the kernel", safe(lambda x: f_int(x["prefetch"])), None],
        ["Instructions of the loop for each key token", safe(lambda x: f_int(x["loop"])), None],
        ["Stack frame of the llama-3.1-8b kernel", safe(lambda x: f_int(x["llama_frame"]) + " bytes"), None],
    ]
    out = [[esc(r[0]), v("base", r[1]), v("fix", r[1])] for r in rows]
    blk = d.get("block")
    out.append(["Dot-product block (addresses and registers masked)", "%s instructions" % blk[1] if blk else NO_READOUT, ("%s instructions: %s" % (blk[2], blk[0])) if blk else NO_READOUT])
    out.append(["Kernel lines that differ (every memory operand and register masked)", "-", f_int(d["diff_lines"]) if d.get("diff_lines") is not None else NO_READOUT])
    return table(["Property", "Base build", "Fix build"], out)


def table_amx(D):
    rows = []
    for a in D["amx_earlier"]:
        rows.append([esc(a["what"]), f_int(a["pairs"]), "%.2f against %.2f us" % (a["a"], a["b"]), "%+.2f %% (%+.2f to %+.2f %%)" % (a["mean"], a["lo"], a["hi"]), esc(vword(a["word"]))])
    return table(["What differed between the two sides (AMX on, no prefetch request)", "Pairs", "Layer time", "Difference", "Word of the rule"], rows)


CONTRASTS = (("A0-B0", "slow offset against fast offset, no request"), ("A8-A0", "the request at the slow offset"), ("B8-B0", "the request at the fast offset"))


def table_amx_new(D):
    fq = D["fq"] or {}
    rows = []
    for cell, users in (("T", "4 users"), ("X", "16 users")):
        c = fq.get("part2", {}).get(cell, {})
        final = D["fq_valid"] and c.get("complete")
        for con, label in CONTRASTS:
            k = c.get("contrasts", {}).get(con, {})
            cells = ["%s: %s" % (users, label), "%d of %d" % (c.get("rounds", 0), D["fq_rounds_planned"] or 0)]
            for q in ("layer", "rate"):
                r = k.get(q, {})
                cells += ([f_ival(r), esc(vword(r.get("word", ""))) if final else "interim: not a verdict"] if "mean" in r else [NO_READOUT, NO_READOUT])
            rows.append(cells)
    return table(["Comparison (probe build, AMX on)", "Rounds done", "Layer time", "Word of the rule", "Decode rate", "Word of the rule"], rows)


def intervals_amx(D):
    """Part 2 chart: every layer time comparison with AMX on, on one percent axis."""
    fq = D["fq"] or {}
    g1 = [{"label": (a.get("short") or a["what"])[:1].upper() + (a.get("short") or a["what"])[1:], "machine": "intel", "mean": a["mean"], "lo": a["lo"], "hi": a["hi"], "verdict": VSHORT.get(a["word"], a["word"]),
           "tip": "%s: %+.3f %% (%+.3f to %+.3f %%), %d pairs" % (a["what"], a["mean"], a["lo"], a["hi"], a["pairs"])} for a in D["amx_earlier"]]
    groups = [("Stored tests of 2026-12-01, no prefetch request", g1)]
    for cell, users in (("T", "4 users"), ("X", "16 users")):
        c = fq.get("part2", {}).get(cell, {})
        final = D["fq_valid"] and c.get("complete")
        rows = []
        for con, label in CONTRASTS:
            r = c.get("contrasts", {}).get(con, {}).get("layer", {})
            if "mean" in r:
                rows.append({"label": label[:1].upper() + label[1:], "machine": "intel", "mean": r["mean"], "lo": r["lo"], "hi": r["hi"],
                             "verdict": VSHORT.get(r.get("word", ""), r.get("word", "")) if final else "interim", "tip": "%s, %s: %+.3f %% (%+.3f to %+.3f %%), %d rounds" % (
                                 users, label, r["mean"], r["lo"], r["hi"], r["n"])})
            else:
                rows.append({"label": label[:1].upper() + label[1:], "machine": "intel", "mean": None,
                             "verdict": NO_READOUT + ((" (%d of %d rounds done)" % (c.get("rounds", 0), D["fq_rounds_planned"] or 0)) if c.get("rounds") else "")})
        groups.append(("New runs of the probe build, %s" % users, rows))
    return chart_intervals(groups, "%", D["t_layer"], -2.0, 2.0, 0.5, "Layer time differences on the Intel CPU with AMX on: three stored tests without the prefetch request, "
                           "and the new runs of the probe build with and without it", axis_text="layer time, first side minus second side, percent of the second side")


def table_krow(D):
    rows = []
    for (host, side), s in D["krow"].items():
        if not s:
            rows.append(["%s, %s offset" % (host, side)] + [NO_READOUT] * 8)
            continue
        pc = lambda k: "%s (%.2f %%)" % (f_int(s[k]), 100.0 * s[k] / s["n"])
        rows.append(["%s, %s offset" % (host, side), f_int(s["n"]), pc("L1 hit"), pc("L2 hit"), pc("L3 hit"), pc("RAM hit"), "%.2f %%" % (100.0 * s["miss"] / s["n"]),
                     "%s (%.3f %%)" % (f_int(s["l2tlb"]), 100.0 * s["l2tlb"] / s["n"]), "%s (%.3f %%)" % (f_int(s["walks"]), 100.0 * s["walks"] / s["n"]), "%.1f" % s["wait"]])
    return table(["Machine and side", "Sampled K-row reads", "From the first-level cache", "From the second-level cache", "From the third-level cache", "From memory",
                  "Missed the first-level cache", "Needed the second-level TLB", "Needed a page walk", "Wait for each read, cycles"], rows)


def table_page_shift(D):
    ps = D["page_shift"]
    rows = []
    for r in ps.get("rows", []):
        us = ps.get("us", {}).get(r["shift"])
        rows.append([f_int(r["shift"]), ("%+.2f us" % us) if us is not None else NO_READOUT, "%s and %s" % (f_int(r["t4_a"]), f_int(r["t4_b"])), "%+d" % r["t4_d"],
                     ("%+.2f us" % (r["t4_d"] / ps["ticks_per_us"])) if ps.get("ticks_per_us") else "-", "%+d" % r["t5_d"]])
    return table(["Shift of the score array, whole pages of 4 KiB", "Layer time, offset 512 minus offset 2,304 (state row of the record)",
                  "Layer period of the decode steps at 512 and at 2,304, ticks (result text)", "Difference, ticks", "Difference at 2,400 ticks for each us",
                  "Join wait for each job, difference in ticks"], rows)


EVENTS = (("visit", "Visit time from the program, ns"), ("cycles", "CPU cycles"), ("instructions", "Instructions"),
          ("ex_no_retire.load_not_complete", "Cycles without a retirement while the oldest operation waits for load data"),
          ("l2_cache_req_stat.ls_rd_blk_c", "Data reads that missed the second-level cache"),
          ("ls_dmnd_fills_from_sys.all", "Cache lines that a load fetched by demand"), ("ls_dmnd_fills_from_sys.dram_io_near", "Of these: from memory"),
          ("ls_hw_pf_dc_fills.all", "Cache lines that the hardware prefetchers fetched"), ("ls_hw_pf_dc_fills.dram_io_near", "Of these: from memory"),
          ("l2_pf_miss_l2_l3.l1_stream", "Requests of the first-level stream prefetcher that missed the second-level and the third-level cache"),
          ("ls_l1_d_tlb_miss.all", "Misses of the first-level data TLB"), ("ls_l1_d_tlb_miss.all_l2_miss", "Page walks (misses of both TLB levels)"),
          ("l2_pf_hit_l2.l1_stride", "Requests of the first-level stride prefetcher that hit the second-level cache"),
          ("de_dis_dispatch_token_stalls1.store_queue_rsrc_stall", "Stalls of the dispatch for a full store queue"),
          ("ls_bad_status2.stli_other", "Loads stopped by an older store that cannot forward"))


def table_counters(D, lev):
    c = D["counters"].get(lev)
    if not c:
        return "<p>%s</p>" % NO_READOUT
    d, tab = c
    offs = [str(o) for o in d["offsets"]]
    ref = str(d["ref"])
    rows = []
    for ev, label in EVENTS:
        if ev == "visit":
            rows.append([esc(label)] + [f_num(d["visit_ns"][o]) for o in offs] + ["-"])
            continue
        if ev not in tab:        # this chain did not count the event
            continue
        m, sep = tab[ev]["mean"], tab[ev]["sep"]
        fmt = "%.4f" if max(m.values()) < 1 else ("%.2f" if max(m.values()) < 1000 else "%.0f")
        cells = [("{:,.0f}".format(m[o]) if fmt == "%.0f" else fmt % m[o]) if o in m else "-" for o in offs]
        seps = [f_int(int(o)) for o in offs if sep.get(o)]
        rows.append([esc(label) + '<span class="sub">%s</span>' % code(ev)] + cells + [("yes: " + ", ".join(seps)) if seps else "no"])
    return table(["Event for each 1,000 stores"] + ["Offset %s%s" % (f_int(int(o)), " (reference)" if o == ref else "") for o in offs] + ["Separated from the reference"], rows)


def table_samples(D):
    rows = []
    for lev in ("L1", "L2", "L3"):
        d = D["samples"].get(lev)
        if not d:
            rows.append(["Level %s" % lev[1]] + [NO_READOUT] * 7)
            continue
        for label, v in d.items():
            k = v["k"]
            off = re.sub(r"\D", "", label)
            rows.append(["Level %s, offset %s" % (lev[1], f_int(int(off))), f_int(k["n"]), "%.2f %%" % k["miss_pct"], "%.1f %%" % k["l2miss_pct_of_miss"], "%.1f" % k["miss_lat"],
                         "%.1f" % k["wait_per_load"], "%.4f %%" % k["l1tlb_pct"], "%.4f %%" % k["l2tlb_pct"]])
    return table(["Capture", "Sampled K-row reads", "Missed the first-level cache", "Of these: also missed the second-level cache", "Wait of such a miss, cycles",
                  "Miss wait for each read, cycles", "Missed the first-level TLB", "Missed the second-level TLB"], rows)


def table_samples2(D, lev="L3b"):
    """A sample chain of kvhello: the K-row loads of every capture, all blocks and each block of 16 rows, and the V-row loads."""
    d = D["samples"].get(lev)
    if not d:
        return "<p>%s</p>" % NO_READOUT
    rows = []
    for label, v in d.items():
        off = re.search(r"-o(\d+)", v.get("file", ""))
        name = "%s%s" % (label, (", W at %s" % f_int(int(off.group(1)))) if off else "")
        parts = [("K rows, all", v["k"])] + [("K rows, block %d" % (int(b) + 1), v["by_block"][b]) for b in sorted(v["by_block"])] + [("V rows", v["v"])]
        for what, k in parts:
            rows.append([esc(name), esc(what), f_int(k["n"]), "%.2f %%" % k["miss_pct"], "%.0f %%" % k["l2miss_pct_of_miss"], "%.0f" % k["miss_lat"],
                         "%.1f" % k["wait_per_load"], "%.4f %%" % k["l1tlb_pct"], "%.4f %%" % k["l2tlb_pct"]])
    return table(["Capture", "Loads", "Sampled loads", "Missed the first-level cache", "Of these: also missed the second-level cache", "Wait of such a miss, cycles",
                  "Miss wait for each load, cycles", "Missed the first-level TLB", "Missed the second-level TLB"], rows, num_from=2)


def table_blocks(D):
    blk, sw, fw = D["blocks"], D.get("slow_w"), D.get("fast_w")
    rows = []
    for key, label in (("run1", "W alone, run 1"), ("run2", "W alone, repeat"), ("req", "W alone, with a prefetch request 8 rows ahead")):
        b = blk.get(key)
        if not b or sw not in b or fw not in b:
            rows.append([label] + [NO_READOUT] * 7)
            continue
        a, f = b[sw], b[fw]
        lat = [e["later"] for e in b.values()]
        rows.append([label, "%.1f and %.1f" % (a["b"][0], f["b"][0]), "%+.2f %%" % (100.0 * (a["b"][0] / f["b"][0] - 1.0)), "%.1f and %.1f" % (a["later"], f["later"]),
                     "%+.2f %%" % (100.0 * (a["later"] / f["later"] - 1.0)), "%.1f to %.1f" % (min(lat), max(lat)), "%.1f and %.1f" % (a["k"], f["k"]), f_int(a["n"])])
    return table(["Scan (24 threads, S and Q at 2,304)", "First block of 16 rows at W = %s and %s, ns" % (f_int(sw or 0), f_int(fw or 0)), "Difference", "Mean of the later three blocks, ns",
                  "Difference", "Later blocks over all 64 offsets, ns", "Whole row loop for each visit, ns", "Repetitions"], rows)


def table_map(D):
    maps = D.get("maps") or []
    if not maps:
        return "<p>%s</p>" % NO_READOUT
    rows = []
    for x in maps:
        s_off = x["s"]
        dist = sorted({(w - s_off) % 4096 for w in x["slow"]})
        tot = [e["tot_pct"] for e in x["rows"]]
        rows.append([f_int(s_off), f_rng(min(tot), max(tot)), "±%.2f" % x["mean_ci_pct"], ranges(x["slow"]), ranges(dist), ranges(x["fast"])])
    return table(["Offset of S and Q", "Lowest and highest setting of W", "Mean interval, %", "Slow offsets of W", "Distance of the slow offsets above S, bytes",
                  "Fast offsets of W"], rows)


def table_scans(D, machine):
    rows = []
    for s in sorted([s for s in D["scans"] if s["machine"] == machine], key=lambda s: (s["start"], s["json"], s["tag"])):
        prog, moved, other = scan_words(s)
        r = s["r"]
        rows.append([code(s["tag"]) + '<span class="sub">%s</span><span class="sub">%s</span>' % (esc(s["json"]), esc(s["start"][11:16] + " UTC" if s["start"] else "")),
                     esc(prog), esc(s["cfg"].get("threads", "")) + '<span class="sub">%s</span>' % esc(placement(s)), esc(moved), esc(other), f_num(r["ref_tot_ns"]),
                     f_rng(r["min_pct"], r["max_pct"]), "±%.2f" % r["mean_ci_pct"],
                     "%d%s" % (len(s["slow"]), (": " + ranges(s["slow"])) if s["slow"] else ""), "%d%s" % (len(s["fast"]), (": " + ranges(s["fast"])) if s["fast"] else "")])
    if not rows:
        return "<p>%s</p>" % NO_READOUT
    return '<div class="scans">%s</div>' % table(["Scan, read-out file, start", "What a visit does", "Threads", "Arrays moved", "Other conditions", "Median visit, ns",
                                                  "Lowest and highest setting", "Mean interval, %", "Slow settings: count and offsets", "Fast settings: count and offsets"], rows, num_from=99)


def table_load(D):
    rows = []
    for s in D["snaps"]:
        f = lambda v: ("%.1f %% (%d CPUs above 50 %%)" % v) if v else "-"
        sh = s.get("short")
        if sh:
            # the short form gives the busy share of each socket and of all CPUs, and no value for our CPUs alone
            rows.append(["delphi-3b35", esc(s["time"].replace("T", " ").replace("Z", " UTC")), "load snapshot over 10 s, short form",
                         "%.2f %% (all CPUs %.2f %%%s)" % (sh["busy_node0"], sh["busy_all"], (", load average %.2f" % sh["loadavg"]) if "loadavg" in sh else ""),
                         "%.2f %%" % sh["busy_node1"], "-", code(s["file"])])
            continue
        rows.append(["delphi-3b35", esc(s["time"].replace("T", " ").replace("Z", " UTC")), "load snapshot over 10 s", f(s.get("socket0")), f(s.get("socket1")),
                     ("%.1f %%" % s["our-app-cores"][0]) if s.get("our-app-cores") else "-", code(s["file"])])
    facts = D["facts"]
    for m, host in (("intel", "delphi-3b35"), ("amd", "andoria-07")):
        fs = [f for f in facts if f["machine"] == m and f["ours_mean"] is not None]
        if not fs:
            continue
        if m == "intel":
            groups = [("kvhello chain 1", fs)]
        else:
            looks = [k for k in D["looks"]]
            groups = []
            for i, lk in enumerate(looks):
                end = looks[i + 1]["time"] if i + 1 < len(looks) else "9999"
                inside = [f for f in fs if lk["time"] <= (f["start"] or "") < end]
                groups.append((lk, inside))
        for g, inside in groups:
            if isinstance(g, str):
                when, what, extra, src = inside[0]["start"], g, "-", "%d facts files" % len(inside)
            else:
                when, what = g["time"], g["what"]
                extra = "load average %s" % g["loadavg"] if g["loadavg"] else "-"
                if g["others"] is not None:
                    extra += "; %d processes of other users above 1 %% CPU" % g["others"]
                if g["busy_other"] is not None:
                    extra += "; %s busy processes of other accounts" % g["busy_other"]
                src = g["file"] + ("; %d facts files" % len(inside) if inside else "")
            if inside:
                om = [float(f["ours_mean"]) for f in inside]
                ox = [float(f["ours_max"]) for f in inside if f["ours_max"]]
                am = [float(f["all_mean"]) for f in inside if f["all_mean"]]
                busy = "%d run blocks: our CPUs %.2f to %.2f %% busy (highest single CPU %.2f %%), all CPUs %.2f to %.2f %%" % (
                    len(inside), min(om), max(om), max(ox) if ox else float("nan"), min(am) if am else float("nan"), max(am) if am else float("nan"))
            else:
                busy = "no kvhello run block with a facts file after this look"
            rows.append([host, esc((when or "").replace("T", " ").replace("Z", " UTC")), esc(what), esc(extra), esc(busy), "-", code(src)])
    return table(["Machine", "Time", "What", "CPU socket 0 / state at the look", "CPU socket 1 / CPU use directly before the run blocks", "Our CPUs", "Files"], rows, num_from=99)


# ---- CSS and script (copies of the earlier generator and of its two-part layout, with the prompt quote added) ------
CSS = """
/* Layout: one reading column of 900 px, charts at full column width. One light theme (the rule of this project). */
:root { --bg: #fbfcfd; --ink: #1b1f24; --muted: #5b6570; --rule: #dfe4ea; --panel: #ffffff; --note: #f3f6f9;
  --intel: #257de0; --amd: #f47230;
  --body: "Inter", system-ui, -apple-system, "Segoe UI", sans-serif; --display: "Space Grotesk", "Inter", system-ui, sans-serif; }
body { background: var(--bg); color: var(--ink); font-family: var(--body); font-size: 15px; line-height: 1.55; }
.wrap { max-width: 900px; margin: 0 auto; padding-block: 28px 56px; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); display: flex; flex-direction: column; gap: 26px; }
header { display: flex; flex-direction: column; gap: 8px; }
h1 { font-family: var(--display); font-size: 28px; line-height: 1.2; margin: 0; text-wrap: balance; }
h2 { font-family: var(--display); font-size: 19px; margin: 0 0 8px; text-wrap: balance; }
section { display: flex; flex-direction: column; gap: 10px; min-width: 0; }
p { margin: 0; max-width: 72ch; } ul, ol { margin: 0; padding-left: 20px; max-width: 72ch; } li { margin: 3px 0; }
.meta { color: var(--muted); font-size: 13px; }
.short { background: var(--note); border-left: 4px solid var(--intel); padding: 12px 16px; border-radius: 4px; gap: 4px; }
figure { margin: 0; background: var(--panel); border: 1px solid var(--rule); border-radius: 6px; padding: 14px; display: flex; flex-direction: column; gap: 8px; min-width: 0; }
figure svg { width: 100%; height: auto; display: block; font-family: var(--body); font-variant-numeric: tabular-nums; min-width: 640px; }
figcaption { color: var(--muted); font-size: 13px; }
.take { font-weight: 600; }
.legend { display: flex; gap: 18px; flex-wrap: wrap; font-size: 13px; }
.legend span::before { content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 6px; background: var(--c); }
.scroll { overflow-x: auto; }
table { border-collapse: collapse; font-size: 13px; font-variant-numeric: tabular-nums; width: 100%; }
th, td { text-align: left; padding: 5px 10px 5px 0; border-bottom: 1px solid var(--rule); vertical-align: top; }
th { font-weight: 600; }
td.num, th.num { text-align: right; }
td.num { white-space: nowrap; }
td .sub { display: block; color: var(--muted); font-size: 12px; }
th:first-child, td:first-child { min-width: 200px; }
details { border: 1px solid var(--rule); border-radius: 6px; padding: 8px 14px; background: var(--panel); }
details > ul, details > div { margin-top: 10px; }
summary { cursor: pointer; font-weight: 600; }
pre { margin: 0; font-size: 12.5px; line-height: 1.4; background: var(--note); padding: 10px 12px; border-radius: 4px; overflow-x: auto; }
#tip { position: fixed; pointer-events: none; background: var(--ink); color: #ffffff; font-size: 12px; padding: 6px 9px; border-radius: 4px; max-width: 320px; z-index: 5; }
.hit:hover { fill-opacity: 0.06; fill: #1b1f24; }
.cell:hover { stroke: #1b1f24; stroke-width: 1.2; }
pre.code { font-size: 11.4px; line-height: 1.42; } pre.code .ln, pre.code .skip { color: var(--muted); }
code { font-size: 12.5px; background: var(--note); padding: 1px 4px; border-radius: 3px; overflow-wrap: anywhere; }
blockquote { margin: 0; }
.warn { border-left: 4px solid #b3261e; background: var(--note); padding: 8px 14px; border-radius: 4px; }
/* The two-part layout. Part 1 has the text width of a letter page (720 px) on the screen too, so the screen shows
   the line breaks of the print. */
.part1 { font-size: 11.5px; line-height: 1.15; display: flex; flex-direction: column; gap: 2px; background: var(--panel);
  border: 1px solid var(--rule); border-radius: 6px; padding: 22px 26px 16px; max-width: 774px; box-sizing: border-box; min-width: 0; }
.part1 p, .part1 ul, .part1 ol { max-width: none; }
.part1 ul { padding-left: 15px; } .part1 ol { padding-left: 19px; } .part1 li { margin: 0; }
.part1 header { gap: 2px; } .part1 h1 { font-size: 17px; line-height: 1.18; } .part1 .meta { font-size: 10.5px; line-height: 1.3; }
.part1 h2 { font-size: 12px; line-height: 1.18; margin: 0; text-wrap: wrap; break-after: avoid; }
.part1 section { gap: 2px; }
.part1 section.item { border-top: 1px solid var(--rule); padding-top: 1px; }
.part1 .short { padding: 4px 11px 5px; gap: 1px; } .part1 .short h2 { border: 0; padding: 0; margin: 0; }
.part1 .runin { display: block; } .part1 .runin h2 { display: inline; } .part1 .runin h2::after { content: ". "; } .part1 .runin p { display: inline; }
.part1 figure { padding: 3px 8px 3px; gap: 1px; break-inside: avoid; }
.part1 figure svg { min-width: 600px; font-variant-numeric: tabular-nums; }
.part1 figcaption { font-size: 10.2px; line-height: 1.2; }
.part1 .take { font-size: 10.6px; line-height: 1.2; }
.part1 figcaption .take { color: var(--ink); }
.part1 .legend { font-size: 10.5px; gap: 14px; } .part1 .legend span::before { width: 8px; height: 8px; margin-right: 5px; }
.part1 details { padding: 0 12px; font-size: 10.6px; } .part1 details > ul { margin-top: 5px; }
.prn, .printonly { display: none; }
.part1 code { font-size: 11px; }
.part1 table.mini { font-size: 11.5px; line-height: 1.15; table-layout: fixed; }
.part1 table.mini th, .part1 table.mini td { padding: 1px 8px 1px 0; vertical-align: top; text-align: left; border-bottom: 1px solid var(--rule); }
.part1 table.mini th { font-weight: 600; color: var(--muted); } .part1 table.mini tr:last-child td { border-bottom: 0; }
.prompt { border-left: 3px solid var(--muted); background: var(--note); border-radius: 3px; padding: 3px 11px 3px; font-size: 10px; line-height: 1.2;
  columns: 3; column-gap: 16px; break-inside: avoid; }
.part1 .split { display: grid; grid-template-columns: 56% 1fr; column-gap: 10px; align-items: start; }
.part1 .split figure svg { min-width: 0; }
.part1 .split.s2 { grid-template-columns: 55% 1fr; }
.part1 a { color: inherit; } .nb { white-space: nowrap; }
.part1 .t4 { float: right; width: 47%; margin: 1px 0 2px 12px; }
.prompt .pt { font-weight: 600; column-span: all; margin-bottom: 3px; }
.prompt p { margin: 0 0 2px; } .prompt ul { margin: 0 0 2px; padding-left: 10px; } .prompt li { margin: 0; }
.prompt p.q { border-left: 2px solid var(--muted); padding-left: 5px; color: var(--muted); }
.prompt code, .ask code { font-size: inherit; background: none; padding: 0; color: var(--muted); }
.ask { border-left: 3px solid var(--muted); padding: 0 0 0 8px; font-size: 10.2px; line-height: 1.22; break-after: avoid; }
.ask .pt { font-weight: 600; } .ask .q { color: var(--muted); } .ask .li { margin-left: 2px; }
.endpart { display: flex; align-items: center; gap: 12px; font-family: var(--display); font-weight: 600; font-size: 12.6px; margin-top: 1px; break-inside: avoid; }
.endpart::before, .endpart::after { content: ""; flex: 1; border-top: 2px solid var(--ink); }
.parthead { display: flex; flex-direction: column; gap: 6px; }
.parthead h2 { font-size: 24px; margin: 0; }
h3 { font-family: var(--display); font-size: 15px; margin: 6px 0 0; }
.tag { display: inline-block; font-family: var(--body); font-size: 11.5px; font-weight: 600; line-height: 1.5; padding: 0 8px; border-radius: 999px;
  background: var(--note); border: 1px solid var(--rule); color: var(--ink); vertical-align: 2px; margin-right: 6px; white-space: nowrap; }
.rec table { table-layout: fixed; } .rec th:first-child, .rec td:first-child { min-width: 0; }
.rec th:nth-child(1) { width: 20%; } .rec th:nth-child(2) { width: 6%; } .rec th:nth-child(3) { width: 25%; } .rec th:nth-child(4) { width: 31%; }
.rec th:nth-child(5) { width: 18%; }
.src table { table-layout: fixed; } .src th:first-child, .src td:first-child { min-width: 0; }
.src th:nth-child(1) { width: 30%; } .src th:nth-child(2) { width: 30%; } .src th:nth-child(3) { width: 40%; }
.scans table { font-size: 12px; } .scans th:first-child, .scans td:first-child { min-width: 120px; }
.rules blockquote { border-left: 3px solid var(--muted); padding-left: 10px; color: var(--ink); }
.ask.p2ask { font-size: 13px; line-height: 1.45; padding-left: 10px; max-width: 80ch; }
ul.rowq { padding-left: 20px; max-width: 86ch; } ul.rowq li { margin: 4px 0; }
@media screen and (max-width: 700px) { .part1 .split { display: block; } }
@page { size: letter; margin: 0.5in; }
@media print {
  * { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  body { background: #ffffff; }
  .wrap { display: block; max-width: none; padding: 0; }
  .wrap > * { margin-bottom: 18px; }
  .part1 { border: 0; border-radius: 0; padding: 0; max-width: none; margin-bottom: 0; }
  .parthead { break-before: page; }
  .part1 .pagebreak { break-before: page; border-top: 0; padding-top: 0; }
  /* The words list of part 1 stays folded on paper. Its line names the printed copy, which stands at the start of part 2. */
  .scr, .part1 details > ul { display: none; } .prn { display: inline; } .printonly { display: block; }
  .part1 details > summary { list-style: none; } .part1 details > summary::-webkit-details-marker { display: none; }
  /* Nothing may be wider than the paper: the browser would shrink the whole print, part 1 included. */
  .scroll { overflow: visible; }
  figure svg, .part1 figure svg { min-width: 0; }
  table { font-size: 10.4px; } .scans table { font-size: 9.4px; } td.num { white-space: normal; } th, td { padding-right: 6px; } td { overflow-wrap: break-word; }
  table code, td .sub { font-size: inherit; }
  th:first-child, td:first-child, .scans th:first-child, .scans td:first-child { min-width: 0; }
  pre { white-space: pre-wrap; } pre.code { font-size: 8.4px; } p, ul, ol { max-width: none; }
  figure, tr { break-inside: avoid; } h2, h3 { break-after: avoid; }
  ol { padding-left: 30px; }
  p:has(> b:only-child), p:has(+ ul.rowq) { break-after: avoid; }
  #tip { display: none; }
}
"""

SCRIPT = """
(function () {
  var tip = document.getElementById('tip');
  function show(e) { var t = e.target.getAttribute && e.target.getAttribute('data-tip'); if (!t) { tip.hidden = true; return; }
    tip.textContent = t; tip.hidden = false;
    var x = Math.min(e.clientX + 14, window.innerWidth - tip.offsetWidth - 8), y = e.clientY + 16;
    if (y + tip.offsetHeight > window.innerHeight - 8) { y = e.clientY - tip.offsetHeight - 10; }
    tip.style.left = Math.max(8, x) + 'px'; tip.style.top = Math.max(8, y) + 'px'; }
  document.addEventListener('mousemove', show);
  document.addEventListener('click', show);
  document.addEventListener('mouseleave', function () { tip.hidden = true; });
})();
"""


def load_text(name="report_text"):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    I = Inputs(INPUTS)
    T = load_text()
    N, D = build_numbers(I)
    made = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
    N.put("made", made, "record", "the clock of the machine that made the page (not a number of the record)")
    used1, used2 = [], []
    parts = T.build(I, N, D, sys.modules[__name__], used1, used2)
    page = ['<title>%s</title>' % esc(T.TITLE), '<meta name="claude:viewport-fit-sides" content="cover">',
            '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">',
            "<style>%s</style>" % CSS, '<div class="wrap">']
    page += parts
    page += ["</div>", '<div id="tip" hidden></div>', "<script>%s</script>" % SCRIPT]
    open(OUT, "w", encoding="utf-8").write("\n".join(page) + "\n")
    with open(NUMBERS_OUT, "w", encoding="utf-8") as f:
        f.write("# Every number that part 1 of the page states, in the order of its first use. Made %s by gen_report.py.\n" % made)
        f.write("name\tvalue\tread-out key\tfile\tfield or calculation\n")
        for name in used1:
            key, how = N.how[name]
            f.write("%s\t%s\t%s\t%s\t%s\n" % (name, N[name], key, I.name(key) if key in I.spec else PAGE_KEYS.get(key, key), how))
    pend = [k for k in I.spec if "file" in I.spec[k] and not I.path(k)]
    print("wrote %s (%d bytes)" % (OUT, os.path.getsize(OUT)))
    print("wrote %s (%d numbers of part 1)" % (NUMBERS_OUT, len(used1)))
    print("read-out of the Intel queue: %s%s" % (D["fq_state"], (" (" + show_path(D["fq_file"]) + ")") if D["fq_file"] else ""))
    print("read-outs that are not there yet: %s" % (", ".join("%s (%s)" % (k, I.name(k)) for k in pend) or "none"))
    print("numbers of part 1 that read \"pending\": %s" % (", ".join(n for n in used1 if N[n] == PENDING) or "none"))
    for w in WARNINGS:
        print("WARNING: %s" % w)


if __name__ == "__main__":
    main()

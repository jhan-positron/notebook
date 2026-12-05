#!/usr/bin/env python3
"""Cheat sheet "Slow and fast start bytes of the score array": jhan's prompt of 2026-12-05 00:49 UTC.

The prompt asks for a cheat sheet with four items: the slow and fast start bytes of Muse Glimmer and of
llama-3.1-8b, AMD against Intel, that the start byte is what matters, and how to compute the start byte.

The script makes no run. It reads stored result files and records of the repository intel-AMX, checks them
against the text of the sheet, and writes slow-fast-offset-thread-local-cheat-sheet.html beside itself.
It stops when a stored value differs from what the text of the sheet says.

Usage: python3 -B gen_cheat_sheet.py
"""
import datetime
import html
import json
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_zone_offset as z   # noqa: E402  (readers, colours and the style sheet of the page "Fast and Slow Zone Offset")

need, num, pct, signed, esc = z.need, z.num, z.pct, z.signed, z.esc
PAGE = z.PAGE
BLUE, ORANGE, AQUA = z.BLUE, z.ORANGE, z.AQUA
INK2, INK3, RULE = z.INK2, z.INK3, z.RULE
SLOW_TINT, OPEN_TINT = z.SLOW_TINT, z.OPEN_TINT
OPEN = "#8d99a6"

OUT = "slow-fast-offset-thread-local-cheat-sheet.html"
INTEL = z.REPO + "/exec/results/pr5666-intel-amd-20261201/delphi-3b35"
INTEL_README = z.REPO + "/exec/pr5666-intel-amd-20261201/README.md"
FIX_INTEL = z.REPO + "/exec/results/amd-fix-20261128/delphi-3b35"
FOLLOW = z.REPO + "/exec/intel-amd-followup-20261203"
FOLLOW_PAGE = z.REPO + "/exec/results/intel-amd-followup-20261203/intel-amd-followup-report.html"
HANDOFF = z.REPO + "/muse-glimmer/status/12-1-handoff.md"
FIX_PLAN = z.REPO + "/muse-glimmer/status/fix-amd-regression.md"

PROMPT_HEAD = "Give me a cheet sheet type of table or chart with succinct verbose:"
PROMPT_ITEMS = [
    "summarize slow and fast of Must Glimmer, Llama",
    "AMD vs Intel",
    "what mattered is the address of the start byte",
    "address mod 4096 is how to calculate the start byte address in this context (right?)",
]
PROMPT_TAIL = "Name it slow-fast-offset-thread-local-cheat-sheet.html"


def found(text, pattern, what):
    match = re.search(pattern, text)
    need(match is not None, "not found in the record: " + what)
    return match


def ranges(values, step=128):
    """[0, 128, 384, 1280, 1408] gives [(0, 128), (384, 384), (1280, 1408)]."""
    out, start, last = [], values[0], values[0]
    for value in values[1:]:
        if value != last + step:
            out.append((start, last))
            start = value
        last = value
    out.append((start, last))
    return out


def range_words(values, last_word=", "):
    parts = [num(a) if a == b else "%s to %s" % (num(a), num(b)) for a, b in ranges(values)]
    if last_word != ", " and len(parts) > 1:
        return ", ".join(parts[:-1]) + last_word + parts[-1]
    return ", ".join(parts)


# ---------------------------------------------------------------- stored data

def read_llama():
    """Scan of 2026-11-28 on andoria-11: the test build with the score array of llama-3.1-8b alone at 32 start bytes."""
    data = json.load(open(z.FIX + "/s3a-L-s.json"))
    runs = data["arms"]["E"]["runs"]
    need(data["cell"] == "L" and not data["missing"] and all(run["ok"] for run in runs), "the llama-3.1-8b scan is not complete")
    scan = {run["s"]: run["layer_us"] for run in runs}
    need(sorted(scan) == list(range(0, PAGE, 128)), "the llama-3.1-8b scan does not hold 32 start bytes 128 bytes apart")
    pair = json.load(open(z.FIX + "/s3b-L-slow.json"))
    need(pair["pairs"] == 4 and pair["verdict"].startswith("differs") and "3712" in pair["name"] and "2944" in pair["name"],
         "the controlled llama-3.1-8b comparison differs from the text")
    return scan, pair, max(run["busy_before"] for run in runs)


def above_fastest(scan):
    fastest = min(scan.values())
    return {byte: (value / fastest - 1.0) * 100.0 for byte, value in scan.items()}


def read_intel():
    record = open(INTEL_README).read()
    pair = json.load(open(INTEL + "/LQ-31001.json"))
    need(pair["verdict"] == "same" and pair["pairs"] == 4 and pair["T_percent"] == 1.17 and pair["arm_a"] == pair["arm_b"] == "E",
         "the Intel comparison 512 against 2,304 differs from the text")
    amd = found(record, r"The AMD CPU gave \+([\d.]+) % \(\+([\d.]+) % to \+([\d.]+) %\) for this file and these offsets", "AMD value of the matched pair")
    found(record, r"both arrays at offset 512 against both at 2,304, 8 pairs", "pair count of the AMD comparison")
    found(record, r"every rinzler file has its two arrays at the offsets that the AMD machines gave", "same offsets on both CPUs")
    found(record, r"the same offsets on the AMD machines and on the Intel machine in all 6 cases", "count of the builds measured on both CPUs")
    found(record, r"That is 4\.82 % of the key tokens of the CPU for the dotter loop", "share of the loop with AMX on, rinzler")
    found(record, r"the constant is 192 and not 64", "rule constant of runtron")
    load = found(record, r"node 0 \(the other users\) ([\d.]+) % to ([\d.]+) %, node 1 \(ours\) ([\d.]+) % to ([\d.]+) %", "load of the Intel runs")
    scan = json.load(open(INTEL + "/S1-scan.json"))
    need(all(point["ok"] and point["probe"][1] == 2304 for point in scan["points"]), "the Intel scan differs from the text")
    points = {point["probe"][0]: point["layer_us"] for point in scan["points"]}
    need(sorted(points) == list(range(0, PAGE, 256)), "the Intel scan does not hold 16 start bytes 256 bytes apart")
    rest = [value for byte, value in points.items() if byte != 2560]
    repeat = json.load(open(INTEL + "/B1-look2.json"))
    need(repeat["verdict"] == "same" and len(repeat["passes"]) == 8, "the repeat of the layout with byte 2,560 differs from the text")
    amx = json.load(open(INTEL + "/A2-look1.json"))
    shares = {round(run["dotter_share"] * 100, 1) for run in amx["runs_a"] + amx["runs_b"]}
    need(shares == {3.4}, "share of the loop with AMX on, runtron")
    stack = json.load(open(FIX_INTEL + "/gscan-m.json"))["scans"]

    def span(key):
        values = list(stack[key]["points"].values())
        need(len(values) == 8, "the Intel stack scan %s does not hold 8 settings" % key)
        return (max(values) - min(values)) / statistics.mean(values) * 100.0
    return {
        "pair": pair, "amd": tuple(float(amd.group(i)) for i in (1, 2, 3)),
        "scan_span": (max(rest) - min(rest)) / statistics.mean(rest) * 100.0,
        "scan_odd": (points[2560] / statistics.mean(rest) - 1.0) * 100.0,
        "llama_span": span("l8b-m-amxoff"), "glm_span": span("glm-m-amxoff"),
        "other_lo": float(load.group(1)), "other_hi": float(load.group(2)), "ours_hi": float(load.group(4)),
    }


def read_captures():
    text = open(FOLLOW + "/intel-capture.md").read()
    intel = found(text, r"\| K-row loads whose data did not come from L1, percent \| ([\d.]+) \| ([\d.]+) \| no difference \|", "Intel capture, loads not from L1")
    amd = found(text, r"K-row reads miss L1 in ([\d.]+) % \(slow\) against ([\d.]+) % \(fast\)", "AMD capture, loads not from L1")
    tlb = found(text, r"AMD: K-row reads missed the first TLB level in ([\d.]+) % against ([\d.]+) %, and the second level never\.\s+"
                      r"Intel: ([\d.]+) % against ([\d.]+) % \(precise samples\), and the second level never", "TLB values of both captures")
    intel_load = found(text, r"socket 1 was ([\d.]+) to ([\d.]+) % busy", "load of the Intel capture")
    amd_load = found(open(FOLLOW + "/amd-capture.md").read(), r"all CPUs ([\d.]+) % busy before the first run", "load of the AMD capture")
    return {"intel": (float(intel.group(1)), float(intel.group(2))), "amd": (float(amd.group(1)), float(amd.group(2))),
            "tlb_amd": (tlb.group(1), tlb.group(2)), "tlb_intel": (tlb.group(3), tlb.group(4)),
            "intel_load": float(intel_load.group(2)), "amd_load": float(amd_load.group(1))}


def read_c_program():
    page = open(FOLLOW_PAGE, encoding="utf-8").read()
    page = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<style.*?</style>|<svg.*?</svg>", " ", page, flags=re.S))))
    values = found(page, r"the Intel machine loses \+([\d.]+) to \+([\d.]+) us for each visit and the AMD machine \+([\d.]+) to \+([\d.]+) us",
                   "values of the plain C program on the result page of the follow-up")
    times = found(page, r"The AMD loss is (\d+) to (\d+) times the Intel loss", "ratio of the plain C program")
    return tuple(values.group(i) for i in (1, 2, 3, 4)) + (times.group(1), times.group(2))


def read_rows():
    """Row tests of 2026-12-02 on andoria-b1a3 (probe builds O and Y, exploring)."""
    text = open(z.MECH_README).read()
    all_rows = found(text, r"Against R: \+177\.1 ticks, \+5\.31 points, \+([\d.]+) us", "all rows at the slow place")
    first = found(text, r"Against R: \+58\.6 ticks, \+2\.00 points, \+([\d.]+) us", "rows 0 to 7 at the slow place")
    second = found(text, r"Against R: \+128\.3 ticks, \+3\.86 points, \+([\d.]+) us", "rows 8 to 15 at the slow place")
    row0 = found(text, r"F1 \(row 0 alone at 512\): 9\.02 % \(0\.24\), ([\d.]+) and ([\d.]+) us", "row 0 alone")
    base = found(text, r"R \(two pieces, both at 1,280; 3 runs\): 9\.60 % \(0\.58\), ([\d.]+), ([\d.]+) and ([\d.]+) us", "reference of the row test")
    load = found(text, r"0\.02 % in the middle and ([\d.]+) % at most", "load of run window 1")
    return {"all": all_rows.group(1), "first": first.group(1), "second": second.group(1),
            "row0": sorted(float(row0.group(i)) for i in (1, 2)), "base": sorted(float(base.group(i)) for i in (1, 2, 3)),
            "load": float(load.group(1))}


# ---------------------------------------------------------------- figure 1: the two maps

def figure_map(glm, llama):
    width, left, right = 720, 44, 12
    plot = width - left - right
    top_y = 6.0                                  # the Y scale ends at +6 %

    def x(byte):
        return left + byte * plot / float(PAGE)
    glm_up, llama_up = above_fastest(glm), above_fastest(llama)
    need(max(glm_up.values()) < top_y and max(llama_up.values()) < top_y, "a value lies above the Y scale of Figure 1")
    slow_llama = [b for b in sorted(llama) if llama_up[b] >= 3.0]
    fast_llama = [b for b in sorted(llama) if llama_up[b] <= 1.0]
    middle_llama = [b for b in sorted(llama) if 1.0 < llama_up[b] < 3.0]

    def span_us(scan, picked):
        values = [scan[b] for b in picked]
        return "%.1f to %.1f us" % (min(values), max(values))
    glm_slow, glm_fast = list(range(0, 768, 128)), list(range(768, 3585, 128))
    panels = [
        {"top": 52, "bottom": 122, "scan": glm, "up": glm_up, "name": "Muse Glimmer: score array of 4,096 bytes (16 rows)",
         "side": "slow %s · fast %s" % (span_us(glm, glm_slow), span_us(glm, glm_fast)),
         "colour": lambda b: ORANGE if b <= 640 else (OPEN if b >= 3712 else BLUE),
         "strips": [(0, 704, ORANGE, "slow: 0 to 640", "start"), (704, 3648, BLUE, "fast: 768 to 3,584", "middle"),
                    (3648, PAGE, OPEN, "not resolved", "end")],
         "tints": [(0, 704, SLOW_TINT), (3648, PAGE, OPEN_TINT)], "peak": 512, "peak_side": "right"},
        {"top": 176, "bottom": 246, "scan": llama, "up": llama_up, "name": "llama-3.1-8b: score array of 1,024 bytes (4 rows)",
         "side": "slow %s · middle %s · fast %s" % (span_us(llama, slow_llama), span_us(llama, middle_llama), span_us(llama, fast_llama)),
         "colour": lambda b: ORANGE if llama_up[b] >= 3.0 else (BLUE if llama_up[b] <= 1.0 else AQUA),
         "strips": [(max(a - 64, 0), b + 64, ORANGE, num(a) if a == b else "%s to %s" % (num(a), num(b)), "start" if a == 0 else "middle")
                    for a, b in ranges(slow_llama)],
         "tints": [(max(a - 64, 0), b + 64, SLOW_TINT) for a, b in ranges(slow_llama)], "peak": max(llama, key=llama.get), "peak_side": "left"},
    ]
    out = ['<svg viewBox="0 0 720 292" role="img" aria-label="Layer time by the start byte of the score array, on the AMD CPU. '
           'Muse Glimmer is slow at start byte 0 to 640. llama-3.1-8b is slow at start byte %s.">' % esc(range_words(slow_llama, " and "))]
    for panel in panels:
        top, bottom = panel["top"], panel["bottom"]

        def y(value, top=top, bottom=bottom):
            return bottom - value / top_y * (bottom - top)
        out.append('<text class="hd" x="%d" y="%d">%s</text>' % (left, top - 28, esc(panel["name"])))
        out.append('<text class="vi" x="%d" y="%d" text-anchor="end">%s</text>' % (width - right, top - 28, esc(panel["side"])))
        for start, end, tint in panel["tints"]:
            out.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="%s"/>' % (x(start), top - 2, x(end) - x(start), bottom - top + 4, tint))
        for start, end, colour, label, anchor in panel["strips"]:
            out.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="%s" stroke-width="2.4" stroke-linecap="round"/>'
                       % (x(start) + 2, x(end) - 2, top - 6, top - 6, colour))
            at = {"start": x(start), "middle": (x(start) + x(end)) / 2.0, "end": x(end)}[anchor]
            out.append('<text class="gl" x="%.1f" y="%d" text-anchor="%s">%s</text>' % (at, top - 12, anchor, label))
        for value in (0, 2, 4, 6):
            out.append('<line class="%s" x1="%d" x2="%d" y1="%.1f" y2="%.1f"/>' % ("zero" if value == 0 else "grid", left, width - right, y(value), y(value)))
            out.append('<text class="tk" x="%d" y="%.1f" text-anchor="end">%s</text>' % (left - 6, y(value) + 3.4, "0" if value == 0 else "+%d %%" % value))
        points = sorted(panel["scan"].items())
        out.append('<polyline fill="none" stroke="#aab5c0" stroke-width="1.3" stroke-linejoin="round" points="%s"/>'
                   % " ".join("%.1f,%.1f" % (x(b), y(panel["up"][b])) for b, _ in points))
        for byte, value in points:
            out.append('<g><title>Start byte %s: %.1f us for each layer, %s above the fastest start byte</title>'
                       '<circle cx="%.1f" cy="%.1f" r="3.4" fill="%s" stroke="#fff" stroke-width="1.3"/></g>'
                       % (num(byte), value, pct(panel["up"][byte], 1).replace("+", ""), x(byte), y(panel["up"][byte]), panel["colour"](byte)))
        peak = panel["peak"]
        label = "%s: %.1f us at byte %s" % (pct(panel["up"][peak], 1), panel["scan"][peak], num(peak))
        if panel["peak_side"] == "right":
            out.append('<text class="vm" x="%.1f" y="%.1f">%s</text>' % (x(peak) + 9, y(panel["up"][peak]) + 3.6, label))
        else:
            out.append('<text class="vm" x="%.1f" y="%.1f" text-anchor="end">%s</text>' % (x(peak) - 9, y(panel["up"][peak]) + 3.6, label))
    axis = 254
    out.append('<line class="zero" x1="%d" x2="%d" y1="%d" y2="%d"/>' % (left, width - right, axis, axis))
    for byte in range(0, PAGE + 1, 512):
        out.append('<line class="zero" x1="%.1f" x2="%.1f" y1="%d" y2="%d"/>' % (x(byte), x(byte), axis, axis + 4))
        out.append('<text class="tk" x="%.1f" y="%d" text-anchor="%s">%s</text>' % (x(byte), axis + 15, "end" if byte == PAGE else "middle", num(byte)))
    out.append('<text class="tk" x="%d" y="%d">start byte of the score array inside its memory page (byte 4,096 is byte 0 of the next page)</text>' % (left, axis + 30))
    out.append("</svg>")
    return "\n".join(out), {"slow": slow_llama, "fast": fast_llama, "middle": middle_llama, "glm_up": glm_up, "llama_up": llama_up}


# ---------------------------------------------------------------- figure 2: the matched pair

def figure_pair(intel):
    left, plot, low, high = 150, 550, -1.5, 5.5

    def x(value):
        return left + (value - low) / (high - low) * plot
    limit = intel["pair"]["T_percent"]
    amd_mean, amd_lo, amd_hi = intel["amd"]
    pair = intel["pair"]
    rows = [
        (38, "AMD EPYC 9654", "8 pairs, andoria-b1a3", amd_mean, amd_lo, amd_hi, ORANGE, "slower"),
        (74, "Intel Xeon 6962P", "4 pairs, delphi-3b35", pair["mean_percent"], pair["lo_percent"], pair["hi_percent"], BLUE, "same"),
    ]
    out = ['<svg viewBox="0 0 720 132" role="img" aria-label="One build with both work arrays at start byte 512 against 2,304. '
           'AMD: the layer time is %s higher. Intel: %s, the same by the rule.">' % (pct(amd_mean), pct(pair["mean_percent"]))]
    out.append('<rect x="%.1f" y="18" width="%.1f" height="74" fill="%s"/>' % (x(-limit), x(limit) - x(-limit), OPEN_TINT))
    out.append('<text class="vi" x="%.1f" y="12" text-anchor="middle">inside ±%.2f %%: the same by the rule</text>' % (x(0), limit))
    out.append('<line class="zero" x1="%.1f" x2="%.1f" y1="18" y2="92"/>' % (x(0), x(0)))
    for centre, name, sub, mean, lo, hi, colour, word in rows:
        out.append('<text class="hd" x="%d" y="%d" text-anchor="end">%s</text>' % (left - 12, centre - 1, name))
        out.append('<text class="vi" x="%d" y="%d" text-anchor="end">%s</text>' % (left - 12, centre + 12, sub))
        out.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="%s" stroke-width="1.6"/>' % (x(lo), x(hi), centre, centre, INK2))
        for end in (lo, hi):
            out.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="%s" stroke-width="1.6"/>' % (x(end), x(end), centre - 4, centre + 4, INK2))
        out.append('<g><title>%s: %s (interval %s to %s)</title><circle cx="%.1f" cy="%d" r="5" fill="%s" stroke="#fff" stroke-width="1.5"/></g>'
                   % (name, pct(mean), signed(lo), signed(hi), x(mean), centre, colour))
        out.append('<text class="vm" x="%.1f" y="%.1f">%s (%s to %s): %s</text>' % (x(hi) + 10, centre + 3.6, pct(mean), signed(lo), signed(hi), word))
    axis = 96
    out.append('<line class="zero" x1="%d" x2="%d" y1="%d" y2="%d"/>' % (left, left + plot, axis, axis))
    for value in range(-1, 6):
        out.append('<line class="zero" x1="%.1f" x2="%.1f" y1="%d" y2="%d"/>' % (x(value), x(value), axis, axis + 4))
        out.append('<text class="tk" x="%.1f" y="%d" text-anchor="middle">%s</text>' % (x(value), axis + 15, "0" if value == 0 else signed(value, 0) + " %"))
    out.append('<text class="tk" x="%d" y="%d">layer time with both work arrays at start byte 512, against both at start byte 2,304</text>' % (left, axis + 30))
    out.append("</svg>")
    return "\n".join(out)


# ---------------------------------------------------------------- figure 3: the thread stack

def figure_stack(before, after):
    right_end, gap, scale = 684.0, 34.0, 56.0     # 56 bytes for each pixel; the fixed part is not to scale
    lanes = [(30, "Commit before PR 5022", before, BLUE, "fast", None),
             (100, "PR 5022", after, ORANGE, "slow", ("+%s bytes: second buffer P" % num(after["tls"] - before["tls"]),
                                                    "+%s bytes: gate line" % num(after["frame"] - before["frame"])))]
    out = ['<svg viewBox="0 0 720 158" role="img" aria-label="The stack of a worker thread before and after PR 5022. The thread-local '
           'block at the top grew by 2,048 bytes and the stack frame of the attention function by 4,416 bytes. So the score array '
           'lies 5,568 bytes lower, and its start byte changed from 1,984 to 512.">']
    geometry = []
    for top, name, row, colour, word, deltas in lanes:
        tls_w, frame_w = row["tls_rounded"] / scale, row["frame"] / scale
        x_tls = right_end - tls_w
        x_fix = x_tls - gap
        x_sp = x_fix - frame_w
        geometry.append((top, name, row, colour, word, deltas, tls_w, frame_w, x_tls, x_fix, x_sp, x_sp + row["s_byte"] / scale))
    starts = [item[-1] for item in geometry]
    # memory page borders: the start byte of the array says where the border below it lies
    first = starts[1] - after["measured"]["s_pages"] / scale
    need(abs((starts[0] - before["measured"]["s_pages"] / scale) - (first + PAGE / scale)) < 0.01, "the page borders of the two lanes differ")
    out.append('<text class="vi" x="40" y="12">← lower addresses</text>')
    out.append('<line x1="250" x2="250" y1="3" y2="15" stroke="%s" stroke-width="1.1"/>' % INK2)
    out.append('<text class="vi" x="257" y="12">tick: memory page border, every 4,096 bytes</text>')
    out.append('<text class="vi" x="%.1f" y="12" text-anchor="end">top of the thread stack →</text>' % right_end)
    for top, name, row, colour, word, deltas, tls_w, frame_w, x_tls, x_fix, x_sp, x_arr in geometry:
        strip, low = top + 16, top + 38
        out.append('<text class="hd" x="40" y="%d">%s</text>' % (top + 9, esc(name)))
        out.append('<text class="vi" x="%.1f" y="%d" text-anchor="middle">score array</text>' % (x_arr + PAGE / scale / 2.0, top + 9))
        out.append('<rect x="%.1f" y="%d" width="%.1f" height="22" fill="#f1f4f8" stroke="%s"/>' % (x_tls, strip, tls_w, INK3))
        out.append('<text class="vi" x="%.1f" y="%d" text-anchor="middle">thread-local block: %s bytes</text>' % (x_tls + tls_w / 2.0, strip + 15, num(row["tls"])))
        out.append('<rect x="%.1f" y="%d" width="%.1f" height="22" fill="#fff" stroke="%s" stroke-dasharray="3 3"/>' % (x_fix, strip, gap, INK3))
        out.append('<text class="vi" x="%.1f" y="%d" text-anchor="middle">fixed</text>' % (x_fix + gap / 2.0, strip + 15))
        out.append('<rect x="%.1f" y="%d" width="%.1f" height="22" fill="#fff" stroke="%s"/>' % (x_sp, strip, frame_w, INK3))
        out.append('<rect x="%.1f" y="%d" width="%.1f" height="22" fill="%s" fill-opacity="0.22" stroke="%s" stroke-width="1.6"/>'
                   % (x_arr, strip, PAGE / scale, colour, colour))
        for k in range(4):
            at = first + k * PAGE / scale
            if x_sp <= at < x_fix:
                for y1, y2 in ((strip - 3, strip + 3), (low - 3, low + 3)):
                    out.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="%s" stroke-width="1.1"/>' % (at, at, y1, y2, INK2))
        out.append('<text class="vm" x="%.1f" y="%d" text-anchor="middle">%s: %s</text>' % (x_arr + PAGE / scale / 2.0, strip + 15, num(row["measured"]["s_pages"]), word))
        label_x = x_arr + 6 if deltas is None else x_sp
        out.append('<text class="vi" x="%.1f" y="%d">stack frame of the attention function: %s bytes</text>' % (label_x, low + 13, num(row["frame"])))
        if deltas:
            out.append('<text class="vm" x="%.1f" y="%d" text-anchor="middle">%s</text>' % (x_tls + tls_w / 2.0, top + 9, deltas[0]))
            out.append('<text class="vm" x="%.1f" y="%d">%s</text>' % (x_arr + PAGE / scale + 14, top + 9, deltas[1]))
    # the move of the array from the upper lane to the lower lane
    arrow, into = 92, 116
    out.append('<polyline fill="none" stroke="%s" stroke-width="1.3" points="%.1f,68 %.1f,%d %.1f,%d %.1f,%d"/>'
               % (INK2, starts[0], starts[0], arrow, starts[1], arrow, starts[1], into - 7))
    out.append('<polygon points="%.1f,%d %.1f,%d %.1f,%d" fill="%s"/>' % (starts[1], into - 1, starts[1] - 3.6, into - 8, starts[1] + 3.6, into - 8, INK2))
    moved = (starts[0] - starts[1]) * scale
    need(abs(moved - 5568) < 0.5, "the drawn move is not 5,568 bytes")
    out.append('<text class="vm" x="%.1f" y="%.1f">%s bytes lower = %s (one page) + %s</text>' % (starts[0] + 10, arrow + 3.6, num(5568), num(PAGE), num(5568 - PAGE)))
    out.append("</svg>")
    return "\n".join(out)


# ---------------------------------------------------------------- page

EXTRA_CSS = """
/* cheat sheet: figures and tables only, one idea in each block */
td.k{font-weight:600;width:25%}
td.amd,td.intel{width:37.5%}
.yes{background:#fdeadf;color:#8a3a10}.no{background:#eef1f5;color:#4b5967}
.formula{background:var(--band);border-left:3px solid var(--blue);border-radius:0 6px 6px 0;padding:7px 12px;margin:6px 0}
.formula p{margin:2px 0}
.formula .f{font-family:var(--mono);font-size:11.4px;font-variant-ligatures:none;color:var(--ink)}
.formula .w{color:var(--ink2);font-size:11px}
figure+.scroll{margin-top:6px}
.note{color:var(--ink2);font-size:10.9px;margin:4px 0 0}
@media print{.pb{break-before:page}.tv{display:none}}
"""


def build_page():
    places = z.read_places()
    builds = z.read_builds(places)
    glm = z.read_scan()
    probe = z.read_probe()
    _, shift_layer = z.read_page_shifts()
    llama, llama_pair, llama_busy = read_llama()
    intel = read_intel()
    capture = read_captures()
    c_program = read_c_program()
    rows = read_rows()
    handoff = open(HANDOFF).read()
    llama_controlled = found(handoff, r"llama-3\.1-8b, 1,280 against 3,072 \| \+([\d.]+) us \(build P\)", "controlled llama-3.1-8b comparison").group(1)
    found(handoff, r"give the dotter work arrays of kv_mul 16 a constant offset inside a memory page", "title of PR 5666")
    plan_load = found(open(FIX_PLAN).read(), r"([\d.]+) % to ([\d.]+) %\s+busy before each run", "load of the tests of 2026-11-28")

    fig1, level = figure_map(glm, llama)
    need(range_words(level["slow"]) == "0 to 128, 384, 1,280 to 1,536, 2,304 to 2,560", "slow start bytes of llama-3.1-8b differ from the text")
    need(range_words(level["fast"]) == "512 to 896, 1,920 to 2,048, 2,688 to 3,200, 3,456, 3,968", "fast start bytes of llama-3.1-8b differ from the text")
    need((len(level["slow"]), len(level["middle"]), len(level["fast"])) == (9, 10, 13), "level counts of llama-3.1-8b differ from the text")
    need(level["llama_up"][2304] >= 3.0 and level["llama_up"][512] <= 1.0, "bytes 512 and 2,304 of llama-3.1-8b differ from the text")

    glm_slow = [glm[b] for b in range(0, 768, 128)]
    glm_fast = [glm[b] for b in range(768, 3585, 128)]
    glm_slow_up = [level["glm_up"][b] for b in range(0, 768, 128)]

    def us_span(scan, picked):
        values = [scan[b] for b in picked]
        return "%.1f to %.1f us" % (min(values), max(values))

    def up_span(up, picked):
        values = [up[b] for b in picked]
        return "%s to %s" % (signed(min(values), 1), pct(max(values), 1))
    at512 = [row["mean"] for row in builds if row["place"] == 512]
    need(len(at512) == 7, "the block search does not hold 7 builds at byte 512")
    s512, q512 = probe["s512"], probe["q512"]
    need(s512["verdict"].startswith("differs") and q512["verdict"] == "same" and s512["pairs"] == q512["pairs"] == 4, "verdicts of the test build differ from the text")
    alone = probe["alone"]

    before, after = places["C"], places["D"]
    for row, expect in ((before, 1984), (after, 512)):
        start = (64 - row["tls_rounded"] - (row["setting"] - 512) - row["frame"] + row["s_byte"]) % PAGE
        need(start == row["measured"]["s_pages"] == expect and row["setting"] == 3968, "the worked example differs from the measured start byte")
    need((before["tls"], before["tls_rounded"], before["frame"], before["s_byte"]) == (14449, 14464, 9408, 576)
         and (after["tls"], after["tls_rounded"], after["frame"], after["s_byte"]) == (16497, 16512, 13824, 1472), "sizes of the two builds differ from the text")
    need(len(places) == 20, "the block search does not hold 20 builds")
    for key, row in places.items():
        start = (64 - row["tls_rounded"] - (row["setting"] - 512) - row["frame"] + row["s_byte"]) % PAGE
        need(start == row["measured"]["s_pages"], "the formula does not give the measured start byte of build %s" % key)
    example = 0x7F2C9A5E3200
    need(example % PAGE == 512 and example & 0xFFF == 0x200, "the example address does not give byte 512")

    amd_load = max(z.bisect_load(), probe["busy"], llama_busy, float(plan_load.group(2)), rows["load"], capture["amd_load"])
    intel_load = max(intel["ours_hi"], capture["intel_load"])
    amd_mean, amd_lo, amd_hi = intel["amd"]
    pair = intel["pair"]
    slow_llama_n = len(level["slow"]) + len(level["middle"])
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    def ref(*numbers):
        return " ".join('<span class="r">[Ref%d]</span>' % n for n in numbers)

    words = f"""
<details><summary>Words used here</summary><ul>
<li><b>tron</b>: the inference program under test. <b>rinzler</b>: its production server. <b>runtron</b>: its command-line tool. A <b>build</b> is one compiled rinzler or runtron.</li>
<li><b>Muse Glimmer, llama-3.1-8b</b>: two models that tron serves. Each has its own compiled attention function.</li>
<li><b>Attention function</b>: the tron function that computes attention on the CPU. <b>Score array</b> (<code>s_pages</code>): its work array with one row of 64 scores (256 bytes) for each query head of a group. It lies on the stack of a worker thread. <b>Query copies</b> (<code>dot_q</code>): the second work array of the Muse Glimmer function.</li>
<li><b>Memory page</b>: 4,096 bytes of memory, the unit in which the CPU translates addresses. <b>Modulo 4,096</b>: the remainder after a division by 4,096.</li>
<li><b>Start byte</b> (in other reports: offset or place): the start address of the score array modulo 4,096. So it is a byte from 0 to 4,095 inside a memory page.</li>
<li><b>Thread-local block</b>: the per-thread variables of a build. The C library puts the block at the top of every thread stack. <b>Stack frame</b>: the stack memory of one call of a function.</li>
<li><b>C library setting</b>: <code>GLIBC_TUNABLES=glibc.rtld.optional_static_tls=&lt;bytes&gt;</code>, 512 by default. More bytes move every thread stack down, without a rebuild.</li>
<li><b>PR 5022</b>: the tron change that lets the AMX code serve Muse Glimmer. <b>Buffer <code>P</code></b>: a thread-local buffer of 2,048 bytes, which PR 5022 holds twice. <b>Gate line</b>: the compile-time condition of PR 5022 that adds the AMX branch to the attention function. <b>PR 5666</b>: the draft fix for Muse Glimmer.</li>
<li><b>AMX</b>: the tile-matrix instructions of the Intel CPU. The AMD CPU does not have them. <b>AMX off</b>: a run in which the Intel CPU uses the code path of the AMD CPU.</li>
<li><b>Layer time</b>: the time of one attention layer on the CPU, from tron's own timers. <b>us</b>: microsecond. <b>Decode perf</b>: generated tokens per second per user.</li>
<li><b>Pair</b>: one run of each side, back to back. <b>Interval</b>: the 97.5 % confidence interval of the mean paired difference. <b>The rule</b>: an interval inside ±1.17 % of the layer time is &ldquo;same&rdquo;, and one outside is &ldquo;differs&rdquo;.</li>
<li><b>K row</b>: the stored key vector of one token, which the attention function reads. <b>First-level cache</b>: the smallest and fastest data cache of a core. <b>TLB</b>: the cache of the CPU for address translations.</li>
<li><b>Test build</b>: a build in which a setting places the score array at a chosen start byte. <b>Nightly build</b>: the rinzler of a nightly tron package.</li>
<li><b>andoria-07, andoria-11, andoria-b1a3</b>: AMD test machines with 2 AMD EPYC 9654 CPUs each. <b>delphi-3b35</b>: the Intel test machine with 2 Intel Xeon 6962P CPUs.</li>
</ul></details>"""

    ordered = sorted(glm)
    table_view = ['<details class="tv"><summary>Table of Figure 1: the layer time at every start byte</summary>',
                  '<div class="scroll"><table><tr><th>Start byte</th><th>Muse Glimmer, us</th><th>llama-3.1-8b, us</th>'
                  '<th>Start byte</th><th>Muse Glimmer, us</th><th>llama-3.1-8b, us</th></tr>']
    for i in range(16):
        table_view.append("<tr>" + "".join("<td>%s</td><td>%.1f</td><td>%.1f</td>" % (num(b), glm[b], llama[b]) for b in (ordered[i], ordered[i + 16])) + "</tr>")
    table_view.append("</table></div></details>")

    zones = f"""
<div class="scroll"><table>
<tr><th></th><th>Muse Glimmer</th><th>llama-3.1-8b</th></tr>
<tr><td class="k">Slow start bytes</td><td><b>0 to 640</b>: {us_span(glm, range(0, 768, 128))} ({up_span(level["glm_up"], range(0, 768, 128))})</td><td><b>{range_words(level["slow"])}</b>: {us_span(llama, level["slow"])} ({up_span(level["llama_up"], level["slow"])})</td></tr>
<tr><td class="k">Fast start bytes</td><td><b>768 to 3,584</b>: {us_span(glm, range(768, 3585, 128))}</td><td><b>{range_words(level["fast"])}</b>: {us_span(llama, level["fast"])}</td></tr>
<tr><td class="k">Between</td><td>3,712 to 4,032: not resolved</td><td>The other {len(level["middle"])} start bytes, at a middle level: {us_span(llama, level["middle"])} ({up_span(level["llama_up"], level["middle"])})</td></tr>
<tr><td class="k">Controlled test</td><td>512 against 2,304: +{s512["mean_us"]:.2f} us ({signed(s512["interval_us"][0])} to {signed(s512["interval_us"][1])}), 4 pairs. Decode perf at byte 512: {signed(max(at512))} to {pct(min(at512))} in 7 builds {ref(2, 4)}</td><td>1,280 against 3,072: +{llama_controlled} us. 3,712 against 2,944: +{llama_pair["mean_us"]:.1f} us ({signed(llama_pair["interval_us"][0], 1)} to {signed(llama_pair["interval_us"][1], 1)}), 4 pairs {ref(3)}</td></tr>
<tr><td class="k">Fix</td><td>Draft PR 5666 keeps the array at byte 2,304</td><td>None. Byte 2,304 is slow for this model</td></tr>
</table></div>"""

    versus = f"""
<div class="scroll"><table>
<tr><th></th><th>AMD EPYC 9654</th><th>Intel Xeon 6962P</th></tr>
<tr><td class="k">Start byte of one build</td><td class="amd">Set by the build</td><td class="intel">The same byte, measured for 6 builds {ref(5)}</td></tr>
<tr><td class="k">Layer time at start byte 512 against 2,304 (Figure 2)</td><td>{pct(amd_mean)} ({signed(amd_lo)} to {signed(amd_hi)}), 8 pairs: slower</td><td>{pct(pair["mean_percent"])} ({signed(pair["lo_percent"])} to {signed(pair["hi_percent"])}), {pair["pairs"]} pairs: same {ref(5)}</td></tr>
<tr><td class="k">Muse Glimmer, scan over the page</td><td>Slow zone at 0 to 640: {up_span(level["glm_up"], range(0, 768, 128))}</td><td>15 of 16 start bytes: layer time inside a span of {intel["scan_span"]:.2f} %. One run at byte 2,560 was {intel["scan_odd"]:.1f} % slow, and 8 pairs there gave &ldquo;same&rdquo; {ref(5)}</td></tr>
<tr><td class="k">llama-3.1-8b, scan over the page</td><td>{slow_llama_n} of 32 start bytes more than 1 % slow, up to {pct(max(level["llama_up"].values()), 1)}</td><td>Decode perf inside a span of {intel["llama_span"]:.2f} % at 8 stack places 512 bytes apart. A slow range under 512 bytes can be missed {ref(5)}</td></tr>
<tr><td class="k">K-row reads with data not from the first-level cache</td><td>{capture["amd"][0]:.2f} % at the slow start byte, {capture["amd"][1]:.2f} % at the fast one</td><td>{capture["intel"][0]:.2f} % at the slow start byte, {capture["intel"][1]:.2f} % at the fast one {ref(6)}</td></tr>
<tr><td class="k">K-row reads that miss the first TLB level</td><td>{capture["tlb_amd"][0]} % slow, {capture["tlb_amd"][1]} % fast: no rise</td><td>{capture["tlb_intel"][0]} % slow, {capture["tlb_intel"][1]} % fast: no difference {ref(6)}</td></tr>
<tr><td class="k">Share of the K rows that the code with this array handles</td><td>All K rows that the CPU handles</td><td>With AMX on: 3.4 to 4.8 %. The AMX code handles the rest {ref(5)}</td></tr>
<tr><td class="k">Plain C test program, while other cores copy memory</td><td>+{c_program[2]} to +{c_program[3]} us for each visit of one block of K rows</td><td>+{c_program[0]} to +{c_program[1]} us: {c_program[4]} to {c_program[5]} times smaller {ref(7)}</td></tr>
<tr><td class="k">Cause</td><td colspan="2">Not named. A proved difference between the two systems is not covered.</td></tr>
</table></div>
<p class="note">Cache and TLB rows: samples from 2 runs for each side. The two CPUs give different sample kinds {ref(6)}.</p>"""

    decides = f"""
<div class="scroll"><table>
<tr><th>Tested (Muse Glimmer, AMD CPU)</th><th>Result</th><th>So</th></tr>
<tr><td>The score array alone, from start byte 2,304 to 512</td><td>+{s512["mean_us"]:.2f} us for each layer ({signed(s512["interval_us"][0])} to {signed(s512["interval_us"][1])}), 4 pairs {ref(2)}</td><td><span class="pill yes">decides</span> the start byte of the score array</td></tr>
<tr><td>The array shifted by 0 to 31 whole pages</td><td>Byte 512 stays +{min(shift_layer.values()):.2f} to +{max(shift_layer.values()):.2f} us slower than byte 2,304, at all {len(shift_layer)} shifts {ref(8)}</td><td><span class="pill no">no role</span> whole pages. Only the address modulo 4,096 counts</td></tr>
<tr><td>The query copies alone, from start byte 2,304 to 512</td><td>{signed(q512["mean_us"])} us ({signed(q512["interval_us"][0])} to {signed(q512["interval_us"][1])}), 4 pairs: same {ref(2)}</td><td><span class="pill no">no role</span> the start byte of the second work array</td></tr>
<tr><td>Start byte 0: the whole array inside one page</td><td>Slow: {alone[0]:.1f} us, against {alone[768]:.1f} us at start byte 768 (one run each) {ref(2)}</td><td><span class="pill no">no role</span> a tail of the array in the next page</td></tr>
<tr><td>Rows of the array placed alone (2 or 3 runs for each setting)</td><td>Row 0 alone: no loss. Rows 0 to 7 alone: +{rows["first"]} us. Rows 8 to 15 alone: +{rows["second"]} us. All rows: +{rows["all"]} us {ref(8)}</td><td>The start byte fixes where all 16 rows lie</td></tr>
</table></div>
<p>At any start byte, the 4,096-byte array covers each byte of a page once. No part of the page gets more of it.</p>"""

    formula = f"""
<div class="formula">
<p><b>From a running program.</b></p>
<p class="f">start byte = start address of the array mod 4,096 = the last 3 hex digits of the address</p>
<p class="w">Example address <code>0x{example:x}</code>: the last 3 hex digits are <code>0x200</code>, so the start byte is 512.</p>
<p style="margin-top:6px"><b>From a build, before any run</b> (rinzler, attention function of Muse Glimmer).</p>
<p class="f">start byte = (64 − B − (S − 512) − F + A) mod 4,096</p>
<p class="w">B: thread-local block, rounded up to 64 bytes. S: C library setting <code>GLIBC_TUNABLES=glibc.rtld.optional_static_tls=&lt;bytes&gt;</code>, 512 by default. F: stack frame of the attention function. A: byte of the array inside the frame.</p>
</div>
<div class="scroll"><table>
<tr><th>Build (S = 3,968)</th><th>B, thread-local block</th><th>F, stack frame</th><th>A, array in the frame</th><th>Start byte</th></tr>
<tr><td>Commit before PR 5022</td><td>{num(before["tls_rounded"])} ({num(before["tls"])} rounded up)</td><td>{num(before["frame"])}</td><td>{num(before["s_byte"])}</td><td><b>{num(before["measured"]["s_pages"])}</b>: fast</td></tr>
<tr><td>PR 5022</td><td>{num(after["tls_rounded"])}: +{num(after["tls"] - before["tls"])} for the second buffer <code>P</code></td><td>{num(after["frame"])}: +{num(after["frame"] - before["frame"])} for the gate line</td><td>{num(after["s_byte"])}: +{num(after["s_byte"] - before["s_byte"])}</td><td><b>{num(after["measured"]["s_pages"])}</b>: slow</td></tr>
</table></div>
<ul>
<li><b>Checked.</b> The formula gives the measured start byte of all {len(places)} builds of the block search {ref(4)}.</li>
<li><b>Move it without a rebuild.</b> N more bytes in the C library setting S put the array N bytes lower.</li>
<li><b>Pin it.</b> The draft PR 5666 keeps the Muse Glimmer array at start byte 2,304 in every build. It is open and not merged.</li>
<li><b>Limit.</b> The constant 64 holds for this function in rinzler. For runtron it is 192. Elsewhere, measure the address {ref(5)}.</li>
</ul>"""

    prompt = esc(" ".join([PROMPT_HEAD] + ["- " + item for item in PROMPT_ITEMS] + [PROMPT_TAIL]))
    body = f"""<div class="sheet">
<h1>Slow and fast start bytes of the score array: cheat sheet</h1>
<p class="meta">Sheet of {stamp}, from stored results of 2026-11-28 to 2026-12-04 (no new run) {ref(1)} to {ref(8)}. Load before the runs: AMD machines at most {amd_load:.2f} % of all CPUs busy. Intel machine: our CPUs at most {intel_load:.2f} % busy, the other users&rsquo; socket {intel["other_lo"]:.1f} to {intel["other_hi"]:.1f} % busy.</p>
<div class="prompt"><b>Prompt</b> (jhan, 2026-12-05 00:49 UTC): &ldquo;{prompt}&rdquo;</div>
<div class="short"><p><b>Short version.</b> Fast or slow follows one number: the start byte of the score array of tron (the inference program under test), which is the start address of the array modulo 4,096. On the AMD CPU, Muse Glimmer is slow at start byte 0 to 640, and llama-3.1-8b at {range_words(level["slow"], " and ")}. The thread-local block and the stack frame of a build set that byte, and it is the same byte on the Intel CPU, where the tests found no loss in tron.</p></div>
{words}
<p class="ask">Your prompt: &ldquo;{esc(PROMPT_ITEMS[0])}&rdquo;</p>
<h2>1. Slow and fast start bytes on the AMD CPU. Each model has its own map</h2>
<figure aria-label="Two maps of one memory page: the layer time of Muse Glimmer and of llama-3.1-8b by the start byte of the score array.">
<div class="legend"><span><i style="background:{BLUE}"></i>fast</span><span><i style="background:{ORANGE}"></i>slow</span><span><i style="background:{AQUA}"></i>middle level (llama-3.1-8b)</span><span><i style="background:{OPEN}"></i>not resolved (Muse Glimmer)</span></div>
<div class="scroll">
{fig1}
</div><figcaption><b>Figure 1.</b> Y axis: layer time above the fastest of the 32 start bytes of that scan (one run for each). Top: the nightly build of 2026-11-26, moved by the C library setting, on andoria-07 {ref(1)}. Bottom: the test build, score array alone moved, on andoria-11 {ref(3)}. Colors, top: the zones of the earlier tests. Colors, bottom: fast is within 1 % of the fastest, slow is 3 % or more above it.</figcaption></figure>
{zones}
{chr(10).join(table_view)}
<p class="ask pb">Your prompt: &ldquo;{esc(PROMPT_ITEMS[1])}&rdquo;</p>
<h2>2. AMD against Intel: the same start byte on both. The tests found a loss in tron on the AMD CPU only</h2>
<figure aria-label="The layer time at start byte 512 against start byte 2,304 on the AMD CPU and on the Intel CPU.">
<div class="scroll">
{figure_pair(intel)}
</div><figcaption><b>Figure 2.</b> One Muse Glimmer build (the test build as rinzler), AMX off. Dot: mean. Line: 97.5 % interval. Grey band: limit of the rule {ref(5)}.</figcaption></figure>
{versus}
<p class="ask">Your prompt: &ldquo;{esc(PROMPT_ITEMS[2])}&rdquo;</p>
<h2>3. Yes: the start byte of the score array decides. Three other things were tested and have no role</h2>
{decides}
<p class="ask pb">Your prompt: &ldquo;{esc(PROMPT_ITEMS[3])}&rdquo;</p>
<h2>4. Right: start byte = start address modulo 4,096. The thread-local block and the stack frame set it</h2>
{formula}
<figure aria-label="The stack of a worker thread before and after PR 5022, with the thread-local block, the stack frame and the score array.">
<div class="scroll">
{figure_stack(before, after)}
</div><figcaption><b>Figure 3.</b> The stack of one worker thread in two builds. Widths are to scale, except the part marked &ldquo;fixed&rdquo;, which is the same in both. A larger thread-local block or stack frame pushes the score array to lower addresses. The colored box holds its start byte {ref(4)}.</figcaption></figure>
<h2>Not covered</h2>
<ul>
<li>The cause in the CPU is not named. A proved difference between the Intel and the AMD system is not covered.</li>
<li>llama-3.1-8b on the Intel CPU with the array alone moved: only the decode perf at 8 stack places is stored.</li>
<li>Muse Glimmer at start byte 3,712 to 4,032, and arrays of another size: each needs its own scan.</li>
</ul>
<h2>References, with paths relative to the repository <code>intel-AMX</code></h2>
<ul class="refs">
<li>[Ref1] Muse Glimmer scan of 32 start bytes: <code>exec/results/amd-regress-20261127/andoria-07/l2/logs/tls-scan-G.txt</code>.</li>
<li>[Ref2] Muse Glimmer test build: <code>exec/results/amd-fix-20261128/andoria-11/l2/logs/s3a-G-s.json</code>, <code>s3b-G-s.json</code>, <code>s3b-G-q.json</code>.</li>
<li>[Ref3] llama-3.1-8b: <code>s3a-L-s.json</code> and <code>s3b-L-slow.json</code> in the same folder, and <code>muse-glimmer/status/12-1-handoff.md</code>, section 3.1.</li>
<li>[Ref4] Block search of PR 5022: <code>exec/results/pr5022-bisect-20261202/andoria-07/places.json</code> and <code>analysis-*.json</code>.</li>
<li>[Ref5] Intel tests: <code>exec/pr5666-intel-amd-20261201/README.md</code>, with the JSON files in <code>exec/results/pr5666-intel-amd-20261201/delphi-3b35</code>. Stack scan: <code>exec/results/amd-fix-20261128/delphi-3b35/gscan-m.json</code>.</li>
<li>[Ref6] Cache and TLB captures: <code>exec/intel-amd-followup-20261203/intel-capture.md</code>, sections 15.6 and 15.11, and <code>amd-capture.md</code>, section 12.</li>
<li>[Ref7] Plain C test program: <code>exec/results/intel-amd-followup-20261203/intel-amd-followup-report.html</code>, finding 2.</li>
<li>[Ref8] Page shifts and row tests: <code>exec/amd-mech-20261130/README.md</code>, rows of 2026-12-01 21:13 UTC and of 2026-12-02 00:27 and 01:39 UTC.</li>
<li>Earlier answer on the same subject: <a href="https://claude.ai/artifact/WWuXbQnVgjF9TauSKnLZ2w">claude.ai/artifact/WWuXbQnVgjF9TauSKnLZ2w</a>. Generator of this sheet: <code>gen_cheat_sheet.py</code> beside it.</li>
</ul>
</div>"""
    need(rows["row0"][1] < rows["base"][0], "row 0 alone is not below the reference of the row test")
    need(abs(amd_load - 0.12) < 0.005, "the largest AMD load differs from the text of the earlier answers")
    head = ('<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n'
            '<title>Slow-Fast Offset Thread-Local Cheat Sheet</title>\n'
            '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&amp;family=Space+Grotesk:wght@500;600&amp;family=JetBrains+Mono:wght@400;600&amp;display=swap">\n'
            '<style>' + z.CSS + EXTRA_CSS + '</style>\n</head>\n<body>\n')
    return head + body + "\n</body>\n</html>\n"


def main():
    page = build_page()
    out = os.path.join(HERE, OUT)
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print("written:", out, len(page), "bytes")


if __name__ == "__main__":
    main()

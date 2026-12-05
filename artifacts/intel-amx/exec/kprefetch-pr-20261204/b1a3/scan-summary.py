#!/usr/bin/env python3
"""amd-fix-20261128: summary of an exploring scan of pilot runs (rules 3, 4 and 5 of section 4.4 of the plan
muse-glimmer/status/fix-amd-regression.md).

Words: tron = the inference program under test. Arm = one rinzler file under test (rinzler = the production server
of tron). Pilot run = a run with tron's own attention timers (TRON_ATTN_STATS=1). Layer time = the time of one
software-attention layer (a model layer in which the CPU computes the attention), in microseconds: the mean of the
timer T4 over these layers, and then the mean over the engines of the run. Setting = the value that a scan varies:
the glibc setting (GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes>, 512 by default) or an offset of build E
(TRON_PROBE_S_OFFSET, TRON_PROBE_Q_OFFSET). Position = the stack pointer inside the attention kernel, modulo 4096.
Reference run = a pilot run of an arm at its default setting, at the start, in the middle and at the end of a
queue. T = the limit of the cell for a difference of layer times (2.6 us in cell G, 5.3 us in cell L).

What it prints:
  1. the reference runs of each arm and their span. A span above T means that the queue is noisy (rule 4).
  2. one line per scanned point: the layer time of each arm.
  3. per arm the fastest and the slowest point that rule 5 allows: a point counts only when its two neighbours
     differ from it by at most T. With --repeat the mean of two scans is used (the second try of rule 5).
  4. for a scan of offsets of build E: the candidate offset of step S3b (the middle of the longest unbroken range
     of fast offsets; see the function candidate).
  5. the runs that are missing or not complete.
A scan decides nothing. It selects settings for a pilot comparison or for counted passes.

The point of a run is computed from its recorded environment (--key):
  position   position = (default position of the arm - (glibc setting - 512)) modulo 4096. --arms "x:384 y:2304"
             gives the sampled default position of each arm. Neighbours: +-STEP, around the memory page.
  glibc      the glibc setting itself. --arms "M E". Neighbours: +-STEP, around the memory page (a setting and the
             setting plus 4096 put the stack at the same place).
  s, q, sq   the offset of s_pages, of dot_q, or of both (the two must be equal) of build E. Neighbours: +-STEP,
             around the memory page.
  w          the offset of w_scores of build Q (TRON_PROBE_W_OFFSET), added by the root-cause work. As s.
--skip "RUN ..." leaves runs out (for example a run that was disturbed). The summary names them.
--ref-arms "x y" names the arms of the reference runs when they are not the scanned arms (a scan of build E has the
nightly files x and y as its reference arms).
--passes and --repeat take pass numbers and ranges. An element with an arm name ("x:1929") holds for that arm only.
Usage: scan-summary.py --l2 DIR --cell L --key position --arms "x:384 y:2304" --passes "700-763 x:1929"
           --refs "601 602 603" --step 64 --T 5.3 [--repeat "800-863"] [--skip "L__x__p729"] [--json FILE]
"""
import glob
import importlib.util
import json
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


ATS = module("attnstats_summary", "attnstats-summary.py")


def passes_of(text, arm=None):
    """Pass numbers of a list like "700-763 x:1929". An element with an arm name holds for that arm only."""
    out = []
    for part in text.split():
        only, _, part = part.rpartition(":")
        if only and only != arm:
            continue
        a, _, b = part.partition("-")
        out.extend(range(int(a), int(b or a) + 1))
    return out


def run_record(l2, cell, arm, p):
    """Layer time, environment and state of one run, or None when the run has no record."""
    run = "%s__%s__p%d" % (cell, arm, p)
    rec = os.path.join(l2, run + ".txt")
    if not os.path.exists(rec):
        return None
    text = open(rec, errors="replace").read()
    env = " ".join(sorted(set(re.findall(r"extra environment: (.*)", text))))
    engines = []
    for f in sorted(glob.glob(os.path.join(l2, "logs", run + ".*.attnstats"))):
        r = ATS.engine_record(f)
        if not r:
            continue
        sw = [v for v in r["layers"].values() if v["fpga_query_passes"] == 0 and v["T4_us"] > 0]
        if sw:
            engines.append(sum(v["T4_us"] for v in sw) / len(sw))
    n_engines = len(re.findall(r"^engine \S+ pid ", text, re.M))
    ok = os.path.exists(os.path.join(l2, run + ".ok")) and len(engines) == n_engines and n_engines > 0
    def env_int(pattern, default):
        m = re.search(pattern, env)
        return int(m.group(1)) if m else default
    load = re.search(r"busy_all=([0-9.]+)%.*?foreign_max=(\S+)", text)
    after = re.search(r"load after the run: busy_all=([0-9.]+)%.*?foreign_max=(\S+)", text)
    return {"run": run, "arm": arm, "pass": p, "ok": ok, "layer_us": statistics.fmean(engines) if engines else None,
            "engines_us": engines, "glibc": env_int(r"optional_static_tls=(\d+)", 512),
            "s": env_int(r"TRON_PROBE_S_OFFSET=(\d+)", None), "q": env_int(r"TRON_PROBE_Q_OFFSET=(\d+)", None),
            "w": env_int(r"TRON_PROBE_W_OFFSET=(\d+)", None),   # amd-mech-20261130, build Q: the offset of w_scores
            "busy_before": float(load.group(1)) if load else None, "foreign_before": load.group(2) if load else None,
            "busy_after": float(after.group(1)) if after else None, "foreign_after": after.group(2) if after else None}


def point_of(r, key, default_pos):
    if key == "position":
        return (default_pos - (r["glibc"] - 512)) % 4096
    if key == "glibc":
        return r["glibc"]
    if key == "s":
        return r["s"]
    if key == "q":
        return r["q"]
    if key == "sq":
        return r["s"] if r["s"] == r["q"] else None
    if key == "w":
        return r["w"]
    raise SystemExit("unknown --key " + key)


def select(points, step, T, lowest):
    """Rule 5: the lowest (or highest) point among the points whose two neighbours differ from it by at most T.
    The neighbours of a point lie STEP below and above it, around the memory page of 4096 bytes."""
    ok = []
    for x, v in points.items():
        near = []
        for d in (-step, step):
            near.append(next((points[c] for c in (x + d, x + d - 4096, x + d + 4096) if c in points), None))
        if all(n is not None and abs(n - v) <= T for n in near):
            ok.append((v, x))
    if not ok:
        return None
    return (min(ok) if lowest else max(ok))[1]


def candidate(points, T):
    """The candidate offset of step S3b: the middle of the longest unbroken range of fast offsets.
    Fast = at most T above the fastest scanned offset. Unbroken range = scanned offsets that are neighbours in
    ascending order and are all fast; a range does not wrap around the end of the memory page. Longest = the most
    bytes from the first to the last offset; equal lengths: the lower mean layer time. The middle is rounded down
    to a multiple of 64 bytes."""
    if not points:
        return None
    xs = sorted(points)
    best = min(points.values())
    ranges, cur = [], []
    for x in xs:
        if points[x] <= best + T:
            cur.append(x)
        elif cur:
            ranges.append(cur)
            cur = []
    if cur:
        ranges.append(cur)
    def key(r):
        return (-(r[-1] - r[0]), statistics.fmean(points[x] for x in r))
    longest = min(ranges, key=key)
    mid = ((longest[0] + longest[-1]) // 2) // 64 * 64
    return {"fastest_us": best, "fast_offsets": [x for r in ranges for x in r], "ranges": [[r[0], r[-1], len(r)] for r in ranges],
            "longest": [longest[0], longest[-1]], "candidate": mid}


def main():
    argv = sys.argv[1:]
    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    l2, cell, key = opt("--l2"), opt("--cell"), opt("--key")
    arms = {}
    for a in opt("--arms").split():
        name, _, pos = a.partition(":")
        arms[name] = int(pos) if pos else None
    refs = passes_of(opt("--refs", ""))
    step, T = int(opt("--step")), float(opt("--T"))
    skip = set(opt("--skip", "").split())
    out = {"cell": cell, "key": key, "T_us": T, "step": step, "arms": {}, "refs": {}, "missing": [], "noisy": False,
           "skipped": sorted(skip)}
    print("cell %s, scan by %s, step %d, T = %.1f us" % (cell, key, step, T))
    print()
    print("reference runs (default setting): layer time in us")
    for arm in (opt("--ref-arms").split() if opt("--ref-arms") else arms):
        rows = [r for r in (run_record(l2, cell, arm, p) for p in refs) if r]
        vals = [r["layer_us"] for r in rows if r["ok"] and r["glibc"] == 512]
        span = max(vals) - min(vals) if len(vals) > 1 else None
        noisy = span is not None and span > T
        out["refs"][arm] = {"runs": rows, "span_us": span, "noisy": noisy}
        out["noisy"] = out["noisy"] or noisy
        print("  arm %s: %s   span %s%s" % (arm, "  ".join("p%d %.1f" % (r["pass"], r["layer_us"]) if r["ok"] else "p%d not complete" % r["pass"] for r in rows),
                                       "%.1f us" % span if span is not None else "-", "  NOISY (above T)" if noisy else ""))
        for p in refs:
            if not any(r["pass"] == p and r["ok"] for r in rows):
                out["missing"].append("%s__%s__p%d" % (cell, arm, p))
    print()
    table = {}
    for arm, default_pos in arms.items():
        pts, pts2, rows = {}, {}, []
        scan, repeat = passes_of(opt("--passes"), arm), passes_of(opt("--repeat", ""), arm)
        for group, store in ((scan, pts), (repeat, pts2)):
            for p in group:
                if "%s__%s__p%d" % (cell, arm, p) in skip:
                    continue
                r = run_record(l2, cell, arm, p)
                if r is None or not r["ok"]:
                    if r is not None or group is scan:
                        out["missing"].append("%s__%s__p%d" % (cell, arm, p))
                    continue
                x = point_of(r, key, default_pos)
                if x is None:
                    continue
                r["point"] = x
                rows.append(r)
                store[x] = r["layer_us"]
        used = {x: (v + pts2[x]) / 2 for x, v in pts.items() if x in pts2} if opt("--repeat") else pts
        fast, slow = select(used, step, T, True), select(used, step, T, False)
        raw_fast = min(used, key=used.get) if used else None
        raw_slow = max(used, key=used.get) if used else None
        out["arms"][arm] = {"default_position": default_pos, "runs": rows, "points": {str(k): v for k, v in sorted(used.items())},
                            "selected_fastest": fast, "selected_slowest": slow, "raw_fastest": raw_fast, "raw_slowest": raw_slow}
        table[arm] = used
    xs = sorted(set(x for t in table.values() for x in t))
    print("%-10s" % key + "".join("%12s" % ("arm " + a) for a in arms))
    for x in xs:
        print("%-10d" % x + "".join("%12s" % ("%.1f" % table[a][x] if x in table[a] else "-") for a in arms))
    print()
    for arm in arms:
        a = out["arms"][arm]
        t = table[arm]
        if not t:
            print("arm %s: no complete run" % arm)
            continue
        v = sorted(t.values())
        print("arm %s: %d points, layer time %.1f to %.1f us, median %.1f us" % (arm, len(v), v[0], v[-1], statistics.median(v)))
        for word, sel, raw in (("fastest", a["selected_fastest"], a["raw_fastest"]), ("slowest", a["selected_slowest"], a["raw_slowest"])):
            if sel is None:
                print("  %s by rule 5: no stable setting (the single %s point is %d with %.1f us)" % (word, word, raw, t[raw]))
            else:
                print("  %s by rule 5: %s %d with %.1f us%s" % (word, key, sel, t[sel], "" if sel == raw else
                                                             "  (the single %s point %d with %.1f us stands alone)" % (word, raw, t[raw])))
    if key in ("s", "q", "sq", "w"):
        print()
        for arm in arms:
            c = candidate(table[arm], T)
            out["arms"][arm]["candidate"] = c
            if c:
                print("arm %s: fast offsets (at most %.1f us above the fastest, %.1f us): %s" % (arm, T, c["fastest_us"], " ".join(map(str, c["fast_offsets"]))))
                print("  unbroken ranges (first offset, last offset, points): %s" % "  ".join("%d-%d (%d)" % tuple(r) for r in c["ranges"]))
                print("  longest range %d to %d, candidate offset (its middle, rounded down to 64 bytes): %d" % (c["longest"][0], c["longest"][1], c["candidate"]))
    print()
    print("missing or not complete: %s" % (" ".join(out["missing"]) if out["missing"] else "none"))
    if skip:
        print("left out by --skip: %s" % " ".join(sorted(skip)))
    js = opt("--json")
    if js:
        json.dump(out, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""amd-regress-20261127: compare the trace summaries of two arms (trace-summary.py), span by span.

Words: arm = one binary under test. Span = one named, timed section of the code. Forward pass = one decode step of
an engine. A summary gives, per span name, the count per forward pass and the summed duration per forward pass.
Captures = the summaries of one arm (several runs, several engines).

For every span name the script prints the mean over the captures of each arm, the difference B minus A in
microseconds per forward pass and in percent, and the range of the single captures of each arm. A difference
counts as clear here when the ranges of the two arms do not overlap. Spans of several threads overlap in time, so
the differences do not add up to the difference of the step time.

Usage: trace-compare.py --a FILE... --b FILE... [--top N] [--json FILE]
  FILE = a JSON file written by trace-summary.py (a list of summaries).
"""
import json
import statistics
import sys


def load(files):
    out = []
    for f in files:
        for s in json.load(open(f)):
            if not s.get("spans"):
                continue
            # The breakdown of the forward pass on its own thread joins the span list under its own prefix.
            for name, v in s.get("forward_children", {}).items():
                s["spans"]["forward thread > " + name] = v
            if "forward_self_us_per_pass" in s:
                s["spans"]["forward thread > (self, no child span)"] = {"per_pass": 1.0, "us_per_pass": s["forward_self_us_per_pass"]}
            for name, v in s.get("forward_grandchildren", {}).items():
                s["spans"]["forward thread > " + name] = v
            out.append(s)
    return out


def main():
    argv = sys.argv[1:]
    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    def many(name):
        i = argv.index(name) + 1
        j = i
        while j < len(argv) and not argv[j].startswith("--"):
            j += 1
        return argv[i:j]
    a, b = load(many("--a")), load(many("--b"))
    top = int(opt("--top", "30"))
    res = {"a": {}, "b": {}, "spans": []}
    for key, group in (("a", a), ("b", b)):
        per = [s["period_mean_ms"] for s in group]
        fwd = [s["forward_mean_ms"] for s in group]
        res[key] = {"captures": len(group), "period_ms": statistics.fmean(per), "period_range": [min(per), max(per)],
                    "forward_ms": statistics.fmean(fwd), "forward_range": [min(fwd), max(fwd)],
                    "passes": sum(s["forward_passes"] for s in group)}
        print("arm %s: %d captures, %d forward passes; period %.3f ms (%.3f to %.3f); span forward %.3f ms (%.3f to %.3f)" % (
            key.upper(), len(group), res[key]["passes"], res[key]["period_ms"], min(per), max(per), res[key]["forward_ms"], min(fwd), max(fwd)))
    dp = res["b"]["period_ms"] - res["a"]["period_ms"]
    print("period B - A: %+.1f us (%+.2f %%)" % (dp * 1e3, 100 * dp / res["a"]["period_ms"]))
    names = sorted(set(k for s in a + b for k in s["spans"]))
    rows = []
    for name in names:
        va = [s["spans"].get(name, {"us_per_pass": 0.0})["us_per_pass"] for s in a]
        vb = [s["spans"].get(name, {"us_per_pass": 0.0})["us_per_pass"] for s in b]
        ca = statistics.fmean(s["spans"].get(name, {"per_pass": 0.0})["per_pass"] for s in a)
        cb = statistics.fmean(s["spans"].get(name, {"per_pass": 0.0})["per_pass"] for s in b)
        ma, mb = statistics.fmean(va), statistics.fmean(vb)
        clear = min(vb) > max(va) or max(vb) < min(va)
        rows.append({"span": name, "a_us": ma, "b_us": mb, "diff_us": mb - ma, "diff_pct": 100 * (mb / ma - 1) if ma > 0 else None,
                     "a_range": [min(va), max(va)], "b_range": [min(vb), max(vb)], "a_count": ca, "b_count": cb, "clear": clear})
    rows.sort(key=lambda r: -abs(r["diff_us"]))
    res["spans"] = rows
    print("%-52s %11s %11s %10s %8s %9s %9s  %s" % ("span (category | name)", "A us/pass", "B us/pass", "B-A us", "B-A %", "A count", "B count", "ranges apart"))
    for r in rows[:top]:
        print("%-52s %11.1f %11.1f %+10.1f %8s %9.2f %9.2f  %s" % (
            r["span"][:52], r["a_us"], r["b_us"], r["diff_us"], "%+.2f" % r["diff_pct"] if r["diff_pct"] is not None else "new",
            r["a_count"], r["b_count"], "yes" if r["clear"] else "no"))
    js = opt("--json")
    if js:
        json.dump(res, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()

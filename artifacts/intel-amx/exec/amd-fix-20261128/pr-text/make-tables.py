#!/usr/bin/env python3
"""amd-fix-20261128: print the AMD performance tables of the PR text from the analysis files of the counted passes.

Words: tron = the inference program under test. Build M = the base build. Fixed build = the build with the change
(build F: the wrapper for both model shapes; build S: the wrapper for kv_mul 16 only). Arm = one file under test
with its glibc setting (GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes>), which moves the stack. Cell = one
model with one load: G (Muse Glimmer 30B, 8 users), L (llama-3.1-8b, 32 users), C (llama-3.1-8b, 8 users).
Pair "a_b" = the paired difference from arm a to arm b in percent of the rate of arm a, as analyze.py writes it.
TTFT = time to first token.

The script reads the analysis JSON files that analyze.py wrote for the looks of one campaign. Per cell it takes the
look with the most passes. It prints two Markdown tables with the pairs that the PR text names, so that no number
of the PR text is typed by hand: one for cell G, and one for cells L and C together. The verdict of a row is the
verdict of the decision rule in the JSON file, in the words of the PR text ("no loss" for "no loss of the nightly
size"). For a row that needs "the whole interval above 0" the script computes that from the interval. A line that
starts with "#" is information for the writer and is no part of the PR text.

Usage: make-tables.py --fixed S,U,V --name S <look1.json> [<look2.json>]
       --fixed gives the arm letters of the fixed build at the default, the fast and the slow setting
       (F,J,K for build F and S,U,V for build S). The arms of build M are M (default), N (fast), O (slow).
       --name is the short name of the fixed build in the row labels.
"""
import json
import sys

# The PR text names the verdict "no loss of the nightly size" of analyze.py "no loss": its decision rule says so.
PR_VERDICT = {"no loss of the nightly size": "no loss"}


def signed(v):
    return "%+.2f %%" % v


def best_look(looks, cell):
    """The record of one cell from the look with the most passes."""
    best = None
    for look in looks:
        c = look["cells"].get(cell)
        if c and (best is None or max(len(v) for v in c["rates"].values()) > max(len(v) for v in best["rates"].values())):
            best = c
    return best


def cells_of(r, need):
    """Difference, interval and verdict of one pair as table cells."""
    verdict = PR_VERDICT.get(r["verdict"], r["verdict"]) if need is None else ("interval above 0" if r["lo"] > 0 else "interval not above 0")
    return "%s | %+.2f to %+.2f | %s" % (signed(r["mean"]), r["lo"], r["hi"], verdict)


def ttft_line(cell, c, d, name):
    t = c.get("ttft_pairs", {}).get("M_" + d)
    if t:
        print("# TTFT in cell %s, M to %s: %s (%s to %s), %d passes, mean TTFT of build M %.2f s" % (
            cell, name, signed(t["mean"]), signed(t["lo"]), signed(t["hi"]), t["n"], t["mean_first"]))


def main():
    argv = sys.argv[1:]
    def opt(name, default=None):
        if name in argv:
            i = argv.index(name)
            v = argv[i + 1]
            del argv[i:i + 2]
            return v
        return default
    d, f, s = opt("--fixed").split(",")
    name = opt("--name")
    looks = [json.load(open(p)) for p in argv]

    # cell G: (pair, label, what is needed: None = the verdict of the rule, "above0" = the whole interval above 0)
    g_rows = [("x_y", "nightly 11-25 to nightly 11-26", None),
              ("N_O", "M: fast to slow", None),
              ("O_" + s, "M to %s, both slow" % name, "above0"),
              ("x_" + s, "nightly 11-25 to %s, %s slow" % (name, name), None),
              ("x_" + d, "nightly 11-25 to %s, %s default" % (name, name), None),
              (d + "_" + f, "%s: default to fast" % name, None),
              (d + "_" + s, "%s: default to slow" % name, None),
              (f + "_" + s, "%s: fast to slow" % name, None),
              ("M_" + d, "M to %s, both default" % name, None),
              ("N_" + f, "M to %s, both fast" % name, None)]
    c = best_look(looks, "G")
    if not c:
        print("# cell G: no result\n")
    else:
        n_pass = set(c["pairs"][key]["n"] for key, _, _ in g_rows if key in c["pairs"])
        print("# cell G, limit %.2f %%, passes of the pairs: %s" % (c["limit"], ", ".join(str(n) for n in sorted(n_pass))))
        print("| Comparison | Decode rate | 97.5 % interval, in % | Verdict |\n|---|---|---|---|")
        for key, label, need in g_rows:
            r = c["pairs"].get(key)
            print("| %s | %s |" % (label, cells_of(r, need)) if r else "| %s | not in the file (pair %s) | | |" % (label, key))
        ttft_line("G", c, d, name)
        print()

    # cells L and C: build M to the fixed build at the default and at the fast setting
    print("| Cell | Stack position of both builds | Decode rate | 97.5 % interval, in % | Verdict |\n|---|---|---|---|---|")
    notes = []
    for cell in ("L", "C"):
        c = best_look(looks, cell)
        if not c:
            print("| %s | no result | | | |" % cell)
            continue
        for key, label in (("M_" + d, "default"), ("N_" + f, "fast")):
            r = c["pairs"].get(key)
            print("| %s | %s | %s |" % (cell, label, cells_of(r, None)) if r else "| %s | %s | not in the file (pair %s) | | |" % (cell, label, key))
        notes.append((cell, c))
    for cell, c in notes:
        print("# cell %s, limit %.2f %%, passes of the two pairs: %s" % (cell, c["limit"], ", ".join(str(c["pairs"][k]["n"]) for k in ("M_" + d, "N_" + f) if k in c["pairs"])))
        ttft_line(cell, c, d, name)


if __name__ == "__main__":
    main()

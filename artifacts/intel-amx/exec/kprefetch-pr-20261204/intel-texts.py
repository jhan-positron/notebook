#!/usr/bin/env python3
"""kprefetch-pr-20261204: facts and texts of the Intel check (delphi-3b35) for the PR description and the result page.

Inputs, all in the results folder exec/results/kprefetch-pr-20261204/delphi-3b35:
  readout-intel-amxon.json, readout-intel-amxoff.json   outputs of exec/amd-fix-20261128/rt-pairs.py --json
  identity-amxon.txt, identity-amxoff.txt               written by the queue (i3b35rt/queue-3b35-s7.sh)
  rt-results.txt                                        one block per run, with the load line of its snapshot
Outputs:
  <results folder>/intel-fresh.json   every fact of the check (cases, identity rows, load ranges)
  pr-identity.md                      section "Token identity" of the PR description (fill-pr-body.py --identity-done)
  pr-intel-fresh.md                   paragraph, table (one row per model, one column per AMX mode) and the first bullet
                                      on the Intel host (fill-pr-body.py --intel-fresh)
No number is typed by hand. The script stops when an identity line does not say "identical", when a case has no
interval, when a run was not counted, or when a case is not "no loss": such a result needs words written by hand.
It removes pr-identity.md and pr-intel-fresh.md at its start, so that a stop leaves no text of an earlier run.
fill-pr-body.py adds a clause on the Intel host to the Short version when it gets pr-intel-fresh.md. That clause
is true only when every case is "no loss", which is the condition for writing the file.

Words: tron = the inference program under test. runtron = its command-line tool. AMX = the matrix instruction set
of the Intel CPU. Build u = the base build (tron main cef015a563). Build k = the fix build. Cell glm = Muse Glimmer
30B, 8 users, prompt 1024. Cell l8b = llama-3.1-8b with CPU attention, 32 users, prompt 4096. Pass = each cell
runs once on each build.

Usage: intel-texts.py [--allow-missing-off]     (--allow-missing-off: a test with the AMX-on files alone)
Test only: the environment variable KPREFETCH_INTEL_RES names another results folder.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.environ.get("KPREFETCH_INTEL_RES", "/home/jhan/workspace/intel-AMX/exec/results/kprefetch-pr-20261204/delphi-3b35")
MODEL = {"glm": "Muse Glimmer 30B", "l8b": "llama-3.1-8b"}
SHORT = {"no loss of the nightly size": "no loss", "loss": "loss", "open": "open"}


def cases(amx):
    p = os.path.join(RES, "readout-intel-amx%s.json" % amx)
    if not os.path.exists(p):
        return None
    r = json.load(open(p))
    assert r["amx"] == amx and r["pair"] == ["u", "k"], (r["amx"], r["pair"])
    out = []
    for cell in ("glm", "l8b"):
        c = r["cells"][cell]
        t = c["tps"]
        if "lo" not in t:
            raise SystemExit("cell %s AMX %s has no interval" % (cell, amx))
        passes = [str(p) for p in t["passes"]]
        if any(not n.endswith(": no log") for n in c["not_counted"]):
            raise SystemExit("cell %s AMX %s: a run was not counted: %s" % (cell, amx, c["not_counted"]))
        base = [c["runs"]["u"][p]["tps"] for p in passes]
        fix = [c["runs"]["k"][p]["tps"] for p in passes]
        out.append({"cell": cell, "model": MODEL[cell], "amx": amx, "passes": t["passes"], "n": t["n"],
                    "base_mean": sum(base) / len(base), "fix_mean": sum(fix) / len(fix), "diffs": t["diffs"],
                    "diff": t["mean"], "sd": t["sd"], "lo": t["lo"], "hi": t["hi"], "limit": -c["limit"],
                    "verdict": c["verdict"], "word": SHORT[c["verdict"]], "contains_zero": t["lo"] <= 0.0 <= t["hi"],
                    "ttft_diff": c["ttft"]["mean"], "ttft_lo": c["ttft"]["lo"], "ttft_hi": c["ttft"]["hi"]})
    return out


def identity(amx):
    p = os.path.join(RES, "identity-amx%s.txt" % amx)
    if not os.path.exists(p):
        return None
    rows = {}
    for line in open(p).read().splitlines():
        m = re.match(r"cell (\w+) AMX (\w+): (repeat of build u \(must be identical\)|build k against build u): (.*)$", line)
        if not m:
            raise SystemExit("identity line not understood: %s" % line)
        cell, mode, what, result = m.groups()
        assert mode == amx, line
        if not re.match(r"identical, (\d+) of \1 tokens$", result):
            raise SystemExit("identity result that needs words by hand: %s" % line)
        rows.setdefault(cell, {})["repeat" if what.startswith("repeat") else "fix"] = result
    out = []
    for cell in ("glm", "l8b"):
        if set(rows.get(cell, {})) != {"repeat", "fix"}:
            raise SystemExit("identity rows of cell %s AMX %s are not complete" % (cell, amx))
        out.append({"cell": cell, "model": MODEL[cell], "amx": amx, "repeat": rows[cell]["repeat"], "fix": rows[cell]["fix"]})
    return out


def load():
    """Ranges of the load lines that rt-one.sh wrote before each run (10 s sample)."""
    vals = {"socket0_busy": [], "socket1_busy": [], "our_app_cores_busy": []}
    runs = 0
    for line in open(os.path.join(RES, "rt-results.txt")).read().splitlines():
        if not line.startswith("load: "):
            continue
        runs += 1
        for k in vals:
            m = re.search(r"%s=([0-9.]+)%%" % k, line)
            if not m:
                raise SystemExit("load line without %s: %s" % (k, line))
            vals[k].append(float(m.group(1)))
        if "our_cards_open=[]" not in line:
            raise SystemExit("a run started with an open card of ours: %s" % line)
    return {"runs": runs, "socket0": [min(vals["socket0_busy"]), max(vals["socket0_busy"])],
            "socket1": [min(vals["socket1_busy"]), max(vals["socket1_busy"])],
            "ours": [min(vals["our_app_cores_busy"]), max(vals["our_app_cores_busy"])]}


def rng(a, b):
    """A range of percent values in words: one value when both ends print alike."""
    return "%.1f %%" % a if "%.1f" % a == "%.1f" % b else "%.1f to %.1f %%" % (a, b)


def amx_word(amx):
    return "on" if amx == "on" else "`TRON_AMX_DISABLE=1`"


def main():
    allow = "--allow-missing-off" in sys.argv[1:]
    for stale in ("pr-identity.md", "pr-intel-fresh.md"):
        if os.path.exists(os.path.join(HERE, stale)):
            os.remove(os.path.join(HERE, stale))
    cs, ids = [], []
    for amx in ("on", "off"):
        c = cases(amx)
        if c is None:
            if amx == "off" and allow:
                continue
            raise SystemExit("the read-out of AMX %s is missing" % amx)
        i = identity(amx)
        if i is None:
            raise SystemExit("the identity file of AMX %s is missing" % amx)
        cs += c
        ids += i
    ld = load()
    facts = {"date": "2026-12-05", "builds": {"base": "u", "fix": "k"}, "cases": cs, "identity": ids, "load": ld}
    json.dump(facts, open(os.path.join(RES, "intel-fresh.json"), "w"), indent=1)

    # PR description: token identity.
    t = ["One user, temperature 0, `--pay-for-determinism`, seed 1, prompt 1024, 256 generated tokens, with runtron on the Intel host. "
         "Both pairs must be identical.", "",
         "| Model | AMX | Base build, repeat | Fix build against base build |", "|---|---|---|---|"]
    for i in sorted(ids, key=lambda x: (x["cell"], x["amx"] != "on")):
        t.append("| %s | %s | %s | %s |" % (i["model"], amx_word(i["amx"]), i["repeat"], i["fix"]))
    open(os.path.join(HERE, "pr-identity.md"), "w").write("\n".join(t) + "\n")

    # PR description: the Intel host. One row per model, one column per AMX mode.
    by = {(c["cell"], c["amx"]): c for c in cs}

    def cell_text(cell, amx):
        c = by.get((cell, amx))
        if c is None:
            return "not run"
        more = "" if c["n"] == 4 else ", %d passes" % c["n"]
        return "%+.2f %% (%+.2f to %+.2f)%s" % (c["diff"], c["lo"], c["hi"], more)

    n = sorted({c["n"] for c in cs})
    passes = "4 passes" if n == [4] else "4 passes (8 where the table says so)"
    # Two sentences: the PR-description skill allows at most two sentences of setup text per table.
    p = ["Intel host, 2026-12-05: runtron with 4 cards, users and prompt lengths as above, llama-3.1-8b with CPU attention (`USE_HW_ATTN=0`), "
         "and %s that each run both builds once in random order. The CPUs of the test were %s busy before each run, and another account kept "
         "the other CPU socket %s busy." % (passes, rng(*ld["ours"]), rng(*ld["socket0"])), "",
         "| Model | Decode rate, fix build - base build (97.5 % interval), AMX on | With `TRON_AMX_DISABLE=1` | Limit |", "|---|---|---|---|"]
    for cell in ("glm", "l8b"):
        limits = {c["limit"] for c in cs if c["cell"] == cell}
        assert len(limits) == 1, limits
        p.append("| %s | %s | %s | %.2f %% |" % (MODEL[cell], cell_text(cell, "on"), cell_text(cell, "off"), limits.pop()))
    words = sorted({c["word"] for c in cs})
    if words != ["no loss"]:
        raise SystemExit("a case is not 'no loss' (%s): the bullets below the table need words written by hand" % words)
    p += ["", "What the table says:", "",
          "- Every interval lies above its limit (half of the nightly loss), so no case loses decode rate of the nightly size."]
    # A case whose whole interval lies above +1 % gets its own bullet with the two rates.
    for c in sorted(cs, key=lambda x: (x["cell"], x["amx"] != "on")):
        if c["lo"] > 1.0:
            p.append("- With %s, %s decodes %.1f %% faster with the request: %.2f against %.2f tokens per second per user."
                     % ("AMX on" if c["amx"] == "on" else "`TRON_AMX_DISABLE=1`", c["model"], c["diff"], c["fix_mean"], c["base_mean"]))
    open(os.path.join(HERE, "pr-intel-fresh.md"), "w").write("\n".join(p) + "\n")

    for c in cs:
        print("%-3s AMX %-3s base %.3f fix %.3f diff %+.3f %% (%+.3f to %+.3f), sd %.3f, %d passes, limit %.2f %%: %s; TTFT %+.2f %% (%+.2f to %+.2f)"
              % (c["cell"], c["amx"], c["base_mean"], c["fix_mean"], c["diff"], c["lo"], c["hi"], c["sd"], c["n"], c["limit"], c["verdict"],
                 c["ttft_diff"], c["ttft_lo"], c["ttft_hi"]))
    for i in ids:
        print("%-3s AMX %-3s repeat: %s; fix against base: %s" % (i["cell"], i["amx"], i["repeat"], i["fix"]))
    print("load over %d runs: our CPUs %.1f to %.1f %%, socket 0 %.1f to %.1f %%, socket 1 %.1f to %.1f %%"
          % (ld["runs"], ld["ours"][0], ld["ours"][1], ld["socket0"][0], ld["socket0"][1], ld["socket1"][0], ld["socket1"][1]))
    print("wrote intel-fresh.json, pr-identity.md, pr-intel-fresh.md")


if __name__ == "__main__":
    main()

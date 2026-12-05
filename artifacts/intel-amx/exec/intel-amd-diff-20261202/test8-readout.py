#!/usr/bin/env python3
"""intel-amd-diff-20261202: read-out of test 8 (the context length on the AMD CPU) of the record
exec/intel-amd-diff-20261202/README.md, section "Test 8".

Words: tron = the inference program under test. Engine = one server process of tron with its 4 FPGA cards. Context =
the count of tokens that a request holds at one decode step: its prompt plus the tokens generated so far. Key token =
one stored token that the attention code of the CPU reads in one decode step. Cell H = Muse Glimmer 30B, the first
engine alone, 4 users, prompt 1024, 1536 generated tokens. The cells Q, S, T and U are cell H with another prompt and
with 1024 generated tokens: prompt 512 (Q), 1024 (S), 2048 (T) and 3072 (U). Arm E = the probe build with array
offsets that can be set. Side A = both work arrays at offset 512. Side B = both at 2304. Layer time = the time of
one software-attention layer in microseconds (us), from tron's own timers. Loss = layer time of side A minus layer
time of side B.

The rule of test 8 (fixed in the record before the runs):
  parts      Q, S, T (and U): cell of the same name, arm E, runs <cell>__E__p<base + 2k - 1> (side A) and
             p<base + 2k> (side B) for pair k, with base 53000 (Q), 49000 (S), 50000 (T), 52000 (U)
  references the passes 49901, 49902 and 49903 of the arms x and y in cell H. The queue is noisy when the three
             reference runs of one file span more than 2.6 us.
  quantity   q = the loss of a pair divided by the key tokens of the CPU per decode step in the software-attention
             layers of its side B run, in us per 100,000 key tokens
  contrast   for two parts, pair by pair: q of the longer context minus q of the shorter context
  interval   mean +- f x sd over the pairs, f as in test 1 (1.00 for 8 pairs)
  words      "the loss per key token is higher at the longer context" when the whole interval of the contrast lies
             above zero, "lower at the longer context" when it lies below zero, "not decided" in every other case
  one read   the words count from one read after the last run, with every pair complete and a queue that is not noisy

Usage: test8-readout.py [--pairs 8] [--parts "Q S T"] [--json FILE]
"""
import importlib.util
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("test1_readout", os.path.join(HERE, "test1-readout.py"))
T1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T1)
PART = {"Q": ("cell Q: prompt 512, 1024 generated tokens (context 512 to 1536)", 53000),
        "S": ("cell S: prompt 1024, 1024 generated tokens (context 1024 to 2048)", 49000),
        "T": ("cell T: prompt 2048, 1024 generated tokens (context 2048 to 3072)", 50000),
        "U": ("cell U: prompt 3072, 1024 generated tokens (context 3072 to 4096)", 52000)}
REF = 49900


def references():
    out, noisy = {}, False
    print("reference runs (nightly files x and y at their default setting, cell H): layer time of the run in us")
    for arm in ("x", "y"):
        vals = []
        for r in (1, 2, 3):
            try:
                vals.append(T1.JW.totals(T1.L2, "H", arm, REF + r, "sw")[T1.PILOT])
            except SystemExit:
                vals.append(None)
        got = [v for v in vals if v is not None]
        span = max(got) - min(got) if len(got) == 3 else None
        flag = span is not None and span > T1.T
        noisy = noisy or flag or span is None
        out["H %s" % arm] = {"layer_us": vals, "span_us": span, "noisy": flag}
        print("    file %s: %s   span %s%s" % (
            arm, "  ".join("%.2f" % v if v is not None else "missing" for v in vals),
            "%.2f us" % span if span is not None else "- (not 3 complete runs)", "   NOISY (above 2.6 us)" if flag else ""))
    return out, noisy


def tokens_per_step(cell, p):
    t = T1.JW.totals(T1.L2, cell, "E", p, "sw", "0-2")
    return t["work"][0] / t["forwards"][0]


def main():
    argv = sys.argv[1:]

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    n = int(opt("--pairs", "8"))
    parts = opt("--parts", "Q S T").split()
    print("test 8 of the record intel-amd-diff-20261202: build E, both arrays at 512 (side A) against 2304 (side B), one engine, several context lengths")
    print("read %s from %d pairs, parts %s" % (os.popen("date -u +%FT%TZ").read().strip(), n, " ".join(parts)))
    print()
    refs, noisy = references()
    print()
    out = {"pairs": n, "noisy": noisy, "parts": parts, "references": refs}
    q = {}
    for part in parts:
        title, base = PART[part]
        pairs = [(base + 2 * k - 1, base + 2 * k) for k in range(1, n + 1)]
        try:
            r = T1.compare("PART %s, %s" % (part, title), part, pairs, "0-2", arm="E")
        except SystemExit as e:
            print("PART %s: not complete (%s)" % (part, str(e)[:120]))
            print()
            continue
        tok = [tokens_per_step(part, pb) for _, pb in pairs]
        r["tokens_per_step_b"] = tok
        r["q"] = [d / (t / 1e5) for d, t in zip(r["d"], tok)]
        r["q_interval"] = T1.interval(r["q"])
        i = r["q_interval"]
        print("    key tokens of the CPU per decode step (software-attention layers, side B): mean %.0f" % statistics.fmean(tok))
        print("    loss per 100,000 key tokens: %s" % " ".join("%+.3f" % x for x in r["q"]))
        print("    mean %+.4f us, sd %.4f us, interval %+.4f to %+.4f us (factor %.4f)" % (i["mean"], i["sd"], i["lo"], i["hi"], i["factor"]))
        print()
        out[part] = r
        q[part] = r["q"]
        out["join_wait_" + part] = T1.compare("join wait per job, part %s" % part, part, pairs, "0-2", key=T1.JOIN, unit="ticks", arm="E")
        print()
    final = not noisy and all(p in q for p in parts)
    print("%s" % ("RULE: every pair is complete and the queue is not noisy. The words below are the words of test 8." if final else
                  "INTERIM: the queue is noisy, or a part or a reference run is not complete. The words below decide nothing."))
    out["final"] = final
    out["contrasts"] = {}
    for i, lo_part in enumerate(parts):
        for hi_part in parts[i + 1:]:
            if lo_part not in q or hi_part not in q:
                continue
            c = [b - a for a, b in zip(q[lo_part], q[hi_part])]
            r = T1.interval(c)
            word = ("the loss per key token is higher at the longer context" if r["lo"] > 0 else
                    "the loss per key token is lower at the longer context" if r["hi"] < 0 else "not decided")
            r.update(c=c, word=word)
            out["contrasts"]["%s minus %s" % (hi_part, lo_part)] = r
            print("contrast %s minus %s, us per 100,000 key tokens, pair by pair: %s" % (hi_part, lo_part, " ".join("%+.3f" % x for x in c)))
            print("    mean %+.4f, sd %.4f, interval %+.4f to %+.4f (factor %.4f): %s" % (r["mean"], r["sd"], r["lo"], r["hi"], r["factor"], word))
    js = opt("--json")
    if js:
        json.dump(out, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()

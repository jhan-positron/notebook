#!/usr/bin/env python3
"""intel-amd-followup-20261203: read-out of the queues "aq" and "aq2" on delphi-3b35 (design and rules: intel-queue.md,
section "Part 3"; run lists: make-aq-spec.py).

Words: tron = the inference program under test. AMX = an instruction set of the Intel CPU. AMX code = the code path
of tron that handles a full, fully visible KV page (64 key tokens) with AMX. Test build YB (arm YB) = probe build Y
plus one offset switch for each of the five work arrays of the AMX code (Q = packed query, T = s_transposed, S =
s_pages of the AMX code, P = the weights as bf16, O = the output array). Offset = the start address of an array
modulo 4,096 bytes. Placement = one offset for each of the five arrays. Cell T = Muse Glimmer 30B on one engine with
4 users, cell X = the same with 16 users, cell H = the reference cell. Layer time = the mean time of one
software-attention layer in us (microseconds), from tron's own timers. Decode rate = generated tokens per second per
user as the load client reports it. Kernel time = the time inside the attention kernel for each key token of the
CPU, in ticks of the CPU clock, from tron's own timers (both code paths together). AMX share = the share of the key
tokens of the CPU that the AMX code worked on. Interval = mean plus and minus f times the sd of the pair
differences, the 97.5 % interval of the mean (f = 1.2914 for 6 pairs).

Rules (fixed in intel-queue.md before the first run):
  part A  difference SA - SB (S at offset 512 minus S at offset 2,304) in percent of SB, 6 pairs per cell.
          Layer time: "same" (whole interval inside +-1.17 %), "differs" (whole interval outside), "open".
          Decode rate: the same with +-0.85 %.
  part B  the scan. Per cell: B = mean layer time of the 8 runs of placement 0. d_i = 100 x (L_i - B) / B for the
          run of placement i. Word "no placement differs by the size that counts": every |d_i| is below 1.17 %.
          A placement at or above 1.17 % is a candidate. Only part C can confirm it.
          Exploring, without a limit: the spread of the 40 d_i against the spread of the 8 base runs, the kernel
          time, the decode rate, d_i against the base run of the same block.
  part C  the placement with the highest d_i of a cell (CS) against the one with the lowest (CF), 6 new pairs,
          difference CS - CF in percent of CF, the words of part A. The read-out compares the two placements of the
          run list with the two ends of the scan.
  parts D to G  pairs inside the rounds of the queue aq2, the words of part A:
          D = DB - DY (test build YB at the offsets of probe build Y against probe build Y, the control of the patch),
          E = DB - E0 (E0 = test build YB at placement 0), F = N - E0 (N = test build YB at the places of the nightly
          build y), G = N - N2 (the nightly layout at two stack positions: score array at 512 and at 2,304).
          The four parts share runs (five runs per round), so their words are not independent of each other.
  noisy   the reference runs span more than 1.17 % of their mean layer time. Then no verdict is valid.
          Parts A and B: the three reference runs of the queue aq. Parts C to G: the three reference runs of the
          queue aq2, and a verdict of these parts needs all three. The span over all six is an exploring read-out.
  void    a run whose reported array addresses do not match its switches, or whose environment or sha256 is not the
          planned one. A void run makes its comparison invalid. The environment is compared word for word with the
          words that make-aq-spec.py writes into the run list.
  position runs (queue aq2p, before the queue aq2)  the server under the register sampler, no time value. A run
          gives a result only when it is complete, not void, and its samples show every one of the five arrays.
          Its places of T, S, P and O are compared with setting N (nightly build y) or setting DB (probe build Y).
A verdict is printed only when every run of the comparison is complete.
Exploring read-outs without a verdict word (fixed in intel-queue.md before the scan was read):
  reach   of the scan: one run per placement finds a true difference of 1.17 % in half of the cases. The size that
          it finds in 95 % of the cases is 1.17 % + t(0.95; base runs - 1) x sd of the base runs x sqrt(1 + 1/8).
  cells   the correlation of the 40 differences d_i of cell T with those of cell X (a placement effect that both
          cells share gives a positive value; the one-sided 5 % limit for 40 placements is 0.264).
  E0      the 6 runs at placement 0 of the queue aq2 against the 8 base runs of the queue aq, per cell.
  N       the nightly layout against the mean placement of the scan: (N - E0) minus the mean of the 40 d_i.

Usage: aq-readout.py [--l2 DIR] [--json FILE]     the whole read-out
       aq-readout.py --runs RUN [RUN ...]         one line per named run, with the address report (smoke runs)
       aq-readout.py --pick                       prints the arguments of "make-aq-spec.py part-c" (after part B)
"""
import datetime
import importlib.util
import json
import math
import os
import re
import statistics
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
L2 = os.path.normpath(os.path.join(HERE, "..", "results", "intel-amd-followup-20261203", "delphi-3b35", "l2"))
T_LAYER, T_RATE = 1.17, 0.85
NAMES = {"Q": "q_pack", "T": "s_transposed", "S": "s_pages", "P": "p_weights", "O": "o"}
YA_SHA_FILE = os.path.join(HERE, "i3b35", "settings-delphi-3b35.sh")


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


FQ = module("fq_readout", os.path.join(HERE, "fq-readout.py"))
PLAN = json.loads(subprocess.run([sys.executable, "-B", os.path.join(HERE, "make-aq-spec.py"), "json"],
                                 capture_output=True, text=True, check=True).stdout)
PL = PLAN["placements"]
ARRAYS = PLAN["arrays"]
ARM = PLAN["arm"]
USERS = {"T": 4, "X": 16}
MK = module("make_aq_spec", os.path.join(HERE, "make-aq-spec.py"))
BASE_ENV = MK.base_environment().split()      # the 20 words that every run of build YB and of build Y carries
NIGHTLY = "nightly"                           # marks a run of the nightly build y: its environment is one word


def planned_env(placement):
    """The environment words that make-aq-spec.py writes into a run line. placement: the offsets of the five switch
    words, or NIGHTLY for a run of the nightly build y (reference runs, position runs)."""
    return ["TRON_ATTN_STATS=1"] if placement == NIGHTLY else BASE_ENV + MK.amx_env(placement).split()


def env_problems(env, placement):
    """The void rule "its environment is not the planned one". env: the words of the record of the run (the script
    l2-run.sh reads them from the engine process: every word that starts with TRON_, GLIBC_TUNABLES or MALLOC_CONF).
    They must be the planned words: every word, each the same number of times. The order of the words is not
    compared (corrected 2026-12-04 22:26 UTC, design note: the wrap script of a position run is a bash script, and
    bash passes its environment on in its own order; a process reads a word by its name)."""
    want = planned_env(placement)
    if sorted(env) == sorted(want):
        return []
    lacks, more = [w for w in want if w not in env], [w for w in env if w not in want]
    if not lacks and not more:
        return ["environment is not the planned one (a planned word is there more than once or less often than planned)"]
    return ["environment is not the planned one (lacks: %s; has in addition: %s)" % (" ".join(lacks) or "no word", " ".join(more) or "no word")]


def want_sha(arm=None):
    try:
        return re.search(r"^L2_SHA_%s=(\w+)" % (arm or ARM), open(YA_SHA_FILE).read(), re.M).group(1)
    except (OSError, AttributeError):
        return None


def addresses(l2, run):
    """The address report of test build YB in the engine logs of one run.
    Returns {"start": {letter: offset} or None, "seen": {letter: {offset: number of threads}}}."""
    out = {"start": None, "seen": {a: {} for a in ARRAYS}, "bad": []}
    counted = set()     # a thread (log file and thread id) counts once for each array and offset
    logs = [f for f in os.listdir(os.path.join(l2, "logs")) if f.startswith(run + ".") and f.endswith(".log")]
    for f in logs:
        for line in open(os.path.join(l2, "logs", f), errors="replace"):
            if "amx_probe:" not in line:
                continue
            m = re.search(r"amx_probe: q_pack offset (\d+), s_transposed offset (\d+), s_pages offset (\d+), p_weights offset (\d+), o offset (\d+)", line)
            if m:
                out["start"] = dict(zip(ARRAYS, map(int, m.groups())))
                continue
            m = re.search(r"amx_probe: tid (\d+) first use of (\w+) at (0x[0-9a-f]+), offset (\d+)", line)
            if m:
                letter = [a for a in ARRAYS if NAMES[a] == m.group(2)]
                if letter:
                    off = int(m.group(3), 16) % 4096
                    if off != int(m.group(4)):     # a damaged line: the run becomes void in one(), the read-out goes on
                        out["bad"].append(line.strip())
                        continue
                    key = (f, m.group(1), letter[0], off)
                    if key not in counted:
                        counted.add(key)
                        d = out["seen"][letter[0]]
                        d[off] = d.get(off, 0) + 1
    return out


def work_queue_cpu(l2, run):
    """The CPU on which the engine thread work_queue ran last (the earlier queue found two decode rate levels that
    follow this CPU)."""
    cpus = []
    for f in os.listdir(os.path.join(l2, "logs")):
        if f.startswith(run + ".") and f.endswith(".threads"):
            for line in open(os.path.join(l2, "logs", f), errors="replace"):
                m = re.match(r"\s*\d+\s+(\S*work_queue\S*) last_cpu=(\d+)", line)
                if m:
                    cpus.append(int(m.group(2)))
    return cpus[0] if len(cpus) == 1 else None


def kernel_ticks(l2, run):
    """Time inside the attention kernel for each key token of the CPU, in ticks (decode-like forwards, all engines)."""
    cyc = tok = 0
    for f in sorted(os.listdir(os.path.join(l2, "logs"))):
        if f.startswith(run + ".") and f.endswith(".attnstats"):
            tot = FQ.T2.JW.leaves(os.path.join(l2, "logs", f))["decode_like_totals"]
            cyc += tot.get("kernel_ready_cycles", 0) + tot.get("kernel_pending_cycles", 0)
            tok += sum(tot.get(k, 0) for k in ("ready_amx_k_tokens", "pending_amx_k_tokens", "ready_avx_k_tokens", "pending_avx_k_tokens"))
    return cyc / tok if tok else None


RUNS = {}
REFS = {}       # the reference runs of the queue aq (rule "noisy" of the parts A and B), filled by main()
REFS2 = {}      # the reference runs of the queue aq2 (rule "noisy" of the parts C to G), filled by main()
REFS3 = {}      # the reference runs of the queue aq3 (rule "noisy" of the second pass of the scan), filled by main()


def keep(x):
    """Notes the facts of one run for the JSON file (the report page reads them there)."""
    RUNS[x["run"]] = {k: x.get(k) for k in ("cell", "pass", "sha", "layer_us", "tps", "kernel", "amx_share", "wq_cpu", "threads_seen", "load",
                                             "placement", "problems")}
    return x


def one(l2, cell, p, placement=None, arm=None):
    """One complete run with its checks, or None.
    placement: for a run of test build YB the expected offsets {letter: offset}. For a run of another build the
    placement whose environment text the run carries (part D and the position runs of probe build Y: build Y does
    not read the five switches), or NIGHTLY for a run of the nightly build y. None: no check of the environment and
    of the addresses (mode --runs)."""
    arm = arm or ARM
    x = FQ.one(l2, cell, arm, p)
    if not x:
        return None
    x["cell"], x["pass"] = cell, p
    x["kernel"] = kernel_ticks(l2, x["run"])
    x["wq_cpu"] = work_queue_cpu(l2, x["run"])
    x["problems"] = []
    if arm != ARM:
        # A run of another build (the reference build y, or build Y in part D): the planned file, and AMX on.
        sha = want_sha(arm)
        if sha and x["sha"] != sha:
            x["problems"].append("sha256 %s, planned %s" % (x["sha"], sha))
        if "TRON_AMX_DISABLE=1" in x["env"].split():
            x["problems"].append("AMX is off")
        if placement:
            x["problems"] += env_problems(x["env"].split(), placement)
        return keep(x)
    env = x["env"].split()
    a = addresses(l2, x["run"])
    x["threads_seen"] = {k: sum(v.values()) for k, v in a["seen"].items()}
    x["problems"] += ["the log line contradicts itself: %s" % line for line in a["bad"]]
    sha = want_sha()
    if sha and x["sha"] != sha:
        x["problems"].append("sha256 %s, planned %s" % (x["sha"], sha))
    if "TRON_AMX_DISABLE=1" in env:
        x["problems"].append("AMX is off")
    if placement:
        x["placement"] = placement
        x["problems"] += env_problems(env, placement)
        for k in ARRAYS:
            if "TRON_PROBE_AMX_%s_OFFSET=%04d" % (k, placement[k]) not in env:
                x["problems"].append("environment lacks the offset %d of array %s" % (placement[k], k))
            if a["start"] is None or a["start"].get(k) != placement[k]:
                x["problems"].append("start line of the build does not give offset %d for array %s" % (placement[k], k))
            seen = a["seen"][k]
            if not seen:
                x["problems"].append("no thread reported the address of array %s" % k)
            elif set(seen) != {placement[k]}:
                x["problems"].append("array %s: reported offsets %s, planned %d" % (k, sorted(seen), placement[k]))
    return keep(x)


def timed(l2, cell, p, placement=None, arm=None):
    """one() for a run of a pair comparison or of the scan. Such a run needs its decode rate. A run with the marker
    of a complete run and without a decode rate (the request file is missing or damaged) counts as not complete."""
    x = one(l2, cell, p, placement, arm=arm)
    if x and x["tps"] is None:
        print("    RUN %s: marker of a complete run, but no decode rate in its request file. The run counts as not complete." % x["run"])
        RUNS.pop(x["run"], None)
        return None
    return x


def pct(v, base):
    return 100.0 * (v - base) / base


def no_verdict(c, refs, queue):
    """Why the words of a comparison are not a verdict, or None when they are one. refs: the reference runs of the
    queue of the comparison."""
    if not c.get("complete"):
        return "not complete"
    if c.get("void"):
        return "void run %s" % " ".join(c["void"])
    if refs.get("void"):
        return "void reference run %s of the queue %s" % (" ".join(refs["void"]), queue)
    if not refs.get("complete"):
        return "the reference runs of the queue %s are not complete" % queue
    if refs.get("noisy"):
        return "noisy: the reference runs of the queue %s span %.2f %% of their mean layer time (limit %.2f %%)" % (queue, refs["span_percent"], T_LAYER)
    return None


def references(l2, passes, queue):
    """The reference runs of one queue. A void reference run (another sha256 or environment than planned, AMX off)
    is no reference: it does not enter the span, and the set is not complete."""
    vals = [one(l2, "H", p, NIGHTLY, arm="y") for p in passes]
    bad = [x for x in vals if x and x["problems"]]
    got = [x for x in vals if x and not x["problems"]]
    print("reference runs of the queue %s: nightly build y in cell H at its default setting (AMX on), passes %s" % (queue, " ".join(map(str, passes))))
    print("  layer time, us:        %s" % "  ".join("%.2f" % x["layer_us"] if x else "missing" for x in vals))
    print("  decode rate, tokens/s: %s" % "  ".join("%.3f" % x["tps"] if x and x["tps"] else "missing" for x in vals))
    for x in bad:
        print("  VOID RUN %s: %s" % (x["run"], "; ".join(x["problems"])))
    out = {"queue": queue, "passes": list(passes), "layer_us": [x["layer_us"] if x else None for x in vals], "tps": [x["tps"] if x else None for x in vals],
           "void": [x["run"] for x in bad], "complete": len(got) == len(vals), "span_percent": None, "noisy": None}
    if len(got) > 1:
        lt = [x["layer_us"] for x in got]
        out["span_percent"] = 100.0 * (max(lt) - min(lt)) / statistics.fmean(lt)
        out["noisy"] = out["span_percent"] > T_LAYER
        print("  span of the layer time: %.2f %% of the mean over %d of %d runs%s" % (
            out["span_percent"], len(got), len(vals), "   NOISY (above %.2f %%)" % T_LAYER if out["noisy"] else ""))
    return out


def pairs(l2, title, cell, pass_first, pass_second, name_first, name_second, place_first, place_second, rounds, arm_second=None, refs=None,
          queue="aq"):
    """Parts A and C to G: 6 pairs of one cell. arm_second: the arm of the second side when it is not test build YB
    (part D: the run of probe build Y carries the environment text of the first side). refs: the reference runs of
    the queue of this comparison (default: those of the queue aq)."""
    refs = REFS if refs is None else refs
    print("  %s" % title)
    first = [timed(l2, cell, pass_first + k, place_first) for k in range(1, rounds + 1)]
    second = [timed(l2, cell, pass_second + k, place_second or (place_first if arm_second else None), arm=arm_second)
              for k in range(1, rounds + 1)]
    done = [k for k in range(rounds) if first[k] and second[k]]
    c = {"cell": cell, "rounds_done": len(done), "rounds": rounds, "complete": len(done) == rounds,
         "placement_first": place_first, "placement_second": place_second, "no_verdict": "not complete"}
    print("    pairs complete: %d of %d%s" % (len(done), rounds, "" if c["complete"] else "   INTERIM"))
    if not done:
        return c
    fx, sx = [first[k] for k in done], [second[k] for k in done]
    bad = [(x["run"], x["problems"]) for x in fx + sx if x["problems"]]
    c["void"] = [b[0] for b in bad]
    for run, problems in bad:
        print("    VOID RUN %s: %s" % (run, "; ".join(problems)))
    print("    environment, sha256 and reported array addresses of every run as planned: %s" % ("yes" if not bad else "NO"))
    seen = [x["threads_seen"] for x in fx + sx if x.get("threads_seen")]
    print("    threads that reported the address of each array, per run of test build YB: %d to %d" % (
        min(min(t.values()) for t in seen), max(max(t.values()) for t in seen)))
    print("    AMX share: %.2f to %.2f %% of a run" % (min(x["amx_share"] for x in fx + sx), max(x["amx_share"] for x in fx + sx)))
    FQ.loads_line(fx + sx)
    c["layer"] = FQ.show("layer time, us", [x["layer_us"] for x in fx], [x["layer_us"] for x in sx], name_first, name_second, "us", "%.2f")
    c["rate"] = FQ.show("decode rate, tokens per second per user", [x["tps"] for x in fx], [x["tps"] for x in sx], name_first, name_second, "tokens/s", "%.3f")
    c["kernel"] = FQ.show("kernel time per key token, ticks (exploring)", [x["kernel"] for x in fx], [x["kernel"] for x in sx], name_first, name_second, "ticks", "%.2f")
    c["wq_cpu"] = {name_first: [x["wq_cpu"] for x in fx], name_second: [x["wq_cpu"] for x in sx]}
    print("    CPU of the engine thread work_queue: %s %s, %s %s" % (name_first, c["wq_cpu"][name_first], name_second, c["wq_cpu"][name_second]))
    if len(done) > 1:
        c["layer"]["word"] = FQ.same_word(c["layer"], T_LAYER)
        c["rate"]["word"] = FQ.same_word(c["rate"], T_RATE)
        c["no_verdict"] = no_verdict(c, refs, queue)
        print("      %s layer time: %s (limit +-%.2f %%). Decode rate: %s (limit +-%.2f %%)" % (
            "VERDICT" if not c["no_verdict"] else "WORDS WITHOUT A VERDICT (%s):" % c["no_verdict"],
            c["layer"]["word"], T_LAYER, c["rate"]["word"], T_RATE))
    return c


def scan(l2, cell, second=False):
    """Part B of one cell. second: the second pass of the scan (queue aq3) in place of the first (queue aq)."""
    kb, kp, ko = ("pass_base2", "pass_place2", "scan_order2") if second else ("pass_base", "pass_place", "scan_order")
    queue, refs = ("aq3", REFS3) if second else ("aq", REFS)
    print("  %spart B, cell %s (users: %d): 40 placements against placement 0" % ("second pass of " if second else "", cell, 4 if cell == "T" else 16))
    base = [timed(l2, cell, PLAN[kb][cell] + j, PL[0]) for j in range(1, PLAN["blocks"] + 1)]
    runs = {i: timed(l2, cell, PLAN[kp][cell] + i, PL[i]) for i in range(1, len(PL))}
    got_b = [x for x in base if x]
    got = {i: x for i, x in runs.items() if x}
    c = {"cell": cell, "base_done": len(got_b), "placements_done": len(got), "complete": len(got_b) == len(base) and len(got) == len(runs),
         "no_verdict": "not complete"}
    print("    runs complete: %d of %d base runs, %d of %d placements%s" % (len(got_b), len(base), len(got), len(runs), "" if c["complete"] else "   INTERIM"))
    if len(got_b) < 2 or not got:
        return c
    allruns = got_b + list(got.values())
    bad = [(x["run"], x["problems"]) for x in allruns if x["problems"]]
    c["void"] = [b[0] for b in bad]
    for run, problems in bad:
        print("    VOID RUN %s: %s" % (run, "; ".join(problems)))
    print("    environment, sha256 and reported array addresses of every run as planned: %s" % ("yes" if not bad else "NO"))
    print("    threads that reported the address of each array, per run: %d to %d" % (
        min(min(x["threads_seen"].values()) for x in allruns), max(max(x["threads_seen"].values()) for x in allruns)))
    print("    AMX share: %.2f to %.2f %% of a run" % (min(x["amx_share"] for x in allruns), max(x["amx_share"] for x in allruns)))
    FQ.loads_line(allruns)
    c["no_verdict"] = no_verdict(c, refs, queue)
    order = PLAN[ko][cell]
    block_of = {i: order.index(i) // PLAN["per_block"] for i in runs}
    c["measures"] = {}
    for key, name, unit, fmt in (("layer_us", "layer time", "us", "%.2f"), ("kernel", "kernel time per key token", "ticks", "%.2f"),
                                 ("tps", "decode rate", "tokens/s", "%.3f")):
        b = [x[key] for x in got_b]
        B = statistics.fmean(b)
        sb = 100.0 * statistics.stdev(b) / B
        d = {i: pct(x[key], B) for i, x in got.items()}
        local = {i: pct(x[key], base[block_of[i]][key]) for i, x in got.items() if base[block_of[i]]}
        sd = statistics.stdev(d.values()) if len(d) > 1 else None
        hi = max(d, key=d.get)
        lo = min(d, key=d.get)
        m = {"base_runs": b, "base_mean": B, "base_sd_percent": sb, "base_span_percent": 100.0 * (max(b) - min(b)) / B,
             "d": d, "d_local": local, "sd_percent": sd, "highest": hi, "lowest": lo,
             "values": {i: x[key] for i, x in got.items()}}
        c["measures"][key] = m
        print("    %s (%s)%s" % (name, unit, "" if key == "layer_us" else "   exploring"))
        print("      placement 0, %d runs: %s   mean %s, sd %.3f %%, span %.3f %%" % (
            len(b), " ".join(fmt % v for v in b), fmt % B, sb, m["base_span_percent"]))
        print("      %d placements: differences from the mean of placement 0 from %+.3f %% (placement %d) to %+.3f %% (placement %d), mean %+.3f %%, sd %.3f %%" % (
            len(d), d[lo], lo, d[hi], hi, statistics.fmean(d.values()), sd or 0.0))
        if sd is not None and sb > 0:
            m["variance_ratio"] = (sd / sb) ** 2
            print("      spread of the placements against the spread of placement 0: sd ratio %.2f (variance ratio %.2f with %d and %d degrees of freedom)" % (
                sd / sb, m["variance_ratio"], len(d) - 1, len(b) - 1))
        if key == "layer_us":
            cand = sorted(i for i in d if abs(d[i]) >= T_LAYER)
            m["candidates"] = cand
            m["word"] = "no placement differs by the size that counts" if not cand else "candidates: placements %s" % " ".join(map(str, cand))
            print("      %s: %s (limit +-%.2f %%)" % (
                "WORD OF THE SCAN" if not c["no_verdict"] else "WORD WITHOUT A VERDICT (%s)" % c["no_verdict"], m["word"], T_LAYER))
            fa = first_after_other_cell(l2, queue)
            if fa:
                m["first_after_other_cell"] = {"base": sum(1 for x in got_b if fa.get(x["run"])), "base_runs": len(got_b),
                                               "placements": sum(1 for x in got.values() if fa.get(x["run"])), "placement_runs": len(got)}
                print("      place in the queue: %d of the %d runs of placement 0 and %d of the %d placement runs are the first run after a run of "
                      "another cell. A time effect of that place would move all differences of this cell, and their mean, together." % (
                          m["first_after_other_cell"]["base"], len(got_b), m["first_after_other_cell"]["placements"], len(got)))
            print("      all differences, sorted: %s" % " ".join("%d:%+.2f" % (i, d[i]) for i in sorted(d, key=d.get)))
            # Exploring: the reach of one run per placement. sd of one difference d_i = sd of the base runs x sqrt(1 + 1/n).
            m["t95"] = FQ.T2.T1.t_quantile(0.95, len(b) - 1)
            m["reach95_percent"] = T_LAYER + m["t95"] * sb * math.sqrt(1.0 + 1.0 / len(b))
            print("      reach of the scan (exploring): one run per placement finds a true difference of %.2f %% in half of the cases, and a true "
                  "difference of %.2f %% in 95 %% of the cases (%.2f + %.3f x %.3f x sqrt(1 + 1/%d))" % (
                      T_LAYER, m["reach95_percent"], T_LAYER, m["t95"], sb, len(b)))
            # The same margin, read against the data. A placement that truly differs by the limit shows |d| above
            # "limit - margin" in 95 % of the cases. So the scan alone excludes a difference of the limit in this cell
            # only when the largest |d| is at or below that value.
            m["largest_abs_d_percent"] = max(abs(v) for v in d.values())
            m["excluded95_below_percent"] = 2.0 * T_LAYER - m["reach95_percent"]
            m["above_excluded95"] = sorted(i for i in d if abs(d[i]) > m["excluded95_below_percent"])
            m["scan_alone_excludes"] = not m["above_excluded95"]
            print("      what the scan alone excludes (exploring): the largest |d| is %.3f %%. A placement that truly differs by %.2f %% shows |d| "
                  "above %.3f %% in 95 %% of the cases. So the scan alone %s a true difference of %.2f %% in this cell%s" % (
                      m["largest_abs_d_percent"], T_LAYER, m["excluded95_below_percent"],
                      "excludes" if m["scan_alone_excludes"] else "does NOT exclude", T_LAYER,
                      "" if m["scan_alone_excludes"] else " (%d placements above that value: %s)" % (
                          len(m["above_excluded95"]), " ".join(map(str, m["above_excluded95"])))))
    c["placements"] = {i: PL[i] for i in runs}
    c["wq_cpu"] = {"base": [x["wq_cpu"] for x in got_b], "placements": {i: x["wq_cpu"] for i, x in got.items()}}
    c["passes"] = {"base": [x["pass"] for x in got_b], "placements": {i: x["pass"] for i, x in got.items()}}
    lm = c["measures"]["layer_us"]
    c["pick"] = {"slow": lm["highest"], "fast": lm["lowest"]}
    return c


PLACES = module("amx_places", os.path.join(HERE, "amx-places.py"))
POSITION_NAMES = {"y": ("nightly-y", "nightly build y", "N"), "Y": ("probe-Y", "probe build Y", "DB")}
MOVED = ("Q", "T", "S", "P", "O")


def position_runs(l2):
    """The four position runs of the queue aq2p: the server under the register sampler. They give no time value.
    amx-places.py reads from the samples where the five arrays stand in the two builds without switches.
    Returns {run: dict(cell, arm, build, setting, complete, void, usable, problems, no_sample, lines, qk_lines,
    pv_lines, threads, offsets={array: {offset: threads}}, shown={array: threads that show the array},
    multi={array: threads with more than one offset}, differs=[arrays of T, S, P, O at another place than planned])}.
    complete: the run and its sample table are there, and the samples show every one of the arrays Q, T, S, P, O.
    void: the sha256 or the environment is not the planned one, or AMX is off. usable: complete and not void. Only a
    usable run gives a result."""
    out = {}
    for arm in ("y", "Y"):
        for cell in ("T", "X"):
            p = PLAN["pass_pos"][cell][arm]
            run = "%s__%s__p%d" % (cell, arm, p)
            rules, build, setting = POSITION_NAMES[arm]
            want = PLAN["placement_n"] if arm == "y" else PLAN["placement_d"]
            who = "%s (%s, %d users)" % (run, build, USERS[cell])
            e = out[run] = {"cell": cell, "arm": arm, "build": build, "setting": setting, "complete": False, "void": False, "usable": False,
                            "problems": [], "no_sample": [], "differs": []}
            # A position run of probe build Y carries the five switch words of the day of its run list (build Y does
            # not read them). The constant OFFSETS_OF_Y may be corrected after that run. So the planned words of the
            # run come from its line in the stored run list of the queue aq2p.
            x = one(l2, cell, p, NIGHTLY if arm == "y" else (listed_placement(l2, "aq2p", run) or PLAN["placement_d"]), arm=arm)
            tsv, maps = os.path.join(l2, "sp", run + ".tsv"), os.path.join(l2, "sp", run + ".maps.0")
            if not x or not os.path.exists(tsv) or not os.path.exists(maps):
                print("  %s: missing or not complete" % who)
                continue
            e["problems"], e["sha"] = list(x["problems"]), x["sha"]
            e["void"] = bool(e["problems"])
            try:
                r = PLACES.read(tsv, maps, "bin/rinzler", rules)
            except (SystemExit, Exception) as err:     # damaged sample files: this run has no read-out, the others keep theirs
                e["not_read"] = "the sample files cannot be read: %s" % (err if isinstance(err, SystemExit) else repr(err))
                print("  %s: NOT READ: %s" % (who, e["not_read"]))
                continue
            # A thread with two offsets counts twice in r["offsets"]. So the threads come from the thread list.
            shown = {k: sum(1 for th in r["threads"] if th[3][k]) for k in PLACES.NAMES}
            # An array that no sample shows has no place in this run. Such a run counts as not complete.
            gone = [k for k in MOVED if not r["offsets"][k]]
            offsets = {k: dict(sorted(v.items())) for k, v in r["offsets"].items()}
            e.update({"complete": not gone, "no_sample": gone, "lines": r["lines"], "qk_lines": r["qk_lines"], "pv_lines": r["pv_lines"],
                      "threads": len(r["threads"]), "offsets": offsets, "shown": shown, "multi": {k: r["multi"][k] for k in PLACES.NAMES}})
            e["usable"] = e["complete"] and not e["void"]
            e["differs"] = [k for k in "TSPO" if offsets[k] and list(offsets[k]) != [want[k]]]
            print("  %s, sha256 %s: %d sample lines, %d in the first kernel, %d in the second, %d threads%s%s" % (
                who, x["sha"], r["lines"], r["qk_lines"], r["pv_lines"], len(r["threads"]),
                ("   VOID (no result): " + "; ".join(e["problems"])) if e["void"] else "",
                ("   NO SAMPLE of %s: no result, the run counts as not complete" % ", ".join(gone)) if gone else ""))
            for k in PLACES.NAMES:
                c = r["offsets"][k]
                few = " ".join("%d(%d)" % (o, n) for o, n in sorted(c.items())) if len(c) <= 6 else "%d to %d" % (min(c), max(c))
                print("    %-14s %2d different offsets in %2d threads, %d of them with more than one offset: %s" % (
                    k, len(c), shown[k], r["multi"][k], few or "no sample"))
            if e["usable"]:
                print("    against setting %s (%s): %s" % (setting, " ".join("%s=%d" % (k, want[k]) for k in "TSPO"), (
                    "T, S, P and O stand as in setting %s" % setting) if not e["differs"] else (
                    "%s NOT as in setting %s: %s" % (", ".join(e["differs"]), setting, "; ".join(
                        "%s at %s" % (k, " ".join(map(str, offsets[k]))) for k in e["differs"])))))
    return out


def run_list(l2, queue):
    """The path of the stored run list of a queue: the copy that the queue wrote into the results folder, else (for
    the real run folder only) the list in the specs folder. None when the list is not there."""
    path = os.path.join(os.path.dirname(os.path.abspath(l2)), "queue-extra-%s.spec" % queue)
    if os.path.exists(path):
        return path
    path = os.path.join(HERE, "i3b35", "specs", "%s.spec" % queue)
    return path if os.path.abspath(l2) == L2 and os.path.exists(path) else None


def listed_runs(l2, queue):
    """The run names of the stored run list of a queue, in the order of the list. Empty when the list is not there."""
    path = run_list(l2, queue)
    if not path:
        return []
    rows = [line.split("|") for line in open(path) if line.strip() and not line.startswith("#")]
    return ["%s__%s__p%s" % (f[1], f[2], f[0]) for f in rows if len(f) >= 3]


def listed_placement(l2, queue, run):
    """The offsets of the five switch words in the line of one run in the stored run list of a queue. None when
    the list or the line is not there, or when the line does not hold all five words."""
    path = run_list(l2, queue)
    for line in (open(path) if path else ()):
        f = line.split("|")
        if not line.startswith("#") and len(f) >= 5 and "%s__%s__p%s" % (f[1], f[2], f[0]) == run:
            d = {k: int(v) for k, v in re.findall(r"TRON_PROBE_AMX_(\w)_OFFSET=(\d+)", f[4])}
            return d if sorted(d) == sorted(ARRAYS) else None
    return None


def first_after_other_cell(l2, queue):
    """For each run name of the stored run list of a queue: True when the run line before it belongs to another cell.
    The first run line of the list has no run before it and counts as False."""
    names = listed_runs(l2, queue)
    return {n: (i > 0 and names[i - 1].split("__")[0] != n.split("__")[0]) for i, n in enumerate(names)}


def read_part_c(l2):
    """The placements of part C, from the stored run list of the queue aq2. None when the list is not there."""
    path = run_list(l2, "aq2")
    if not path:
        return None
    pick = {}
    for line in open(path):
        m = re.search(r"part C, cell (\w) .* setting (C[SF]) = placement (\d+) ", line)
        if m:
            pick.setdefault(m.group(1), {})[m.group(2)] = int(m.group(3))
    return pick or None


def correlation(a, b):
    ma, mb = statistics.fmean(a), statistics.fmean(b)
    sa, sb = math.sqrt(sum((v - ma) ** 2 for v in a)), math.sqrt(sum((v - mb) ** 2 for v in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb) if sa > 0 and sb > 0 else None


def scan_cells(part_b):
    """Exploring: do the two cells agree on the placements? The correlation of the differences d_i of cell T with
    those of cell X over the placements that both cells have. A placement effect that both cells share gives a
    positive value. Limit: the one-sided 5 % limit of the correlation of n independent pairs."""
    d = {cell: ((part_b.get(cell) or {}).get("measures") or {}).get("layer_us", {}).get("d") or {} for cell in ("T", "X")}
    common = sorted(set(d["T"]) & set(d["X"]))
    if len(common) < 4:
        return None
    r = correlation([d["T"][i] for i in common], [d["X"][i] for i in common])
    tq = FQ.T2.T1.t_quantile(0.95, len(common) - 2)
    out = {"n": len(common), "r": r, "limit": tq / math.sqrt(tq * tq + len(common) - 2)}
    print("  the two cells against each other (exploring): correlation of the differences of cell T with those of cell X over %d placements: %s "
          "(one-sided 5 %% limit %.3f)" % (out["n"], "%+.3f" % r if r is not None else "not defined", out["limit"]))
    return out


def e0_against_base(l2, out):
    """Exploring: the runs at placement 0 of the queue aq2 (setting E0) against the base runs of the queue aq, and
    the nightly layout against the mean placement of the scan."""
    res = {}
    for cell in ("T", "X"):
        b = ((out["part_b"].get(cell) or {}).get("measures") or {})
        e0 = [x for x in (timed(l2, cell, PLAN["pass_e"][cell] + k, PL[0]) for k in range(1, PLAN["rounds_d"] + 1)) if x and not x["problems"]]
        r = res[cell] = {"e0_runs": len(e0)}
        for key, name, fmt in (("layer_us", "layer time", "%.2f"), ("tps", "decode rate", "%.3f")):
            if key in b and e0:
                base = b[key]["base_runs"]
                v = [x[key] for x in e0]
                r[key] = {"e0_mean": statistics.fmean(v), "base_mean": statistics.fmean(base), "diff_percent": pct(statistics.fmean(v), statistics.fmean(base)),
                          "e0_sd_percent": 100.0 * statistics.stdev(v) / statistics.fmean(v) if len(v) > 1 else None,
                          "base_sd_percent": b[key]["base_sd_percent"]}
                print("  cell %s, %s: %d runs at placement 0 in the queue aq2 (mean %s) against %d base runs of the queue aq (mean %s): %+.3f %% (exploring)" % (
                    cell, name, len(v), fmt % r[key]["e0_mean"], len(base), fmt % r[key]["base_mean"], r[key]["diff_percent"]))
        fa, fa2 = first_after_other_cell(l2, "aq"), first_after_other_cell(l2, "aq2")
        if fa and e0 and "layer_us" in b:
            base_names = ["%s__%s__p%d" % (cell, ARM, PLAN["pass_base"][cell] + j) for j in range(1, PLAN["blocks"] + 1)]
            r["first_after_other_cell"] = {"base": sum(1 for n in base_names if fa.get(n)), "base_runs": len(base_names),
                                           "e0": sum(1 for x in e0 if fa2.get(x["run"])), "e0_runs": len(e0)}
            print("  cell %s, place in the queue: %d of the %d base runs of the queue aq and %d of the %d runs at placement 0 of the queue aq2 are the "
                  "first run after a run of another cell. A time effect of that place is part of the lines of this cell above, together with the "
                  "drift between the two queues. It is also part of the mean of the differences of the scan in the line below." % (
                      cell, r["first_after_other_cell"]["base"], len(base_names), r["first_after_other_cell"]["e0"], len(e0)))
        f = (out.get("part_f") or {}).get(cell) or {}
        if "layer_us" in b and "mean" in (f.get("layer") or {}) and b["layer_us"]["d"]:
            md = statistics.fmean(b["layer_us"]["d"].values())
            r["n_against_mean_placement"] = {"n_minus_e0": f["layer"]["mean"], "mean_d": md, "diff": f["layer"]["mean"] - md,
                                             "pairs": f["rounds_done"], "placements": len(b["layer_us"]["d"])}
            print("  cell %s, layer time: the nightly layout against the mean placement of the scan: (N - E0) %+.3f %% minus the mean of the %d "
                  "differences of the scan %+.3f %% = %+.3f %% (exploring)" % (cell, f["layer"]["mean"], len(b["layer_us"]["d"]), md, r["n_against_mean_placement"]["diff"]))
    return res


def second_pass_cells(l2):
    """The cells with a second pass of the scan, from the stored run list of the queue aq3. Empty without that list."""
    names = set(listed_runs(l2, "aq3"))
    return [cell for cell in ("T", "X") if "%s__%s__p%d" % (cell, ARM, PLAN["pass_base2"][cell] + 1) in names]


def two_passes(out):
    """Both passes of the scan together, for each cell with a second pass (rule: intel-queue.md, changes of 2026-12-04
    21:18 UTC). m = (d + d2) / 2 for each placement. s = the pooled sd of the base runs of both passes in percent.
    Margin of m = t(0.95; n1 + n2 - 2) x s x sqrt(2 + 1/n1 + 1/n2) / 2, which is t x s x sqrt((1 + 1/8) / 2) for 8 base
    runs in each pass. The two passes exclude a difference of the limit at a placement when |m| is at or below the
    limit minus that margin."""
    res = {}
    for cell, c2 in out["part_b2"].items():
        c1 = out["part_b"].get(cell) or {}
        m1, m2 = (((c.get("measures") or {}).get("layer_us")) for c in (c1, c2))
        r = res[cell] = {"no_verdict": c1.get("no_verdict") or c2.get("no_verdict")}
        if not m1 or not m2:
            print("  cell %s (users: %d), both passes together: no read-out (a pass has no values yet)" % (cell, USERS[cell]))
            continue
        common = sorted(set(m1["d"]) & set(m2["d"]))
        n1, n2 = len(m1["base_runs"]), len(m2["base_runs"])
        sd = math.sqrt(((n1 - 1) * m1["base_sd_percent"] ** 2 + (n2 - 1) * m2["base_sd_percent"] ** 2) / (n1 + n2 - 2))
        t = FQ.T2.T1.t_quantile(0.95, n1 + n2 - 2)
        margin = t * sd * math.sqrt(2.0 + 1.0 / n1 + 1.0 / n2) / 2.0
        m = {i: (m1["d"][i] + m2["d"][i]) / 2.0 for i in common}
        below = T_LAYER - margin
        above = sorted(i for i in m if abs(m[i]) > below)
        hi, lo = max(m, key=m.get), min(m, key=m.get)
        r.update({"placements": len(common), "m": m, "pooled_sd_percent": sd, "df": n1 + n2 - 2, "t95": t, "margin_percent": margin,
                  "excluded95_below_percent": below, "largest_abs_m_percent": max(abs(v) for v in m.values()), "not_excluded": above,
                  "highest": hi, "lowest": lo, "candidates_1": m1.get("candidates"), "candidates_2": m2.get("candidates"),
                  "mean_d": statistics.fmean(m1["d"][i] for i in common), "mean_d2": statistics.fmean(m2["d"][i] for i in common)})
        r["word"] = ("the two passes exclude a difference of the size that counts at every placement" if not above else
                     "not excluded after two passes: placements %s" % " ".join(map(str, above)))
        print("  cell %s (users: %d), both passes together: mean of the two differences of %d placements from %+.3f %% (placement %d) to %+.3f %% "
              "(placement %d)" % (cell, USERS[cell], len(common), m[lo], lo, m[hi], hi))
        print("    pooled sd of the base runs of both passes %.3f %% (%d degrees of freedom), margin of a mean %.3f %% (t %.3f). A placement that truly "
              "differs by %.2f %% shows a mean above %.3f %% in 95 %% of the cases" % (sd, n1 + n2 - 2, margin, t, T_LAYER, below))
        print("    %s: %s" % ("WORD OF THE TWO PASSES" if not r["no_verdict"] else "WORD WITHOUT A VERDICT (%s)" % r["no_verdict"], r["word"]))
        print("    candidates (a single run at or above %.2f %%): first pass %s, second pass %s" % (
            T_LAYER, " ".join(map(str, m1.get("candidates") or [])) or "none", " ".join(map(str, m2.get("candidates") or [])) or "none"))
        if len(common) >= 4:
            tq = FQ.T2.T1.t_quantile(0.95, len(common) - 2)
            r["r"] = correlation([m1["d"][i] for i in common], [m2["d"][i] for i in common])
            r["r_limit"] = tq / math.sqrt(tq * tq + len(common) - 2)
            print("    the two passes against each other (exploring): correlation of the differences of the first pass with those of the second "
                  "pass over %d placements: %s (one-sided 5 %% limit %.3f)" % (len(common), "%+.3f" % r["r"] if r["r"] is not None else "not defined", r["r_limit"]))
        r["mean_d2_minus_d"] = r["mean_d2"] - r["mean_d"]
        print("    mean of the differences (exploring): second pass %+.3f %%, first pass %+.3f %%, second minus first %+.3f %%. This value holds the "
              "effect of the place of the base runs in the queue, with the noise of the two base means" % (r["mean_d2"], r["mean_d"], r["mean_d2_minus_d"]))
        print("    all means, sorted: %s" % " ".join("%d:%+.2f" % (i, m[i]) for i in sorted(m, key=m.get)))
    return res


def summary_line(text, c, extra=""):
    if c.get("no_verdict"):
        print("  %s: no verdict (%s)" % (text, c["no_verdict"]))
    else:
        print("  %s: layer time %+.3f %% (%+.3f to %+.3f): %s. Decode rate %+.3f %% (%+.3f to %+.3f): %s%s" % (
            text, c["layer"]["mean"], c["layer"]["lo"], c["layer"]["hi"], c["layer"]["word"],
            c["rate"]["mean"], c["rate"]["lo"], c["rate"]["hi"], c["rate"]["word"], extra))


def label_note(positions, cell, arm):
    """The mark beside a summary line of the parts D to G. Such a line names a setting by the build whose places
    it carries (DB: probe build Y, N and N2: nightly build y). The label holds for a cell only when the position
    run of that build in that cell gives a result and shows the places of the setting."""
    e = positions.get("%s__%s__p%d" % (cell, arm, PLAN["pass_pos"][cell][arm]))
    build = POSITION_NAMES[arm][1]
    if not e or not e["usable"]:
        return "   (LABEL NOT CONFIRMED: no result for the places of %s in this cell)" % build
    if e["differs"]:
        return "   (LABEL NOT CONFIRMED: %s has %s at another place in this cell)" % (build, ", ".join(e["differs"]))
    return ""


def main():
    args = sys.argv[1:]
    l2 = L2
    if "--l2" in args:
        i = args.index("--l2")
        l2 = args[i + 1]
        del args[i:i + 2]
    if "--runs" in args:
        for run in args[args.index("--runs") + 1:]:
            cell, arm, p = re.match(r"(\w+?)__(\w+?)__p(\d+)$", run).groups()
            x = one(l2, cell, int(p), arm=arm)
            if not x:
                print("%-16s missing or not complete" % run)
                continue
            print("%-16s sha256 %s  layer %.2f us  decode rate %.3f tokens/s  kernel %.2f ticks per key token  AMX share %.2f %%  work_queue CPU %s" % (
                run, x["sha"], x["layer_us"], x["tps"] or 0.0, x["kernel"] or 0.0, x["amx_share"], x["wq_cpu"]))
            if arm == ARM:
                a = addresses(l2, run)
                env = " ".join(e for e in x["env"].split() if e.startswith("TRON_PROBE_AMX"))
                print("    environment: %s" % (env or "(no switch of the AMX arrays)"))
                print("    start line of the build: %s" % (a["start"],))
                for k in ARRAYS:
                    print("    array %s (%s): offsets reported at first use {offset: threads} = %s" % (k, NAMES[k], a["seen"][k]))
                for line in a["bad"]:
                    print("    DAMAGED LINE (its offset text is not its address modulo 4096): %s" % line)
        return
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = {"read": now, "l2": l2, "plan": PLAN, "ya_sha": want_sha()}
    if "--pick" in args:
        REFS.update(references(l2, PLAN["refs"], "aq"))
        parts, again, undecided = [], [], []
        for cell in ("T", "X"):
            c = scan(l2, cell)
            if not c.get("complete") or c.get("void"):
                raise SystemExit("part B of cell %s is not complete or holds a void run: no pick" % cell)
            parts.append("%s:%d:%d" % (cell, c["pick"]["slow"], c["pick"]["fast"]))
            # The trigger of the second pass (queue aq3): the scan alone does not exclude a difference of the limit.
            if c.get("no_verdict"):
                undecided.append("%s (%s)" % (cell, c["no_verdict"]))
            elif not c["measures"]["layer_us"]["scan_alone_excludes"]:
                again.append(cell)
        print("PICK " + " ".join(parts))
        print("SECOND PASS " + (" ".join(again) or "none") + ("" if not undecided else "   UNDECIDED, the scan has no verdict: " + "; ".join(undecided)))
        return
    jpath = args[args.index("--json") + 1] if "--json" in args else None
    try:
        read_out(l2, now, out)
    finally:
        # The JSON file is written also when a later part stops with an error: the report page then shows the parts
        # that were read, and "read_error" names the error.
        out["runs"] = RUNS
        if sys.exc_info()[0] is not None:
            out["read_error"] = repr(sys.exc_info()[1])
        if jpath:
            json.dump(out, open(jpath, "w"), indent=1, default=str)
            print("stored: %s" % jpath)


def read_out(l2, now, out):
    print("queues aq, aq2p, aq2 and aq3 on delphi-3b35 (Intel CPU), test build YB with AMX on. Read %s, run folder %s" % (now, l2))
    print("placement 0: %s" % " ".join("%s=%d" % (a, PL[0][a]) for a in ARRAYS))
    out["references"] = references(l2, PLAN["refs"], "aq")
    REFS.update(out["references"])
    print()
    print("part A: the score array of the AMX code (S) at offset %d (SA) against offset %d (SB), the other arrays as in placement 0" % (PLAN["s_a"], PLAN["s_b"]))
    out["part_a"] = {}
    for cell in ("T", "X"):
        out["part_a"][cell] = pairs(l2, "cell %s (users: %d)" % (cell, USERS[cell]), cell, PLAN["pass_a"][cell]["SA"], PLAN["pass_a"][cell]["SB"],
                                    "SA", "SB", dict(PL[0], S=PLAN["s_a"]), dict(PL[0], S=PLAN["s_b"]), PLAN["rounds_a"])
    print()
    print("part B: the scan")
    out["part_b"] = {cell: scan(l2, cell) for cell in ("T", "X")}
    out["scan_cells"] = scan_cells(out["part_b"])
    print()
    out["positions"] = {}
    if run_list(l2, "aq2p"):
        print("position runs of the queue aq2p (register sampler, no time value): where the arrays stand in the builds without switches")
        out["positions"] = position_runs(l2)
        print()
    pick = read_part_c(l2)
    out["part_c"] = {}
    if pick:
        out["references_c"] = references(l2, PLAN["refs_c"], "aq2")
        REFS2.update(out["references_c"])
        lt6 = out["references"]["layer_us"] + out["references_c"]["layer_us"]
        got6 = [v for v in lt6 if v is not None]
        ra = out["reference_all"] = {"passes": out["references"]["passes"] + out["references_c"]["passes"], "layer_us": lt6, "span_percent": None}
        if len(got6) > 1:
            ra["span_percent"] = 100.0 * (max(got6) - min(got6)) / statistics.fmean(got6)
            print("  span of the layer time over the reference runs of both queues (exploring): %.2f %% of the mean over %d of %d runs" % (
                ra["span_percent"], len(got6), len(lt6)))
        print()
        q2 = {"refs": REFS2, "queue": "aq2"}
        print("part C: the slowest placement of the scan (CS) against the fastest (CF), new runs")
        for cell in ("T", "X"):
            s, f = pick[cell]["CS"], pick[cell]["CF"]
            c = out["part_c"][cell] = pairs(l2, "cell %s (users: %d): placement %d (CS) against placement %d (CF)" % (cell, USERS[cell], s, f),
                                            cell, PLAN["pass_c"][cell]["CS"], PLAN["pass_c"][cell]["CF"], "CS", "CF", PL[s], PL[f], PLAN["rounds_c"], **q2)
            c["slow"], c["fast"] = s, f
            # The rule of part C names the two ends of the scan. The read-out compares the placements of the run list
            # with the scan of part B.
            b = out["part_b"][cell]
            if b.get("complete") and not b.get("void"):
                ends = (b["pick"]["slow"], b["pick"]["fast"])
                c["pick_matches_scan"] = (s, f) == ends
                if (s, f) != ends:
                    print("    WARNING: the run list of part C names placement %d (CS) and placement %d (CF). The scan of cell %s has placement %d as its "
                          "slowest and placement %d as its fastest. These pairs are NOT the slowest against the fastest placement of the scan." % (
                              s, f, cell, ends[0], ends[1]))
            else:
                c["pick_matches_scan"] = None
                print("    the placements of part C are not compared with the scan: part B of cell %s is not complete or holds a void run" % cell)
        print()
        print("part D: test build YB at the offsets of build Y (DB) against probe build Y (DY), the control of the patch itself")
        out["part_d"] = {}
        for cell in ("T", "X"):
            out["part_d"][cell] = pairs(l2, "cell %s (users: %d): DB - DY in percent of DY" % (cell, USERS[cell]), cell,
                                        PLAN["pass_d"][cell]["DB"], PLAN["pass_d"][cell]["DY"], "DB", "DY", PLAN["placement_d"], None, PLAN["rounds_d"],
                                        arm_second="Y", **q2)
        print()
        print("part E: test build YB at the offsets of build Y (DB) against test build YB at placement 0 (E0)")
        out["part_e"] = {}
        for cell in ("T", "X"):
            out["part_e"][cell] = pairs(l2, "cell %s (users: %d): DB - E0 in percent of E0" % (cell, USERS[cell]), cell,
                                        PLAN["pass_d"][cell]["DB"], PLAN["pass_e"][cell], "DB", "E0", PLAN["placement_d"], PL[0], PLAN["rounds_d"], **q2)
        print()
        print("part F: test build YB at the places of the nightly build y (N) against test build YB at placement 0 (E0)")
        out["part_f"] = {}
        for cell in ("T", "X"):
            out["part_f"][cell] = pairs(l2, "cell %s (users: %d): N - E0 in percent of E0" % (cell, USERS[cell]), cell,
                                        PLAN["pass_n"][cell]["N"], PLAN["pass_e"][cell], "N", "E0", PLAN["placement_n"], PL[0], PLAN["rounds_d"], **q2)
        print()
        print("part G: the nightly layout at two stack positions: setting N (score array at %d) against setting N2 (the three stack arrays moved by "
              "%d bytes, score array at %d)" % (PLAN["placement_n"]["S"], PLAN["stack_move"], PLAN["placement_n2"]["S"]))
        out["part_g"] = {}
        for cell in ("T", "X"):
            out["part_g"][cell] = pairs(l2, "cell %s (users: %d): N - N2 in percent of N2" % (cell, USERS[cell]), cell,
                                        PLAN["pass_n"][cell]["N"], PLAN["pass_n"][cell]["N2"], "N", "N2", PLAN["placement_n"], PLAN["placement_n2"],
                                        PLAN["rounds_d"], **q2)
        print()
        print("exploring read-outs of the queue aq2 against the queue aq (no verdict word)")
        out["exploring"] = e0_against_base(l2, out)
    else:
        print("part C: no run list yet (it is written after the read-out of part B and of the position runs)")
    cells3 = second_pass_cells(l2)
    out["part_b2"] = {}
    if cells3:
        print()
        print("second pass of the scan (queue aq3) for the cells: %s" % " ".join(cells3))
        out["references_3"] = references(l2, PLAN["refs_3"], "aq3")
        REFS3.update(out["references_3"])
        out["part_b2"] = {cell: scan(l2, cell, second=True) for cell in cells3}
        out["second_pass"] = two_passes(out)
    print()
    parts = list(out["part_a"].values()) + list(out["part_b"].values())
    later = [c for key in ("part_c", "part_d", "part_e", "part_f", "part_g", "part_b2") for c in out.get(key, {}).values()]
    complete = out["references"]["complete"] and all(c.get("complete") for c in parts)
    void = sorted(set(sum((c.get("void", []) for c in parts + later), []) + out["references"]["void"] + (out.get("references_c") or {}).get("void", [])
                      + (out.get("references_3") or {}).get("void", [])))
    out["complete_ab"], out["void"] = complete, void
    if void:
        print("VOID RUNS: %s. Their comparisons are not valid." % " ".join(void))
    wrong_c = [cell for cell, c in out["part_c"].items() if c.get("pick_matches_scan") is False]
    if wrong_c:
        print("PART C IS NOT THE SLOWEST AGAINST THE FASTEST PLACEMENT OF THE SCAN in cell %s: see the WARNING lines of part C." % " and ".join(wrong_c))
    names = listed_runs(l2, "aq")
    if names:
        late = [r for r in names if r not in RUNS]
        out["aq_runs"] = {"listed": len(names), "complete": len(names) - len(late), "not_complete": late}
        print("The queue aq: %d of %d runs of its run list are complete%s" % (len(names) - len(late), len(names), "" if not late else (
            ". NOT COMPLETE: %s%s" % (" ".join(late[:6]), "" if len(late) <= 6 else " and %d more" % (len(late) - 6)))))
    if not complete:
        print("THE QUEUE aq IS NOT COMPLETE in this read-out: every word of the parts A and B is interim.")
    elif out["references"]["noisy"]:
        print("NO VALID VERDICT of the parts A and B: the queue aq is noisy by the rule of the reference runs.")
    else:
        print("The queue aq is complete and not noisy by its reference runs.")
    print("SUMMARY of the queue aq:")
    for cell, c in out["part_a"].items():
        summary_line("part A, cell %s, SA - SB" % cell, c)
    for cell, c in out["part_b"].items():
        if c.get("no_verdict"):
            print("  part B, cell %s: no word of the scan (%s)" % (cell, c["no_verdict"]))
            continue
        m = c["measures"]["layer_us"]
        print("  part B, cell %s: layer time of %d placements %+.3f to %+.3f %% from placement 0 (sd %.3f %%; sd of placement 0 %.3f %%): %s" % (
            cell, len(m["d"]), m["d"][m["lowest"]], m["d"][m["highest"]], m["sd_percent"], m["base_sd_percent"], m["word"]))
    if out["positions"]:
        names = listed_runs(l2, "aq2p")
        late = [r for r in names if not out["positions"].get(r, {}).get("complete")]
        usable = [r for r, e in out["positions"].items() if e["usable"]]
        differs = {r: e["differs"] for r, e in out["positions"].items() if e["usable"] and e["differs"]}
        out["positions_check"] = {"listed": len(names), "usable": len(usable), "differs": differs,
                                  "confirmed": len(usable) == len(out["positions"]) and not differs}
        print("SUMMARY of the position runs (queue aq2p): %d of %d runs give a result%s" % (len(usable), len(out["positions"]), "" if not late else (
            ". No complete read-out: %s" % " ".join(late))))
        for run, e in out["positions"].items():
            who = "%s (%s, %d users)" % (run, e["build"], USERS[e["cell"]])
            if "offsets" not in e:
                print("  position run %s: no read-out (%s)" % (who, e.get("not_read") or "the run is not complete or its sample table is missing"))
                continue
            got = e["offsets"]
            print("  position run %s: %s, Q at %d offsets. %s%s%s" % (
                who, ", ".join("%s %s" % (k, " ".join(map(str, got[k])) or "no sample") for k in "TSPO"), len(got["Q"]),
                ("%s NOT as in setting %s" % (" ".join(e["differs"]), e["setting"])) if e["differs"] else (
                    "T, S, P and O as in setting %s" % e["setting"] if not [k for k in "TSPO" if not got[k]] else "the arrays with samples as in setting %s" % e["setting"]),
                ("   NO SAMPLE of %s: no result" % ", ".join(e["no_sample"])) if e["no_sample"] else "",
                ("   VOID, no result: " + "; ".join(e["problems"])) if e["void"] else ""))
        if out["positions_check"]["confirmed"]:
            print("  The places of T, S, P and O in the four position runs equal the settings N and DB of the run-list tool.")
        elif differs:
            print("  THE PLACES DIFFER FROM THE SETTINGS OF THE RUN-LIST TOOL in %s: correct OFFSETS_OF_NIGHTLY or OFFSETS_OF_Y in make-aq-spec.py "
                  "before the run list of the queue aq2 is written." % ", ".join(differs))
        else:
            print("  The settings N and DB are not confirmed yet: not every position run gives a result.")
    if pick:
        names = listed_runs(l2, "aq2")
        late = [r for r in names if r not in RUNS]
        out["aq2_runs"] = {"listed": len(names), "complete": len(names) - len(late), "not_complete": late}
        out["complete_aq2"] = bool(names) and not late
        print("The queue aq2: %d of %d runs of its run list are complete%s" % (len(names) - len(late), len(names), "" if not late else (
            ". NOT COMPLETE: %s%s" % (" ".join(late[:6]), "" if len(late) <= 6 else " and %d more" % (len(late) - 6)))))
        rc = out["references_c"]
        if rc["void"]:
            print("NO VALID VERDICT of the parts C to G: void reference run %s." % " ".join(rc["void"]))
        elif not rc["complete"]:
            print("NO VERDICT of the parts C to G yet: the reference runs of the queue aq2 are not complete (%d of %d)." % (
                sum(1 for v in rc["layer_us"] if v is not None), len(rc["layer_us"])))
        elif rc["noisy"]:
            print("NO VALID VERDICT of the parts C to G: the queue aq2 is noisy by the rule of its reference runs (span %.2f %%, limit %.2f %%)." % (
                rc["span_percent"], T_LAYER))
        else:
            print("The reference runs of the queue aq2 are complete and not noisy (span %.2f %%, limit %.2f %%)." % (rc["span_percent"], T_LAYER))
        print("SUMMARY of the queue aq2:")
        for cell, c in out["part_c"].items():
            summary_line("part C, cell %s, placement %d - placement %d" % (cell, c["slow"], c["fast"]), c,
                         "" if c.get("pick_matches_scan") is not False else "   (NOT the two ends of the scan)")
        for key, arm, text in (("part_d", "Y", "part D, cell %s, test build YB at the offsets of build Y - build Y"),
                               ("part_e", "Y", "part E, cell %s, offsets of build Y - placement 0 (both in test build YB)"),
                               ("part_f", "y", "part F, cell %s, places of the nightly build y - placement 0 (both in test build YB)"),
                               ("part_g", "y", "part G, cell %s, the nightly layout with the score array at %d - the same with the score array at %d" % (
                                   "%s", PLAN["placement_n"]["S"], PLAN["placement_n2"]["S"]))):
            for cell, c in out.get(key, {}).items():
                summary_line(text % cell, c, label_note(out["positions"], cell, arm))
    if cells3:
        names = listed_runs(l2, "aq3")
        late = [r for r in names if r not in RUNS]
        out["aq3_runs"] = {"listed": len(names), "complete": len(names) - len(late), "not_complete": late}
        out["complete_aq3"] = bool(names) and not late
        print("The queue aq3: %d of %d runs of its run list are complete%s" % (len(names) - len(late), len(names), "" if not late else (
            ". NOT COMPLETE: %s%s" % (" ".join(late[:6]), "" if len(late) <= 6 else " and %d more" % (len(late) - 6)))))
        r3 = out["references_3"]
        if r3["void"]:
            print("NO VALID VERDICT of the second pass: void reference run %s." % " ".join(r3["void"]))
        elif not r3["complete"]:
            print("NO VERDICT of the second pass yet: the reference runs of the queue aq3 are not complete (%d of %d)." % (
                sum(1 for v in r3["layer_us"] if v is not None), len(r3["layer_us"])))
        elif r3["noisy"]:
            print("NO VALID VERDICT of the second pass: the queue aq3 is noisy by the rule of its reference runs (span %.2f %%, limit %.2f %%)." % (
                r3["span_percent"], T_LAYER))
        else:
            print("The reference runs of the queue aq3 are complete and not noisy (span %.2f %%, limit %.2f %%)." % (r3["span_percent"], T_LAYER))
        print("SUMMARY of the queue aq3 (second pass of the scan):")
        for cell, c in out["part_b2"].items():
            if c.get("no_verdict"):
                print("  second pass, cell %s: no word of the scan (%s)" % (cell, c["no_verdict"]))
            else:
                m = c["measures"]["layer_us"]
                print("  second pass, cell %s: layer time of %d placements %+.3f to %+.3f %% from placement 0 (sd %.3f %%; sd of placement 0 %.3f %%): %s" % (
                    cell, len(m["d"]), m["d"][m["lowest"]], m["d"][m["highest"]], m["sd_percent"], m["base_sd_percent"], m["word"]))
            r = out["second_pass"].get(cell) or {}
            if "word" not in r:
                print("  both passes, cell %s: no read-out yet" % cell)
            elif r.get("no_verdict"):
                print("  both passes, cell %s: no word (%s)" % (cell, r["no_verdict"]))
            else:
                print("  both passes, cell %s: largest mean of the two differences %.3f %%, a difference of %.2f %% is excluded at or below %.3f %%: %s" % (
                    cell, r["largest_abs_m_percent"], T_LAYER, r["excluded95_below_percent"], r["word"]))


if __name__ == "__main__":
    main()

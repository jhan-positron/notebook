#!/usr/bin/env python3
"""Update 10 of the report page of intel-amd-followup-20261203 (2026-12-04): the second test of item 3.

jhan read the answer row of item 3 and asked what "The arrays of the AMX code path were not moved" meant. The first
test of item 3 moved one array of the dot-product loop. With AMX on, that loop handles about 3.7 % of the key tokens.
The second test (queues aq and aq2 on delphi-3b35, the switch build) moves the five work arrays of the AMX code, which
handles the rest. Design and rules: intel-queue.md, section "Part 3". Read-out: aq-readout.py. The page calls the
test build of this test "the switch build" (arm YB in the run names; its first form was arm YA).

Words: tron = the inference program under test. AMX = an instruction set of the Intel CPU. AMX code = the code path
of tron that handles a full, fully visible KV page (64 key tokens) with AMX. Switch build = the probe build (commit
8ea3868a3f) plus one offset switch for each of the five work arrays of the AMX code. Offset = the start address of an
array modulo 4,096 bytes. Placement = one offset for each of the five arrays. Cell T = 4 users, cell X = 16 users.

numbers()  the numbers of the second test (called at the end of gen_report.build_numbers())
row3(), finding4()  the pieces of part 1 that change (called by part8.part1())
part2()    the subsections of part 2, section 5, and the reference line
"""
import json
import math
import re
import statistics

T_LAYER, T_RATE = 1.17, 0.85
CELLS = (("T", "4 users"), ("X", "16 users"))
# letter, name in the code, switch, what the array holds, memory, bytes, written by, read by
ARRAYS = (
    ("Q", "amx_qpack", "TRON_PROBE_AMX_Q_OFFSET", "the query rows of one token, packed for the tiles", "heap, one slot for each token of a call", 4096,
     "pack_q_group_128x4, once for each token and call", "tile loads of the first kernel (queries times K rows), in every page visit"),
    ("T", "s_transposed", "TRON_PROBE_AMX_T_OFFSET", "the raw scores in the order of the tiles: one row for each key token", "stack of the first kernel", 4096,
     "4 tile stores of the first kernel", "transpose_scores, which copies them to S"),
    ("S", "s_pages", "TRON_PROBE_AMX_S_OFFSET", "the scores: one row of 64 for each of the 16 query heads", "stack of apply_dense_amx_page", 4096,
     "transpose_scores, then the softmax step rewrites it in place", "the softmax step, then the second kernel"),
    ("P", "P", "TRON_PROBE_AMX_P_OFFSET", "the weights (the scores after the softmax step) as bf16", "thread-local data of the second kernel", 2048,
     "the second kernel, from S", "tile loads of the second kernel (weights times V)"),
    ("O", "amx_o", "TRON_PROBE_AMX_O_OFFSET", "the output of the second kernel: 16 rows of 128 values", "stack of apply_dense_amx_page", 8192,
     "8 tile stores of the second kernel", "the update of the running sums (v*, s*, m*)"),
)
NAME = {a[0]: a[1] for a in ARRAYS}
ROLE = {"Q": "packed query", "T": "scores, tile order", "S": "scores", "P": "weights", "O": "output"}
WORDS = [
    ("AMX code", "The code path of tron that handles a full and fully visible KV page with AMX: two AMX kernels and the softmax step between them. Every other page "
                 "visit goes to the dot-product loop."),
    ("tile", "A register of AMX that holds a small matrix (16 rows of 64 bytes). A tile load reads it from memory, and a tile store writes it to memory."),
    ("switch build", "The probe build (commit 8ea3868a3f) plus a patch that gives each of the five work arrays of the AMX code a switch for its offset. The patch is "
                     "not committed. Its runs carry the arm name YB."),
    ("placement", "One offset for each of the five work arrays of the AMX code."),
]
WORD = {"same": "no difference of the size that counts", "open": "undecided", "differs": "a difference of the size that counts",
        "differs, side A is higher": "a difference: the first side is higher", "differs, side A is lower": "a difference: the first side is lower"}


def pstd(v):
    return statistics.stdev(v) if len(v) > 1 else 0.0


def final_part(c):
    """True when the words of one comparison of the read-out are a verdict: every run is there, no run is void, and
    the reference runs of its queue are complete and not noisy (key no_verdict of aq-readout.py)."""
    return bool(c.get("complete")) and not c.get("void") and not c.get("no_verdict")


def read_identity(text):
    """aq-identity.txt -> [dict(run, build, sha, words, equal, env, start, seen={array name: {offset: threads}})]."""
    out = []
    for blk in re.split(r"(?m)^(?=id-)", text or ""):
        m = re.match(r"(id-\S+): build (\w+), token file sha256 (\w+) \((\d+) words\) (equal to id-Y|DIFFERENT from id-Y)", blk)
        if not m:
            continue
        e = {"run": m.group(1), "build": m.group(2), "sha": m.group(3), "words": int(m.group(4)), "equal": m.group(5).startswith("equal"), "seen": {}}
        env = re.search(r"environment: (.*)", blk)
        e["env"] = env.group(1).strip() if env else ""
        st = re.search(r"amx_probe: q_pack offset (\d+), s_transposed offset (\d+), s_pages offset (\d+), p_weights offset (\d+), o offset (\d+)", blk)
        e["start"] = dict(zip("QTSPO", map(int, st.groups()))) if st else None
        for name, rest in re.findall(r"^\s+(\w+): offsets reported at first use \(count offset\):(.*)$", blk, re.M):
            e["seen"][name] = {int(o): int(c) for c, o in re.findall(r"(\d+) (\d+);", rest)}
        out.append(e)
    return out


def read_smoke(text):
    """smoke-aq-check.txt -> {run: dict(sha, layer, rate, kernel, share, cpu)} from the lines of aq-readout.py --runs."""
    out = {}
    for m in re.finditer(r"^(\w+__\w+__p\d+)\s+sha256 (\w+)\s+layer ([\d.]+) us\s+decode rate ([\d.]+) tokens/s\s+kernel ([\d.]+) ticks per key token\s+"
                         r"AMX share ([\d.]+) %\s+work_queue CPU (\w+)", text or "", re.M):
        out[m.group(1)] = {"sha": m.group(2), "layer": float(m.group(3)), "rate": float(m.group(4)), "kernel": float(m.group(5)), "share": float(m.group(6)),
                           "cpu": m.group(7)}
    return out


def numbers(P, N, I, D, G):
    """Declares every number that the texts of update 10 use, and leaves the data of the tables and charts in D["p10"]."""
    E = D["p10"] = {"state": "none", "c_state": "none"}
    f_int, f_pct, f_rng, f_ival = G.f_int, G.f_pct, G.f_rng, G.f_ival
    aq = E["aq"] = I.json("aq")
    plan = E["plan"] = (aq or {}).get("plan") or {}

    # ---- the build, the patch, the same-tokens check, the trial runs -------------------------------------------------
    patch = I.text("aq_patch") or ""
    add = len([l for l in patch.split("\n") if l.startswith("+") and not l.startswith("+++")])
    rem = len([l for l in patch.split("\n") if l.startswith("-") and not l.startswith("---")])
    P("aq_patch_add", f_int(add) if patch else None, "aq_patch", "count of the lines that start with one plus sign")
    P("aq_patch_rem", f_int(rem) if patch else None, "aq_patch", "count of the lines that start with one minus sign")
    P("aq_patch_files", f_int(len(re.findall(r"^diff --git ", patch, re.M))) if patch else None, "aq_patch", "count of the lines \"diff --git\"")
    b, by = I.text("aq_build") or "", I.text("aq_build_y") or ""
    tls = lambda t: (lambda m: int(m.group(1), 16) if m else None)(re.search(r"TLS segment: file size \w+, memory size (0x[0-9a-f]+)", t))
    sha = lambda t, f: (lambda m: m.group(1)[:16] if m else None)(re.search(r"^(\w{64})  %s$" % re.escape(f), t, re.M))
    E["ya_sha"], E["y_sha"] = sha(b, "gen/rinzler"), sha(by, "gen/rinzler")
    P("aq_ya_sha", E["ya_sha"], "aq_build", "sha256 of gen/rinzler, first 16 digits")
    P("aq_ya_tls", (f_int(tls(b)) + " bytes") if tls(b) else None, "aq_build", "TLS segment: memory size")
    P("aq_y_tls", (f_int(tls(by)) + " bytes") if tls(by) else None, "aq_build_y", "TLS segment: memory size")
    P("aq_tls_diff", (f_int(tls(b) - tls(by)) + " bytes") if tls(b) and tls(by) else None, "aq_build", "TLS memory size of the switch build minus that of the probe build (aq_build_y)")
    m = re.search(r"built (\S+) in (\d+) s", b)
    P("aq_ya_built", m.group(1).replace("T", " ").replace("Z", " UTC") if m else None, "aq_build", "line \"targets\": time of the build")
    idt = E["identity"] = read_identity(I.text("aq_identity"))
    ya = [e for e in idt if e["build"] != "y"]
    ok = bool(idt) and all(e["equal"] for e in idt) and bool(re.search(r"^IDENTITY: all token files are identical", I.text("aq_identity") or "", re.M))
    E["identity_ok"] = ok
    P("aq_id_runs", f_int(len(idt)) if idt else None, "aq_identity", "count of the run blocks")
    P("aq_id_ya", f_int(len(ya)) if idt else None, "aq_identity", "count of the run blocks of the switch build (tag yb)")
    P("aq_id_words", f_int(idt[0]["words"]) if idt else None, "aq_identity", "words of the token file of the first run")
    thr = [c for e in ya for d in e["seen"].values() for c in d.values()]
    P("aq_id_threads", (f_int(min(thr)) if min(thr) == max(thr) else "%d to %d" % (min(thr), max(thr))) if thr else None, "aq_identity",
      "threads that reported an array at its first use, lowest and highest count of the runs of the switch build")
    sm = E["smoke"] = read_smoke(I.text("aq_smoke"))
    y1, a1 = sm.get("T__Y__p94981"), sm.get("T__YB__p94982")
    P("aq_smoke_y", ("%.2f us" % y1["layer"]) if y1 else None, "aq_smoke", "run T__Y__p94981: layer time")
    P("aq_smoke_ya", ("%.2f us" % a1["layer"]) if a1 else None, "aq_smoke", "run T__YB__p94982: layer time")
    P("aq_smoke_diff", f_pct(100.0 * (a1["layer"] - y1["layer"]) / y1["layer"]) if y1 and a1 else None, "aq_smoke",
      "layer time of run T__YB__p94982 against run T__Y__p94981, in percent of the second")
    ex = re.search(r"^=== the lines of one worker thread of run (\S+).*\n((?:amx_probe:.*\n?)+)", I.text("aq_smoke") or "", re.M)
    E["example_run"], E["example"] = (ex.group(1), ex.group(2).strip().split("\n")) if ex else ("", [])
    b1 = I.text("aq_build_form1") or ""
    P("aq_f1_sha", sha(b1, "gen/rinzler"), "aq_build_form1", "sha256 of gen/rinzler, first 16 digits")
    sm1 = read_smoke(I.text("aq_smoke_form1"))
    y0, a0 = sm1.get("T__Y__p95991"), sm1.get("T__YA__p95992")
    P("aq_f1_smoke_y", ("%.2f us" % y0["layer"]) if y0 else None, "aq_smoke_form1", "run T__Y__p95991: layer time")
    P("aq_f1_smoke_ya", ("%.2f us" % a0["layer"]) if a0 else None, "aq_smoke_form1", "run T__YA__p95992: layer time")
    P("aq_f1_smoke_diff", f_pct(100.0 * (a0["layer"] - y0["layer"]) / y0["layer"]) if y0 and a0 else None, "aq_smoke_form1",
      "layer time of run T__YA__p95992 against run T__Y__p95991, in percent of the second")
    idt1 = read_identity(I.text("aq_identity_form1"))
    P("aq_f1_id_runs", f_int(len(idt1)) if idt1 else None, "aq_identity_form1", "count of the run blocks")
    E["f1_identity_ok"] = bool(idt1) and all(e["equal"] for e in idt1)
    fq2 = ((D.get("fq") or {}).get("part2") or {})
    for cell, _ in CELLS:
        v = (((fq2.get(cell) or {}).get("settings") or {}).get("A0") or {}).get("amx_share")
        P("aq_first_share_%s" % cell, ("%.2f %%" % v) if v else None, "fq", "part2.%s.settings.A0.amx_share" % cell)

    # ---- the review of the patch: counts from the journal of the workflow (one JSON line for each agent) ------------------
    sev, verd = [], []
    for line in (I.text("aq_review_journal") or "").split("\n"):
        try:
            r = (json.loads(line) if line.strip() else {}).get("result")
        except ValueError:
            r = None
        if isinstance(r, dict) and "findings" in r:
            sev += [f.get("severity") for f in r["findings"]]
        elif isinstance(r, dict) and "is_real" in r:
            verd.append(bool(r["is_real"]))
    has_rev = bool(sev) and len(verd) == len(sev)
    how_rev = "lines of the type \"result\": "
    P("aq_rev_findings", f_int(len(sev)) if has_rev else None, "aq_review_journal", how_rev + "count of the findings of the three reviewers")
    P("aq_rev_minor", f_int(sev.count("minor")) if has_rev else None, "aq_review_journal", how_rev + "findings with the severity \"minor\"")
    P("aq_rev_notes", f_int(sev.count("note")) if has_rev else None, "aq_review_journal", how_rev + "findings with the severity \"note\"")
    P("aq_rev_real", f_int(verd.count(True)) if has_rev else None, "aq_review_journal", how_rev + "verdicts of the checking agents with is_real true")
    P("aq_rev_not_real", f_int(verd.count(False)) if has_rev else None, "aq_review_journal", how_rev + "verdicts of the checking agents with is_real false")
    E["rev_other"] = sorted(set(x for x in sev if x not in ("minor", "note")))

    # ---- the review of the tools of the second queue: counts from the journal of its workflow ---------------------------------------
    sev2, verd2 = [], []
    for line in (I.text("aq2_review_journal") or "").split("\n"):
        try:
            r = (json.loads(line) if line.strip() else {}).get("result")
        except ValueError:
            r = None
        if isinstance(r, dict) and "findings" in r:
            sev2 += [f.get("severity") for f in r["findings"]]
        elif isinstance(r, dict) and "is_real" in r:
            verd2.append(bool(r["is_real"]))
    has2 = bool(sev2) and len(verd2) == len(sev2)
    E["rev2_ok"] = has2
    for name, val, how in (("aq2_rev_findings", len(sev2), "count of the findings of the four reviewers"),
                           ("aq2_rev_major", sev2.count("major"), "findings with the severity \"major\""),
                           ("aq2_rev_minor", sev2.count("minor"), "findings with the severity \"minor\""),
                           ("aq2_rev_notes", sev2.count("note"), "findings with the severity \"note\""),
                           ("aq2_rev_real", verd2.count(True), "verdicts of the checking agents with is_real true"),
                           ("aq2_rev_not_real", verd2.count(False), "verdicts of the checking agents with is_real false")):
        P(name, f_int(val) if has2 else None, "aq2_review_journal", how_rev + how)

    # ---- where the packed query stands in builds without a switch (register samples of 2026-12-01, tool qaddr.py) -----------
    for tag, key in (("y", "aq_qaddr_y"), ("m", "aq_qaddr_m")):
        t = I.text(key) or ""
        m = re.search(r"(\d+) lines, (\d+) lines with rip in the readable part of the kernel, (\d+) threads", t)
        dv = re.search(r"distinct values of Q modulo 4096 over all threads: (\d+):", t)
        ch = re.search(r"threads with more than one value: (\d+)", t)
        z = re.search(r"values that are multiples of 4096 \(page aligned\): (\d+) of (\d+) thread values", t)
        rows = re.findall(r"^\s+tid \S+ \S+\s+(\d+) lines, samples\s+\d+ to\s+\d+, Q modulo 4096: ([\d ]+), Q modulo 64: ([\d ]+), example", t, re.M)
        ok_q = bool(m and dv and ch and z and rows and len(rows) == int(m.group(3)))
        P("aq_q_%s_samples" % tag, f_int(int(m.group(2))) if ok_q else None, key, "first line: lines with the instruction pointer in the readable part of the kernel")
        P("aq_q_%s_threads" % tag, f_int(int(m.group(3))) if ok_q else None, key, "first line: threads")
        P("aq_q_%s_offsets" % tag, f_int(int(dv.group(1))) if ok_q else None, key, "line \"distinct values of Q modulo 4096 over all threads\"")
        P("aq_q_%s_changed" % tag, f_int(int(ch.group(1))) if ok_q else None, key, "line \"threads with more than one value\"")
        P("aq_q_%s_multi" % tag, f_int(sum(1 for r in rows if int(r[0]) >= 2)) if ok_q else None, key, "count of the thread lines with 2 or more sample lines")
        P("aq_q_%s_at0" % tag, f_int(int(z.group(1))) if ok_q else None, key, "line \"values that are multiples of 4096\": the first count")
        E["q_%s_ok" % tag] = ok_q
        E["q_%s_all64" % tag] = ok_q and all(r[2].strip() == "0" for r in rows)

    # ---- where the four other arrays stand in the nightly build (the same samples, tool amx-places.py) -------------------------
    tp = I.text("aq_places_y") or ""
    m = re.search(r"(\d+) lines, (\d+) lines in the first kernel, (\d+) lines in the second kernel, (\d+) threads", tp)
    ny = {}
    for k in ("Q", "T", "S", "P", "O", "caller", "thread pointer"):
        mm = re.search(r"^%s\s+offsets modulo 4096 \(threads\): (\d+) different: (.*?); threads with more than one value: (\d+); not a multiple of 64: (\d+)"
                       % re.escape(k), tp, re.M)
        if mm:
            vals = [(int(o), int(n)) for o, n in re.findall(r"(\d+)\((\d+)\)", mm.group(2))]
            ny[k] = {"n": int(mm.group(1)), "vals": vals, "threads": sum(n for _, n in vals), "multi": int(mm.group(3))}
    ok_ny = bool(m) and all(k in ny for k in ("T", "S", "P", "O", "caller", "thread pointer")) and all(ny[k]["n"] == 1 for k in ("T", "S", "P", "O", "caller", "thread pointer"))
    E["ny"] = ny if ok_ny else {}
    P("aq_ny_qk", f_int(int(m.group(2))) if ok_ny else None, "aq_places_y", "line \"load address\": lines in the first kernel")
    P("aq_ny_pv", f_int(int(m.group(3))) if ok_ny else None, "aq_places_y", "line \"load address\": lines in the second kernel")
    P("aq_ny_threads", f_int(int(m.group(4))) if ok_ny else None, "aq_places_y", "line \"load address\": threads")
    for k, short in (("T", "T"), ("S", "S"), ("P", "P"), ("O", "O"), ("caller", "caller"), ("thread pointer", "tp")):
        P("aq_ny_%s" % short, f_int(ny[k]["vals"][0][0]) if ok_ny else None, "aq_places_y", "line \"%s\": the one offset" % k)
        P("aq_ny_%s_threads" % short, f_int(ny[k]["threads"]) if ok_ny else None, "aq_places_y", "line \"%s\": threads at that offset" % k)
    pn_, pn2_ = plan.get("placement_n") or {}, plan.get("placement_n2") or {}
    E["placement_n"], E["placement_n2"] = pn_, pn2_
    E["n_matches"] = bool(ok_ny and pn_) and all(pn_[a] == ny[a]["vals"][0][0] for a in "TSPO")
    if ok_ny and pn_ and not E["n_matches"]:
        G.warn("Update 10: the setting N of the plan does not equal the places read from the samples of the nightly build.")
    P("aq_stack_move", (f_int(plan["stack_move"]) + " bytes") if plan.get("stack_move") else None, "aq", "plan.stack_move")

    # ---- the queue aq: the state ------------------------------------------------------------------------------------------
    P("aq_n_place", f_int(len(plan["placements"]) - 1) if plan else None, "aq", "plan.placements: count without placement 0")
    if not aq:
        for n in ("aq_runs_done", "aq_runs_total", "aq_ref_span", "aq_share_rng", "aq_read"):
            P(n, None, "aq", "the read-out is not there yet")
        return
    runs = aq.get("runs") or {}
    refs = aq.get("references") or {}
    A, B, C, DD = aq.get("part_a") or {}, aq.get("part_b") or {}, aq.get("part_c") or {}, aq.get("part_d") or {}
    EE = aq.get("part_e") or {}
    FF, GG = aq.get("part_f") or {}, aq.get("part_g") or {}
    E["positions"] = aq.get("positions") or {}
    total = 3 + 2 * (2 * plan["rounds_a"] + plan["blocks"] * (1 + plan["per_block"]))
    done = (sum(1 for v in refs.get("layer_us") or [] if v is not None) + sum(2 * (A.get(c) or {}).get("rounds_done", 0) for c, _ in CELLS) +
            sum((B.get(c) or {}).get("base_done", 0) + (B.get(c) or {}).get("placements_done", 0) for c, _ in CELLS))
    P("aq_runs_done", f_int(done), "aq", "complete runs of the queue aq: references, part_a.*.rounds_done times 2, part_b.*.base_done and placements_done")
    P("aq_runs_total", f_int(total), "aq", "plan: 3 reference runs, 2 cells times (2 times rounds_a plus blocks times (1 plus per_block))")
    P("aq_read", (aq.get("read") or "").replace("T", " ").replace("Z", " UTC"), "aq", "read")
    P("aq_ref_span", ("%.2f %%" % refs["span_percent"]) if refs.get("span_percent") is not None else None, "aq", "references.span_percent")
    void = aq.get("void") or []
    E["void"] = void
    if not aq.get("complete_ab"):
        E["state"] = "interim"
    elif refs.get("noisy"):
        E["state"] = "noisy"
    elif void:
        E["state"] = "void"
    else:
        E["state"] = "done"
    arm = "__%s__" % plan.get("arm", "YB")
    E["arm"] = arm
    ya_runs = [r for name, r in runs.items() if arm in name]
    sh = [r["amx_share"] for r in ya_runs if r.get("amx_share") is not None]
    P("aq_share_rng", ("%.2f to %.2f %%" % (min(sh), max(sh))) if sh else None, "aq", "runs.*.amx_share of the runs of the switch build, lowest and highest")
    ts = [min(r["threads_seen"].values()) for r in ya_runs if r.get("threads_seen")]
    P("aq_threads_rng", (("%d to %d" % (min(ts), max(ts))) if min(ts) != max(ts) else "%d" % min(ts)) if ts else None, "aq", "runs.*.threads_seen of the runs of the switch build: the lowest count of the five arrays, lowest and highest run")
    P("aq_ya_runs", f_int(len(ya_runs)), "aq", "count of the runs of the switch build in runs")
    for cell_ in ("T", "X", "H"):
        s_ = [r["amx_share"] for name, r in runs.items() if name.startswith(cell_ + "__") and (cell_ == "H" or arm in name) and r.get("amx_share") is not None]
        P("aq_share_" + cell_, ("%.2f %%" % statistics.fmean(s_)) if s_ and max(s_) - min(s_) < 0.005 else None, "aq",
          "runs.*.amx_share: mean over the runs of %s (all lie within 0.005 points)" % (
              "the reference cell" if cell_ == "H" else "the switch build with %s users" % ("4" if cell_ == "T" else "16")))
    qn_ = ["the first queue"] + [n_ for k_, n_ in (("aq2_runs", "the second queue"), ("aq3_runs", "the queue of the second pass")) if (aq.get(k_) or {}).get("listed")]
    E["ya_queues"] = qn_[0] if len(qn_) == 1 else ", ".join(qn_[:-1]) + " and " + qn_[-1]
    ld = [r["load"] for r in runs.values() if r.get("load")]
    for k, name in (("busy_all", "aq_load_all"), ("busy_node1", "aq_load_ours"), ("busy_node0", "aq_load_other")):
        v = [l[k] for l in ld if k in l]
        P(name, ("%.1f to %.1f %%" % (min(v), max(v))) if v else None, "aq", "runs.*.load.%s, lowest and highest" % k)

    # ---- part A and part C: pairs ---------------------------------------------------------------------------------------------
    def pair_numbers(pre, part, what):
        words = {}
        for cell, _ in CELLS:
            c = part.get(cell) or {}
            for q, lim in (("layer", T_LAYER), ("rate", T_RATE), ("kernel", None)):
                r = c.get(q) or {}
                has = "mean" in r
                P("%s_%s_%s" % (pre, cell, q), f_ival(r) if has else None, "aq", "%s.%s.%s: mean, lo, hi" % (what, cell, q))
                P("%s_%s_%s_mean" % (pre, cell, q), f_pct(r["mean"]) if has else None, "aq", "%s.%s.%s.mean" % (what, cell, q))
                if lim:
                    words[(cell, q)] = r.get("word") if final_part(c) else None
            P("%s_%s_pairs" % (pre, cell), f_int(c.get("rounds_done", 0)), "aq", "%s.%s.rounds_done" % (what, cell))
        return words

    E["a_words"] = pair_numbers("aq_A", A, "part_a")
    E["c_words"] = pair_numbers("aq_C", C, "part_c") if C else {}
    E["d_words"] = pair_numbers("aq_D", DD, "part_d") if DD else {}
    E["e_words"] = pair_numbers("aq_E", EE, "part_e") if EE else {}
    E["f_words"] = pair_numbers("aq_F", FF, "part_f") if FF else {}
    E["g_words"] = pair_numbers("aq_G", GG, "part_g") if GG else {}
    for pre, part, what in (("aq_C", C, "part_c"), ("aq_D", DD, "part_d"), ("aq_E", EE, "part_e"), ("aq_F", FF, "part_f"), ("aq_G", GG, "part_g")):
        if not part:
            for cell, _ in CELLS:
                for q in ("layer", "rate", "kernel"):
                    P("%s_%s_%s" % (pre, cell, q), None, "aq", "%s is not there yet" % what)
                    P("%s_%s_%s_mean" % (pre, cell, q), None, "aq", "%s is not there yet" % what)
                P("%s_%s_pairs" % (pre, cell), None, "aq", "%s is not there yet" % what)
    whole = lambda part: all(final_part(part.get(c) or {}) for c, _ in CELLS)
    if C:
        E["c_state"] = "done" if whole(C) else "interim"
    E["d_state"] = ("done" if whole(DD) else "interim") if DD else "none"
    E["e_state"] = ("done" if whole(EE) else "interim") if EE else "none"
    E["f_state"] = ("done" if whole(FF) else "interim") if FF else "none"
    E["g_state"] = ("done" if whole(GG) else "interim") if GG else "none"
    # ---- the repeat of the layout of the nightly build at two stack positions with 4 users (queue aq4, read-out aq-g2.py) ----
    g2 = E["g2"] = (I.json("aq_g2") if "aq_g2" in I.spec else None) or {}
    c2, r2 = g2.get("part_g2") or {}, g2.get("references") or {}
    if "aq_g2" in I.spec:
        for q in ("layer", "rate", "kernel"):
            r = c2.get(q) or {}
            P("aq_G2_%s" % q, f_ival(r) if "mean" in r else None, "aq_g2", "part_g2.%s: mean, lo, hi" % q)
        P("aq_G2_pairs", f_int(c2["rounds"]) if c2.get("rounds") else None, "aq_g2", "part_g2.rounds")
        P("aq_G2_pairs_done", f_int(c2.get("rounds_done", 0)) if c2 else None, "aq_g2", "part_g2.rounds_done")
        P("aq_G2_ref_span", ("%.2f %%" % r2["span_percent"]) if r2.get("span_percent") is not None else None, "aq_g2", "references.span_percent")
        rl = g2.get("runs_listed") or {}
        P("aq_G2_runs_done", f_int(rl["complete"]) if rl else None, "aq_g2", "runs_listed.complete")
        P("aq_G2_runs_total", f_int(rl["listed"]) if rl else None, "aq_g2", "runs_listed.listed")
        al = (g2.get("all") or {}).get("layer") or {}
        P("aq_G2_all_layer", f_ival(al) if "mean" in al else None, "aq_g2", "all.layer: mean, lo, hi over the pairs of both queues")
        P("aq_G2_all_pairs", f_int(al["n"]) if "n" in al else None, "aq_g2", "all.layer.n")
        P("aq_G2_read", (g2.get("read") or "").replace("T", " ").replace("Z", " UTC") if g2 else None, "aq_g2", "read")
        sd2 = (g2.get("sides") or {}).get("layer") or {}
        for side_ in ("N", "N2"):
            v_ = (sd2.get(side_) or {}).get("sd_percent")
            P("aq_G2_sd_%s" % side_, ("%.2f %%" % v_) if v_ is not None else None, "aq_g2", "sides.layer.%s.sd_percent" % side_)
        ld2 = [r["load"] for name, r in (g2.get("runs") or {}).items() if r.get("load") and str(r.get("pass"))[:3] in ("895", "896", "809") and
               int(r["pass"]) not in (plan.get("refs") or []) + (plan.get("refs_c") or []) + (plan.get("refs_3") or [])]
        for k, name in (("busy_all", "aq_G2_load_all"), ("busy_node1", "aq_G2_load_ours"), ("busy_node0", "aq_G2_load_other")):
            v_ = [l[k] for l in ld2 if k in l]
            P(name, ("%.1f to %.1f %%" % (min(v_), max(v_))) if v_ else None, "aq_g2", "runs.*.load.%s of the runs of the queue aq4, lowest and highest" % k)
    if not c2:
        E["g2_state"] = "none"
    elif not (g2.get("complete") and c2.get("complete") and r2.get("complete")):
        E["g2_state"] = "interim"
    elif r2.get("void") or c2.get("void"):
        E["g2_state"] = "void"
    elif r2.get("noisy"):
        E["g2_state"] = "noisy"
    else:
        E["g2_state"] = "done"
    E["g2_words"] = ({q: (c2.get(q) or {}).get("word") for q in ("layer", "rate")} if E["g2_state"] == "done" and final_part(c2) else {})
    pd = plan.get("placement_d") or {}
    E["placement_d"] = pd
    for cell, _ in CELLS:
        c = C.get(cell) or {}
        P("aq_C_%s_slow" % cell, f_int(c["slow"]) if "slow" in c else None, "aq", "part_c.%s.slow: placement number" % cell)
        P("aq_C_%s_fast" % cell, f_int(c["fast"]) if "fast" in c else None, "aq", "part_c.%s.fast: placement number" % cell)

    # ---- part B: the scan ---------------------------------------------------------------------------------------------------------
    E["b_words"] = {}
    allmax = []
    for cell, _ in CELLS:
        c = B.get(cell) or {}
        m = (c.get("measures") or {}).get("layer_us") or {}
        d = {int(k): v for k, v in (m.get("d") or {}).items()}
        has = bool(d)
        how = "part_b.%s.measures.layer_us" % cell
        P("aq_B_%s_rng" % cell, f_rng(min(d.values()), max(d.values())) if has else None, "aq", how + ".d: lowest and highest")
        P("aq_B_%s_lo" % cell, f_pct(min(d.values())) if has else None, "aq", how + ".d: lowest")
        P("aq_B_%s_hi" % cell, f_pct(max(d.values())) if has else None, "aq", how + ".d: highest")
        P("aq_B_%s_lo_at" % cell, f_int(m["lowest"]) if has else None, "aq", how + ".lowest: placement number")
        P("aq_B_%s_hi_at" % cell, f_int(m["highest"]) if has else None, "aq", how + ".highest: placement number")
        P("aq_B_%s_absmax" % cell, ("%.2f %%" % max(abs(x) for x in d.values())) if has else None, "aq", how + ".d: the largest distance from 0")
        P("aq_B_%s_sd" % cell, ("%.2f %%" % m["sd_percent"]) if has and m.get("sd_percent") is not None else None, "aq", how + ".sd_percent")
        P("aq_B_%s_base_sd" % cell, ("%.2f %%" % m["base_sd_percent"]) if has else None, "aq", how + ".base_sd_percent")
        P("aq_B_%s_base_span" % cell, ("%.2f %%" % m["base_span_percent"]) if has else None, "aq", how + ".base_span_percent")
        P("aq_B_%s_base" % cell, ("%.2f us" % m["base_mean"]) if has else None, "aq", how + ".base_mean")
        P("aq_B_%s_n" % cell, f_int(len(d)) if has else None, "aq", how + ".d: count")
        P("aq_B_%s_base_n" % cell, f_int(len(m.get("base_runs") or [])) if has else None, "aq", how + ".base_runs: count")
        P("aq_B_%s_cand_n" % cell, f_int(len(m.get("candidates") or [])) if has else None, "aq", how + ".candidates: count")
        E["b_words"][cell] = (m.get("candidates") or []) if (has and final_part(c)) else None
        P("aq_B_%s_reach" % cell, ("%.2f %%" % m["reach95_percent"]) if m.get("reach95_percent") is not None else None, "aq", how + ".reach95_percent")
        P("aq_B_%s_excl" % cell, ("%.2f %%" % m["excluded95_below_percent"]) if m.get("excluded95_below_percent") is not None else None, "aq",
          how + ".excluded95_below_percent: 1.17 % minus the margin of one run")
        P("aq_B_%s_above_n" % cell, f_int(len(m["above_excluded95"])) if m.get("above_excluded95") is not None else None, "aq", how + ".above_excluded95: count")
        fa = m.get("first_after_other_cell") or {}
        P("aq_B_%s_fa_base" % cell, ("%d of %d" % (fa["base"], fa["base_runs"])) if fa else None, "aq", how + ".first_after_other_cell: base and base_runs")
        if has:
            allmax.append(max(abs(x) for x in d.values()))
        for q in ("kernel", "tps"):
            mm = (c.get("measures") or {}).get(q) or {}
            dd = list((mm.get("d") or {}).values())
            P("aq_B_%s_%s_rng" % (cell, q), f_rng(min(dd), max(dd)) if dd else None, "aq", "part_b.%s.measures.%s.d: lowest and highest" % (cell, q))
            P("aq_B_%s_%s_base_sd" % (cell, q), ("%.2f %%" % mm["base_sd_percent"]) if dd else None, "aq", "part_b.%s.measures.%s.base_sd_percent" % (cell, q))
    P("aq_B_absmax", ("%.2f %%" % max(allmax)) if allmax else None, "aq", "part_b.*.measures.layer_us.d: the largest distance from 0 of both cells")
    P("aq_B_cells", f_int(len(allmax)) if allmax else None, "aq", "part_b: cells with values")

    # ---- what the scan excludes, and its second pass (queue aq3; design note, changes of 2026-12-04 21:18 UTC) -------------
    B2, SP2 = aq.get("part_b2") or {}, aq.get("second_pass") or {}
    E["scan_state"] = {}
    E["b2_words"] = {}
    allmax2, runs2 = [], 0
    rlim = None
    for cell, _ in CELLS:
        c1, c2, r = B.get(cell) or {}, B2.get(cell) or {}, SP2.get(cell) or {}
        m1 = (c1.get("measures") or {}).get("layer_us") or {}
        m2 = (c2.get("measures") or {}).get("layer_us") or {}
        d2 = list((m2.get("d") or {}).values())
        how = "second_pass.%s" % cell
        P("aq3_%s_rng" % cell, f_rng(min(d2), max(d2)) if d2 else None, "aq", "part_b2.%s.measures.layer_us.d: lowest and highest" % cell)
        P("aq3_%s_n" % cell, f_int(len(d2)) if d2 else None, "aq", "part_b2.%s.measures.layer_us.d: count" % cell)
        P("aq3_%s_base_sd" % cell, ("%.2f %%" % m2["base_sd_percent"]) if d2 else None, "aq", "part_b2.%s.measures.layer_us.base_sd_percent" % cell)
        P("aq3_%s_base" % cell, ("%.2f us" % m2["base_mean"]) if d2 else None, "aq", "part_b2.%s.measures.layer_us.base_mean" % cell)
        P("aq3_%s_sd" % cell, ("%.2f %%" % m2["sd_percent"]) if d2 and m2.get("sd_percent") is not None else None, "aq", "part_b2.%s.measures.layer_us.sd_percent" % cell)
        P("aq3_%s_cand_n" % cell, f_int(len(m2.get("candidates") or [])) if d2 else None, "aq", "part_b2.%s.measures.layer_us.candidates: count" % cell)
        fa2 = m2.get("first_after_other_cell") or {}
        P("aq3_%s_fa_base" % cell, ("%d of %d" % (fa2["base"], fa2["base_runs"])) if fa2 else None, "aq", "part_b2.%s.measures.layer_us.first_after_other_cell" % cell)
        P("aq3_%s_mmax" % cell, ("%.2f %%" % r["largest_abs_m_percent"]) if r.get("largest_abs_m_percent") is not None else None, "aq", how + ".largest_abs_m_percent")
        P("aq3_%s_mrng" % cell, f_rng(min(r["m"].values()), max(r["m"].values())) if r.get("m") else None, "aq", how + ".m: lowest and highest")
        P("aq3_%s_excl" % cell, ("%.2f %%" % r["excluded95_below_percent"]) if r.get("excluded95_below_percent") is not None else None, "aq",
          how + ".excluded95_below_percent: 1.17 % minus the margin of a mean of two runs")
        P("aq3_%s_pooled" % cell, ("%.2f %%" % r["pooled_sd_percent"]) if r.get("pooled_sd_percent") is not None else None, "aq", how + ".pooled_sd_percent")
        P("aq3_%s_r" % cell, ("%+.2f" % r["r"]) if r.get("r") is not None else None, "aq", how + ".r")
        P("aq3_%s_shift" % cell, f_pct(r["mean_d2_minus_d"]) if r.get("mean_d2_minus_d") is not None else None, "aq", how + ".mean_d2_minus_d")
        P("aq3_%s_not_n" % cell, f_int(len(r["not_excluded"])) if r.get("not_excluded") is not None else None, "aq", how + ".not_excluded: count")
        P("aq3_%s_absmax" % cell, ("%.2f %%" % max(abs(x) for x in d2)) if d2 else None, "aq", "part_b2.%s.measures.layer_us.d: the largest distance from 0" % cell)
        # A single run of the second pass at or above the limit (read-out 1 of the second pass). None: no complete second pass with a verdict.
        final2 = bool(d2) and final_part(c2) and "word" in r and not r.get("no_verdict")
        cand2 = sorted(int(i) for i in (m2.get("candidates") or [])) if final2 else None
        E["b2_words"][cell] = cand2
        d1m = {int(k): v for k, v in (m1.get("d") or {}).items()}
        d2m = {int(k): v for k, v in (m2.get("d") or {}).items()}
        mm_ = {int(k): v for k, v in (r.get("m") or {}).items()}
        P("aq3_%s_cand_text" % cell, "; ".join("placement %d (%s in the second pass, %s in the first, mean %s)" % (
            i, f_pct(d2m[i]), f_pct(d1m[i]) if i in d1m else "no value", f_pct(mm_[i]) if i in mm_ else "no value") for i in cand2) if cand2 else None, "aq",
          "part_b2.%s.measures.layer_us.candidates, each with its d of both passes and with second_pass.%s.m" % (cell, cell))
        if final2:
            allmax2.append(max(abs(x) for x in d2))
            runs2 += len(d2)
        both_ = list(d1m.values()) + (d2 if final2 else [])
        P("aq_scan_%s_rng" % cell, f_rng(min(both_), max(both_)) if both_ else None, "aq",
          "part_b.%s.measures.layer_us.d, and part_b2.%s.measures.layer_us.d when the second pass is complete and has a verdict: lowest and highest" % (cell, cell))
        rlim = r.get("r_limit") or rlim
        # The state of a cell: "alone" (one pass excludes a difference of the limit at each placement), "two" (the mean of
        # two passes does), "two-not" (two passes, and some placements stay), "open" (one pass does not, and no
        # complete second pass with a verdict), None (no final scan).
        if not final_part(c1) or m1.get("scan_alone_excludes") is None:
            st = None
        elif m1["scan_alone_excludes"]:
            st = "alone"
        elif "word" in r and not r.get("no_verdict") and final_part(c2):
            st = "two" if not r["not_excluded"] else "two-not"
        else:
            st = "open"
        E["scan_state"][cell] = st
    P("aq3_r_limit", ("%.2f" % rlim) if rlim is not None else None, "aq", "second_pass.*.r_limit")
    runs1 = sum(len((((B.get(c) or {}).get("measures") or {}).get("layer_us") or {}).get("d") or {}) for c, _ in CELLS)
    P("aq_B_absmax_all", ("%.2f %%" % max(allmax + allmax2)) if allmax else None, "aq",
      "part_b.*.measures.layer_us.d and part_b2.*.measures.layer_us.d (complete second passes with a verdict): the largest distance from 0")
    P("aq_scan_runs", f_int(runs1 + runs2) if runs1 else None, "aq", "count of the placement runs of the scan: part_b.*.measures.layer_us.d, plus part_b2 of the "
      "complete second passes with a verdict")
    r3, ref3 = aq.get("aq3_runs") or {}, aq.get("references_3") or {}
    P("aq3_runs_done", f_int(r3["complete"]) if r3 else None, "aq", "aq3_runs.complete")
    P("aq3_runs_total", f_int(r3["listed"]) if r3 else None, "aq", "aq3_runs.listed")
    P("aq3_ref_span", ("%.2f %%" % ref3["span_percent"]) if ref3.get("span_percent") is not None else None, "aq", "references_3.span_percent")
    E["aq3"] = {"cells": [c for c, _ in CELLS if c in B2], "listed": bool(r3), "complete": bool(aq.get("complete_aq3")),
                "noisy": ref3.get("noisy"), "ref_complete": ref3.get("complete"), "ref_void": ref3.get("void") or []}

    # ---- exploring read-outs without a rule (fixed in the design note after the review of the tools) ---------------------
    reach = [(((B.get(c) or {}).get("measures") or {}).get("layer_us") or {}).get("reach95_percent") for c, _ in CELLS]
    P("aq_B_reach", ("%.2f %%" % max(reach)) if all(x is not None for x in reach) else None, "aq", "part_b.*.measures.layer_us.reach95_percent: the larger of the two cells")
    sc = aq.get("scan_cells") or {}
    E["scan_cells"] = sc
    P("aq_cells_r", ("%+.2f" % sc["r"]) if sc.get("r") is not None else None, "aq", "scan_cells.r")
    P("aq_cells_n", f_int(sc["n"]) if sc.get("n") else None, "aq", "scan_cells.n")
    P("aq_cells_limit", ("%.3f" % sc["limit"]) if sc.get("limit") is not None else None, "aq", "scan_cells.limit")
    ex = aq.get("exploring") or {}
    E["exploring"] = ex
    for cell, _ in CELLS:
        e = ex.get(cell) or {}
        for q, key in (("layer", "layer_us"), ("rate", "tps")):
            r = e.get(key) or {}
            P("aq_e0_%s_%s" % (cell, q), f_pct(r["diff_percent"]) if r else None, "aq", "exploring.%s.%s.diff_percent" % (cell, key))
        P("aq_e0_%s_runs" % cell, f_int(e["e0_runs"]) if e.get("e0_runs") else None, "aq", "exploring.%s.e0_runs" % cell)
        nm_ = e.get("n_against_mean_placement") or {}
        P("aq_nmean_%s" % cell, f_pct(nm_["diff"]) if nm_ else None, "aq", "exploring.%s.n_against_mean_placement.diff" % cell)
        P("aq_nmean_%s_md" % cell, f_pct(nm_["mean_d"]) if nm_ else None, "aq", "exploring.%s.n_against_mean_placement.mean_d" % cell)

    # ---- the second queue: its reference runs and its state ------------------------------------------------------------------
    rc = aq.get("references_c") or {}
    ra = aq.get("reference_all") or {}
    a2 = aq.get("aq2_runs") or {}
    P("aq_ref2_span", ("%.2f %%" % rc["span_percent"]) if rc.get("span_percent") is not None else None, "aq", "references_c.span_percent")
    P("aq_ref_all_span", ("%.2f %%" % ra["span_percent"]) if ra.get("span_percent") is not None else None, "aq", "reference_all.span_percent")
    P("aq2_runs_done", f_int(a2["complete"]) if a2 else None, "aq", "aq2_runs.complete")
    P("aq2_runs_total", f_int(a2["listed"]) if a2 else None, "aq", "aq2_runs.listed")
    if not rc:
        E["aq2_state"] = "none"
    elif rc.get("void"):
        E["aq2_state"] = "void-ref"
    elif not rc.get("complete") or not aq.get("complete_aq2"):
        E["aq2_state"] = "interim"
    elif rc.get("noisy"):
        E["aq2_state"] = "noisy"
    else:
        E["aq2_state"] = "done"
    # ---- confirmation runs of the placement of the scan with the highest mean of two passes (queues aq5 and aq6, read-out aq-p14.py) ----
    E["p14"], E["p14_state"], E["p14_words"], E["p14_second"] = {}, {}, {}, {}
    for cell, key, ranges in (("T", "aq_p14", ("897", "898")), ("X", "aq_p14x", ("887", "888"))):
        j = (I.json(key) if key in I.spec else None) or {}
        E["p14"][cell] = j
        c_, r_ = j.get("part") or {}, j.get("references") or {}
        if key in I.spec:
            for q in ("layer", "rate", "kernel"):
                r = c_.get(q) or {}
                P("p14_%s_%s" % (cell, q), f_ival(r) if "mean" in r else None, key, "part.%s: mean, lo, hi" % q)
            L_ = c_.get("layer") or {}
            P("p14_%s_layer_mean" % cell, f_pct(L_["mean"]) if "mean" in L_ else None, key, "part.layer.mean")
            P("p14_%s_pairs" % cell, f_int(c_["rounds"]) if c_.get("rounds") else None, key, "part.rounds")
            rl = j.get("runs_listed") or {}
            P("p14_%s_runs_done" % cell, f_int(rl["complete"]) if rl else None, key, "runs_listed.complete")
            P("p14_%s_runs_total" % cell, f_int(rl["listed"]) if rl else None, key, "runs_listed.listed")
            P("p14_%s_ref_span" % cell, ("%.2f %%" % r_["span_percent"]) if r_.get("span_percent") is not None else None, key, "references.span_percent")
            P("p14_%s_read" % cell, (j.get("read") or "").replace("T", " ").replace("Z", " UTC") if j else None, key, "read")
            sd_ = (j.get("sides") or {}).get("layer") or {}
            for side_ in ("P14", "P0"):
                v_ = (sd_.get(side_) or {}).get("sd_percent")
                P("p14_%s_sd_%s" % (cell, side_), ("%.2f %%" % v_) if v_ is not None else None, key, "sides.layer.%s.sd_percent" % side_)
            ld_ = [r["load"] for r in (j.get("runs") or {}).values() if r.get("load") and str(r.get("pass"))[:3] in ranges]
            for k, name in (("busy_all", "all"), ("busy_node1", "ours"), ("busy_node0", "other")):
                v_ = [l[k] for l in ld_ if k in l]
                P("p14_%s_load_%s" % (cell, name), ("%.1f to %.1f %%" % (min(v_), max(v_))) if v_ else None, key,
                  "runs.*.load.%s of the pair runs of the queue, lowest and highest" % k)
        if not c_:
            st_ = "none"
        elif not (j.get("complete") and c_.get("complete") and r_.get("complete")):
            st_ = "interim"
        elif r_.get("void") or c_.get("void"):
            st_ = "void"
        elif r_.get("noisy"):
            st_ = "noisy"
        else:
            st_ = "done"
        E["p14_state"][cell] = st_
        fin_ = st_ == "done" and final_part(c_)
        E["p14_words"][cell] = {q: (c_.get(q) or {}).get("word") for q in ("layer", "rate")} if fin_ else {}
        E["p14_second"][cell] = j.get("second_word") if fin_ else None
    # Whether the rule asks for the pairs with 16 users: True or False with a complete first stage, None before.
    E["p14_stage2"] = (E["p14"]["T"] or {}).get("stage2_runs") if E["p14_state"]["T"] in ("done", "void", "noisy") else None
    mT_ = {int(k): x for k, x in ((SP2.get("T") or {}).get("m") or {}).items()}
    no14 = ((E["p14"]["T"].get("plan") or {}).get("placement")) or (max(mT_, key=mT_.get) if mT_ else None)
    E["p14_no"] = no14
    how14 = "the placement of the confirmation runs (plan.placement of aq_p14), else the placement with the highest second_pass.T.m"
    P("p14_no", f_int(no14) if no14 is not None else None, "aq", how14)
    pl14 = (plan.get("placements") or [])
    P("p14_offsets", ", ".join("%s %s" % (a, f_int(pl14[no14][a])) for a in "QTSPO") if no14 is not None and len(pl14) > no14 else None, "aq",
      "plan.placements of that placement: the five offsets in bytes")
    k14 = str(no14)
    d1_ = ((((B.get("T") or {}).get("measures") or {}).get("layer_us") or {}).get("d") or {}).get(k14)
    d2_ = ((((B2.get("T") or {}).get("measures") or {}).get("layer_us") or {}).get("d") or {}).get(k14)
    dx_ = ((((B.get("X") or {}).get("measures") or {}).get("layer_us") or {}).get("d") or {}).get(k14)
    m14 = mT_.get(no14)
    ex14 = (SP2.get("T") or {}).get("excluded95_below_percent")
    P("p14_scan_d", f_pct(d1_) if d1_ is not None else None, "aq", "part_b.T.measures.layer_us.d of that placement")
    P("p14_scan_d2", f_pct(d2_) if d2_ is not None else None, "aq", "part_b2.T.measures.layer_us.d of that placement")
    P("p14_scan_dX", f_pct(dx_) if dx_ is not None else None, "aq", "part_b.X.measures.layer_us.d of that placement")
    P("p14_scan_m", f_pct(m14) if m14 is not None else None, "aq", "second_pass.T.m of that placement")
    P("p14_scan_gap", ("%.2f percentage points" % (ex14 - m14)) if m14 is not None and ex14 is not None else None, "aq",
      "second_pass.T.excluded95_below_percent minus second_pass.T.m of that placement")
    nx_ = sorted((x, i) for i, x in mT_.items() if i != no14)
    P("p14_scan_next", f_pct(nx_[-1][0]) if nx_ else None, "aq", "second_pass.T.m: the highest value of the other placements")
    P("p14_scan_next_at", f_int(nx_[-1][1]) if nx_ else None, "aq", "second_pass.T.m: the placement with the highest value of the other placements")
    # ---- count of slow starts (queues aq5 and aq7, read-out aq-slow.py), and the stored runs that raised the question ----
    E["slow"], E["slow_state"], E["slow_word"] = {}, {}, {}
    for q_, key, tkey, ranges in (("aq5", "aq_slow5", "P14", ("897", "898")), ("aq7", "aq_slow7", "N2", ("889", "899"))):
        j = (I.json(key) if key in I.spec else None) or {}
        E["slow"][q_] = j
        c_, r_, n_ = j.get("part") or {}, j.get("references") or {}, j.get("count") or {}
        if key in I.spec:
            for side_ in ("test", "base"):
                s_ = n_.get(side_) or {}
                P("slow_%s_%s" % (q_, side_), ("%d of %d" % (s_["slow"], s_["n"])) if s_ else None, key, "count.%s: slow, n" % side_)
            P("slow_%s_p" % q_, (("p = %.4f" % n_["p"]) if n_["p"] >= 0.0001 else "p below 0.0001") if "p" in n_ else None, key, "count.p")
            P("slow_%s_limit" % q_, ("%.2f us" % n_["limit"]) if "limit" in n_ else None, key, "count.limit")
            P("slow_%s_median" % q_, ("%.2f us" % n_["median_base"]) if "median_base" in n_ else None, key, "count.median_base")
            rl = j.get("runs_listed") or {}
            P("slow_%s_runs_done" % q_, f_int(rl["complete"]) if rl else None, key, "runs_listed.complete")
            P("slow_%s_runs_total" % q_, f_int(rl["listed"]) if rl else None, key, "runs_listed.listed")
            P("slow_%s_ref_span" % q_, ("%.2f %%" % r_["span_percent"]) if r_.get("span_percent") is not None else None, key, "references.span_percent")
            P("slow_%s_read" % q_, (j.get("read") or "").replace("T", " ").replace("Z", " UTC") if j else None, key, "read")
            P("slow_%s_rounds" % q_, f_int(c_["rounds"]) if c_.get("rounds") else None, key, "part.rounds")
            L_ = c_.get("layer") or {}
            P("slow_%s_mean" % q_, f_ival(L_) if "mean" in L_ else None, key, "part.layer: mean, lo, hi (the test side minus the base side, percent of the base side)")
            P("slow_%s_mean_only" % q_, f_pct(L_["mean"]) if "mean" in L_ else None, key, "part.layer.mean (the test side minus the base side, percent of the base side)")
            P("slow_%s_factor" % q_, ("%.4f" % L_["factor"]) if L_.get("factor") else None, key, "part.layer.factor")
            if L_.get("first") and L_.get("second") and len(L_["first"]) == len(L_["second"]):
                back_ = [100.0 * (b_ - a_) / a_ for a_, b_ in zip(L_["first"], L_["second"])]
                P("slow_%s_back" % q_, f_pct(statistics.fmean(back_)), key,
                  "part.layer.first and .second: mean of (base side - test side) in percent of the test side, over the pairs")
                E.setdefault("slow_back", {})[q_] = statistics.fmean(back_)
            else:
                P("slow_%s_back" % q_, None, key, "part.layer.first and .second")
            g_ = (j.get("groups") or {}).get(tkey) or {}
            gs_, go_ = g_.get("slow") or {}, g_.get("other") or {}
            both_ = bool(gs_ and go_)
            P("slow_%s_slow_us" % q_, ("%.2f us" % gs_["layer_us"]) if gs_ else None, key, "groups.%s.slow.layer_us" % tkey)
            P("slow_%s_other_us" % q_, ("%.2f us" % go_["layer_us"]) if go_ else None, key, "groups.%s.other.layer_us" % tkey)
            P("slow_%s_gap" % q_, ("%.2f %%" % (100.0 * (gs_["layer_us"] / go_["layer_us"] - 1.0))) if both_ else None, key,
              "groups.%s: slow.layer_us over other.layer_us, minus 1, in percent" % tkey)
            P("slow_%s_rate_gap" % q_, ("%.2f %%" % (100.0 * (1.0 - gs_["tps"] / go_["tps"]))) if both_ else None, key,
              "groups.%s: 1 minus slow.tps over other.tps, in percent" % tkey)
            P("slow_%s_kernel_slow" % q_, ("%.2f ticks" % gs_["kernel"]) if gs_ else None, key, "groups.%s.slow.kernel" % tkey)
            P("slow_%s_kernel_other" % q_, ("%.2f ticks" % go_["kernel"]) if go_ else None, key, "groups.%s.other.kernel" % tkey)
            ld_ = [r["load"] for r in (j.get("runs") or {}).values() if r.get("load") and str(r.get("pass"))[:3] in ranges]
            for k, name in (("busy_all", "all"), ("busy_node1", "ours"), ("busy_node0", "other")):
                v_ = [l[k] for l in ld_ if k in l]
                P("slow_%s_load_%s" % (q_, name), ("%.1f to %.1f %%" % (min(v_), max(v_))) if v_ else None, key,
                  "runs.*.load.%s of the pair runs of the queue, lowest and highest" % k)
        if not c_:
            st_ = "none"
        elif not (j.get("complete") and c_.get("complete") and r_.get("complete")):
            st_ = "interim"
        elif r_.get("void") or c_.get("void"):
            st_ = "void"
        elif r_.get("noisy"):
            st_ = "noisy"
        else:
            st_ = "done"
        E["slow_state"][q_] = st_
        E["slow_word"][q_] = j.get("word") if st_ == "done" and j.get("valid") and n_ else None
    seen = E["slow_seen"] = slow_seen(aq or {}, g2)
    how_ = "runs of the read-outs aq and aq_g2 (queues aq, aq2p, aq2, aq3, aq4), computed by slow_seen() of part10.py: "
    sr_ = seen.get("rule") or {}
    qp_ = sr_.get("q_pairs") or []
    # The rows of the 18 earlier pairs in the table of section 2: the first one names the keys and the limit, the others point at it.
    how2_ = ("old.layer and part_g2.layer, first and second" + (
        (" (the %d pairs of the queue aq2 and the %d pairs of the queue aq4)" % tuple(qp_)) if len(qp_) == 2 else "") +
        ", computed by slow_seen() of part10.py. A slow run is a run of the second side (second stack position) above 1.006 times the median of the "
        "first side (nightly layout) of the same queue. Value: ")
    how3_ = ("the keys and the limit of the row \"%d of %d\": " % (sr_["n2_slow"], sr_["n2_n"])) if sr_ else how_
    P("slow_seen_n2", ("%d of %d" % (sr_["n2_slow"], sr_["n2_n"])) if sr_ else None, "aq_g2",
      how2_ + "count of the slow runs, and count of the runs of the second side")
    P("slow_seen_n", ("%d of %d" % (sr_["n_slow"], sr_["n_n"])) if sr_ else None, "aq_g2",
      how3_ + "count of the runs of the first side above the limit, and count of the runs of the first side")
    P("slow_seen_n2_slow", f_int(sr_["n2_slow"]) if sr_ else None, "aq_g2", how3_ + "count of the slow runs")
    P("slow_seen_n2_other", f_int(sr_["n2_n"] - sr_["n2_slow"]) if sr_ else None, "aq_g2", how3_ + "count of the runs of the second side that are not slow")
    P("slow_seen_pairs", f_int(sr_["n2_n"]) if sr_ else None, "aq_g2", how3_ + "count of the pairs of the two queues")
    P("slow_seen_runs", f_int(sr_["n2_n"] + sr_["n_n"]) if sr_ else None, "aq_g2", how3_ + "count of the runs of both sides")
    P("slow_seen_p", ("%.4f" % sr_["p"]) if sr_ else None, "aq_g2", how_ + "Fisher's exact test with one side on these two counts")
    P("slow_seen_slow_us", ("%.2f us" % sr_["slow_us"]) if sr_.get("slow_us") else None, "aq_g2", how_ + "mean layer time of the slow runs at the second stack position")
    P("slow_seen_other_us", ("%.2f us" % sr_["other_us"]) if sr_.get("other_us") else None, "aq_g2", how_ + "mean layer time of its other runs")
    P("slow_seen_gap", ("%.2f %%" % sr_["gap"]) if sr_.get("gap") is not None else None, "aq_g2",
      how3_ + ("mean layer time of the %d slow runs over the mean of the %d other runs of the second side, minus 1, in percent" % (
          sr_["n2_slow"], sr_["n2_n"] - sr_["n2_slow"]) if sr_ else "slow mean over other mean, minus 1, in percent"))
    P("slow_seen_rate_gap", ("%.2f %%" % sr_["rate_gap"]) if sr_.get("rate_gap") is not None else None, "aq_g2",
      how_ + "1 minus the mean decode rate of the slow runs over that of the other runs, in percent")
    P("slow_seen_kernel_slow", ("%.2f ticks" % sr_["kernel_slow"]) if sr_.get("kernel_slow") else None, "aq_g2", how_ + "mean kernel time of the slow runs")
    P("slow_seen_kernel_other", ("%.2f ticks" % sr_["kernel_other"]) if sr_.get("kernel_other") else None, "aq_g2", how_ + "mean kernel time of the other runs")
    for cell_ in ("T", "X"):
        sc_ = seen.get(cell_) or {}
        P("slow_seen_%s_n" % cell_, f_int(sc_["n"]) if sc_ else None, "aq", how_ + "stored runs of the cell")
        P("slow_seen_%s_median" % cell_, ("%.2f us" % sc_["median"]) if sc_ else None, "aq", how_ + "median layer time of these runs")
        P("slow_seen_%s_high" % cell_, f_int(sc_["high"]) if sc_ else None, "aq", how_ + "runs more than 0.7 % above that median")
    st_ = seen.get("T") or {}
    P("slow_seen_T_n2", ("%d of the %d" % (st_["n2_high"], st_["n2_n"])) if "n2_n" in st_ else None, "aq", how_ + "the same count for the runs at the second stack position")
    P("slow_seen_T_other", ("%d of the %d" % (st_["other_high"], st_["other_n"])) if "other_n" in st_ else None, "aq", how_ + "the same count for all other runs")
    pc = aq.get("positions_check") or {}
    E["positions_check"] = pc
    P("aq_pos_usable", f_int(pc["usable"]) if pc else None, "aq", "positions_check.usable")
    E["pick_ok"] = {c: (C.get(c) or {}).get("pick_matches_scan") for c, _ in CELLS} if C else {}
    # Every place at which a run of the switch build put an array, over all read-outs of the second test. The scan alone puts each array at
    # as many places as it has placements. The base placement and the pair comparisons add places.
    place_ = {a_: set() for a_ in "QTSPO"}
    for j_ in (aq or {}, g2 or {}, (E.get("p14") or {}).get("T") or {}, (E.get("p14") or {}).get("X") or {}, E["slow"].get("aq5") or {},
               E["slow"].get("aq7") or {}):
        for n_, v_ in (j_.get("runs") or {}).items():
            if n_.split("__")[1:2] == ["YB"] and v_.get("placement"):
                for a_ in "QTSPO":
                    place_[a_].add(v_["placement"][a_])
    pcnt_ = {a_: len(s_) for a_, s_ in place_.items()}
    E["place_counts"] = pcnt_
    plc_ = (aq.get("plan") or {}).get("placements") or []
    scan_ = {a_: {p_[a_] for p_ in plc_[1:]} for a_ in "QTSPO"} if len(plc_) > 1 else {}
    add_ = [(len(place_[a_] - scan_[a_]), a_) for a_ in "TSPO" + "Q" if scan_ and place_[a_] - scan_[a_]]
    E["place_add_text"] = ("The base placement and the pair comparisons add " + ", ".join(
        ("%d %s for %s" % (n_, "place" if n_ == 1 else "places", a_)) if i_ == 0 else "%d for %s" % (n_, a_) for i_, (n_, a_) in enumerate(add_[:-1])) + (
            " and " if len(add_) > 1 else "") + (("%d for %s" % add_[-1]) if len(add_) > 1 else "%d %s for %s" % (
                add_[0][0], "place" if add_[0][0] == 1 else "places", add_[0][1])) + ".") if add_ else ""
    P("aq_place_rng", (("%d to %d" % (min(pcnt_.values()), max(pcnt_.values())) if min(pcnt_.values()) != max(pcnt_.values()) else f_int(min(pcnt_.values())))
                       if min(pcnt_.values()) else None), "aq",
      "runs.*.placement of the runs of the switch build in this read-out and in the read-outs of the repeat (aq_g2), of the confirmation runs (aq_p14) and "
      "of the new queue of the count of slow starts (aq_slow7): count of the different offsets of each array, lowest and highest (%s)" % ", ".join(
          "%s %d" % (a_, pcnt_[a_]) for a_ in sorted(pcnt_, key=lambda a_: (pcnt_[a_], "QTSPO".index(a_)))))
    step_ = all(o_ % 64 == 0 for p_ in plc_ for o_ in p_.values()) if plc_ else False
    P("aq_place_all", f_int(4096 // 64) if step_ else None, "aq",
      "plan.placements: every offset is a multiple of 64 bytes, and 4,096 bytes divided by 64 bytes gives 64 places")
    # The decode rate over every pair comparison of test 2 that has a rule (the comparisons of the first two queues, the repeat and the
    # confirmation runs): how many are undecided.
    v_ = verdicts(E)
    rw_ = rate_words_all(E, v_) if v_ else []
    P("aq_rate_open_of", ("%d of %d" % (sum(1 for x_ in rw_ if not x_ or x_ == "open"), len(rw_))) if rw_ else None, "aq",
      "pair comparisons with rate.word \"open\", of all pair comparisons of test 2 with a rule: part_a, part_c, part_d, part_e, part_f and part_g with the "
      "cells T and X, part_g2 of the repeat (aq_g2) and part of the confirmation runs (aq_p14)")


# ---- part 1 ---------------------------------------------------------------------------------------------------------------
def verdicts(E):
    """The words of the second test, or None while the queue aq is not complete and valid.
    Returns dict(a_layer, a_rate, b_clean, cand, c_layer, c_rate, c_done)."""
    if E.get("state") != "done":
        return None
    aw, bw, cw = E["a_words"], E["b_words"], E.get("c_words") or {}
    dw, ew = E.get("d_words") or {}, E.get("e_words") or {}
    fw, gw = E.get("f_words") or {}, E.get("g_words") or {}
    cand = {c: bw.get(c) for c, _ in CELLS}
    # cand2: the single runs of a complete second pass at or above the limit. None for a cell without such a pass.
    cand2 = {c: (E.get("b2_words") or {}).get(c) for c, _ in CELLS}
    return {"a_layer": [aw.get((c, "layer")) for c, _ in CELLS], "a_rate": [aw.get((c, "rate")) for c, _ in CELLS],
            "b_clean": all(v == [] for v in cand.values()), "cand": cand,
            "cand2": cand2, "b2_clean": all(not v for v in cand2.values()), "pass2": [c for c, _ in CELLS if cand2[c] is not None],
            "c_done": E.get("c_state") == "done",
            # False when the run list of the slowest against the fastest placement names other placements than the two ends of the scan
            "c_ends": all(x is not False for x in (E.get("pick_ok") or {}).values()),
            "c_layer": [cw.get((c, "layer")) for c, _ in CELLS], "c_rate": [cw.get((c, "rate")) for c, _ in CELLS],
            "d_done": E.get("d_state") == "done", "e_done": E.get("e_state") == "done",
            "d_layer": [dw.get((c, "layer")) for c, _ in CELLS], "d_rate": [dw.get((c, "rate")) for c, _ in CELLS],
            "e_layer": [ew.get((c, "layer")) for c, _ in CELLS], "e_rate": [ew.get((c, "rate")) for c, _ in CELLS],
            "f_done": E.get("f_state") == "done", "g_done": E.get("g_state") == "done",
            "f_layer": [fw.get((c, "layer")) for c, _ in CELLS], "f_rate": [fw.get((c, "rate")) for c, _ in CELLS],
            "g_layer": [gw.get((c, "layer")) for c, _ in CELLS], "g_rate": [gw.get((c, "rate")) for c, _ in CELLS]}


REPEAT_TAIL = {"same": "shows no difference of the size that counts", "open": "is undecided too", "differs": "shows a difference of the size that counts",
               "invalid": "gave no valid result"}


def repeat_word(E, v):
    """The word of the layer time in the repeat of the layout of the nightly build at two stack positions with 4 users (queue
    aq4), when that repeat is complete and valid and the 6 pairs of the second queue left this comparison undecided. Else None.
    Returns "same", "open" or "differs", and "invalid" for a complete repeat without a valid word (a noisy queue or a void run)."""
    if not v or not v.get("g_done") or v["g_layer"][0] != "open":
        return None
    if E.get("g2_state") in ("noisy", "void"):
        return "invalid"
    w = (E.get("g2_words") or {}).get("layer")
    if not w:
        return None
    return "differs" if w.startswith("differs") else w


def pair_words(v, q):
    """The words of every complete pair comparison of the second test for one quantity ("layer" or "rate")."""
    return (v["a_" + q] + (v["c_" + q] if v["c_done"] else []) + (v["d_" + q] if v["d_done"] else []) + (v["e_" + q] if v["e_done"] else []) +
            (v["f_" + q] if v["f_done"] else []) + (v["g_" + q] if v["g_done"] else []))


def rate_words_all(E, v):
    """The words of the decode rate of every pair comparison of test 2 that has a rule: the comparisons of the first two queues, the
    repeat and the confirmation runs (with 16 users too when that queue has a result)."""
    g2c, p14c = ((E.get("g2") or {}).get("part_g2") or {}), (((E.get("p14") or {}).get("T") or {}).get("part") or {})
    p14x = (((E.get("p14") or {}).get("X") or {}).get("part") or {})
    return list(pair_words(v, "rate")) + [(g2c.get("rate") or {}).get("word"), (p14c.get("rate") or {}).get("word")] + (
        [(p14x.get("rate") or {}).get("word")] if p14_kind(E, "X") else [])


def cells_words(ws):
    """The verdict words of the two cells (4 users, 16 users) as one phrase."""
    a, b = (WORD.get(x, x or "no verdict") for x in ws)
    return a if a == b else "%s with 4 users and %s with 16 users" % (a, b)


def scan_strength(E):
    """One sentence of part 1 on what the scan excludes (design note, changes of 2026-12-04 21:18 UTC)."""
    st = E.get("scan_state") or {}
    users = dict(CELLS)
    alone = [c for c, _ in CELLS if st.get(c) == "alone"]
    two = [c for c, _ in CELLS if st.get(c) == "two"]
    two_not = [c for c, _ in CELLS if st.get(c) == "two-not"]
    if len(alone) == len(CELLS):
        return "By its largest single difference, the scan excludes a true difference of 1.17 % at each placement, at both user counts (95 % for each placement)."
    if len(two) == len(CELLS):
        return ("One pass of the scan did not exclude a true difference of 1.17 % at each placement, so the scan ran twice. The mean of the two passes "
                "excludes it at each placement, at both user counts (95 % for each placement).")
    if len(alone) + len(two) == len(CELLS):
        return ("The scan excludes a true difference of 1.17 %% at each placement (95 %% for each one): with %s by one pass, and with %s by the mean of two "
                "passes." % (users[alone[0]], users[two[0]]))
    if two_not and len(alone) + len(two) + len(two_not) == len(CELLS):
        parts = ["With %s the mean of two passes of the scan does not exclude a true difference of 1.17 %% at {aq3_%s_not_n} of the 40 placements." % (users[c], c)
                 for c in two_not]
        parts += ["With %s the scan excludes it at each placement." % users[c] for c in alone + two]
        return " ".join(parts)
    return "The scan has one run for each placement. One pass finds a true difference of 1.17 % in half of the cases, and one of {aq_B_reach} in 95 % of them."


P14_CONFIRMED = "a small difference is confirmed"


def p14_kind(E, cell="T"):
    """The result of the confirmation runs of the placement of the scan with the highest mean of two passes (queue aq5 with 4 users,
    queue aq6 with 16): "differs", "open", "confirmed" (no difference of the size that counts, and the whole interval lies above
    0), "not confirmed" (no difference of the size that counts, and the interval holds 0 or lies below it). None without a valid
    result."""
    if (E.get("p14_state") or {}).get(cell) != "done":
        return None
    w = ((E.get("p14_words") or {}).get(cell) or {}).get("layer")
    if not w:
        return None
    if w.startswith("differs"):
        return "differs"
    if w == "open":
        return "open"
    return "confirmed" if (E.get("p14_second") or {}).get(cell) == P14_CONFIRMED else "not confirmed"


def p14_part1(E):
    """Part 1: the sentences of finding 4 on the confirmation runs. Empty without a valid result with 4 users."""
    k = p14_kind(E)
    if not k:
        return ""
    lead = " Placement {p14_no} has the highest mean of the two passes with 4 users ({p14_scan_m}). "
    s = {"differs": " In {p14_T_pairs} new pairs with 4 users, placement {p14_no} differs from the base placement by the size that counts: {p14_T_layer}.",
         "open": lead + "{p14_T_pairs} new pairs against the base placement leave it undecided: {p14_T_layer}.",
         "confirmed": lead + "{p14_T_pairs} new pairs against the base placement confirm a difference below the size that counts: {p14_T_layer}.",
         "not confirmed": lead + "{p14_T_pairs} new pairs against the base placement do not confirm a difference: {p14_T_layer}."}[k]
    kx = p14_kind(E, "X")
    if kx:
        s += " The same pairs with 16 users: {p14_X_layer} (%s)." % {
            "differs": "a difference of the size that counts", "open": "undecided", "confirmed": "a difference below the size that counts",
            "not confirmed": "no difference confirmed"}[kx]
    elif E.get("p14_stage2") and (E.get("p14_state") or {}).get("X") in ("void", "noisy"):
        s += " The same pairs with 16 users gave no valid result."
    return s


def fisher_one_sided(a, n1, b, n2):
    """Fisher's exact test with one side: the chance of a or more slow starts among n1 runs, when a + b slow starts fall by chance
    on n1 + n2 runs (the same calculation as in aq-slow.py)."""
    tot = a + b
    return sum(math.comb(n1, k) * math.comb(n2, tot - k) for k in range(a, min(n1, tot) + 1) if tot - k <= n2) / math.comb(n1 + n2, tot)


def slow_seen(aq, g2):
    """The stored runs that raised the question of the slow starts (queues aq, aq2, aq3 and aq4). Read-outs without a rule.
    "rule": the two queues with pairs of the nightly layout (first side) and the nightly layout at the second stack position (second
    side), counted with the limit of the count rule (1.006 times the median of the first side of the queue), and the two groups of the
    second side. "T", "X": all stored runs of a cell, counted against 1.007 times their median."""
    out = {}
    runs = dict((aq or {}).get("runs") or {})
    runs.update((g2 or {}).get("runs") or {})
    plan = (g2 or {}).get("plan") or {}
    pn, pn2 = plan.get("placement_n"), plan.get("placement_n2")
    for cell in ("T", "X"):
        rs = [v for v in runs.values() if v.get("cell") == cell and v.get("layer_us") is not None]
        if not rs:
            continue
        med = statistics.median(v["layer_us"] for v in rs)
        hi = [v for v in rs if v["layer_us"] > 1.007 * med]
        out[cell] = {"n": len(rs), "median": med, "high": len(hi)}
        if cell == "T" and pn2:
            n2 = [v for v in rs if v.get("placement") == pn2]
            out[cell].update(n2_n=len(n2), n2_high=sum(1 for v in n2 if v["layer_us"] > 1.007 * med),
                             other_n=len(rs) - len(n2), other_high=len(hi) - sum(1 for v in n2 if v["layer_us"] > 1.007 * med))
    a = b = na = nb = 0
    slow, other, q_pairs = [], [], []
    for c in ((g2 or {}).get("old") or {}, (g2 or {}).get("part_g2") or {}):
        L = c.get("layer") or {}
        first, second = L.get("first") or [], L.get("second") or []
        if not first or not second or not c.get("complete"):
            continue
        lim = 1.006 * statistics.median(first)
        q_pairs.append(len(second))
        a, na, b, nb = a + sum(1 for x in second if x > lim), na + len(second), b + sum(1 for x in first if x > lim), nb + len(first)
        # the runs of the second side with their decode rate and kernel time, found by their layer time
        for x in second:
            r = [v for v in runs.values() if v.get("cell") == "T" and v.get("placement") == pn2 and v.get("layer_us") == x]
            if len(r) == 1:
                (slow if x > lim else other).append(r[0])
    if na and nb:
        out["rule"] = {"n2_slow": a, "n2_n": na, "n_slow": b, "n_n": nb, "p": fisher_one_sided(a, na, b, nb), "q_pairs": q_pairs}
        if slow and other and len(slow) + len(other) == na:
            ms, mo = statistics.fmean(v["layer_us"] for v in slow), statistics.fmean(v["layer_us"] for v in other)
            out["rule"].update(slow_us=ms, other_us=mo, gap=100.0 * (ms / mo - 1.0),
                               rate_gap=100.0 * (1.0 - statistics.fmean(v["tps"] for v in slow) / statistics.fmean(v["tps"] for v in other)),
                               kernel_slow=statistics.fmean(v["kernel"] for v in slow), kernel_other=statistics.fmean(v["kernel"] for v in other))
    return out


def slow_kind(E, q="aq7"):
    """The word of the count of slow starts of one queue: "more" (more slow starts at the test side), "not shown", or None without
    a valid word."""
    w = (E.get("slow_word") or {}).get(q)
    return None if not w else ("more" if w.startswith("more") else "not shown")


def slow_not_measured(E):
    """Item of the list "What the second test does not measure": how often a start is slow."""
    t = "How often a start is slow. The rules of the means do not show whether a layout changes that. "
    if slow_kind(E, "aq5") == "not shown" and slow_kind(E, "aq7") == "not shown":
        return t + ("Two counts by a rule did not show more slow starts at the test side: placement {p14_no} with {slow_aq5_test} against {slow_aq5_base}, "
                    "and the nightly layout at the second stack position with {slow_aq7_test} against {slow_aq7_base} ([[SN:5|Slow starts with 4 users]]). "
                    "\"Not shown\" does not say that the layouts are equal. The cause of a slow start is not known.")
    return t + "[[SNC:5|Slow starts with 4 users]] gives the counts by a rule and their state."


def slow_part1(E, long=False):
    """Finding 4 on the slow starts: the sentences of part 1, or with long=True the text that closes the bullet in part 2. Empty when
    no count has a valid word and no count queue failed."""
    k7, k5 = slow_kind(E, "aq7"), slow_kind(E, "aq5")
    st7 = (E.get("slow_state") or {}).get("aq7", "none")
    if not ((E.get("slow_seen") or {}).get("rule") or {}).get("gap"):
        return ""
    # The look at the earlier pairs came after their runs and has no rule. The count of the new queue has a rule that was written before
    # its runs. The two must not share one form.
    seen = (" Seen after the runs above, 4 users: {slow_seen_n2} runs at the second stack position were slow (layer time {slow_seen_gap} above its other "
            "runs), against {slow_seen_n} at the nightly layout.")
    seen_long = (" Slow starts with 4 users ([[SN:5|Slow starts with 4 users]]). A start is one start of the engine with one run of the load, so each run "
                 "of a pair is one start. Seen after the runs, without a rule: in the {slow_seen_pairs} earlier pairs of the layout of the nightly build at "
                 "two stack positions (the {aq_G_T_pairs} pairs and the {aq_G2_pairs} pairs of the repeat above), {slow_seen_n2} starts at the second stack "
                 "position lie above the limit of the count, against {slow_seen_n} at the nightly layout. The limit is 1.006 times the median layer time "
                 "of the starts at the nightly layout in the same queue. It was chosen on these runs. The {slow_seen_n2_slow} starts have a mean layer "
                 "time {slow_seen_gap} above the {slow_seen_n2_other} other starts at the second stack position." + (
                     " I then wrote the rule of the count before the first run of a new queue with {slow_aq7_rounds} pairs." if st7 != "none" else ""))
    lead = seen_long if long else seen
    unknown = " The cause of a slow start is not known." if long else " Their cause is not known ([[P2:5]])."
    if k7 == "more":
        s = lead + (" By that rule the new pairs show more slow starts at the second stack position: {slow_aq7_test} against {slow_aq7_base} ({slow_aq7_p})."
                    if long else " {slow_aq7_rounds} new pairs with a rule show it too: {slow_aq7_test} against {slow_aq7_base} ({slow_aq7_p}).")
        if k5 == "more":
            s += " Placement {p14_no} has more slow starts than the base placement too: {slow_aq5_test} against {slow_aq5_base}."
        return s + unknown
    if k7 == "not shown":
        s = lead + (" By that rule the {slow_aq7_rounds} new pairs do not show more slow starts at the second stack position: {slow_aq7_test} against "
                    "{slow_aq7_base}." if long else
                    " {slow_aq7_rounds} new pairs with a rule do not show that: {slow_aq7_test} against {slow_aq7_base}.")
        if k5 == "more":
            s += " Placement {p14_no} has more slow starts than the base placement in its new pairs: {slow_aq5_test} against {slow_aq5_base} ({slow_aq5_p})."
        return s + (" The cause of a slow start is not known." if long else "")
    if k5 == "more":
        return lead + (" Placement {p14_no} has more slow starts than the base placement in its new pairs: {slow_aq5_test} against {slow_aq5_base} ("
                       "{slow_aq5_p}).") + unknown
    if st7 in ("void", "noisy"):
        return lead + " A count of slow starts by layout in a new queue gave no valid result" + ("." if long else " ([[P2:5]]).")
    return ""


def row3(E, first_same, first_rate_open):
    """Answer row of item 3 in part 1, or None when the second test has no valid result yet."""
    v = verdicts(E)
    if not v or not first_same:
        return None
    # The row answers jhan's question first: test 1 moved no array of the AMX code. Finding 4 names the placements of test 2.
    lead = ("Tested twice with AMX on, in test builds. No product code is changed. Test 1 moved no array of the AMX code. It moved one array of the "
            "dot-product loop, which handles about {amx_loop_share} of the key tokens. Test 2 moved the five arrays of the AMX code, which handles the "
            "rest. ")
    words = pair_words(v, "layer")
    n_diff = sum(1 for w in words if w and w.startswith("differs"))
    n_open = sum(1 for w in words if not w or w == "open")
    n_cand = sum(len(x or []) for x in v["cand"].values())
    pairs_tail = ("%d of the %d pair comparisons of test 2 %s a difference of the layer time" % (n_diff, len(words), "shows" if n_diff == 1 else "show") if n_diff else
                  "%d of the %d pair comparisons of test 2 %s undecided" % (n_open, len(words), "is" if n_open == 1 else "are") if n_open else "")
    g2w = repeat_word(E, v) if n_open == 1 and not n_diff else None
    if g2w == "same":
        # The repeat decided the one undecided comparison: the row takes the sentence of a test without an undecided comparison.
        # Finding 4 names the 6 undecided pairs and the repeat with their values.
        n_open, pairs_tail = 0, ""
    elif g2w:
        pairs_tail = "1 of the %d pair comparisons of test 2 " % len(words) + {
            "open": "is undecided, also after its repeat",
            "differs": "shows a difference of the size that counts in its repeat", "invalid": "is undecided, and its repeat gave no valid result"}[g2w]
    n_cand2 = sum(len(x or []) for x in v["cand2"].values())
    if v["b_clean"] and n_cand2:
        tail = ("In test 2, %d single %s of the second pass of the scan %s at or above the size that counts for the layer time, and the first pass shows "
                "none. " % (n_cand2, "run" if n_cand2 == 1 else "runs", "lies" if n_cand2 == 1 else "lie") +
                ((pairs_tail[0].upper() + pairs_tail[1:]) if pairs_tail else "No pair comparison of test 2 shows a difference") + " (finding 4).")
    elif v["b_clean"] and not n_diff and not n_open:
        tail = "Layer time: no offset effect of the size that counts (finding 4)."
    elif v["b_clean"]:
        tail = "No single run of the scan of test 2 reached the size that counts. " + pairs_tail[0].upper() + pairs_tail[1:] + " (finding 4)."
    else:
        tail = ("In test 2, %d single %s at or above the size that counts for the layer time. " % (n_cand, "run lies" if n_cand == 1 else "runs lie") + (
            ("The pair runs of the slowest placement against the fastest show " + cells_words(v["c_layer"]) + " (finding 4).")
            if v["c_done"] and v["c_ends"] else "The pair runs that can confirm it are not complete (finding 4)."))
    # The confirmation runs of the placement with the highest mean of two passes: one clause, unless they confirm no difference.
    add = {"differs": "In 12 new pairs, one placement of test 2 differs from the base placement by the size that counts ({p14_T_layer_mean})",
           "open": "One placement of test 2 is undecided in 12 new pairs",
           "confirmed": "One placement of test 2 is slower in 12 new pairs, by less than that size ({p14_T_layer_mean})"}.get(p14_kind(E))
    end = " (finding 4)."
    if add and tail.endswith(end):
        body = tail[:-len(end)]
        if p14_kind(E) == "differs" and body.startswith("Layer time: no offset effect"):
            body = "Test 1 found no offset effect of the size that counts in the layer time."
        tail = body + (" " if body.endswith(".") else ". ") + add + end
    # The count of slow starts: one clause when a layout has them more often by the rule of the count.
    if "more" in (slow_kind(E, "aq7"), slow_kind(E, "aq5")) and tail.endswith(end):
        body = tail[:-len(end)]
        tail = body + (" " if body.endswith(".") else ". ") + "With 4 users, one layout has slow starts more often" + end
    # The row names the decode rate when a comparison of it is undecided: in test 1 (both user counts) or in test 2.
    if (first_rate_open or any((not x) or x == "open" for x in pair_words(v, "rate"))) and tail.endswith(end) and "ecode rate" not in tail:
        body = tail[:-len(end)]
        tail = body + (" " if body.endswith(".") else ". ") + "Decode rate: undecided in part" + end
    return lead + tail


def finding4(E):
    """The heading tail, the bullet and the limit of finding 4 for the second test, or None.
    Returns dict(head, bullet, limit, full)."""
    v = verdicts(E)
    if not v:
        return None
    w = lambda x: WORD.get(x, x or "no verdict")
    lw = pair_words(v, "layer")
    n_diff_l = sum(1 for x in lw if x and x.startswith("differs"))
    n_open_l = sum(1 for x in lw if not x or x == "open")
    users = dict(CELLS)
    g2w = repeat_word(E, v) if n_open_l == 1 and not n_diff_l else None
    und = ("1 of %d pair comparisons %s undecided, and its repeat %s" % (len(lw), "is" if g2w == "invalid" else "was", REPEAT_TAIL[g2w])) if g2w else (
        "%d of %d pair comparisons %s undecided" % (n_open_l, len(lw), "is" if n_open_l == 1 else "are"))
    # The ranges of the single runs of each user count. A cell with a complete second pass gives the range over both passes.
    rng2 = " and ".join("{aq_scan_%s_rng} with %s%s" % (c, u, " (two passes)" if c in v["pass2"] else "") for c, u in CELLS)
    over = "over {aq_n_place}"
    if v["b_clean"] and not v["b2_clean"]:
        n2 = sum(len(x or []) for x in v["cand2"].values())
        head = ("With AMX on, %d of {aq_scan_runs} single runs of the scan of the five arrays of the AMX code %s at or above the size that counts for the layer "
                "time (in the second pass of the scan), and %s" % (
                    n2, "lies" if n2 == 1 else "lie",
                    ("%d of %d pair comparisons %s a difference" % (n_diff_l, len(lw), "shows" if n_diff_l == 1 else "show")) if n_diff_l else
                    und if n_open_l else
                    "no pair comparison shows a difference"))
        b_scan = ("Item 3, test 2: {aq_n_place} placements of the five work arrays of the AMX code against {aq_B_T_base_n} runs of a base placement. Layer time, "
                  "first pass: {aq_B_T_rng} with 4 users and {aq_B_X_rng} with 16. At or above ±1.17 % in a single run of the second pass: " + "; ".join(
                      "with %s {aq3_%s_cand_text}" % (users[c], c) for c, _ in CELLS if v["cand2"][c]) + ".")
    elif v["b_clean"]:
        if n_diff_l:
            head = ("With AMX on, %d of %d pair comparisons of work array places %s a difference of the layer time of the size that counts, and the scan of "
                    "{aq_n_place} placements of the five arrays of the AMX code shows none (at most {aq_B_absmax_all})" % (n_diff_l, len(lw), "shows" if n_diff_l == 1 else "show"))
        elif n_open_l and g2w == "differs":
            head = ("With AMX on, 1 of %d pair comparisons of work array places shows a difference of the layer time of the size that counts in its repeat "
                    "({aq_G2_layer}), and the scan of {aq_n_place} placements of the five arrays of the AMX code shows none (at most {aq_B_absmax_all})" % len(lw))
        elif n_open_l and g2w == "same":
            head = ("With AMX on, no tested place of a work array shows a change of the layer time of the size that counts: at most {aq_B_absmax_all} " + over +
                    " placements of the five arrays of the AMX code")
        elif n_open_l:
            head = ("With AMX on, no tested place of a work array shows a change of the layer time of the size that counts: at most {aq_B_absmax_all} " + over +
                    " placements of the five arrays of the AMX code, " + (
                        "with 1 of %d pair comparisons undecided, also in its repeat" % len(lw) if g2w == "open" else
                        "with 1 of %d pair comparisons undecided (its repeat gave no valid result)" % len(lw) if g2w == "invalid" else
                        "with %d of %d pair comparisons undecided" % (n_open_l, len(lw))))
        else:
            head = ("With AMX on, the tests found no place of a work array that changes the layer time by the size that counts: at most {aq_B_absmax_all} " + over +
                    " placements of the five arrays of the AMX code")
        b_scan = ("Item 3, test 2: {aq_n_place} placements of the five work arrays of the AMX code, " + ("single runs" if v["pass2"] else "one run each") +
                  ", against {aq_B_T_base_n} runs of a base placement. Layer time: " + rng2 + ". No single run reaches the size that counts (±1.17 %).")
    else:
        n = sum(len(x or []) for x in v["cand"].values())
        head = ("With AMX on, %d %s (of {aq_n_place} placements of the five arrays of the AMX code, at two user counts) %s at or above the size that counts for "
                "the layer time, and the pair runs of the slowest placement against the fastest %s" % (
                    n, "single run" if n == 1 else "single runs", "lies" if n == 1 else "lie",
                    ("show " + cells_words(v["c_layer"])) if v["c_done"] and v["c_ends"] else "are not complete"))
        b_scan = ("Item 3, test 2: {aq_n_place} placements of the five work arrays of the AMX code, one run each, against {aq_B_T_base_n} runs of a base placement. "
                  "Layer time: {aq_B_T_rng} with 4 users and {aq_B_X_rng} with 16. At or above ±1.17 % in its single run: " + "; ".join(
                      "placement %s with %s" % (", ".join(map(str, v["cand"][c])), u) for c, u in CELLS if v["cand"][c]) + ".")
    # The confirmation runs of the placement with the highest mean of two passes (queues aq5 and aq6).
    pk, b_p14 = p14_kind(E), p14_part1(E)
    if pk == "differs" and v["b_clean"]:
        head = ("With AMX on, one of {aq_n_place} placements of the five arrays of the AMX code differs from the base placement by the size that counts for "
                "the layer time: {p14_T_layer} in {p14_T_pairs} pairs with 4 users")
    elif pk == "open" and v["b_clean"]:
        head += ", and one placement is undecided in {p14_T_pairs} new pairs: {p14_T_layer}"
    elif pk == "confirmed" and v["b_clean"]:
        head += ". One placement is slower by {p14_T_layer_mean} in {p14_T_pairs} new pairs, below that size"
    b_scan += b_p14
    b_pairs = (" The score array of the AMX code at offset 512 against 2,304, {aq_A_T_pairs} pairs: {aq_A_T_layer} and {aq_A_X_layer} (" +
               (w(v["a_layer"][0]) if v["a_layer"][0] == v["a_layer"][1] else "%s, %s" % (w(v["a_layer"][0]), w(v["a_layer"][1]))) + ").")
    if v["c_done"] and v["c_ends"]:
        b_c = (" The slowest placement of the scan against the fastest, {aq_C_T_pairs} new pairs: {aq_C_T_layer} and {aq_C_X_layer} (" +
               (w(v["c_layer"][0]) if v["c_layer"][0] == v["c_layer"][1] else "%s, %s" % (w(v["c_layer"][0]), w(v["c_layer"][1]))) + ").")
    elif v["c_done"]:
        b_c = (" Two placements of the scan in {aq_C_T_pairs} new pairs (by an error of the run list they are not its slowest and its fastest placement in "
               "each cell): {aq_C_T_layer} and {aq_C_X_layer}.")
    else:
        b_c = " The run of the slowest placement against the fastest is not complete."
    two = lambda ws: w(ws[0]) if ws[0] == ws[1] else "%s, %s" % (w(ws[0]), w(ws[1]))
    if v["g_done"]:
        b_night = (" The layout of the nightly build at two stack positions (score array at 512 against 2,304), {aq_G_T_pairs} pairs. 4 users: "
                   "{aq_G_T_layer}, " + w(v["g_layer"][0]) + ". 16 users: {aq_G_X_layer}, " + w(v["g_layer"][1]) + ".")
    else:
        b_night = ""
    if b_night and g2w == "invalid":
        b_night += " Its repeat with 4 users gave no valid result ([[P2:5]])."
    elif b_night and g2w:
        b_night += " Its repeat with 4 users, {aq_G2_pairs} new pairs: {aq_G2_layer} (" + w(g2w) + ")."
    b_base = (" The places of the nightly build against the base placement: {aq_F_T_layer} and {aq_F_X_layer} (" + two(v["f_layer"]) + ").") if v["f_done"] else ""
    b_ctl = (" Control of the patch, the switch build against the probe build with T, S, P and O at equal places: {aq_D_T_layer} and {aq_D_X_layer} (" + two(v["d_layer"]) + ").") if v["d_done"] else ""
    rates = pair_words(v, "rate")
    n_open = sum(1 for x in rates if x == "open")
    n_diff = sum(1 for x in rates if x and x.startswith("differs"))
    # The scan has no pairs. So the sentence names whose pair comparisons it counts: the ones of test 2 (part 2 lists them).
    of = "the %d pair comparisons of test 2" % len(rates)
    if n_diff and n_open:
        b_rate = " Decode rate: a difference in %d and undecided in %d of %s." % (n_diff, n_open, of)
    elif n_diff:
        b_rate = " Decode rate: a difference in %d of %s." % (n_diff, of)
    elif n_open:
        b_rate = " Decode rate: undecided in %d of %s." % (n_open, of)
    elif len(rates) == 2 and not v["c_done"]:
        b_rate = " Decode rate in the pair runs of the score array at 512 against 2,304: no difference of the size that counts."
    else:
        b_rate = " Decode rate: no difference of the size that counts in all %s." % of.replace("the ", "", 1)
    limit = ("test 2 saw each array at {aq_place_rng} of its {aq_place_all} possible places, on one Intel machine. The {aq_n_place} placements of the scan "
             "put each array at {aq_n_place} places. " + ((E.get("place_add_text") + " ") if E.get("place_add_text") else "") + scan_strength(E) +
             " All workers get one place of the packed query, and the nightly build gives each worker its own ([[P2:5]]).")
    # Part 1 names every other pair comparison of the layer time that is not "no difference of the size that counts".
    others = [("the score array at 512 against 2,304 in the base placement", "A", v["a_layer"], True),
              ("the slowest placement of the scan against the fastest", "C", v["c_layer"], v["c_done"] and v["c_ends"] and v["b_clean"]),
              ("the control of the patch", "D", v["d_layer"], v["d_done"]),
              ("the places of the probe build against the base placement", "E", v["e_layer"], v["e_done"]),
              ("the places of the nightly build against the base placement", "F", v["f_layer"], v["f_done"])]
    outside = [(name, key, ws) for name, key, ws, done in others if done and not all(x == "same" for x in ws)]
    b_out = "".join(" Not so for %s: {aq_%s_T_layer} and {aq_%s_X_layer} (%s)." % (name, key, key, two(ws)) for name, key, ws in outside)
    b_out_plain = "".join(" %s%s: {aq_%s_T_layer} and {aq_%s_X_layer} (%s)." % (name[0].upper(), name[1:], key, key, two(ws)) for name, key, ws in outside)
    # With a candidate of the scan, part 1 names the result of the pair runs that test it directly behind the scan.
    night = b_scan + ("" if v["b_clean"] else b_c) + b_night + b_out_plain + b_rate
    if v["b_clean"] and v["b2_clean"] and v["g_done"] and all(x == "same" for x in v["g_layer"]):
        # The compact form for part 1: the two layer time results share one closing sentence.
        night = ("Item 3, test 2: the five work arrays of the AMX code. {aq_n_place} placements, " + ("single runs" if v["pass2"] else "one run each") +
                 ", against {aq_B_T_base_n} runs of a base placement: " +
                 " and ".join("{aq_scan_%s_rng} (%s%s)" % (c, u, ", two passes" if c in v["pass2"] else "") for c, u in CELLS) +
                 ". The layout of the nightly build at two stack positions (score array at 512 and at 2,304), "
                 "{aq_G_T_pairs} pairs: {aq_G_T_layer} and {aq_G_X_layer}. Layer time: no difference of the size that counts (±1.17 %) in each." + b_p14 +
                 b_out + b_rate)
    if g2w in ("same", "open", "differs") and v["b_clean"] and len(outside) == 0:
        night = (b_scan + " The layout of the nightly build at two stack positions, 4 users: {aq_G_T_layer} in {aq_G_T_pairs} pairs (undecided), then "
                 "{aq_G2_layer} in {aq_G2_pairs} new pairs (" + {"same": "no difference of the size that counts", "open": "undecided again"}.get(
                     g2w, "a difference of the size that counts") +
                 ")." + b_rate)
    # The count of slow starts (queues aq5 and aq7): the sentences close the bullet, and the heading names a layout with more slow starts.
    b_slow = slow_part1(E)
    if "more" in (slow_kind(E, "aq7"), slow_kind(E, "aq5")) and v["b_clean"]:
        long_tail = " shows a change of the layer time of the size that counts: at most {aq_B_absmax_all} " + over + " placements of the five arrays of the AMX code"
        if head.endswith(long_tail):
            # the short form keeps the heading in three lines: the bullet of test 2 names the 40 placements and the five arrays
            head = (head[:-len(long_tail)] + " changes the layer time by the size that counts (at most {aq_B_absmax_all} in a single run). With 4 users, "
                    "one layout has slow starts more often")
        else:
            head += ". With 4 users, one layout has slow starts (about {slow_seen_gap} in the layer time) more often"
    # The lean form of the bullet for part 1: the scan, then the two comparisons with 12 new pairs in one sentence. Only when both have a
    # first word "no difference of the size that counts", the same number of pairs, and no other comparison lies outside. Part 2 has
    # every value of the long form.
    lean = None
    g2c, p14c = ((E.get("g2") or {}).get("part_g2") or {}), (((E.get("p14") or {}).get("T") or {}).get("part") or {})
    if (g2w == "same" and pk in ("confirmed", "not confirmed") and v["b_clean"] and len(outside) == 0 and g2c.get("rounds") and
            g2c.get("rounds") == p14c.get("rounds")):
        kx = p14_kind(E, "X")
        # The decode rate over every pair comparison of test 2 that has a rule: the first ones, the repeat and the confirmation runs.
        rw = rate_words_all(E, v)
        ro, rd = sum(1 for x in rw if not x or x == "open"), sum(1 for x in rw if x and x.startswith("differs"))
        rate_all = (" Decode rate: a difference in %d and undecided in %d of %d pair comparisons." % (rd, ro, len(rw)) if rd and ro else
                    " Decode rate: a difference in %d of %d pair comparisons." % (rd, len(rw)) if rd else
                    " Decode rate: undecided in {aq_rate_open_of} pair comparisons." if ro else
                    " Decode rate: no difference of the size that counts in all %d pair comparisons." % len(rw))
        rng3 = " and ".join("{aq_scan_%s_rng} (%s%s)" % (c, u, ", two passes" if c in v["pass2"] else "") for c, u in CELLS)
        lean = ("Item 3, test 2: {aq_n_place} placements of the five work arrays of the AMX code in single runs, against {aq_B_T_base_n} runs of a base "
                "placement: " + rng3 + ". {aq_G2_pairs} new pairs each, 4 users: placement {p14_no} (the highest mean of the scan) "
                "against the base placement {p14_T_layer}" + (" (slower by a small amount)" if pk == "confirmed" else "") +
                ", and the layout of the nightly build at two stack positions {aq_G2_layer}, after {aq_G_T_pairs} undecided pairs. Both lie inside "
                "±1.17 %." + (
                    " Placement {p14_no} with 16 users: {p14_X_layer}." if kx in ("confirmed", "not confirmed") else
                    " Placement {p14_no} with 16 users: {p14_X_layer} (%s)." % {"open": "undecided", "differs": "a difference of the size that counts"}[kx]
                    if kx else "") + rate_all)
    limit_lean = ("test 2 saw each array at {aq_place_rng} of its {aq_place_all} places, on one Intel machine. All workers get one place of the packed query, "
                  "and the nightly build gives each worker its own ([[P2:5]]).")
    # The long form (part 2): every pair of values names its order, and the decode rate names its set of comparisons.
    order = " In each pair of values that follows, the first value is with 4 users and the second with 16."
    b_rate_long = b_rate.replace("pair comparisons of test 2.", "pair comparisons of the first two queues of test 2.") + (
        (" With the repeat and the confirmation runs:" + rate_all[len(" Decode rate:"):]) if lean else "")
    return {"head": head, "bullet": b_scan + order + b_pairs + b_c + b_night + b_base + b_ctl + b_rate_long + slow_part1(E, long=True), "short": b_scan + b_rate,
            "night": night,
            "limit": limit, "limit_lean": limit_lean, "slow": b_slow.strip(), "lean": lean}


def predictions(E):
    """My predictions of the second test (design note, each written before its runs) against the results.
    Returns a list of (prediction, result, word). word: "held", "failed" or "no result yet". The texts are format strings of the numbers."""
    v = verdicts(E)
    aq = E.get("aq") or {}
    w = lambda x: WORD.get(x, x or "no verdict")
    out = []

    def pair_pred(part, key, what, mean_range=None):
        done = bool(v) and (key == "a" or v.get(key + "_done"))
        text = what + ": no difference of the size that counts in the layer time, with 4 and with 16 users"
        if mean_range:
            text += ", and a mean between %s and %s" % mean_range[2:]
        if not done:
            out.append((text, "the runs are not complete", "no result yet"))
            return
        words = v[key + "_layer"]
        res = "{aq_%s_T_layer} (%s) and {aq_%s_X_layer} (%s)" % (key.upper(), w(words[0]), key.upper(), w(words[1]))
        ok = all(x == "same" for x in words)
        if ok and mean_range:
            means = [(((aq.get(part) or {}).get(c) or {}).get("layer") or {}).get("mean") for c, _ in CELLS]
            inside = all(m is not None and mean_range[0] <= m <= mean_range[1] for m in means)
            if not inside:
                out.append((text, res + ". The word held, and a mean lies outside the predicted range", "failed"))
                return
        out.append((text, res, "held" if ok else "failed"))

    pair_pred("part_a", "a", "The score array S of the AMX code at offset 512 against 2,304")
    if v:
        out.append(("No placement of the scan reaches 1.17 % of the layer time", ("the largest distance from the base placement is {aq_B_absmax}" + (
                        " in the first pass, and {aq3_T_absmax} in the second pass with 4 users" if (E.get("b2_words") or {}).get("T") is not None else "")) if v["b_clean"] else
                    "single runs at or above 1.17 %: " + "; ".join("placement %s with %s" % (", ".join(map(str, v["cand"][c])), u) for c, u in CELLS if v["cand"][c]),
                    "held" if v["b_clean"] else "failed"))
    else:
        out.append(("No placement of the scan reaches 1.17 % of the layer time", "the runs are not complete", "no result yet"))
    pair_pred("part_c", "c", "The slowest placement of the scan against the fastest, in new runs")
    pair_pred("part_d", "d", "Control of the patch, the switch build against the probe build", (0.0, 0.5, "0", "+0.5 %"))
    pair_pred("part_e", "e", "The places of the probe build against the base placement")
    pair_pred("part_f", "f", "The places of the nightly build against the base placement")
    pair_pred("part_g", "g", "The layout of the nightly build at two stack positions (score array at 512 against 2,304)")
    rates = pair_words(v, "rate") if v else []
    if rates:
        n_open = sum(1 for x in rates if x == "open")
        # The prediction speaks of all 12 pair comparisons of the test (6 kinds, 2 user counts). It holds with the first undecided one. It fails
        # only when all 12 are complete and none is undecided.
        all_done = len(rates) >= 12
        out.append(("The decode rate is undecided in part of the pair comparisons",
                    "undecided in %d of %d complete pair comparisons%s" % (n_open, len(rates), "" if all_done else " (12 are planned)"),
                    "held" if 0 < n_open else "failed" if all_done else "no result yet"))
    else:
        out.append(("The decode rate is undecided in part of the pair comparisons", "the runs are not complete", "no result yet"))
    pos = E.get("positions") or {}
    for arm, name, want in (("y", "the nightly build", E.get("placement_n") or {}), ("Y", "the probe build", E.get("placement_d") or {})):
        text = ("Sampled runs of %s: " % name + ", ".join("%s at %s" % (a, "{:,}".format(want[a])) for a in "TSPO" if a in want) +
                " in every sampled worker, with 4 and with 16 users, and Q at many offsets")
        runs = [e for e in pos.values() if e.get("arm") == arm]
        # A sampled run gives a result only when it is complete, not void, and its samples show each of the five arrays (key usable).
        if not want or len(runs) != 2 or not all(e.get("usable", e.get("complete") and not e.get("problems")) for e in runs):
            why = ("a run is void" if any(e.get("problems") for e in runs) else
                   "the samples of a run do not show every array" if any(e.get("no_sample") for e in runs) else "the runs are not complete")
            out.append((text, why, "no result yet"))
            continue
        res, ok = [], True
        for e in sorted(runs, key=lambda e: e.get("cell") != "T"):
            o = e.get("offsets") or {}
            got = {a: sorted(int(x) for x in (o.get(a) or {})) for a in "QTSPO"}
            same = all(got[a] == [want[a]] for a in "TSPO")
            ok = ok and same and len(got["Q"]) > 3
            res.append("%s: %s, Q at %d %s" % ("4 users" if e.get("cell") == "T" else "16 users",
                                             "the four places as predicted" if same else "other places for " + ", ".join(a for a in "TSPO" if got[a] != [want[a]]),
                                             len(got["Q"]), "offset" if len(got["Q"]) == 1 else "different offsets"))
        out.append((text, ". ".join(res), "held" if ok else "failed"))
    # The predictions for the exploring read-outs (design note, section on the changes after the review of the tools).
    sc, ex = E.get("scan_cells") or {}, E.get("exploring") or {}
    scan_done = bool(v) and all(x is not None for x in v["cand"].values())
    if scan_done and sc.get("r") is not None:
        out.append(("The correlation of the layer time differences of the two user counts lies below its limit 0.264", "{aq_cells_r} over {aq_cells_n} placements",
                    "held" if sc["r"] < sc["limit"] else "failed"))
    else:
        out.append(("The correlation of the layer time differences of the two user counts lies below its limit 0.264", "the runs are not complete", "no result yet"))
    e0 = [((ex.get(c) or {}).get("layer_us") or {}).get("diff_percent") for c, _ in CELLS]
    if all(x is not None for x in e0) and E.get("aq2_state") in ("done", "noisy"):
        out.append(("The runs of the base placement in the second queue lie within 0.5 % of the base runs of the scan (layer time)", "{aq_e0_T_layer} and {aq_e0_X_layer}",
                    "held" if all(abs(x) <= 0.5 for x in e0) else "failed"))
    else:
        out.append(("The runs of the base placement in the second queue lie within 0.5 % of the base runs of the scan (layer time)", "the runs are not complete",
                    "no result yet"))
    if E.get("aq2_state") in ("done", "noisy"):
        out.append(("The reference runs of the second queue span less than 1.17 % of their mean layer time", "{aq_ref2_span}",
                    "held" if E.get("aq2_state") == "done" else "failed"))
    else:
        out.append(("The reference runs of the second queue span less than 1.17 % of their mean layer time", "the runs are not complete", "no result yet"))
    nm_ = [((ex.get(c) or {}).get("n_against_mean_placement") or {}).get("diff") for c, _ in CELLS]
    if all(x is not None for x in nm_) and E.get("aq2_state") in ("done", "noisy") and bool(v) and v["f_done"]:
        out.append(("The layout of the nightly build lies within 0.5 % of the mean placement of the scan (layer time)", "{aq_nmean_T} and {aq_nmean_X}",
                    "held" if all(abs(x) <= 0.5 for x in nm_) else "failed"))
    else:
        out.append(("The layout of the nightly build lies within 0.5 % of the mean placement of the scan (layer time)", "the runs are not complete", "no result yet"))
    # The prediction for the second pass of the scan (design note, changes of 2026-12-04 21:18 UTC). It names the cell with 4 users.
    st = (E.get("scan_state") or {}).get("T")
    sp = ((E.get("aq") or {}).get("second_pass") or {}).get("T") or {}
    text = "Second pass of the scan with 4 users: the mean of the two passes excludes a difference of 1.17 % at every placement, and the correlation of the two passes lies below 0.264"
    if st == "alone":
        out.append((text, "no second pass was needed: one pass excludes it with 4 users", "not tested"))
    elif st in ("two", "two-not") and sp.get("r") is not None:
        out.append((text, ("every placement excluded" if st == "two" else "{aq3_T_not_n} placements not excluded") + ", correlation {aq3_T_r}",
                    "held" if st == "two" and sp["r"] < sp["r_limit"] else "failed"))
    else:
        out.append((text, "the runs are not complete", "no result yet"))
    # The predictions for the repeat of the layout of the nightly build at two stack positions (design note, section on the repeat).
    g2, st2 = E.get("g2") or {}, E.get("g2_state", "none")
    c2 = g2.get("part_g2") or {}
    p_text = ("Repeat of the layout of the nightly build at two stack positions with 4 users: no difference of the size that counts in the layer time, with a "
              "mean between -0.8 % and 0", "Repeat: the decode rate is undecided", "Repeat: the reference runs span less than 1.17 % of their mean layer time",
              "Repeat: the single runs with the score array at 2,304 spread wider than those with the score array at 512")
    if st2 == "done" and final_part(c2):
        lw_, rw_ = c2["layer"].get("word"), c2["rate"].get("word")
        inside = -0.8 <= c2["layer"]["mean"] <= 0.0
        out.append((p_text[0], "{aq_G2_layer} (%s)" % w(lw_) + ("" if lw_ != "same" or inside else ". The word held, and the mean lies outside the predicted range"),
                    "held" if lw_ == "same" and inside else "failed"))
        out.append((p_text[1], "{aq_G2_rate} (%s)" % w(rw_), "held" if rw_ == "open" else "failed"))
        out.append((p_text[2], "{aq_G2_ref_span}", "held"))
        sd_ = (g2.get("sides") or {}).get("layer") or {}
        a_, b_ = (sd_.get("N") or {}).get("sd_percent"), (sd_.get("N2") or {}).get("sd_percent")
        if a_ is not None and b_ is not None:
            out.append((p_text[3], "sd of the layer time: {aq_G2_sd_N2} of the mean against {aq_G2_sd_N}", "held" if b_ > a_ else "failed"))
        else:
            out.append((p_text[3], "the read-out has no spread of the single runs", "no result yet"))
    elif st2 == "noisy":
        out.append((p_text[0], "the queue of the repeat is noisy by its rule: no word", "no result yet"))
        out.append((p_text[1], "the queue of the repeat is noisy by its rule: no word", "no result yet"))
        out.append((p_text[2], "{aq_G2_ref_span}", "failed"))
        out.append((p_text[3], "the queue of the repeat is noisy by its rule", "no result yet"))
    elif st2 != "none" or (E.get("aq") or {}).get("part_g"):
        for t_ in p_text:
            out.append((t_, "the runs are not complete", "no result yet"))
    # The predictions for the confirmation runs of the placement with the highest mean of two passes (design note, section on these runs).
    stp = (E.get("p14_state") or {}).get("T", "none")
    jp = (E.get("p14") or {}).get("T") or {}
    cp = jp.get("part") or {}
    q_text = ("Confirmation runs of placement {p14_no} with 4 users: no difference of the size that counts in the layer time, with a mean between +0.3 % and "
              "+0.9 %", "Confirmation runs: the second word of the rule is \"a small difference is confirmed\", so the pairs with 16 users run",
              "Confirmation runs: the decode rate is undecided", "Confirmation runs: the reference runs span less than 1.17 % of their mean layer time")
    if stp == "done" and final_part(cp):
        lw_, rw_ = cp["layer"].get("word"), cp["rate"].get("word")
        inside = 0.3 <= cp["layer"]["mean"] <= 0.9
        out.append((q_text[0], "{p14_T_layer} (%s)" % w(lw_) + ("" if lw_ != "same" or inside else ". The word held, and the mean lies outside the predicted range"),
                    "held" if lw_ == "same" and inside else "failed"))
        sec_ = jp.get("second_word")
        out.append((q_text[1], ("the second word is \"%s\"" % sec_) if sec_ else "no second word: the first word is a difference of the size that counts",
                    "held" if sec_ == P14_CONFIRMED else "failed"))
        out.append((q_text[2], "{p14_T_rate} (%s)" % w(rw_), "held" if rw_ == "open" else "failed"))
        out.append((q_text[3], "{p14_T_ref_span}", "held"))
    elif stp == "noisy":
        for t_ in q_text[:3]:
            out.append((t_, "the queue of the confirmation runs is noisy by its rule: no word", "no result yet"))
        out.append((q_text[3], "{p14_T_ref_span}", "failed"))
    elif stp != "none":
        for t_ in q_text:
            out.append((t_, "the runs are not complete" if stp == "interim" else "the queue holds a void run: no word", "no result yet"))
    # The predictions for the count of slow starts (design note, section on the count, written before a run of its queues was read).
    sst, S_ = E.get("slow_state") or {}, E.get("slow") or {}
    s_text = {"aq5": "Count of slow starts, placement {p14_no} against the base placement: 4 to 9 slow starts of 12 against 0 or 1, so the rule says "
                     "that placement {p14_no} has more slow starts",
              "aq7": "Count of slow starts, the nightly layout at the second stack position against the nightly layout: 5 to 11 slow starts of 20 "
                     "against 0 to 2, so the rule says that the second stack position has more slow starts"}
    for q_, lo_, hi_, top_ in (("aq5", 4, 9, 1), ("aq7", 5, 11, 2)):
        s_ = sst.get(q_, "none")
        if s_ == "none":
            continue
        n_ = (S_.get(q_) or {}).get("count") or {}
        if s_ == "done" and slow_kind(E, q_):
            ok_ = lo_ <= n_["test"]["slow"] <= hi_ and n_["base"]["slow"] <= top_ and slow_kind(E, q_) == "more"
            out.append((s_text[q_], "{slow_%s_test} against {slow_%s_base}, {slow_%s_p} (%s)" % (
                q_, q_, q_, "more slow starts at the test side" if slow_kind(E, q_) == "more" else "not shown") + (
                    ". The word held, and the counts lie outside the predicted range" if slow_kind(E, q_) == "more" and not ok_ else ""),
                        "held" if ok_ else "failed"))
        else:
            out.append((s_text[q_], {"interim": "the runs are not complete", "void": "the queue holds a void run: no word",
                                     "noisy": "the queue is noisy by its rule: no word"}.get(s_, "no valid word"), "no result yet"))
    if sst.get("aq7", "none") != "none":
        s7 = sst["aq7"]
        r7 = (S_.get("aq7") or {}).get("references") or {}
        ref_ok = bool(r7.get("complete")) and not r7.get("void") and r7.get("span_percent") is not None
        out.append(("Count of slow starts, the same queue: the reference runs span less than 1.17 % of their mean layer time",
                    "{slow_aq7_ref_span}" if ref_ok else "the reference runs are not complete",
                    ("failed" if r7.get("noisy") else "held") if ref_ok else "no result yet"))
        back = (E.get("slow_back") or {}).get("aq7")
        out.append(("Count of slow starts, the same queue: the mean of the pair differences of the layer time, nightly layout minus second stack position, "
                    "lies between -0.8 % and 0 % (a read-out without a rule)",
                    "{slow_aq7_back} (in percent of the second stack position)" if s7 == "done" and back is not None else "no valid read-out",
                    ("held" if -0.8 <= back <= 0.0 else "failed") if s7 == "done" and back is not None else "no result yet"))
    return out


# The two last checks of the texts of the second test. None while a check runs. Else the counts of its findings, filled in by hand from
# its record: {"n": findings, "real": confirmed, "applied": " and are applied in this version", "rest": a closing sentence or ""}.
# The check workflows on the page text after the three checks of section 12. n: findings, real: confirmed, no: refuted.
CHECK_C = {"n": 26, "real": 21, "no": 5}    # page copy of 2026-12-05 02:49 UTC (made before the new queue of the count ended)
CHECK_D = {"n": 21, "real": 20, "no": 1}    # the texts on the new queue of the count, page copy of 2026-12-05 03:04 UTC
CHECK_E = None                              # the last reader of the sentences that changed for the findings of C and D


def checks_html(f2):
    """Section 12, the checks after the third check: the reviews before the runs, and the check workflows on the page text."""
    last = ("No independent reader has read the sentences that this version changed for the findings of the workflows C and D." if not CHECK_E else
            "Workflow E read the sentences that changed for the findings of the workflows C and D, in the page copy of %(copy)s. %(who)s reported %(n)d "
            "findings, and %(agents)s tried to refute each finding. %(result)s No independent reader has read the sentences that changed for the findings "
            "of workflow E." % CHECK_E)
    return "<p>%s</p>" % f2(
        "Later checks (2026-12-04 and 2026-12-05), after the three checks above. The patch of the switch build and the tools of the second queue were reviewed "
        "before their runs (section 5, under their headings). This paragraph lists the check workflows on the page text. It names them by letters, because "
        "\"second check\" and \"third check\" are the names of two checks above. Workflow A read the 52 changes of the capture texts of 2026-12-04. Three "
        "checkers (numbers, the first-time reader, logic) reported 27 findings. Three more agents, one for each checker, tried to refute each finding. 22 were "
        "confirmed and are applied, and 5 were refuted. Workflow B read the result sections of the second test of item 3 in the page copy of 2026-12-05 "
        "01:11 UTC, and the capture sentences that had changed after workflow A. Three checkers (numbers of the pairs and the scan, the changed capture "
        "sentences, conclusions) reported 31 findings, and three more agents tried to refute each finding. 30 were confirmed and are applied. 1 was refuted, "
        "and the page changed two of its sentences for clarity. That page copy did not hold the results of the repeat, of the confirmation runs and of the "
        "count of slow starts. Workflow C read the sections with these results in the page copy of 2026-12-05 02:49 UTC, and the sentences that changed "
        "after workflow B. Three checkers (numbers of the new results, the fixes of workflow B, conclusions) reported %d findings, and three more agents "
        "tried to refute each finding. %d were confirmed and are applied in this version, and %d were refuted. Two of the confirmed findings asked for a "
        "mark on a read-out that was missing in that copy. The read-out exists now, and this version gives its result. That copy was made before the new "
        "queue of the count of slow starts ended. So workflow D read the texts on that queue in the page copy of 03:04 UTC. Two checkers (numbers, "
        "conclusions) reported %d findings, and two more agents tried to refute each finding. %d were confirmed and are applied in this version, and %d "
        "was refuted. " % (CHECK_C["n"], CHECK_C["real"], CHECK_C["no"], CHECK_D["n"], CHECK_D["real"], CHECK_D["no"]) + last)


# The predictions that I wrote while the first queue ran, after interim values of the scan were seen (design note, sections of 20:49 and 21:18 UTC).
LATE_PRED = ("The correlation of the layer time differences of the two user counts", "The runs of the base placement in the second queue lie within",
             "The layout of the nightly build lies within 0.5 % of the mean placement", "Second pass of the scan with 4 users")


# ---- charts ---------------------------------------------------------------------------------------------------------------
def y_range(vals, floor=2.0):
    top = max([abs(v) for v in vals] + [floor - 0.25])
    return float(int(top + 1.25)) if top + 0.25 > floor else floor


def chart_scan(G, E, width=None):
    """Two panels (4 users, 16 users). In each: the runs of placement 0 as open circles at the left, then the 40
    placements as dots in the order of their value. Dashed lines at the size that counts."""
    width = width or G.W
    B = (E.get("aq") or {}).get("part_b") or {}
    n_pan, left, gap, top, plot_h = 2, 44.0, 26.0, 30.0, 150.0
    pw = (width - left - gap * (n_pan - 1) - 6) / n_pan
    vals = []
    for cell, _ in CELLS:
        m = ((B.get(cell) or {}).get("measures") or {}).get("layer_us") or {}
        vals += list((m.get("d") or {}).values())
        vals += [100.0 * (x - m["base_mean"]) / m["base_mean"] for x in m.get("base_runs") or []]
    lim = y_range(vals)
    y0 = top + plot_h
    h = y0 + 34
    Y = lambda v: y0 - plot_h * (max(-lim, min(lim, v)) + lim) / (2 * lim)
    b = ['<rect x="0" y="0" width="%d" height="%.0f" fill="#ffffff"/>' % (width, h)]
    for i, (cell, users) in enumerate(CELLS):
        x0 = left + i * (pw + gap)
        c = B.get(cell) or {}
        m = (c.get("measures") or {}).get("layer_us") or {}
        d = {int(k): v for k, v in (m.get("d") or {}).items()}
        base = [100.0 * (x - m["base_mean"]) / m["base_mean"] for x in m.get("base_runs") or []]
        b.append(G.text(x0, 11, "%s: layer time of each run against the mean of the base runs" % users, 10.5, "start", G.INK, 600))
        b.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (x0, Y(T_LAYER), pw, Y(-T_LAYER) - Y(T_LAYER), G.BAND))
        v = -lim
        while v <= lim + 1e-9:
            b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (x0, Y(v), x0 + pw, Y(v), G.MUTED if abs(v) < 1e-9 else G.RULE))
            if i == 0:
                b.append(G.text(x0 - 5, Y(v) + 3.4, ("%+.0f %%" % v) if abs(v) > 1e-9 else "0", 9.4, "end", G.MUTED))
            v += 1.0
        for s in (T_LAYER, -T_LAYER):
            b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="0.9" stroke-dasharray="3 3"/>' % (x0, Y(s), x0 + pw, Y(s), G.INK))
        b.append(G.text(x0 + pw - 3, Y(T_LAYER) - 3.5, "+%.2f %%: the size that counts" % T_LAYER, 9.2, "end", G.MUTED))
        b.append(G.text(x0 + pw - 3, Y(-T_LAYER) + 10.5, "-%.2f %%" % T_LAYER, 9.2, "end", G.MUTED))
        if not d:
            b.append(G.text(x0 + pw / 2, top + plot_h / 2, G.NO_READOUT, 10, "middle", G.MUTED))
            continue
        slots = len(base) + 2 + len(d)
        X = lambda k, x0=x0, slots=slots: x0 + 10 + (pw - 20) * k / max(1, slots - 1)
        for k, v in enumerate(base):
            b.append('<circle cx="%.1f" cy="%.1f" r="3.4" fill="#ffffff" stroke="%s" stroke-width="1.6"/>' % (X(k), Y(v), G.GRAY))
            b.append(G.hit(X(k) - 4, top, 8, plot_h, "%s, base placement, run %d: %+.2f %%" % (users, k + 1, v)))
        order = sorted(d, key=d.get)
        for k, pl in enumerate(order):
            x = X(len(base) + 2 + k)
            b.append('<circle cx="%.1f" cy="%.1f" r="3.4" fill="%s" stroke="#ffffff" stroke-width="1"/>' % (x, Y(d[pl]), G.BLUE))
            b.append(G.hit(x - 4, top, 8, plot_h, "%s, placement %d (%s): %+.2f %%" % (
                users, pl, " ".join("%s %s" % (a, G.f_int(o)) for a, o in (c.get("placements") or {}).get(str(pl), {}).items()), d[pl])))
        lo, hi = order[0], order[-1]
        b.append(G.text(X(len(base) + 2) + 7, Y(d[lo]) + 12, "lowest: placement %d, %+.2f %%" % (lo, d[lo]), 9.6, "start", G.INK, 600))
        b.append(G.text(X(slots - 1) - 7, Y(d[hi]) - 7, "highest: placement %d, %+.2f %%" % (hi, d[hi]), 9.6, "end", G.INK, 600))
        xb = (X(0) + X(len(base) - 1)) / 2
        b.append(G.text(xb, y0 + 13, "%d runs of the" % len(base), 9.2, "middle", G.MUTED))
        b.append(G.text(xb, y0 + 24, "base placement", 9.2, "middle", G.MUTED))
        xm = (X(len(base) + 2) + X(slots - 1)) / 2
        b.append(G.text(xm, y0 + 13, "%d placements, one run each, in the order of their value" % len(d), 9.2, "middle", G.MUTED))
    return G.svg(h, b, "Layer time of every run of the scan against the mean of the runs of the base placement, for 4 and for 16 users", width)


def chart_two_passes(G, E, width=None):
    """One panel for each cell with a second pass of the scan. Each dot is one placement: x = its difference of the
    layer time in the first pass, y = its difference in the second pass (each against the mean of the base runs of
    its own pass, percent). Shaded square: both single runs inside the size that counts. Dashed diagonal: where a
    placement effect that repeats would lie. Two solid lines: the mean of both passes at the value of the two-pass
    rule. Returns None when no cell has values of both passes."""
    width = width or G.W
    aq = E.get("aq") or {}
    B, B2, SP2 = aq.get("part_b") or {}, aq.get("part_b2") or {}, aq.get("second_pass") or {}
    cells = []
    for cell, users in CELLS:
        d1 = {int(k): v for k, v in ((((B.get(cell) or {}).get("measures") or {}).get("layer_us") or {}).get("d") or {}).items()}
        d2 = {int(k): v for k, v in ((((B2.get(cell) or {}).get("measures") or {}).get("layer_us") or {}).get("d") or {}).items()}
        both = sorted(set(d1) & set(d2))
        if both:
            cells.append((cell, users, d1, d2, both, SP2.get(cell) or {}))
    if not cells:
        return None
    side, left, top = (300.0 if len(cells) == 1 else 228.0), 58.0, 30.0
    span = (width - left - 8) / len(cells)
    top_v = max(abs(v) for _, _, d1, d2, both, _ in cells for i in both for v in (d1[i], d2[i]))
    lim = max(1.5, 0.5 * int((top_v + 0.2) / 0.5 + 1))
    h = top + side + 44
    S = lambda v: side * (max(-lim, min(lim, v)) + lim) / (2 * lim)
    b = ['<rect x="0" y="0" width="%d" height="%.0f" fill="#ffffff"/>' % (width, h)]
    for k, (cell, users, d1, d2, both, r) in enumerate(cells):
        x0 = left + k * span
        X = lambda v, x0=x0: x0 + S(v)
        Y = lambda v: top + side - S(v)
        b.append(G.text(x0, 12, "%s: each placement in the first and in the second pass" % users, 10.5, "start", G.INK, 600))
        b.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#ffffff" stroke="%s" stroke-width="1"/>' % (x0, top, side, side, G.RULE))
        b.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (X(-T_LAYER), Y(T_LAYER), X(T_LAYER) - X(-T_LAYER), Y(-T_LAYER) - Y(T_LAYER), G.BAND))
        v = -int(lim)
        while v <= lim + 1e-9:
            col = G.MUTED if v == 0 else G.RULE
            b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (x0, Y(v), x0 + side, Y(v), col))
            b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (X(v), top, X(v), top + side, col))
            lab = ("%+d %%" % v) if v else "0"
            b.append(G.text(x0 - 5, Y(v) + 3.4, lab, 9.4, "end", G.MUTED))
            b.append(G.text(X(v), top + side + 12, lab, 9.4, "middle", G.MUTED))
            v += 1
        b.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="%s" stroke-width="0.9" stroke-dasharray="3 3"/>' % (
            X(-T_LAYER), Y(T_LAYER), X(T_LAYER) - X(-T_LAYER), Y(-T_LAYER) - Y(T_LAYER), G.INK))
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1" stroke-dasharray="5 3"/>' % (X(-lim), Y(-lim), X(lim), Y(lim), G.GRAY))
        bound = r.get("excluded95_below_percent")
        if bound is not None and 2 * bound < 2 * lim:
            for s in (1.0, -1.0):
                xa, xb = max(-lim, s * 2 * bound - lim), min(lim, s * 2 * bound + lim)
                b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.3"/>' % (X(xa), Y(s * 2 * bound - xa), X(xb), Y(s * 2 * bound - xb), G.ORANGE))
        m = {i: (d1[i] + d2[i]) / 2.0 for i in both}
        out_ = set(int(i) for i in (r.get("not_excluded") or []))
        for i in both:
            hot = i in out_ or abs(d1[i]) >= T_LAYER or abs(d2[i]) >= T_LAYER
            b.append('<circle cx="%.1f" cy="%.1f" r="3.5" fill="%s" stroke="#ffffff" stroke-width="1"/>' % (X(d1[i]), Y(d2[i]), G.ORANGE if hot else G.BLUE))
            b.append(G.hit(X(d1[i]) - 4, Y(d2[i]) - 4, 8, 8, "%s, placement %d: first pass %+.2f %%, second pass %+.2f %%, mean %+.2f %%" % (users, i, d1[i], d2[i], m[i])))
        # direct labels: a ring and the number of the placement with the highest and with the lowest mean of both passes
        hi, lo = max(both, key=lambda i: m[i]), min(both, key=lambda i: m[i])
        for i in (hi, lo):
            b.append('<circle cx="%.1f" cy="%.1f" r="6.2" fill="none" stroke="%s" stroke-width="1.3"/>' % (X(d1[i]), Y(d2[i]), G.INK))
            b.append(G.text(X(d1[i]) + 9, Y(d2[i]) - 6, str(i), 10.2, "start", G.INK, 600))
        b.append(G.text(x0 + side / 2, top + side + 26, "first pass: difference from the base, %", 9.6, "middle", G.MUTED))
        b.append('<text x="%.1f" y="%.1f" font-size="9.6" text-anchor="middle" fill="%s" transform="rotate(-90 %.1f %.1f)">second pass, %%</text>' % (
            x0 - 40, top + side / 2, G.MUTED, x0 - 40, top + side / 2))
        # the key of the drawing and the key values, beside the panel
        tx, ty = x0 + side + 16, top + 8
        rows = [("Shaded square:", "both single runs inside ±%.2f %%" % T_LAYER, G.MUTED),
                ("Dashed diagonal:", "where a placement effect that repeats would lie", G.MUTED)]
        if bound is not None:
            rows.append(("Orange lines:", "mean of both passes at ±%.2f %%, the value of the two-pass rule" % bound, G.MUTED))
        if r.get("r") is not None:
            rows.append(("Correlation of the two passes:", "%+.2f (a shared pattern would show above %.3f)" % (r["r"], r.get("r_limit") or 0.264), G.INK))
        rows.append(("Ringed dots, the highest and the lowest mean of both passes:", "placement %d: %+.2f %%, and placement %d: %+.2f %%" % (hi, m[hi], lo, m[lo]), G.INK))
        if r.get("not_excluded") is not None:
            n_out = len(r["not_excluded"])
            rows.append(("Placements outside the orange lines:", "%d of %d" % (n_out, len(both)), G.INK))
        if span - side - 30 >= 200:
            for j, (a, c, colr) in enumerate(rows):
                b.append(G.text(tx, ty + j * 36, a, 10.6, "start", colr, 600))
                b.append(G.text(tx, ty + j * 36 + 14, c, 10.6, "start", colr))
    return G.svg(h, b, "Each placement of the scan: its layer time difference in the first pass against its difference in the second pass", width)


def chart_by_array(G, E, width=None):
    """Small multiples: one column for each array, one row for each user count. x = the offset of that array in the
    placement, y = the layer time of the run against the mean of the base runs."""
    width = width or G.W
    B = (E.get("aq") or {}).get("part_b") or {}
    left, gap, top, plot_h, row_gap = 62.0, 10.0, 34.0, 88.0, 30.0
    pw = (width - left - gap * 4 - 4) / 5
    vals = []
    for cell, _ in CELLS:
        vals += list((((B.get(cell) or {}).get("measures") or {}).get("layer_us") or {}).get("d", {}).values())
    lim = y_range(vals)
    h = top + 2 * plot_h + row_gap + 26
    b = ['<rect x="0" y="0" width="%d" height="%.0f" fill="#ffffff"/>' % (width, h)]
    for j, a in enumerate(ARRAYS):
        x0 = left + j * (pw + gap)
        b.append(G.text(x0, 11, "%s: %s" % (a[0], ROLE[a[0]]), 10.2, "start", G.INK, 600))
        b.append(G.text(x0, 22.5, "%s bytes" % G.f_int(a[5]), 9.2, "start", G.MUTED))
    for i, (cell, users) in enumerate(CELLS):
        ytop = top + i * (plot_h + row_gap)
        y0 = ytop + plot_h
        Y = lambda v, y0=y0: y0 - plot_h * (max(-lim, min(lim, v)) + lim) / (2 * lim)
        c = B.get(cell) or {}
        d = {int(k): v for k, v in (((c.get("measures") or {}).get("layer_us") or {}).get("d") or {}).items()}
        pls = c.get("placements") or {}
        b.append(G.text(4, ytop + plot_h / 2 - 2, users, 10.2, "start", G.INK, 600))
        for j, a in enumerate(ARRAYS):
            x0 = left + j * (pw + gap)
            X = lambda off, x0=x0: x0 + 4 + (pw - 8) * off / 4032.0
            b.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (x0, Y(T_LAYER), pw, Y(-T_LAYER) - Y(T_LAYER), G.BAND))
            v = -lim
            while v <= lim + 1e-9:
                b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (x0, Y(v), x0 + pw, Y(v), G.MUTED if abs(v) < 1e-9 else G.RULE))
                if j == 0:
                    b.append(G.text(x0 - 5, Y(v) + 3.2, ("%+.0f %%" % v) if abs(v) > 1e-9 else "0", 8.8, "end", G.MUTED))
                v += 1.0
            for s in (T_LAYER, -T_LAYER):
                b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="0.9" stroke-dasharray="3 3"/>' % (x0, Y(s), x0 + pw, Y(s), G.INK))
            for off in (0, 2048, 4032):
                b.append(G.text(X(off), y0 + 10.5, G.f_int(off), 8.8, "start" if off == 0 else ("end" if off == 4032 else "middle"), G.MUTED))
            if not d:
                b.append(G.text(x0 + pw / 2, ytop + plot_h / 2, G.NO_READOUT, 9.2, "middle", G.MUTED))
                continue
            for pl, val in sorted(d.items()):
                off = (pls.get(str(pl)) or {}).get(a[0])
                if off is None:
                    continue
                b.append('<circle cx="%.1f" cy="%.1f" r="2.7" fill="%s" stroke="#ffffff" stroke-width="0.8"/>' % (X(off), Y(val), G.BLUE))
                b.append(G.hit(X(off) - 3, ytop, 6, plot_h, "%s, placement %d, array %s at offset %s: %+.2f %%" % (users, pl, a[0], G.f_int(off), val)))
    b.append(G.text(left, h - 4, "x: the offset of the array in the placement, bytes. y: layer time against the mean of the base runs. Dashed: ±%.2f %%, the size that counts."
                    % T_LAYER, 9.4, "start", G.MUTED))
    return G.svg(h, b, "Layer time of every placement against the offset of each of the five arrays, for 4 and for 16 users", width)


def chart_pairs(G, E, q, limit, lo, hi, step, axis):
    aq = E.get("aq") or {}
    groups = []
    for part, title, sides in (("part_a", "The score array S of the AMX code at offset 512 against 2,304 (the offsets of the first test)", "S at 512 against S at 2,304"),
                               ("part_c", "The slowest placement of the scan against the fastest, new runs", None),
                               ("part_d", "Control of the patch: the switch build at the places of the probe build, against the probe build", "control"),
                               ("part_e", "The places of the probe build against the base placement of the scan, both in the switch build", "places"),
                               ("part_f", "The places of the nightly build against the base placement of the scan, both in the switch build", "places"),
                               ("part_g", "The layout of the nightly build at two stack positions: score array at 512 against score array at 2,304",
                                "places")):
        rows = []
        for cell, users in CELLS:
            c = (aq.get(part) or {}).get(cell) or {}
            r = c.get(q) or {}
            lab = users if sides else (users + (": placement %s against %s" % (c.get("slow"), c.get("fast")) if "slow" in c else ""))
            final = final_part(c) and E.get("state") == "done"
            if "mean" in r:
                rows.append({"label": lab, "machine": "intel", "mean": r["mean"], "lo": r["lo"], "hi": r["hi"],
                             "verdict": G.VSHORT.get(r.get("word", ""), r.get("word", "")) if final else "interim",
                             "tip": "%s, %s: %+.3f %% (%+.3f to %+.3f %%), %d pairs" % (title, lab, r["mean"], r["lo"], r["hi"], r["n"])})
            else:
                rows.append({"label": lab, "machine": "intel", "mean": None, "verdict": G.NO_READOUT})
        groups.append((title, rows))
    c = (E.get("g2") or {}).get("part_g2") or {}
    r = c.get(q) or {}
    if "mean" in r:
        title = "Repeat of the layout of the nightly build at two stack positions, in %d new pairs" % c.get("rounds", r["n"])
        final = E.get("g2_state") == "done" and final_part(c)
        groups.append((title, [{"label": "4 users", "machine": "intel", "mean": r["mean"], "lo": r["lo"], "hi": r["hi"],
                                "verdict": G.VSHORT.get(r.get("word", ""), r.get("word", "")) if final else "interim",
                                "tip": "%s, 4 users: %+.3f %% (%+.3f to %+.3f %%), %d pairs" % (title, r["mean"], r["lo"], r["hi"], r["n"])}]))
    return G.chart_intervals(groups, "%", limit, lo, hi, step, "Pair comparisons of the second test with AMX on: %s" % axis, axis_text=axis)


def flow(G, width=None):
    """The data flow of one page visit in the AMX code, with the five arrays that the switch build can move."""
    width = width or G.W
    h = 150
    b = ['<rect x="0" y="0" width="%d" height="%d" fill="#ffffff"/>' % (width, h)]
    box = lambda x, y, w, hh, fill, stroke, dash=False: '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="4" fill="%s" stroke="%s" stroke-width="1.3"%s/>' % (
        x, y, w, hh, fill, stroke, ' stroke-dasharray="4 3"' if dash else "")
    arrow = lambda x1, y1, x2, y2: ('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.3"/>' % (x1, y1, x2 - 5, y2, G.INK) +
                                    '<path d="M%.1f %.1f l-7 -3.5 v7 z" fill="%s"/>' % (x2, y2, G.INK))
    step_w, arr_w, y_mid, bh = 108.0, 46.0, 62.0, 40.0
    # the chain: step, array, step, array ...
    x = 96.0
    chain = [("step", ["first kernel", "queries x K rows"]), ("arr", "T"), ("step", ["transpose", "the scores"]), ("arr", "S"), ("step", ["softmax step", "rewrites S"]),
             ("arr", "S"), ("step", ["second kernel", "weights x V"]), ("arr", "O"), ("step", ["update of the", "running sums"])]
    pos = []
    for kind, lab in chain:
        w = step_w if kind == "step" else arr_w
        pos.append((kind, lab, x, w))
        x += w + 16
    scale = (width - 8 - 96.0) / (x - 16 - 96.0)
    pos = [(k, l, 96.0 + (px - 96.0) * scale, w * scale) for k, l, px, w in pos]
    for n, (kind, lab, px, w) in enumerate(pos):
        if kind == "step":
            b.append(box(px, y_mid - bh / 2, w, bh, "#ffffff", G.MUTED))
            for k, line in enumerate(lab):
                b.append(G.text(px + w / 2, y_mid - 3 + 12 * k, line, 9.6, "middle", G.INK, 600 if k == 0 else 400))
        else:
            b.append(box(px, y_mid - 15, w, 30, "#e6f0fc", G.BLUE))
            b.append(G.text(px + w / 2, y_mid + 4.5, lab, 12, "middle", G.INK, 600))
        if n:
            pk, pl, ppx, pw = pos[n - 1]
            b.append(arrow(ppx + pw, y_mid, px, y_mid))
    # inputs of the first kernel: Q (movable) and the K rows (not movable)
    k1x, k1w = pos[0][2], pos[0][3]
    b.append(box(4, y_mid - 38, 44, 28, "#e6f0fc", G.BLUE))
    b.append(G.text(26, y_mid - 19.5, "Q", 12, "middle", G.INK, 600))
    b.append(box(4, y_mid + 8, 62, 28, "#ffffff", G.MUTED, True))
    b.append(G.text(35, y_mid + 26, "K rows", 9.6, "middle", G.MUTED))
    b.append(arrow(48, y_mid - 24, k1x, y_mid - 8))
    b.append(arrow(66, y_mid + 22, k1x, y_mid + 8))
    # inputs of the second kernel: P (movable, its own work array) and the packed V data (not movable)
    k2 = pos[6]
    pw_, vw_ = 34.0, k2[3] - 34.0 - 8.0
    b.append(box(k2[2], y_mid + 44, pw_, 28, "#e6f0fc", G.BLUE))
    b.append(G.text(k2[2] + pw_ / 2, y_mid + 62.5, "P", 12, "middle", G.INK, 600))
    b.append(box(k2[2] + pw_ + 8, y_mid + 44, vw_, 28, "#ffffff", G.MUTED, True))
    b.append(G.text(k2[2] + pw_ + 8 + vw_ / 2, y_mid + 62, "V data", 9.6, "middle", G.MUTED))
    for xx in (k2[2] + pw_ / 2, k2[2] + pw_ + 8 + vw_ / 2):
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.3"/>' % (xx, y_mid + 44, xx, y_mid + bh / 2, G.INK))
    last = pos[-1]
    b.append(box(last[2] + 8, y_mid + 44, last[3] - 16, 28, "#ffffff", G.MUTED, True))
    b.append(G.text(last[2] + last[3] / 2, y_mid + 62, "v*, s*, m*", 9.6, "middle", G.MUTED))
    b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.3"/>' % (last[2] + last[3] / 2, y_mid + bh / 2, last[2] + last[3] / 2, y_mid + 44, G.INK))
    b.append(G.text(4, 12, "One visit of a full KV page in the AMX code. Blue: the five work arrays that the switch build moves. Dashed: data that it cannot move.", 10, "start", G.INK))
    b.append(G.text(4, h - 4, "The second kernel writes P from S (the weights as bf16) and then loads P into a tile. Sequence only: the widths show no time.", 9.4, "start", G.MUTED))
    return G.svg(h, b, "Data flow of one page visit in the AMX code: packed query and K rows into the first kernel, scores in tile order, transpose, scores, softmax "
                       "step, second kernel with the weights and the V data, output, update of the running sums", width)


# ---- part 2 -----------------------------------------------------------------------------------------------------------------
# The counts of the review record build-ya-review.md (13 findings of 3 reviewers, one checking agent for each).
REVIEW_COUNTS = ("They reported {aq_rev_findings} findings: {aq_rev_minor} of the class \"minor\" and {aq_rev_notes} notes. None is of a class that blocks a run. "
                 "The checking agents confirmed {aq_rev_real} findings and judged {aq_rev_not_real} as not real for this use. The record lists each finding with the "
                 "verdict of its checking agent and with what was done[[REF10]].")


QUESTION = ("i am confused at this, `The arrays of the AMX code path were not moved`. You meant you did moving it during the A/B tests, but did not move it in product "
            "code through git push/merge, correct?")
OLD_ROW = ("Tested in part. With AMX on, the layer time shows no offset effect of the size that counts, and the decode rate is undecided (finding 4). The arrays of the "
           "AMX code path were not moved.")


def md_block(md, head_rx):
    """The bullets and paragraphs under one heading of intel-queue.md, as HTML (words unchanged)."""
    m = re.search(head_rx, md or "", re.M)
    if not m:
        return None
    rest = md[m.end():]
    stop = re.search(r"^#{2,3} ", rest, re.M)
    return rest[:stop.start()] if stop else rest


def md_html(G, block):
    """Markdown bullets and paragraphs of the design note as HTML. The words stay as they are."""
    out, items, para = [], [], []

    def flush():
        if items:
            out.append("<ul>%s</ul>" % "".join("<li>%s</li>" % G.md_inline(" ".join(x.split())) for x in items))
            del items[:]
        if para:
            out.append("<p>%s</p>" % G.md_inline(" ".join(" ".join(para).split())))
            del para[:]

    for line in (block or "").strip("\n").split("\n"):
        if line.startswith("- "):
            if para:
                flush()
            items.append(line[2:])
        elif line.startswith("  ") and items:
            items[-1] += " " + line.strip()
        elif not line.strip():
            flush()
        elif line.startswith("|"):
            continue
        else:
            if items:
                flush()
            para.append(line.strip())
    flush()
    return "".join(out)


NOWRAP = '<span style="white-space:nowrap">%s</span>'


def pair_table(G, E, part, first, second):
    aq = E.get("aq") or {}
    rows = []
    for cell, users in CELLS:
        users = NOWRAP % users
        c = (aq.get(part) or {}).get(cell) or {}
        final = final_part(c) and E.get("state") == "done"
        for q, name, unit, fmt in (("layer", "Layer time", "us", "%.2f"), ("rate", "Decode rate", "tokens/s", "%.3f"), ("kernel", "Kernel time for each key token", "ticks", "%.2f")):
            r = c.get(q) or {}
            if "mean" not in r:
                rows.append([users, name, G.NO_READOUT, "", "", "", ""])
                continue
            word = (G.esc(G.vword(r["word"])) if q != "kernel" and r.get("word") else ("not judged (no rule)" if q == "kernel" else "")) if final else "interim: not a verdict"
            rows.append([users, name, NOWRAP % ((fmt + " %s") % (r["mean_first"], unit)), NOWRAP % ((fmt + " %s") % (r["mean_second"], unit)),
                         NOWRAP % G.f_ival(r), "%d" % r["n"], word])
    return G.table(["Users", "Quantity", first, second, "Difference (interval)", "Pairs", "Word of the rule"], rows, num_from=2)


def part2(I, N, D, G, f2, rows=None):
    """Returns dict(html=the subsections for section 5 of part 2, ref=the reference line, s11=a note for section 11)."""
    E = D["p10"]
    aq = E.get("aq") or {}
    esc, code, li, table = G.esc, G.code, (lambda items: "<ul>%s</ul>" % "".join("<li>%s</li>" % x for x in items if x)), G.table
    md = I.text("intel_queue") or ""
    m3 = re.search(r"^## Part 3:.*$", md, re.M)
    md = md[m3.start():] if m3 else ""
    m3 = re.search(r"^## State", md, re.M)
    md = md[:m3.start()] if m3 else md
    out = []
    P = lambda t: "<p>%s</p>" % f2(t)

    # ---- the question ---------------------------------------------------------------------------------------------------------
    out.append("<h3>Second test of item 3 (2026-12-04): jhan's question on the answer row, and what the first test moved</h3>")
    out.append('<blockquote class="ask p2ask"><span class="pt">jhan on the answer row of item 3, 2026-12-04.</span> The row that jhan quoted: <q>%s</q> '
               'jhan: <q>%s</q></blockquote>' % (esc(OLD_ROW), G.md_inline(QUESTION)))
    out.append(li([
        f2("<b>Answer: no.</b> The first test moved no array of the AMX code in any run. It moved one array of the dot-product loop: the score array, with the switch "
           "<code>TRON_PROBE_S_OFFSET</code> of the probe build, at offset 512 against 2,304. Product code is no part of either test: both tests set the places with "
           "switches of a test build."),
        f2("With AMX on, tron sends a full and fully visible KV page to its AMX code and returns before the dot-product loop. The excerpt below shows that place. In the "
           "runs of the first test the AMX code worked on {aq_first_share_T} of the key tokens with 4 users and on {aq_first_share_X} with 16. So the first test moved an "
           "array of the code that handles about {amx_loop_share} of the key tokens."),
        f2("The old answer row said this in its last sentence, and that sentence could be read as you read it. The row now says for each test which code the moved arrays belong to."),
        f2("A correction of my chat answer of 2026-12-04: it named three arrays of the AMX code. The source has five. The second test moves all five."),
    ]))
    src = I.text("ya_src_attn") or ""
    # the excerpt starts at the comment of the two gates in apply_page_tok and ends behind the first lines of the dot-product loop's buffers
    cut = [(r"bool query_visible = run_visible_in_software", r"// BUILD E: s_pages starts attn_probe::offsets\.s_pages")]
    pre, n, miss = G.code_excerpt(src, cut)
    if pre:
        out.append(P("The dispatch in <code>apply_page_tok</code> (file h/tron/models/self_attention.hpp of the tree of the switch build; these lines are equal in the probe "
                     "build). The <code>return</code> ends the visit before the code of the dot-product loop, whose first comment is the last line shown[[REF10]]:"))
        out.append(pre)
    else:
        G.warn("Update 10: the excerpt of the dispatch was not found in the stored source (%s)." % miss)

    # ---- the five arrays ----------------------------------------------------------------------------------------------------------
    out.append("<h3>The five work arrays of the AMX code</h3>")
    out.append(G.figure(flow(G), f2("Five arrays carry the data of a page visit between the steps of the AMX code. The first test moved none of them."), f2(
        "Figure 51. The steps of <code>apply_dense_amx_page</code> and its two kernels in the source of the probe build[[REF10]].")))
    one = lambda t: '<span style="white-space:nowrap">%s</span>' % code(t)
    out.append(table(["Array", "Name in the code", "What it holds", "Memory and size", "Written by", "Read by"],
                     [["<b>%s</b>" % a[0], one(a[1]), esc(a[3]), esc("%s, %s bytes" % (a[4], G.f_int(a[5]))), esc(a[6]), esc(a[7])] for a in ARRAYS], num_from=99))
    out.append(P("The switch of an array in the switch build is <code>TRON_PROBE_AMX_&lt;letter&gt;_OFFSET</code> with the letter of the table, for example "
                 "<code>TRON_PROBE_AMX_S_OFFSET=2880</code>."))
    out.append(li([
        f2("The switch build cannot move: the K rows and the packed V data (they lie in the huge pages of the KV store), the running sums v*, s* and m* (they lie in the "
           "scratchpad of the worker), and three small arrays of 64 bytes each on the stack of <code>apply_dense_amx_page</code>."),
        f2("The second kernel exists in two compiled forms (4 and 16 query heads for each KV head). Muse Glimmer uses the form with 16. Each form has its own "
           "thread-local array P."),
    ]))
    cut = [(r"using amx_s_pages_t = ", r"page::page_size\);$"), (r"constexpr size_t amx_o_floats", r"amx_attn_h128g4::amx_probe::report_address\(\"o\", amx_o\);")]
    pre, n, miss = G.code_excerpt(src, cut)
    out.append("<h3>The switch build: one switch for each array, and the proof of the place in every run</h3>")
    out.append(li([
        f2("The switch build is the probe build (commit <code>8ea3868a3f</code>) plus a patch of {aq_patch_add} added and {aq_patch_rem} removed lines in "
           "{aq_patch_files} source files. The patch is not committed. Built {aq_ya_built}, sha256 of the server program <code>{aq_ya_sha}</code>[[REF10]]."),
        f2("Each array lies in a buffer that starts at a memory page boundary and is one memory page longer than the array. The switch gives the distance of the array "
           "from that boundary: a multiple of 64 from 0 to 4,032 bytes. So the offset of the array is the value of its switch, whatever the stack does."),
        f2("The proof in every run: the build prints one start line with the five offsets it read. And each worker thread prints the address of each array at its first "
           "use. The read-out compares both with the switches of the run. A run with a difference is void."),
        f2("Side effect of the patch: the thread-local data of the program grow from {aq_y_tls} to {aq_ya_tls} ({aq_tls_diff} more), because the buffer of P takes "
           "three memory pages in each of the two compiled forms. This moves the stack frames of the worker threads of the switch build against the probe build. So "
           "every comparison of placements is between runs of the switch build. One control compares the switch build with the probe build (see the results below)."),
        f2("The packed queries of a call lie side by side, one memory page apart, as in the probe build. The Q switch moves the start of all of them by the same "
           "amount. This is the second form of the patch (see the review below)."),
        f2("Trial runs with 4 users before the queue, one run each: the probe build {aq_smoke_y} and the switch build at the base placement {aq_smoke_ya} ({aq_smoke_diff}). "
           "This is one pair, not a comparison by the rule. It shows no large cost of the patch."),
    ]))
    if pre:
        out.append(P("The arrays S and O in <code>apply_dense_amx_page</code> of the switch build, with the lines that report the addresses[[REF10]]:"))
        out.append(pre)
    else:
        G.warn("Update 10: the excerpt of the arrays S and O was not found in the stored source (%s)." % miss)
    ex = E.get("example") or []
    if ex:
        out.append(P("The lines of one run (run <code>%s</code>): the start line, and the five lines of one worker thread:" % esc(E.get("example_run", ""))))
        out.append('<pre class="code">%s</pre>' % "\n".join(esc(l) for l in ex))

    # ---- same tokens ------------------------------------------------------------------------------------------------------------------
    idt = E.get("identity") or []
    out.append("<h3>Same tokens: the switch build against the probe build</h3>")
    if idt:
        out.append(P("{aq_id_runs} runs of runtron (the command-line tool of tron) on delphi-3b35: 1 user, prompt 1024, {aq_id_words} generated tokens, temperature 0, "
                     "the option <code>--pay-for-determinism</code>, AMX on. " + ("All token files are identical. " if E.get("identity_ok") else
                                                                                   "NOT all token files are identical. ") +
                     "In each run of the switch build {aq_id_threads} threads reported each array, and every reported offset equals its switch. The offsets 0 and 4,032 are "
                     "the two ends of the range, so these runs test the size of each buffer too[[REF10]]."))
        rws = []
        for e in idt:
            st = e.get("start")
            seen_ok = bool(st) and all(set(e["seen"].get(nm, {})) == {st[a]} for a, nm in zip("QTSPO", ("q_pack", "s_transposed", "s_pages", "p_weights", "o")))
            rws.append([code(e["run"]), "switch build" if e["build"] != "y" else "probe build",
                        " ".join("%s %s" % (a, G.f_int(st[a])) for a in "QTSPO") if st else "no switch (the arrays stand where the compiler puts them)",
                        code(e["sha"][:16]), "equal" if e["equal"] else "DIFFERENT", ("yes" if seen_ok else "NO") if st else "not reported by this build"])
        out.append(table(["Run", "Build", "Offsets set by the switches", "sha256 of the token file", "Against the probe build", "Reported addresses equal the switches"],
                         rws, num_from=99))
    else:
        out.append(P("The result file of the same-tokens check is not there yet."))

    # ---- design and rules ----------------------------------------------------------------------------------------------------------------
    out.append("<h3>Design and rules of the second test, fixed before the first run</h3>")
    des = md_block(md, r"^### Design\s*$")
    d_html = md_html(G, des) if des else None
    if not d_html:
        G.warn("Update 10: the design of part 3 was not found in the design note.")
    rul = md_block(md, r"^### Rules of part 3.*$")
    not_m = md_block(md, r"^### What part 3 does not measure.*$")
    out.append(P("The design note fixed the design, the rules and my predictions at 17:54 UTC, before the first run. Two changes followed, both before the first "
                 "run of the first queue. At 18:05 UTC: every switch value takes 4 digits, so that the environment of the server has the same length in every run. "
                 "From 18:16 to 18:42 UTC: the changes after the review of the patch (next subsection). Two more changes followed while the first queue ran, both "
                 "before the first run of the second queue. At 19:12 UTC: the comparisons at the places of the nightly build. At 20:49 UTC: the changes after the "
                 "review of the tools of the second queue. Each has its own subsection below. The note names the test \"part 3\", its steps \"part A\" to "
                 "\"part G\" and its queues \"aq\", \"aq2p\" and \"aq2\". It names the two forms of the switch build \"build YA\" and \"build YB\"[[REF10]]. "
                 "Its words:"))
    if d_html:
        out.append(d_html)
    if rul:
        out.append("<p><b>Rules (word for word).</b></p>" + md_html(G, rul))
    chg = md_block(md, r"^### Changes after the review of the patch.*$")
    out.append("<h3>Review of the patch before the runs, and what it changed</h3>")
    out.append(li([
        f2("Three reviewer agents read the patch and the compiled first form of the switch build, each with one question: is the C++ correct, does the build give "
           "the same results as the probe build, and is the measurement valid. One more agent for each finding tried to refute it. " + REVIEW_COUNTS),
        f2("No finding changes a result of tron, and none stopped the runs. The review changed the plan in four points, all before the first run of the queue. "
           "The design note lists them below."),
        f2("The first form of the switch build (sha256 of the server program <code>{aq_f1_sha}</code>) had passed its own same-tokens check ({aq_f1_id_runs} runs, "
           "all token files identical) and 4 trial runs (probe build {aq_f1_smoke_y}, first form at the base placement {aq_f1_smoke_ya}, {aq_f1_smoke_diff}). No "
           "run of the queue used it. Its patch, build record and outputs are kept[[REF10]]."),
        f2("One correction by a checking agent entered the plan: for the control of the patch I had taken the place of the array P from the command-line tool "
           "(2,944). The runs use the server program, where the same rule gives 1,472 (est.)."),
    ] + ([
        f2("One checking agent turned a hypothesis of mine into a measurement, 11 minutes after the start of the queue. The builds without the switch leave the place "
           "of the packed query to the allocator. An earlier run of the nightly build (the server program, 4 users, AMX on, 2026-12-01) has samples of the CPU "
           "registers of every thread. In the first AMX kernel one register holds the address of the packed query. {aq_q_y_samples} samples of {aq_q_y_threads} "
           "worker threads lie there. They show {aq_q_y_offsets} different offsets" + (", all multiples of 64 bytes" if E.get("q_y_all64") else "") + ", and "
           "{aq_q_y_at0} at offset 0. Each of the {aq_q_y_multi} threads with two or more samples kept its offset. I repeated the read-out with the agent's tool "
           "and got the same counts[[REF10]]."),
        f2("A second sampled run of that day (our build of tron main as the command-line tool, 4 users, AMX on): {aq_q_m_offsets} different offsets in "
           "{aq_q_m_threads} threads, and {aq_q_m_changed} threads had two offsets during the run[[REF10]]."),
        f2("What follows for the second test: a nightly build has no single place of the packed query, and the switch build gives all workers one place. So no "
           "placement of the scan equals the layout of a nightly build for this array. The scan shows an effect of its offset at full size, where a nightly build "
           "would show the mean over its workers. Not measured: the probe build itself, and 16 users."),
    ] if E.get("q_y_ok") and E.get("q_m_ok") else [])))
    if chg:
        out.append("<p><b>The design note on these changes, word for word.</b></p>" + md_html(G, chg))
    else:
        G.warn("Update 10: the section on the changes after the review was not found in the design note.")
    pl = E.get("plan", {}).get("placements") or []
    if pl:
        out.append(P("The base placement (placement 0): " + ", ".join("%s at %s" % (a, G.f_int(pl[0][a])) for a in "QTSPO") + ". The table of all placements is at "
                     "the end of this section."))

    # ---- the places in the nightly build -----------------------------------------------------------------------------------------------------
    ny = E.get("ny") or {}
    out.append("<h3>Where the arrays stand in the nightly build: read from stored register samples</h3>")
    if ny:
        pn, pn2 = E.get("placement_n") or {}, E.get("placement_n2") or {}
        out.append(li([
            f2("The work of 2026-12-01 had stored samples of the CPU registers of one run of the nightly build (the server program, 4 users, prompt 1024, AMX on). "
               "The sampler read the registers of every running thread every 250 ms. {aq_ny_qk} samples lie in the first AMX kernel and {aq_ny_pv} in the second, "
               "from {aq_ny_threads} worker threads. No new run was needed[[REF10]]."),
            f2("The listing of the two kernels shows which register holds which address, and in which range of instructions. The excerpt below shows these lines."),
            f2("Result: T stands at {aq_ny_T} ({aq_ny_T_threads} threads), S at {aq_ny_S} ({aq_ny_S_threads} threads), P at {aq_ny_P} ({aq_ny_P_threads} threads) "
               "and O at {aq_ny_O} ({aq_ny_O_threads} threads). Every sampled thread shows the same value. The packed query Q differs from worker to worker "
               "({aq_q_y_offsets} offsets in {aq_q_y_threads} threads)."),
            f2("S at {aq_ny_S} is the offset of the score array at which the AMD CPU shows its loss with AMX off. T, S and O lie on the stack at fixed distances. "
               "So a nightly build with another stack position moves the three together. This last sentence follows from the frame layout in the listing: one stack "
               "position was sampled."),
            f2("A correction of my design note: it called the setting with the places of the probe build \"nightly-like\". That name was wrong. The probe build "
               "aligns the frame of the calling function to 4,096 bytes for its buffers, so S and O stand at offset 0 there. The nightly build aligns that frame to "
               "64 bytes. I corrected the note at 19:12 UTC, before the first run of the second queue."),
            (f2("Two comparisons entered the second queue before its first run. The first sets the switch build at the places of the nightly build (" +
                ", ".join("%s at %s" % (a, G.f_int(pn[a])) for a in "TSPO") + ", with Q at " + G.f_int(pn["Q"]) + ") against the base placement. The second sets it "
                "against the same placement with the three stack arrays moved by {aq_stack_move} (" + ", ".join("%s at %s" % (a, G.f_int(pn2[a])) for a in "TSO") +
                "). That move takes the score array to 2,304. A nightly build with another stack position moves these three arrays together in this way.")
             if pn and pn2 else ""),
            f2("Four sampled runs entered the plan: the nightly build and the probe build, each with 4 and with 16 users and prompt 2048. They give no time "
               "value. They show whether these places hold with the two loads of the test. They run before the second queue (change of 20:49 UTC, see the next "
               "subsection)."),
        ]))
        lst = I.text("aq_listing_y") or ""
        cut = [(r"^ 337edb0:", r"^ 337edf0:"), (r"^ 337eecf:", r"^ 337eedc:"), (r"^ 337ef23:", r"^ 337ef40:"), (r"^ 337f560:", r"^ 337f594:")]
        pre, n, miss = G.code_excerpt(lst, cut)
        if pre:
            out.append(P("Lines of the two 16-head AMX kernels in the server program of the nightly build (objdump listing, file addresses). First kernel: "
                         "<code>rsi</code> holds the address of Q and <code>rdx</code> the address of S from the entry on, and the tile stores write T at the stack "
                         "pointer. Second kernel: <code>rcx</code> (then <code>rbx</code>) holds the address of O, <code>rsi</code> (then <code>r15</code>) the address "
                         "of S, and P lies 12,096 bytes (0x2f40) below the thread pointer[[REF10]]:"))
            out.append(pre)
        else:
            G.warn("Update 10: the excerpt of the nightly listing was not found (%s)." % miss)
        how = {"Q": "register rsi in the first kernel", "T": "stack pointer of the first kernel", "S": "register rdx in the first kernel, r15 in the second",
               "P": "thread pointer minus 12,096 bytes", "O": "register rbx in the second kernel"}
        rws = []
        for a in "QTSPO":
            v = ny.get(a) or {}
            if not v:
                continue
            place = (G.f_int(v["vals"][0][0]) if v["n"] == 1 else "%d different offsets" % v["n"])
            rws.append(["<b>%s</b>" % a, code(NAME[a]), esc(how[a]), place, G.f_int(v["threads"])])
        out.append(table(["Array", "Name in the code", "How the address is read", "Offset in the nightly build", "Sampled threads"], rws, num_from=3))
        out.append(P("The stack pointer of the calling function stands at offset {aq_ny_caller} in all {aq_ny_caller_threads} threads, and the thread pointer at "
                     "{aq_ny_tp} in all {aq_ny_tp_threads}."))
        chn = md_block(md, r"^### Changes after the reading of the nightly places.*$")
        if chn:
            out.append("<p><b>The design note on this change, word for word.</b></p>" + md_html(G, chn))
        else:
            G.warn("Update 10: the section on the nightly places was not found in the design note.")
    else:
        out.append(P("The read-out of the stored register samples is not there yet."))

    # ---- the review of the tools of the second queue --------------------------------------------------------------------------------------------
    out.append("<h3>Review of the tools of the second queue before its runs, and what it changed</h3>")
    chg2 = md_block(md, r"^### Changes after the review of the tools of the queue aq2.*$")
    out.append(li([
        (f2("While the first queue ran, four reviewer agents read the tools of the second queue, each with one subject: the rules that read an address from the CPU "
            "registers, the run list with its helper scripts, the read-out script, and the conclusions that the plan allows. One more agent for each finding tried "
            "to refute it. They reported {aq2_rev_findings} findings: {aq2_rev_major} of the class \"major\", {aq2_rev_minor} \"minor\" and {aq2_rev_notes} notes. "
            "The checking agents confirmed {aq2_rev_real} findings and judged {aq2_rev_not_real} as not real. None blocked the runs. The record lists each finding "
            "with what was done[[REF10]].") if E.get("rev2_ok") else
         f2("While the first queue ran, four reviewer agents read the tools of the second queue. The record of the review is not complete yet.")),
        f2("First major finding: the second queue had one reference run, and no rule used it. The second queue now has three reference runs, and its comparisons "
           "have a rule of their own for a noisy queue."),
        f2("Second major finding: one run for each placement finds a true difference of 1.17 % in half of the cases only. The results below now give the size "
           "that the scan finds in 95 % of the cases."),
        f2("The sampled runs moved in front of the second queue. Two settings of the second queue carry the labels \"the places of the nightly build\" and \"the "
           "places of the probe build\". The sampled runs measure these places with the two loads of the test (4 and 16 users), so they must be read before the timing runs."),
        f2("A correction of my wording, made in two steps. I had called the comparison of the nightly layout at two stack positions the counterpart of the AMD "
           "comparison \"slow offset against fast offset\". After a finding of the review I wrote that only the comparison of the score array alone is that "
           "counterpart. The check of that finding read the AMD records again and judged the finding not real. The AMD work compared the two offsets in two forms: "
           "both stack arrays of the dot-product loop moved together, and the score array alone. The nightly layout at two stack positions is the counterpart of "
           "the first form for the AMX code. The score array S at 512 against 2,304 in the base placement is the counterpart of the second[[REF10]]."),
        f2("The check of the second major finding went one step further: the scan alone excludes a difference of 1.17 % for a user count only when the largest "
           "single difference of that user count lies at or below 1.17 % minus the margin of one run. The read-out now prints that comparison. A user count for "
           "which the scan alone does not exclude such a difference gets a second pass of the scan (a third queue). I fixed this rule before the final read-out of the first queue."),
        f2("The note lists what I had seen of the results of the first queue when I fixed these changes."),
    ]))
    chg3 = md_block(md, r"^### Changes after the last verdicts of the tool review.*$")
    if chg2:
        out.append("<p><b>The design note on these changes, word for word.</b></p>" + md_html(G, chg2))
    if chg3:
        out.append("<p><b>The design note on the changes after the last verdicts, word for word.</b></p>" + md_html(G, chg3))
    else:
        G.warn("Update 10: the section on the changes after the review of the tools was not found in the design note.")

    # ---- results ----------------------------------------------------------------------------------------------------------------------------
    state = E.get("state")
    out.append("<h3>Result of the second test: state of the runs</h3>")
    st_text = {"none": "The read-out of the queue is not there yet.",
               "interim": "The queue is not complete: {aq_runs_done} of {aq_runs_total} runs are done (read {aq_read}). Every value below is interim and no verdict is valid.",
               "noisy": "The queue is complete, and it is noisy by its rule: the reference runs span {aq_ref_span} of their mean layer time. No verdict is valid.",
               "void": "The queue is complete. It holds void runs (%s), and their comparisons are not valid." % ", ".join(E.get("void") or []),
               "done": "The first queue is complete: {aq_runs_done} of {aq_runs_total} runs (read {aq_read}). No run is void: in all {aq_ya_runs} runs of the "
                       "switch build that this read-out holds (" + E.get("ya_queues", "the first queue") + ") the "
                       "environment, the sha256 and the reported addresses of the five arrays are as planned ({aq_threads_rng} threads reported each array in a run). "
                       "The reference runs of the first queue span {aq_ref_span} of their mean layer time (limit 1.17 %), so the queue is not noisy by its rule. "
                       "The AMX code worked on {aq_share_T} of the key tokens with 4 users and on {aq_share_X} with 16 (reference runs: {aq_share_H})."}[state]
    out.append(P(st_text))
    st2 = {"none": "The second queue has no read-out yet.",
           "interim": "The second queue is not complete: {aq2_runs_done} of {aq2_runs_total} runs are done. The values of its comparisons are interim, and no verdict "
                      "of them is valid.",
           "void-ref": "A reference run of the second queue is void. No verdict of its comparisons is valid.",
           "noisy": "The second queue is complete, and it is noisy by its rule: its three reference runs span {aq_ref2_span} of their mean layer time. No verdict of "
                    "its comparisons is valid.",
           "done": "The second queue is complete: {aq2_runs_done} of {aq2_runs_total} runs. Its three reference runs span {aq_ref2_span} of their mean layer time "
                   "(limit 1.17 %), so it is not noisy by its rule. The six reference runs of both queues span {aq_ref_all_span}."}[E.get("aq2_state", "none")]
    if state != "none":
        out.append(P(st2))
    if state != "none":
        out.append(P("Load of the machine, sampled before each run: {aq_load_all} of all CPUs busy, {aq_load_other} on the CPUs of the other half (another account "
                     "runs its servers there) and {aq_load_ours} on our half."))
        B = aq.get("part_b") or {}
        out.append("<h3>Result, scan of 40 placements (part B of the note)</h3>")
        v = verdicts(E)
        if v:
            take = (("No placement leaves the band of ±1.17 %: the largest distance from the base is {aq_B_absmax}" + (
                        " in this first pass." if aq.get("part_b2") else ".")) if v["b_clean"] else
                    "One placement or more lies at or outside ±1.17 % in a single run: a candidate, which only the pair runs can confirm.")
        else:
            take = "Interim values: the scan is not complete."
        out.append(G.figure(chart_scan(G, E), f2(take), f2(
            "Figure 52. Each dot is one run of the switch build with AMX on. Open circles: the runs of the base placement. y: layer time against the mean of the base "
            "runs, percent. Band: ±1.17 %, the limit of the rule of the scan. A run inside the band did not reach the size that counts. This alone does not "
            "exclude a true difference of 1.17 % (next section)[[REF10]].")))
        out.append(G.figure(chart_by_array(G, E), f2("No array shows a slow band of offsets." if v and v["b_clean"] else
                                                      "The same runs, set against the offset of each array."), f2(
            "Figure 53. The runs of Figure 52. Each panel sets them against the offset of one array. The offsets of the four other arrays differ from dot to dot[[REF10]].")))
        rws = []
        for cell, users in CELLS:
            users = NOWRAP % users
            c = B.get(cell) or {}
            for q, name, unit, fmt, pre_ in (("layer_us", "Layer time", "us", "%.2f", "the rule uses this quantity"), ("kernel", "Kernel time for each key token", "ticks", "%.2f", "no rule"),
                                             ("tps", "Decode rate", "tokens/s", "%.3f", "no rule")):
                m = (c.get("measures") or {}).get(q) or {}
                d = {int(k): x for k, x in (m.get("d") or {}).items()}
                if not d:
                    rws.append([users, name, G.NO_READOUT, "", "", "", "", ""])
                    continue
                rws.append([users, name, NOWRAP % ((fmt + " %s") % (m["base_mean"], unit)), "%.2f %% (%.2f %%)" % (m["base_sd_percent"], m["base_span_percent"]),
                            "%+.2f %% (placement %d)" % (d[m["lowest"]], m["lowest"]), "%+.2f %% (placement %d)" % (d[m["highest"]], m["highest"]),
                            "%.2f %%" % m["sd_percent"] if m.get("sd_percent") is not None else "", pre_])
        out.append(table(["Users", "Quantity", "Mean of the base runs", "sd of the base runs (their span)", "Lowest placement", "Highest placement",
                          "sd of the 40 placements", "Use"], rws, num_from=2))
        out.append(li([
            f2("Reading of the table. Kernel time for each key token: the time inside the attention kernel for each key token, in ticks of the CPU clock, from "
               "tron's own timers (both code paths together, summed over all worker threads). sd: the standard deviation. The sd of the base runs is the "
               "spread of runs that have one placement. The sd of the 40 placements holds this spread plus any "
               "effect of the place. Layer time: {aq_B_T_sd} against {aq_B_T_base_sd} with 4 users, and {aq_B_X_sd} against {aq_B_X_base_sd} with 16."),
            f2("The decode rate and the kernel time have no rule in the scan. The queue of the items 1 and 3 found two levels of the decode rate, 1.1 to 1.4 % apart, that "
               "follow the CPU of the server thread work_queue (section 3.1). So a single run can sit on either level."),
            (f2("Reach of the scan (no rule). Each placement has one run. A placement with a true difference of 1.17 % lands at or above the limit in half of the "
                "cases. From the sd of the base runs, the scan finds a true difference of {aq_B_T_reach} with 4 users and of {aq_B_X_reach} with 16 in 95 % of the "
                "cases (est.: 1.17 % plus 1.895 times the sd of the base runs times 1.06). The factor 1.895 covers 95 % of the cases on one side when the sd "
                "comes from 8 runs (Student's t distribution, written t(0.95; 7) in the design note). The factor 1.06 is the square root of 1 + 1/8: the "
                "difference of one run from the base mean holds the noise of that run and the noise of the mean of the 8 base runs. A single placement with "
                "an effect below these sizes can stay unseen.")
             if (((B.get("T") or {}).get("measures") or {}).get("layer_us") or {}).get("reach95_percent") is not None else ""),
            (f2("The two user counts against each other (no rule). A placement that is slow by its place should be slow with 4 and with 16 users. The correlation "
                "of the differences of the two user counts over {aq_cells_n} placements is {aq_cells_r}. A value above {aq_cells_limit} would point to a shared "
                "pattern (one-sided 5 % limit). " + ("The value lies below it: the single runs show no shared pattern of the placements. " if
                                                     (E.get("scan_cells") or {}).get("r", 9) < (E.get("scan_cells") or {}).get("limit", 0) else
                                                     "The value lies at or above it: the placements show a shared pattern in both user counts. ") +
                "A value below the limit does not prove that no effect exists.") if (E.get("scan_cells") or {}).get("r") is not None else ""),
        ]))
        out.append(second_pass_html(G, E, f2, li))
        out.append(p14_html(G, E, f2, li, md))
        out.append(slow_html(G, E, f2, li, md))
        out.append("<h3>Result, pairs of runs (parts A and C to G of the note)</h3>")
        out.append(G.figure(chart_pairs(G, E, "layer", T_LAYER, -2.0, 2.0, 0.5, "layer time, first side minus second side, percent of the second side"),
                            f2("Layer time of the pair comparisons." if not v else (
                                "Every interval of the layer time lies inside the band." if all(w == "same" for w in pair_words(v, "layer"))
                                else "Not every interval of the layer time lies inside the band.")),
                            f2("Figure 54. Mean and interval of the pair differences of the layer time. The interval is the mean plus and minus 1.2914 times the sd of "
                               "6 pair differences" + (" (for the repeat: 0.7486 times the sd of 12 pair differences)" if "mean" in (
                                   ((E.get("g2") or {}).get("part_g2") or {}).get("layer") or {}) else "") + "[[REF10]].")))
        out.append("<p><b>The score array S at offset 512 against 2,304.</b> The four other arrays stand as in the base placement.</p>")
        out.append(pair_table(G, E, "part_a", "S at 512", "S at 2,304"))
        C = aq.get("part_c") or {}
        if C:
            out.append("<p><b>The slowest placement of the scan against the fastest, in new runs.</b> %s</p>" % f2(
                "4 users: placement {aq_C_T_slow} against {aq_C_T_fast}. 16 users: placement {aq_C_X_slow} against {aq_C_X_fast}. " + (
                    "The scan picked these as its two ends, and the read-out compared the run list with the scan. The new runs measure the pair without that selection."
                    if all(x is True for x in (E.get("pick_ok") or {"-": None}).values()) else
                    "The read-out could not confirm that these are the two ends of the scan in both cells. So these pairs are not the comparison that the rule names.")))
            out.append(pair_table(G, E, "part_c", "Slowest of the scan", "Fastest of the scan"))
        else:
            out.append(P("The pairs of the slowest placement of the scan against the fastest have no runs yet."))
        pd = E.get("placement_d") or {}
        # The sampled runs of the probe build show its packed queries at many offsets. So the two sides of the control differ in the place of Q.
        qy = {e.get("cell"): len((e.get("offsets") or {}).get("Q") or {}) for e in (E.get("positions") or {}).values() if e.get("arm") == "Y"}
        q_ctl = ("The sampled runs of the probe build show Q at %d different offsets with 4 users and at %d with 16 users (below, Result, sampled runs). So the "
                 "two sides of this control differ in the place of Q, and the control holds the cost of the patch together with that difference. " % (
                     qy["T"], qy["X"])) if (E.get("positions_check") or {}).get("confirmed") and qy.get("T", 0) > 1 and qy.get("X", 0) > 1 else ""
        out.append("<p><b>Control of the patch itself: the switch build against the probe build.</b> %s</p>" % f2(
            "The patch adds buffers, a few instructions for each kernel call and the address report. This control asks whether that changes the layer time. A "
            "reviewer read from the compiled probe build where four of the arrays stand there: " + ", ".join(
                "%s at %s" % (a, G.f_int(pd[a])) for a in "TSPO" if a in pd) + (
                    " (the value of P was an estimate at that time). The sampled runs measured the four places later and found the same values (below, Result, "
                    "sampled runs). The switch build ran with these offsets, and with Q at " if (E.get("positions_check") or {}).get("confirmed") else
                    " (the value of P is an estimate). The switch build ran with these offsets, and with Q at ") +
            (G.f_int(pd["Q"]) if "Q" in pd else "its base offset") + " for all workers: the probe build does not print where its packed queries stand. " +
            q_ctl + "First side: the switch build. "
            "Second side: the probe build."))
        if aq.get("part_d"):
            out.append(pair_table(G, E, "part_d", "Switch build", "Probe build"))
        else:
            out.append(P("The control has no runs yet."))
        out.append("<p><b>The places of the probe build against the base placement of the scan, both in the switch build.</b> %s</p>" % f2(
            "No placement of the scan has S at offset 0 or T at 3,968, the places of the probe build. This comparison sets the runs of the control (the switch "
            "build at those places) against runs of the switch build at the base placement, in the same rounds."))
        if aq.get("part_e"):
            out.append(pair_table(G, E, "part_e", "Places of the probe build", "Base placement"))
        else:
            out.append(P("This comparison has no runs yet."))
        pn, pn2 = E.get("placement_n") or {}, E.get("placement_n2") or {}
        out.append("<p><b>The places of the nightly build against the base placement of the scan, both in the switch build.</b> %s</p>" % f2(
            "First side: the switch build with T, S, P and O at the places read from the nightly build" + (
                " (" + ", ".join("%s at %s" % (a, G.f_int(pn[a])) for a in "TSPO") + "), and Q at " + G.f_int(pn["Q"]) if pn else "") +
            ". The nightly build gives each worker its own place of Q, and the switch build cannot do that. Second side: the base placement."))
        if aq.get("part_f"):
            out.append(pair_table(G, E, "part_f", "Places of the nightly build", "Base placement"))
        else:
            out.append(P("This comparison has no runs yet."))
        out.append("<p><b>The layout of the nightly build at two stack positions.</b> %s</p>" % f2(
            "Second side: T, S and O moved by {aq_stack_move}" + (" (" + ", ".join("%s at %s" % (a, G.f_int(pn2[a])) for a in "TSO") + ")" if pn2 else "") +
            ", P and Q as on the first side. The score array then stands at 2,304. A nightly build with another stack position moves the three stack arrays "
            "together, and this pair shows two such positions. The AMD work compared the offsets 512 and 2,304 in two forms: both stack arrays of the "
            "dot-product loop moved together, and the score array alone. This pair is the counterpart of the first form for the arrays of the AMX code. The "
            "first pair table of this subsection is the counterpart of the second form. This pair moves three arrays, so a result other than \"no difference\" "
            "would not name the array."))
        if aq.get("part_g"):
            out.append(pair_table(G, E, "part_g", "Score array at 512", "Score array at 2,304"))
        else:
            out.append(P("This comparison has no runs yet."))
        out.append(repeat_html(G, E, f2, li, md))
        ex = E.get("exploring") or {}
        if any((ex.get(c) or {}).get("layer_us") for c, _ in CELLS):
            out.append("<p><b>Read-outs without a rule: the second queue against the first.</b></p>")
            out.append(li([
                f2("The base placement in both queues. The {aq_e0_T_runs} runs of the base placement in the second queue against the {aq_B_T_base_n} base runs of "
                   "the scan: layer time {aq_e0_T_layer} with 4 users and {aq_e0_X_layer} with 16, decode rate {aq_e0_T_rate} and {aq_e0_X_rate}. Why this is read: "
                   "7 of the 8 base runs of the scan are the first run after a run of another kind (the other user count, or a reference run), and no run of a "
                   "placement is. The base runs of the second queue follow a run of their own user count. So this difference holds 7/8 of any effect of that "
                   "place in the queue, together with any drift between the two queues. A check of the review estimated that this read-out shows such an "
                   "effect only when the effect is about 0.6 to 0.7 % or larger (est.)[[REF10]]."),
                (f2("The layout of the nightly build against the mean placement of the scan: {aq_nmean_T} with 4 users and {aq_nmean_X} with 16. This is the pair "
                    "difference \"places of the nightly build against the base placement\" minus the mean of the 40 differences of the scan ({aq_nmean_T_md} and "
                    "{aq_nmean_X_md}). Why this is read: the base placement is one random placement, and the mean of 40 placements is a wider base.")
                 if all((ex.get(c) or {}).get("n_against_mean_placement") for c, _ in CELLS) else ""),
                f2("The four comparisons of the second queue that are not the slowest against the fastest placement share their runs: five runs of a round serve "
                   "four comparisons. So their four words are not independent of each other."),
                f2("In the control of the patch, every run of the probe build follows a run of the switch build, and half of the runs of the switch build follow a "
                   "run of the probe build. So the control can hold an effect of the change of the build before a run."),
            ]))
        out.append(chart_rate_note(G, E, f2))
        out.append(positions_html(G, E, f2))

        # ---- reference runs and work_queue ----------------------------------------------------------------------------------------------------
        refs = aq.get("references") or {}
        out.append("<h3>Reference runs and the CPU of the server thread</h3>")
        rr = [[str(p), ("%.2f us" % l) if l is not None else "missing", ("%.3f tokens/s" % t) if t else "missing"]
              for p, l, t in zip(refs.get("passes") or [], refs.get("layer_us") or [], refs.get("tps") or [])]
        rr = [["first queue, " + w_, a, b, c_] for w_, (a, b, c_) in zip(("start", "middle", "end"), rr)]
        rc = aq.get("references_c") or {}
        rr += [["second queue, " + w_, str(p), ("%.2f us" % l) if l is not None else "missing", ("%.3f tokens/s" % t_) if t_ else "missing"]
               for w_, p, l, t_ in zip(("start", "middle", "end"), rc.get("passes") or [], rc.get("layer_us") or [], rc.get("tps") or [])]
        out.append(P("Reference runs: the nightly build of 2026-11-26 with 4 users, prompt 1024, at its default setting (AMX on). Each queue has three: at its start, "
                     "in its middle and at its end. The rule of a noisy queue takes the three runs of the queue of a comparison."))
        out.append(table(["Where", "Run (the number in its name)", "Layer time", "Decode rate"], rr, num_from=2))
        out.append(wq_table(G, E, f2))

    # ---- predictions against results ---------------------------------------------------------------------------------------------------------
    pr = predictions(E)
    E["pred"] = pr
    out.append("<h3>My predictions of the second test against its results</h3>")
    n_held, n_failed, n_none, n_not = (sum(1 for x in pr if x[2] == k) for k in ("held", "failed", "no result yet", "not tested"))
    late_ = [x for x in pr if x[0].startswith(LATE_PRED)]
    if len(late_) != 4:
        G.warn("Update 10: the table of predictions holds %d of the 4 predictions that were written while the first queue ran. The sentence above the table "
               "does not explain them." % len(late_))
    slow5_ = [x for x in pr if x[0].startswith("Count of slow starts, placement")]
    # Predictions that were written before the first run that they concern, for new runs of a comparison whose earlier runs were seen.
    seen_kinds = (("Repeat", "the repeat"), ("Confirmation runs", "the confirmation runs"),
                  (("Count of slow starts, the nightly layout", "Count of slow starts, the same queue"), "the new queue of the count of slow starts"))
    seen_ = [x for x in pr if any(x[0].startswith(k) for k, _ in seen_kinds)]
    sn_ = [n for k, n in seen_kinds if any(x[0].startswith(k) for x in pr)]
    seen_names = sn_[0] if len(sn_) == 1 else ", ".join(sn_[:-1]) + " and " + sn_[-1] if sn_ else ""
    out.append(P("The design note holds each prediction with the time at which I wrote it. I wrote %d of the %d before the first run that they concern. " % (
        len(pr) - len(late_) - len(slow5_), len(pr)) + (
            "%d of these concern new runs of a comparison of which I had seen earlier runs: %s. " % (len(seen_), seen_names) if seen_ else "") + (
            "I wrote %d while the first queue ran, after I had seen interim values of the scan, which the design note lists. One of them concerns the scan "
            "alone: the correlation of the two user counts. Three set later runs against the scan: the base placement in both queues, the layout of the "
            "nightly build against the mean placement, and the second pass. " % len(late_) if len(late_) == 4 else "") + (
            "I wrote the prediction on the count of slow starts of the confirmation runs while their queue ran, before I read a run of it. " if slow5_ else "") +
        "%d of %d held%s%s%s." % (
        n_held, len(pr), (", %d failed" % n_failed) if n_failed else ", none failed", (", %d was not tested" % n_not) if n_not == 1 else
        (", %d were not tested" % n_not) if n_not else "", (", and %d %s no result yet" % (n_none, "has" if n_none == 1 else "have")) if n_none else "")))
    out.append(table(["Prediction", "Result", "Held?"], [[f2(a), f2(b), ("<b>%s</b>" % c) if c == "failed" else c] for a, b, c in pr], num_from=99))

    # ---- what it does not measure --------------------------------------------------------------------------------------------------------------
    out.append("<h3>What the second test does not measure</h3>")
    if not_m:
        out.append("<p>The design note, word for word[[REF10]]:</p>" + md_html(G, not_m))
    out.append(li([
        f2("One machine and one CPU type. The test says nothing on the AMD CPU: it has no AMX, and tron does not run the AMX code there."),
        f2("One pass of the scan has one run for each placement. It finds a true difference of 1.17 % in half of the cases. The section \"what the scan "
           "excludes, and its second pass\" above gives what the runs exclude."),
        f2(slow_not_measured(E)),
        f2("A positive control (a setting that must show a time difference). The code has no such setting, as the design note above explains. Three facts stand "
           "in its place. Each run of the switch build reports the address of each array, so the move of the arrays is proved. The pair method found a "
           "difference of the size that counts on this machine in the queue of the items 1 and 3: fix build against base build with AMX off and 16 users, "
           "layer time {fq_X_off_layer} in {fq_pairs} pairs (finding 4, and section 3.1). That was another code path (AMX off) in another queue. "
           "tron's timers showed the layer time loss on the AMD CPU, in the dot-product loop on another machine. The comparison of the switch build with the probe build is a control of the patch. It does not prove that the method sees a difference."),
    ]))

    # ---- table of the placements --------------------------------------------------------------------------------------------------------------------
    if pl:
        B = aq.get("part_b") or {}
        lay = lambda part, cell: (((part.get(cell) or {}).get("measures") or {}).get("layer_us") or {})
        ints = lambda d_: {int(k): x for k, x in (d_ or {}).items()}
        dT, vT = ints(lay(B, "T").get("d")), ints(lay(B, "T").get("values"))
        dX, vX = ints(lay(B, "X").get("d")), ints(lay(B, "X").get("values"))
        # the second pass of the scan with 4 users, and the mean of the two differences of each placement
        B2_ = aq.get("part_b2") or {}
        dT2, vT2 = ints(lay(B2_, "T").get("d")), ints(lay(B2_, "T").get("values"))
        mT = ints(((aq.get("second_pass") or {}).get("T") or {}).get("m"))
        two = bool(dT2) and bool(mT)
        us = lambda d_, i: ("%.2f us" % d_[i]) if i in d_ else ""
        pc = lambda d_, i: ("%+.2f %%" % d_[i]) if i in d_ else ""
        base = ["mean of the base runs", "0 (by definition)"]
        rws = []
        for i, p in enumerate(pl):
            offs = [G.f_int(p[a]) for a in "QTSPO"]
            if i == 0:
                rws.append(["0 (base)"] + offs + base + ((base + ["0 (by definition)"]) if two else []) + base)
            else:
                rws.append([str(i)] + offs + [us(vT, i), pc(dT, i)] + ([us(vT2, i), pc(dT2, i), pc(mT, i)] if two else []) + [us(vX, i), pc(dX, i)])
        out.append("<h3>Every placement of the scan with its layer time</h3>")
        if two:
            out.append(P("Offsets in bytes. With 4 users the scan has two passes. Each difference is against the mean of the base runs of its own pass and user "
                         "count (4 users: {aq_B_T_base} in the first pass and {aq3_T_base} in the second. 16 users: {aq_B_X_base}). The last column for 4 "
                         "users is the mean of the two differences."))
            out.append(table(["Placement", "Q", "T", "S", "P", "O", "Layer time, 4 users, first pass", "Difference", "Layer time, 4 users, second pass",
                              "Difference", "Mean of the two differences", "Layer time, 16 users", "Difference"], rws))
        else:
            out.append(P("Offsets in bytes. The difference is against the mean of the base runs of the same user count ({aq_B_T_base} with 4 users, {aq_B_X_base} with 16)."))
            out.append(table(["Placement", "Q", "T", "S", "P", "O", "Layer time, 4 users", "Difference", "Layer time, 16 users", "Difference"], rws))

    nm = lambda k: G.code(I.name(k))
    ref = ("The second test of item 3 (2026-12-04): design note " + nm("intel_queue") + " (section \"Part 3\"), patch of the switch build " + nm("aq_patch") +
           ", the patched source files in " + G.code(G.show_path(I._abs("stored/build-yb-src"))) + ", build records " + nm("aq_build") + " and " + nm("aq_build_y") +
           ", same-tokens check " + nm("aq_identity") + ", trial runs " + nm("aq_smoke") + ", run lists " + nm("aq_spec") + ", " + nm("aq2p_spec") + ", " + nm("aq2_spec") + " and " + nm("aq3_spec") + ", read-out script " +
           nm("aq_rule") + ", read-out " + nm("aq") + " (state: " + I.state("aq") + ")." + (
               " Repeat of the layout of the nightly build at two stack positions with 4 users: run list " + nm("aq4_spec") + ", read-out script " + nm("aq_g2_rule") +
               ", read-out " + nm("aq_g2") + " (state: " + I.state("aq_g2") + ")." if "aq_g2" in I.spec else "") + (
               " Confirmation runs of one placement of the scan: run list " + nm("aq5_spec") + ", read-out script " + nm("aq_p14_rule") + ", read-out " +
               nm("aq_p14") + " (state: " + I.state("aq_p14") + ")." + (
                   " The same with 16 users: run list " + nm("aq6_spec") + ", read-out " + nm("aq_p14x") + " (state: " + I.state("aq_p14x") + ")."
                   if "aq_p14x" in I.spec and (E.get("p14_state") or {}).get("X", "none") != "none" else "")
               if "aq_p14" in I.spec else "") + (
               " Count of slow starts: read-out script " + nm("aq_slow_rule") + ", read-out of the confirmation queue " + nm("aq_slow5") + " (state: " +
               I.state("aq_slow5") + "), run list of the new queue " + nm("aq7_spec") + ", its read-out " + nm("aq_slow7") + " (state: " + I.state("aq_slow7") + ")."
               if "aq_slow7" in I.spec else "") + " Review record of the patch " + nm("aq_review") + ", with the answers of its agents in " + nm("aq_review_journal") + ". Review record of the tools of "
           "the second queue " + nm("aq2_review") + ", with the answers of its agents in " + nm("aq2_review_journal") +
           ". Place of the packed query in builds without the switch: tool " + nm("aq_qaddr_tool") + ", outputs " + nm("aq_qaddr_y") + " and " + nm("aq_qaddr_m") +
           " (register samples and run records in " + G.code("exec/results/pr5666-intel-amd-20261201/delphi-3b35") + "). Places of the four other arrays in the "
           "nightly build: tool " + nm("aq_places_tool") + ", output " + nm("aq_places_y") + ", listing " + nm("aq_listing_y") + ". First form of the switch build: patch " +
           nm("aq_patch_form1") + ", build record " + nm("aq_build_form1") + ", same-tokens check " + nm("aq_identity_form1") + ", trial runs " + nm("aq_smoke_form1") + ".")
    return {"html": "".join(out), "ref": ref, "s12": checks_html(f2)}


def repeat_html(G, E, f2, li, md):
    """The repeat of the layout of the nightly build at two stack positions with 4 users (queue aq4): reason, state, table,
    the read-outs without a rule, and the rule of the design note word for word."""
    g2, st = E.get("g2") or {}, E.get("g2_state", "none")
    rule = md_block(md, r"^### Repeat of part G with 4 users.*$")
    if st == "none" and not rule:
        return ""
    out = ["<p><b>Repeat of this comparison with 4 users, in 12 new pairs (a fourth queue).</b> %s</p>" % f2(
        "With 4 users the 6 pairs above leave the layer time undecided: the lower end of their interval lies beyond the limit of -1.17 %. So I repeated the "
        "comparison with 12 new pairs. I chose the repeat after I had seen the 6 pairs. For that reason its rule takes the 12 new pairs alone, and the 6 "
        "pairs keep their word. I wrote the rule into the design note before the first run of the repeat[[REF10]].")]
    c, refs = g2.get("part_g2") or {}, g2.get("references") or {}
    if st == "none":
        out.append("<p>%s</p>" % f2("The repeat has no read-out yet."))
    else:
        out.append("<p>%s</p>" % f2({
            "interim": "The queue of the repeat is not complete: {aq_G2_runs_done} of {aq_G2_runs_total} runs are done (read {aq_G2_read}). Its values are interim, "
                       "and no word of it is valid.",
            "void": "The queue of the repeat is complete and holds a void run. No word of it is valid.",
            "noisy": "The queue of the repeat is complete, and it is noisy by its rule: its three reference runs span {aq_G2_ref_span} of their mean layer time. No "
                     "word of it is valid.",
            "done": "The queue of the repeat is complete: {aq_G2_runs_done} of {aq_G2_runs_total} runs (read {aq_G2_read}). No run is void. Its three reference runs "
                    "span {aq_G2_ref_span} of their mean layer time (limit 1.17 %), so it is not noisy by its rule. Load of the machine, sampled before each run: "
                    "{aq_G2_load_all} of all CPUs busy, {aq_G2_load_other} on the CPUs of the other half and {aq_G2_load_ours} on our half."}[st]))
        final = st == "done" and final_part(c)
        rows = []
        for q, name, unit, fmt in (("layer", "Layer time", "us", "%.2f"), ("rate", "Decode rate", "tokens/s", "%.3f"), ("kernel", "Kernel time for each key token", "ticks", "%.2f")):
            r = c.get(q) or {}
            if "mean" not in r:
                rows.append([name, G.NO_READOUT, "", "", "", ""])
                continue
            word = (G.esc(G.vword(r["word"])) if q != "kernel" and r.get("word") else ("not judged (no rule)" if q == "kernel" else "")) if final else "interim: not a verdict"
            rows.append([name, NOWRAP % ((fmt + " %s") % (r["mean_first"], unit)), NOWRAP % ((fmt + " %s") % (r["mean_second"], unit)), NOWRAP % G.f_ival(r), "%d" % r["n"], word])
        out.append(G.table(["Quantity (4 users)", "Score array at 512", "Score array at 2,304", "Difference (interval)", "Pairs", "Word of the rule"], rows, num_from=1))
        L = c.get("layer") or {}
        items = []
        if L.get("d"):
            items.append(f2("The %d pair differences of the layer time, in the order of the rounds: %s %%." % (len(L["d"]), ", ".join("%+.2f" % x for x in L["d"]))))
        sides = (g2.get("sides") or {}).get("layer") or {}
        old = (g2.get("sides_old") or {}).get("layer") or {}
        if sides.get("N") and sides.get("N2"):
            items.append(f2("The single runs (no rule). In the repeat the layer times of the runs with the score array at 512 have an sd of {aq_G2_sd_N} of their "
                            "mean, and those with the score array at 2,304 one of {aq_G2_sd_N2}." + ((" In the 6 pairs of the second queue: %.2f %% and %.2f %%." % (
                                old["N"]["sd_percent"], old["N2"]["sd_percent"])) if old.get("N") and old.get("N2") else "")))
        if (g2.get("all") or {}).get("layer"):
            items.append(f2("All {aq_G2_all_pairs} pairs of both queues together (no rule and no word, because the repeat was chosen after the first 6 pairs were "
                            "read): {aq_G2_all_layer}."))
        if (E.get("slow_state") or {}).get("aq7") == "done":
            items.append(f2("A later queue adds {slow_aq7_rounds} pairs of this comparison. They belong to the count of slow starts, and their mean has no "
                            "rule ([[SN:5|Slow starts with 4 users]])."))
        if items:
            out.append(li(items))
    if rule:
        out.append("<p><b>The design note on the repeat, word for word.</b> %s</p>" % f2(
            "The note names this comparison \"part G\", its first side \"setting N\" and its second side \"setting N2\". It names the second queue \"aq2\" and "
            "the queue of the repeat \"aq4\". \"Cell T\" is the load with 4 users, and \"cell H\" is the load of the reference runs. The \"section above\" in the "
            "note's text is the result section of the second queue in the note, which this page does not quote. \"The 96 runs\" are the runs of the switch build "
            "with 4 users in the first and the second queue. Sorted from the slowest run, the 6 runs of setting N2 have the ranks 1, 3, 7, 12, 70 and 89 among "
            "them. The note made this look after the read-out, outside the rule. It gives a chance of 0.19 % for 4 or more of the 6 runs among the 12 "
            "slowest. It says that this number is not corrected for the choice of the setting after the data were seen. The 96 runs hold 46 settings.") +
                   md_html(G, rule))
    return "".join(out)


def p14_html(G, E, f2, li, md):
    """Confirmation runs of the placement of the scan with the highest mean of the two passes (queues aq5 and aq6): reason, the rule in
    short, state and table of each stage, what the result says, and the rule of the design note word for word."""
    st, P14 = E.get("p14_state") or {}, E.get("p14") or {}
    rule = md_block(md, r"^### Confirmation runs of placement 14.*$")
    if st.get("T", "none") == "none" and not rule:
        return ""
    out = ["<h3>Confirmation runs of the placement with the highest mean of the two passes</h3>"]
    out.append("<p>%s</p>" % f2(
        "Placement {p14_no} ({p14_offsets}) is high in both passes of the scan with 4 users: {p14_scan_d} in the first pass and {p14_scan_d2} in the second, "
        "mean {p14_scan_m}. The rule of the two passes excludes a true difference of 1.17 % at or below {aq3_T_excl}. So this placement passes the rule by "
        "{p14_scan_gap}. The second-highest mean is {p14_scan_next} (placement {p14_scan_next_at}). Two single runs do not say whether placement {p14_no} is "
        "slower than the base placement by a small real amount, or whether two high runs met by chance. So I tested this one placement in 12 new pairs "
        "against the base placement (a fifth queue). I chose the placement after I had seen both passes. For that reason the words of this test come from "
        "the new pairs alone, and the word of the two passes stays as it is. I wrote the rule into the design note before the first run[[REF10]]."))
    out.append(li([
        f2("First word, as in every pair comparison of this test: no difference of the size that counts, a difference of the size that counts, or undecided "
           "(limits ±1.17 % for the layer time and ±0.85 % for the decode rate). Difference of a pair: placement {p14_no} minus the base placement, in "
           "percent of the base placement."),
        f2("Second word, for the layer time alone: \"a small difference is confirmed\" when the first word is not \"a difference\" and the whole interval "
           "lies above 0. \"not confirmed\" when the interval holds 0 or lies below 0."),
        f2("The same pairs with 16 users (a sixth queue) run only when the first word is \"a difference\" or the second word is \"a small difference is "
           "confirmed\". Neither queue has a repeat.")]))
    for cell, users in CELLS:
        j, s = P14.get(cell) or {}, st.get(cell, "none")
        c = j.get("part") or {}
        if cell == "X":
            ask = E.get("p14_stage2")
            if ask is None and s == "none":
                continue
            out.append("<p><b>The same pairs with 16 users.</b> %s</p>" % f2(
                ("The rule does not ask for them: " + {
                    "not confirmed": "the pairs with 4 users did not confirm a difference.",
                    "open": "the pairs with 4 users are undecided, and their interval holds 0."}.get(
                        p14_kind(E), "the queue with 4 users gave no valid word.") + " They did not run.") if ask is False and s == "none" else
                "The rule asks for them. They have no read-out yet." if s == "none" else
                "The rule asks for them: placement {p14_no} against the base placement in 12 pairs with 16 users."))
            if s == "none":
                continue
        elif s == "none":
            out.append("<p>%s</p>" % f2("The confirmation runs have no read-out yet."))
            continue
        out.append("<p>%s</p>" % f2({
            "interim": "The queue with %s is not complete: {p14_%s_runs_done} of {p14_%s_runs_total} runs are done (read {p14_%s_read}). Its values are "
                       "interim, and no word of it is valid.",
            "void": "The queue with %s is complete and holds a void run ({p14_%s_runs_done} of {p14_%s_runs_total} runs, read {p14_%s_read}). No word of "
                    "it is valid.",
            "noisy": "The queue with %s is complete ({p14_%s_runs_done} of {p14_%s_runs_total} runs, read {p14_%s_read}), and it is noisy by its rule: its "
                     "three reference runs span {p14_%s_ref_span} of their mean layer time. No word of it is valid.",
            "done": "The queue with %s is complete: {p14_%s_runs_done} of {p14_%s_runs_total} runs (read {p14_%s_read}). No run is void. Its three reference "
                    "runs span {p14_%s_ref_span} of their mean layer time (limit 1.17 %%), so it is not noisy by its rule. Load of the machine, sampled "
                    "before each run: {p14_%s_load_all} of all CPUs busy, {p14_%s_load_other} on the CPUs of the other half and {p14_%s_load_ours} on our "
                    "half."}[s] % ((users,) + (cell,) * {"interim": 3, "void": 3, "noisy": 4, "done": 7}[s])))
        final = s == "done" and final_part(c)
        rows = []
        for q, name, unit, fmt in (("layer", "Layer time", "us", "%.2f"), ("rate", "Decode rate", "tokens/s", "%.3f"), ("kernel", "Kernel time for each key token", "ticks", "%.2f")):
            r = c.get(q) or {}
            if "mean" not in r:
                rows.append([name, G.NO_READOUT, "", "", "", ""])
                continue
            word = (G.esc(G.vword(r["word"])) if q != "kernel" and r.get("word") else ("not judged (no rule)" if q == "kernel" else "")) if final else "interim: not a verdict"
            rows.append([name, NOWRAP % ((fmt + " %s") % (r["mean_first"], unit)), NOWRAP % ((fmt + " %s") % (r["mean_second"], unit)), NOWRAP % G.f_ival(r), "%d" % r["n"], word])
        out.append(G.table(["Quantity (%s)" % users, "Placement %s" % E.get("p14_no"), "Base placement", "Difference (interval)", "Pairs", "First word of the rule"],
                           rows, num_from=1))
        L = c.get("layer") or {}
        items = []
        if final:
            sec = j.get("second_word")
            items.append(f2("Second word of the rule for the layer time: " + (("\"%s\"." % sec) if sec else "none, because the first word is a difference of the size that counts.")))
        if L.get("d"):
            items.append(f2("The %d pair differences of the layer time, in the order of the rounds: %s %%." % (len(L["d"]), ", ".join("%+.2f" % x for x in L["d"]))))
        sides = (j.get("sides") or {}).get("layer") or {}
        if sides.get("P14") and sides.get("P0"):
            items.append(f2("The single runs (no rule). The layer times of the runs at placement {p14_no} have an sd of {p14_%s_sd_P14} of their mean, and "
                            "those at the base placement one of {p14_%s_sd_P0}." % (cell, cell)))
        if items:
            out.append(li(items))
    k, kx = p14_kind(E), p14_kind(E, "X")
    if k:
        says = {
            "not confirmed": "The two high scan runs of placement {p14_no} did not repeat. In the 12 new pairs the interval of the difference holds 0 and lies "
                             "inside ±1.17 %: {p14_T_layer}. So placement {p14_no}, the one placement near the limit of the two passes ({aq3_T_excl}), does not stand "
                             "near it in the new pairs.",
            "confirmed": "Placement {p14_no} is slower than the base placement by a small amount: {p14_T_layer}. The whole interval lies above 0 and inside "
                         "±1.17 %. So with AMX on, the layer time on the Intel CPU depends on the placement of the five work arrays, and at this placement "
                         "by less than the size that counts. The five arrays move together between the two placements, so the test does not name the "
                         "array.",
            "open": "The 12 new pairs do not decide whether placement {p14_no} differs from the base placement by the size that counts: the interval "
                    "{p14_T_layer} reaches beyond the limit of 1.17 %. " + (
                        "The whole interval lies above 0. So placement {p14_no} is slower than the base placement, and the pairs do not say whether by "
                        "the size that counts. " if (E.get("p14_second") or {}).get("T") == P14_CONFIRMED else "The interval holds 0 too. ") +
                    "The rule allows no repeat.",
            "differs": "Placement {p14_no} differs from the base placement by the size that counts: {p14_T_layer}. That is a place effect with AMX on, on the "
                       "Intel CPU. The five arrays move together between the two placements, so the test does not name the array."}[k]
        if kx:
            says += " " + {
                "not confirmed": "With 16 users the pairs do not confirm a difference: {p14_X_layer}.",
                "confirmed": "With 16 users the pairs confirm a small difference too: {p14_X_layer}.",
                "open": "With 16 users the pairs are undecided: {p14_X_layer}.",
                "differs": "With 16 users the pairs show a difference of the size that counts: {p14_X_layer}."}[kx]
        says += (" Limits: one machine and one CPU type. One placement of 40 was tested this way, and it was chosen after the scan data were seen.")
        out.append("<p><b>What the confirmation runs say.</b> %s</p>" % f2(says))
    if rule:
        out.append("<p><b>The design note on the confirmation runs, word for word.</b> %s</p>" % f2(
            "The note names the queue with 4 users \"aq5\" or \"stage 1\" and the queue with 16 users \"aq6\" or \"stage 2\". \"Cell T\" is the load with 4 "
            "users, \"cell X\" the load with 16 users, and \"cell H\" the load of the reference runs. \"d\", \"d2\" and \"m\" are the difference of a placement "
            "in the first pass, in the second pass, and their mean.") + md_html(G, rule))
    return "".join(out)


def slow_html(G, E, f2, li, md):
    """Part 2: the slow starts with 4 users in the 18 earlier pairs (read-outs without a rule), the rule of the count, the state and the
    counts of the two queues (aq5 and aq7), what the counts say, and the section of the design note word for word."""
    st, S, seen = E.get("slow_state") or {}, E.get("slow") or {}, E.get("slow_seen") or {}
    rule = md_block(md, r"^### Count of slow starts.*$")
    sr = seen.get("rule") or {}
    if not sr.get("gap") and all(st.get(q, "none") == "none" for q in ("aq5", "aq7")) and not rule:
        return ""
    out = ["<h3>Slow starts with 4 users, and a count of them by layout</h3>"]
    if sr.get("gap"):
        out.append("<p>%s</p>" % f2(
            "A start is one start of the engine with one run of the load, so each run of a pair is one start. A slow start is a run whose layer time lies "
            "above a limit: 1.006 times the median layer time of the runs of the base side of the same queue (0.6 % above that median). In the pairs of "
            "the nightly layout at two stack positions the base side is the nightly layout itself. This section starts from two earlier queues with such "
            "pairs: the second queue with {aq_G_T_pairs} pairs and the repeat with {aq_G2_pairs} pairs ([[SN:5|Result, pairs of runs]] gives both). The "
            "single runs of the repeat fall into two groups at the second stack position. Over the two queues, {slow_seen_n2} starts at the second stack "
            "position are slow, against {slow_seen_n} at the nightly layout itself. The text below calls these {slow_seen_runs} runs the "
            "{slow_seen_pairs} earlier pairs. The slow starts have a mean layer time of {slow_seen_slow_us}, and the {slow_seen_n2_other} other starts at "
            "the second stack position have {slow_seen_other_us}. That is {slow_seen_gap} more. The decode rate of the slow starts is "
            "{slow_seen_rate_gap} lower. These are read-outs without a rule: I looked for the two groups after I had seen the single runs, and I chose "
            "the factor 1.006 on these runs[[REF10]]."))
        items = []
        if (seen.get("T") or {}).get("n2_n") and seen.get("X"):
            items.append(f2("A second read-out without a rule, on all {slow_seen_T_n} runs with 4 users of the second test before the confirmation queue "
                            "(the first queue, the sampled runs, the second queue, the second pass of the scan and the repeat): {slow_seen_T_high} lie "
                            "more than 0.7 % above their median ({slow_seen_T_median}). These are {slow_seen_T_n2} runs at the second stack position and "
                            "{slow_seen_T_other} other runs. With 16 users: {slow_seen_X_high} of the {slow_seen_X_n} runs of the same queues lie that "
                            "far above their median. This look has another limit than the count: 0.7 % above the median of all these runs, where the "
                            "count takes 0.6 % above the median of the base side of one queue."))
        items.append(f2("A third read-out without a rule. As a mean over all key tokens, the time inside the attention kernel does not separate the two "
                        "groups: {slow_seen_kernel_slow} for each key token in the slow starts against {slow_seen_kernel_other} in the others. An "
                        "attention job is the attention of one layer in one decode step (one pass of the model in which every user gets one token). "
                        "Worker 0 is one thread of the worker pool of the engine. The layer time is the period on worker 0 from the start of the "
                        "attention job of one layer to the start of the job of the next layer. So it holds more than the attention jobs."))
        # The two counters of the design note, with its values (read from the quoted section, so that the page and the note cannot differ).
        note = " ".join((rule or "").split())
        pend = re.search(r"Kernel time for each pending key token \(a key token of a page that the layer still waits for, ([\d.]+) % of all key tokens\): "
                         r"([\d.,]+) ticks against ([\d.,]+) ticks \(([+-][\d.]+) %\)", note)
        join = re.search(r"Join wait while software pages are missing \(tron counter join_wait_sw_missing_cycles\): ([\d.,]+) ticks for each layer period "
                         r"against ([\d.,]+) ticks \(([+-][\d.]+) %\)", note)
        if pend and join:
            items.append(f2(("The design note lists two counters of tron that are higher in the {slow_seen_n2_slow} slow starts than in the "
                             "{slow_seen_n2_other} other starts at the second stack position. The first is the kernel time for each key token of the kv "
                             "blocks that the layer still waits for: %s against %s ticks (%s %%). These kv blocks hold %s %% of all key tokens, so the "
                             "mean over all key tokens does not show the difference. The second is a part of the join wait. The join wait is the time that a "
                             "worker waits in the join of its job without progress. In the join a worker waits for the results of the other workers. "
                             "The counter holds the part of this wait that began while results of other workers were missing: %s against %s ticks for "
                             "each layer period (%s %%). The design note calls it the join wait while software pages are missing. I picked the two "
                             "counters after I had compared all counters of these runs. So they describe a slow start, and they do not name its "
                             "cause.") % (pend.group(2), pend.group(3), pend.group(4), pend.group(1), join.group(1), join.group(2), join.group(3))))
        else:
            if rule:
                G.warn("Slow starts: the two counter lines of the design note were not found. The page gives the two counters without their values.")
            items.append(f2("The design note lists two counters of tron that are higher in the slow starts: the kernel time on the kv blocks that the "
                            "layer still waits for, and a part of the wait of a worker for the results of the other workers. I picked them after I had compared "
                            "all counters. So they describe a slow start, and they do not name its cause."))
        out.append(li(items))
    out.append("<p><b>The question and the rule.</b> %s</p>" % f2(
        "Does the layout change how often a start is slow? The rules of the means do not answer that: a layout with 4 slow starts in 10 has a mean "
        "difference of about 0.45 % (est.), below the size that counts. " + (
            "The {slow_seen_pairs} earlier pairs raised the question, so they cannot answer it. " if sr else "") +
        "I wrote a rule of the count into the design note at 01:54 UTC. The new queue of the rule had not started. The confirmation queue was running, "
        "and no run of it had been read."))
    out.append(li([
        f2("Limit of a queue: the median layer time of the runs of its base side, times 1.006. The base side is the base placement in the confirmation "
           "queue and the nightly layout in the new queue. The other side is the test side: placement {p14_no} in the confirmation queue and the nightly "
           "layout at the second stack position in the new queue. A slow start: a run of either side above the limit."),
        f2("Test: Fisher's exact test with one side on the counts of slow starts of the two sides. \"One side\" means one direction: the test asks only "
           "whether the test side has more slow starts than the base side. Its result p is the chance that the test side gets its counted number of slow "
           "starts or more, when the slow starts of both sides fall by chance on the runs of both sides. The word is \"more slow starts at the test "
           "side\" when p is at or below 0.05, and \"not shown\" in every other case."),
        f2("Two queues. The confirmation queue: placement {p14_no} against the base placement, 12 starts each. The count is a second rule on its runs. A "
           "new queue (the seventh): 20 starts of the nightly layout at the second stack position and 20 of the nightly layout. Its pairs get no word for "
           "their mean. Neither queue has a repeat.")]))
    names = {"aq5": ("placement %s" % E.get("p14_no"), "the base placement"), "aq7": ("the nightly layout at the second stack position", "the nightly layout")}
    kinds = {"aq5": "placements", "aq7": "layouts"}
    look = None
    for q, title in (("aq5", "Placement %s against the base placement (the confirmation queue)" % E.get("p14_no")),
                     ("aq7", "The nightly layout at the second stack position against the nightly layout (the new queue)")):
        s, j = st.get(q, "none"), S.get(q) or {}
        n, c = j.get("count") or {}, j.get("part") or {}
        if s == "none":
            out.append("<p><b>%s.</b> No read-out yet.</p>" % G.esc(title))
            continue
        out.append("<p><b>%s.</b> %s</p>" % (G.esc(title), f2({
            "interim": "The queue is not complete: {slow_%s_runs_done} of {slow_%s_runs_total} runs are done (read {slow_%s_read}). Its values are "
                       "interim, and no word of it is valid.",
            "void": "The queue is complete and holds a void run ({slow_%s_runs_done} of {slow_%s_runs_total} runs, read {slow_%s_read}). No word of it is "
                    "valid.",
            "noisy": "The queue is complete ({slow_%s_runs_done} of {slow_%s_runs_total} runs, read {slow_%s_read}), and it is noisy by its rule: its "
                     "three reference runs span {slow_%s_ref_span} of their mean layer time. No word of it is valid.",
            "done": "The queue is complete: {slow_%s_runs_done} of {slow_%s_runs_total} runs (read {slow_%s_read}). No run is void. Its three reference "
                    "runs span {slow_%s_ref_span} of their mean layer time (limit 1.17 %%), so it is not noisy by its rule. Load of the machine, sampled "
                    "before each run: {slow_%s_load_all} of all CPUs busy, {slow_%s_load_other} on the CPUs of the other half and {slow_%s_load_ours} on "
                    "our half."}[s] % ((q,) * {"interim": 3, "void": 3, "noisy": 4, "done": 7}[s]))))
        L = c.get("layer") or {}
        if n and L.get("first") and L.get("second"):
            lim = n["limit"]
            mark = lambda vals: ", ".join(("<b>%.2f</b>" if x > lim else "%.2f") % x for x in vals)
            rows = [[G.esc(names[q][0][0].upper() + names[q][0][1:]), "%d" % n["test"]["n"], "%d" % n["test"]["slow"], mark(L["first"])],
                    [G.esc(names[q][1][0].upper() + names[q][1][1:]), "%d" % n["base"]["n"], "%d" % n["base"]["slow"], mark(L["second"])]]
            out.append(G.table(["Side", "Starts", "Slow starts", "Layer time of each start in the order of the rounds, us (slow starts in bold)"], rows, num_from=1))
            valid = s == "done" and slow_kind(E, q)
            # The limit line names the base side and the one direction of the test, so that p can be read without the quoted note.
            items = [f2(("Limit: {slow_%s_limit} (median of the base side, %s: {slow_%s_median}). Fisher's exact test with one side: {slow_%s_p}. The test "
                         "asks only whether %s has more slow starts. " % (q, names[q][1], q, q, names[q][0])) + (
                ("Word of the rule: \"more slow starts at the test side\"." if slow_kind(E, q) == "more" else
                 "Word of the rule: \"not shown\". The word does not say that the two %s are equal, and the rule has no test for more slow starts at %s." % (
                     kinds[q], names[q][1])) if valid else "No valid word."))]
            near = [(sd, k + 1, x) for sd, vals in (("test", L["first"]), ("base", L["second"])) for k, x in enumerate(vals) if abs(x - lim) <= 0.10]
            if near:
                # a start close to the limit: the counts and the word with that start on the other side of the limit
                a2 = n["test"]["slow"] + sum((-1 if x > lim else 1) for sd, _, x in near if sd == "test")
                b2 = n["base"]["slow"] + sum((-1 if x > lim else 1) for sd, _, x in near if sd == "base")
                p2 = fisher_one_sided(a2, n["test"]["n"], b2, n["base"]["n"])
                same = bool(valid) and ((slow_kind(E, q) == "more") == (p2 <= 0.05))
                items.append(f2("%d %s within 0.10 us of the limit (%s). With %s on the other side of the limit the counts would be %d of %d against %d of %d "
                                "(%s), and the word would be %s." % (
                                    len(near), "start lies" if len(near) == 1 else "starts lie",
                                    ", ".join("%s, round %d: %.2f us" % (names[q][0] if sd == "test" else names[q][1], k, x) for sd, k, x in near),
                                    "it" if len(near) == 1 else "them", a2, n["test"]["n"], b2, n["base"]["n"],
                                    ("p = %.4f" % p2) if p2 >= 0.0001 else "p below 0.0001",
                                    "the same" if same else "\"%s\"" % ("more slow starts at the test side" if p2 <= 0.05 else "not shown"))))
            g = (j.get("groups") or {}).get("P14" if q == "aq5" else "N2") or {}
            if g.get("slow") and g.get("other"):
                items.append(f2(("The two groups of the test side (no rule): the slow starts have a mean layer time of {slow_%s_slow_us} against "
                                 "{slow_%s_other_us} in its other starts ({slow_%s_gap} more), a decode rate that is {slow_%s_rate_gap} lower, and a kernel "
                                 "time of {slow_%s_kernel_slow} against {slow_%s_kernel_other} for each key token.") % ((q,) * 6)))
            if q == "aq7" and "mean" in L:
                items.append(f2("Mean of the pair differences of the layer time, second stack position minus nightly layout, in percent of the nightly "
                                "layout (no rule and no word): {slow_aq7_mean}. The interval is the mean plus and minus {slow_aq7_factor} times the sd of "
                                "the {slow_aq7_rounds} pair differences."))
            if q == "aq7" and s == "done":
                # A look outside the rule: the starts of one side that lie above the highest start of the other side.
                tmax, bmax = max(L["first"]), max(L["second"])
                up_b, up_t = sorted((x for x in L["second"] if x > tmax), reverse=True), sorted((x for x in L["first"] if x > bmax), reverse=True)
                if max(len(up_b), len(up_t)) >= 3:
                    base_up = len(up_b) >= len(up_t)
                    up, top = (up_b, tmax) if base_up else (up_t, bmax)
                    n_side, n_all = (n["base"]["n"] if base_up else n["test"]["n"]), n["base"]["n"] + n["test"]["n"]
                    # the chance that the len(up) highest of all starts stand at one given side, as the design note computes it (count of all ways)
                    look = {"base_up": base_up, "k": len(up), "n_all": n_all, "chance": math.comb(n_side, len(up)) / math.comb(n_all, len(up))}
                    items.append(f2("A look outside the rule, made after the runs were read: %d of the %d starts of %s lie above the highest start of %s "
                                    "(%.2f us). Their layer times: %s us. %s" % (
                                        len(up), n_side, names[q][1] if base_up else names[q][0],
                                        names[q][0] if base_up else names[q][1], top, ", ".join("%.2f" % x for x in up),
                                        "So the new runs give no sign that the second stack position is the slower layout. In the {slow_seen_pairs} "
                                        "earlier pairs the slow starts stood at the second stack position." if base_up else
                                        "In the {slow_seen_pairs} earlier pairs the slow starts stood at the second stack position too. The rule of the "
                                        "count does not use this look.")))
                # The three queues with pairs of the two nightly layouts, in one direction and with one base: nightly layout minus second stack
                # position, in percent of the second stack position (the direction and the base of the rules of the second queue and of the repeat).
                g2_, qs = E.get("g2") or {}, []
                for name_, c_, ruled_ in (("the second queue", g2_.get("old") or {}, True), ("the repeat", g2_.get("part_g2") or {}, True),
                                          ("the new queue", c, False)):
                    L_ = c_.get("layer") or {}
                    f_, s_ = L_.get("first") or [], L_.get("second") or []
                    side2 = [(x.get("S") == 2304) for x in (c_.get("placement_first") or {}, c_.get("placement_second") or {})]
                    if f_ and len(f_) == len(s_) and c_.get("complete") and sorted(side2) == [False, True]:
                        n_, n2_ = (s_, f_) if side2[0] else (f_, s_)
                        word_ = ("%s by its rule" % WORD.get(L_.get("word"), L_.get("word") or "no word")) if ruled_ else "no rule"
                        qs.append((name_, word_, [100.0 * (a_ / b_ - 1.0) for a_, b_ in zip(n_, n2_)]))
                if len(qs) == 3:
                    alld = [d_ for _, _, ds in qs for d_ in ds]
                    neg = [name_ for name_, _, ds in qs if statistics.fmean(ds) < 0]
                    pos = [name_ for name_, _, ds in qs if statistics.fmean(ds) > 0]
                    signs = ("The mean lies below 0 in %s, and above 0 in %s. So the three queues do not show one slower layout." % (
                        " and in ".join(neg), " and in ".join(pos))) if neg and pos else "The mean has one sign in all three queues."
                    items.append(f2("The three queues with pairs of the two layouts, side by side. This comparison has no rule. Mean of the pair "
                                    "differences of the layer time, nightly layout minus second stack position, in percent of the second stack position: "
                                    "%s. The rules of the second queue and of the repeat have this direction and this base. The read-out of the new queue "
                                    "has the other direction and the other base. So it gives {slow_aq7_mean_only} for the same {slow_aq7_rounds} pairs. "
                                    "All %d pairs together: %+.3f %% (sd %.3f %%). %s Each later queue was chosen after the earlier one was read." % (
                                        ", ".join("%+.3f %% in %s (%d pairs, %s)" % (statistics.fmean(ds), name_, len(ds), word_) for name_, word_, ds in qs),
                                        len(alld), statistics.fmean(alld), statistics.stdev(alld), signs)))
            out.append(li(items))
    k7, k5 = slow_kind(E, "aq7"), slow_kind(E, "aq5")
    says = []
    if k7 == "more":
        says.append("The layout changes how often a start with 4 users is slow: the nightly layout at the second stack position has {slow_aq7_test} slow "
                    "starts in the pairs of the new queue, against {slow_aq7_base} at the nightly layout. That is a place effect with AMX on, on the Intel "
                    "CPU. Its mean size stays below the size that counts. The three stack arrays move together between the two layouts, so the count "
                    "does not name the array.")
    elif k7 == "not shown":
        says.append("The {slow_aq7_rounds} pairs of the new queue do not show more slow starts at the second stack position: {slow_aq7_test} against "
                    "{slow_aq7_base}. The counts of the {slow_seen_pairs} earlier pairs ({slow_seen_n2} against {slow_seen_n}) stay an observation that "
                    "the new queue did not repeat.")
    if k5 == "more":
        says.append("Placement {p14_no} has more slow starts than the base placement in the {slow_aq5_rounds} pairs of the confirmation queue: "
                    "{slow_aq5_test} against {slow_aq5_base}.")
    elif k5 == "not shown":
        says.append("The {slow_aq5_rounds} pairs of the confirmation queue do not show more slow starts at placement {p14_no} than at the base placement: "
                    "{slow_aq5_test} against {slow_aq5_base}.")
    if says:
        if k7 == "not shown" and look and look["base_up"]:
            ch = "%.4f" % look["chance"]
            if ch not in " ".join((md or "").split()):
                G.warn("Slow starts: the page computes a chance of %s for the highest starts of the new queue, and the design note does not hold that value." % ch)
            says.append(("Not explained: in the {slow_seen_pairs} earlier pairs the higher layer times stand at the second stack position, and in the new "
                         "queue they stand at the nightly layout. Chance can give that. Both looks were made after the data were seen. The design note "
                         "gives a chance of {slow_seen_p} for the earlier counts ({slow_seen_n2} against {slow_seen_n}) and of %s for the new queue (the "
                         "%d highest of its %d starts all at one given layout), and neither value is corrected for such a look[[REF10]]. A property that "
                         "differs between the queues, and that acts on the runs of one layout more than on the runs of the other, can give it too. These "
                         "runs do not tell chance and such a property apart. The measurement that would tell them apart: the same pairs again in two or "
                         "more new queues, with the side of the higher layer times read for each queue. By the rule of the count no further queue of "
                         "this test follows. That measurement would be a new test with its own rule.") % (ch, look["k"], look["n_all"]))
        says.append("The cause of a slow start is not known. Limits: one machine and one CPU type, 4 users only. The limit of 1.006 was chosen on the "
                    "{slow_seen_pairs} earlier pairs. The count of the confirmation queue is a second rule on runs that have a rule of the mean.")
        out.append("<p><b>What the counts say.</b> %s</p>" % f2(" ".join(says)))
    if rule:
        out.append("<p><b>The design note on the count of slow starts, word for word.</b> %s</p>" % f2(
            "The note names the nightly layout \"setting N\" and the nightly layout at the second stack position \"setting N2\". \"aq5\" is the confirmation "
            "queue and \"aq7\" the new queue. \"Cell T\" is the load with 4 users. A \"page\" is a kv block. A \"ready key token\" is a key token of a kv "
            "block that is complete, and a \"pending key token\" is one of a kv block that the layer still waits for.") + md_html(G, rule))
    return "".join(out)


def second_pass_html(G, E, f2, li):
    """Part 2: what one pass of the scan excludes, and the second pass of the scan (queue aq3)."""
    aq = E.get("aq") or {}
    st, a3 = E.get("scan_state") or {}, E.get("aq3") or {}
    B, B2, SP2 = aq.get("part_b") or {}, aq.get("part_b2") or {}, aq.get("second_pass") or {}
    out = ["<h3>Result, what the scan excludes, and its second pass</h3>"]
    mg = {c: (T_LAYER - m_["excluded95_below_percent"]) for c, m_ in ((c, ((B.get(c) or {}).get("measures") or {}).get("layer_us") or {}) for c, _ in CELLS)
          if m_.get("excluded95_below_percent") is not None}
    items = [f2("One run of a placement carries the noise of that run and of the mean of the base runs. The margin for this noise is 1.895 times the sd of "
                "the base runs times 1.06 (est., with the two factors of the reach of the scan above)" + (
                    ": %.2f %% with 4 users and %.2f %% with 16" % (mg["T"], mg["X"]) if len(mg) == 2 else "") +
                ". A placement that truly differs by 1.17 % shows a single difference whose size lies above 1.17 % minus this margin in 95 % of the cases. So "
                "one pass of the scan excludes a true difference of 1.17 % at the 40 placements of a user count only when the largest single difference of "
                "that user count lies at or below 1.17 % minus the margin. This read-out has no rule: the limit of 1.17 % and the word of the scan are "
                "unchanged[[REF10]].")]
    for cell, users in CELLS:
        m = ((B.get(cell) or {}).get("measures") or {}).get("layer_us") or {}
        if m.get("scan_alone_excludes") is None:
            continue
        ab = sorted(int(x) for x in (m.get("above_excluded95") or []))
        dd = {int(k): x for k, x in (m.get("d") or {}).items()}
        n_slow, n_fast = sum(1 for p_ in ab if dd.get(p_, 0.0) > 0), sum(1 for p_ in ab if dd.get(p_, 0.0) < 0)
        which = (" (%s %s: %d slower than the base placement, %d faster)" % (
            "placement" if len(ab) == 1 else "placements", ", ".join(map(str, ab[:-1])) + (" and " if len(ab) > 1 else "") + str(ab[-1]), n_slow, n_fast)) if ab else ""
        items.append(f2("%s: 1.17 %% minus the margin is {aq_B_%s_excl}, the largest single difference is {aq_B_%s_absmax}, and the size of the difference "
                        "lies above {aq_B_%s_excl} at {aq_B_%s_above_n} of the {aq_B_%s_n} placements%s. %s%s." % (
                            users[0].upper() + users[1:], cell, cell, cell, cell, cell, which,
                            "So one pass excludes a true difference of 1.17 % against the base placement at each of the placements of the scan, with a risk "
                            "of 5 % for each one. It says nothing about a placement outside the scan" if m["scan_alone_excludes"] else
                            "So one pass does not exclude a true difference of 1.17 % at " + ("this placement" if len(ab) == 1 else "these %d placements" % len(ab)),
                            "" if st.get(cell) else " (interim: the scan has no verdict yet)")))
    need = [users for cell, users in CELLS if st.get(cell) in ("open", "two", "two-not")]
    if need:
        items.append(f2("Rule for a second pass, fixed at 21:18 UTC before the final read-out of the first queue: a user count gets a second pass of the scan "
                        "when one pass does not exclude a true difference of 1.17 % for it. I fixed it after I had seen interim values of the scan, which the design "
                        "note lists. The second pass repeats the 40 placements once, in another random order, with 8 base runs of its own. The mean of the "
                        "two differences of a placement has a smaller margin than one difference."))
    out.append(li(items))
    if not a3.get("cells"):
        if need:
            out.append("<p>%s</p>" % f2("The second pass for %s has no runs yet." % " and ".join(need)))
        return "".join(out)
    state = ("The third queue holds the second pass: {aq3_runs_done} of {aq3_runs_total} runs are complete. " +
             ("A reference run of it is void, so the second pass has no verdict." if a3.get("ref_void") else
              "Its reference runs are not complete, so every value of it is interim." if not a3.get("ref_complete") else
              "Its reference runs span {aq3_ref_span} of their mean layer time: the queue is noisy by its rule, and the second pass has no verdict." if a3.get("noisy") else
              "Its reference runs span {aq3_ref_span} of their mean layer time (limit 1.17 %), so it is not noisy by its rule."))
    out.append("<p>%s</p>" % f2(state))
    ch = chart_two_passes(G, E)
    if ch:
        fin = [c for c, _ in CELLS if (E.get("b2_words") or {}).get(c) is not None]
        clean = bool(fin) and all(st.get(c) == "two" and not (E.get("b2_words") or {}).get(c) for c in fin)
        take = ("Interim values: the second pass is not complete or has no verdict." if not fin else
                ("The dots form no line along the diagonal, and no placement lies outside the orange lines: the two passes show no shared pattern of the "
                 "placements." + (" One placement is high in both passes: placement {p14_no} ({p14_scan_d} and {p14_scan_d2}). [[SNC:5|Confirmation runs]] "
                                  "tests it in new pairs." if E.get("p14_no") is not None else "")) if clean else
                "One placement or more lies outside the orange lines or outside the shaded square: the table below names it.")
        out.append(G.figure(ch, f2(take), f2(
            "Figure 56. One dot for each placement of the scan. x: its layer time against the mean of the base runs in the first pass. y: the same in the second "
            "pass. A placement that is slow by its place lies near the dashed diagonal, away from the centre. Noise of single runs gives a round cloud around "
            "the centre[[REF10]].")))
    rows = []
    for cell, users in CELLS:
        if cell not in B2:
            continue
        r, c2 = SP2.get(cell) or {}, B2.get(cell) or {}
        final = bool(r.get("word")) and not r.get("no_verdict") and final_part(c2)
        word = (G.esc(r["word"]) if final else "interim or without a verdict: %s" % G.esc(str(r.get("no_verdict") or "not complete"))) if r.get("word") else G.NO_READOUT
        rows.append([NOWRAP % users, f2("{aq_B_%s_rng}" % cell), f2("{aq3_%s_rng}" % cell), f2("{aq_B_%s_base_sd}, {aq3_%s_base_sd}" % (cell, cell)),
                     f2("{aq3_%s_mrng}" % cell), f2("{aq3_%s_excl}" % cell), word, f2("{aq3_%s_r} ({aq3_r_limit})" % cell), f2("{aq3_%s_shift}" % cell)])
    out.append(G.table(["Users", "Pass 1, lowest and highest difference", "Pass 2, lowest and highest difference", "sd of the base runs, pass 1 and 2",
                        "Mean of both passes, lowest and highest", "A true 1.17 % is excluded at or below", "Word of the two passes",
                        "Correlation of the two passes (5 % limit)", "Mean of pass 2 minus mean of pass 1"], rows, num_from=1))
    singles = []
    for cell, users in CELLS:
        c2 = (E.get("b2_words") or {}).get(cell)
        if c2 is None:
            continue
        singles.append(f2(("%s, single runs of the second pass alone (the rule of the scan on its own base runs): " % (users[0].upper() + users[1:])) + (
            ("at or above ±1.17 %%: {aq3_%s_cand_text}. The pair runs of the second queue did not test %s: they ran before the second pass." % (
                cell, "this placement" if len(c2) == 1 else "these placements")) if c2 else
            "no run reaches ±1.17 %% (largest distance from the base {aq3_%s_absmax})." % cell)))
    out.append(li(singles + [
        f2("Reading of the table. The mean of the two differences of a placement is judged against 1.17 % minus the margin of such a mean: 1.761 times the "
           "pooled sd of the base runs of both passes times 0.75. The factor 1.761 is the same 95 % factor when the sd comes from the 16 base runs of both "
           "passes (t(0.95; 14) in the design note). The factor 0.75 is 1.06 divided by the square root of 2: a mean of two differences has less noise than "
           "one difference. The word says whether every placement lies at or below it."),
        f2("The correlation asks whether a placement that was slow in the first pass is slow in the second pass too. A placement effect that repeats gives "
           "a positive value. A value below the limit does not prove that no effect exists."),
        f2("The last column holds the effect of the place of the base runs in the queue, together with the noise of the two base means. A base run can be "
           "the first run after a run of another kind (the other user count, or a reference run). " + " ".join(
               "With %s that holds for {aq_B_%s_fa_base} base runs of the first pass and for {aq3_%s_fa_base} of the second." % (users, cell, cell)
               for cell, users in CELLS if cell in B2) + (
               " The mean of the two passes of a placement holds 7/16 of this effect of the first pass. The design note bounds that share to about 0.14 % "
               "with 4 users (est.). Placement {p14_no} passes the rule of the two passes by less than that. [[SNC:5|Confirmation runs]] tests it in new "
               "pairs." if E.get("p14_no") is not None and "T" in B2 else "")),
    ]))
    return "".join(out)


def positions_html(G, E, f2):
    """The four sampled runs before the second queue: where the arrays stand in the builds without switches."""
    pos = E.get("positions") or {}
    out = ["<h3>Result, sampled runs: the places of the arrays in the builds without switches</h3>"]
    P = lambda t: "<p>%s</p>" % f2(t)
    if not pos or not any("offsets" in e for e in pos.values()):
        out.append(P("The four sampled runs have no read-out yet. They run before the second queue."))
        return "".join(out)
    out.append(P("Each run is the server under the register sampler, with AMX on and prompt 2048. The four runs ran before the second queue. No time value of these "
                 "runs enters a comparison. A field of the table shows the offset and, in brackets, the number of threads that showed it. A run gives a result only when it is complete, "
                 "when it is not void, and when its samples show each of the five arrays."))

    def cellf(e, a):
        # A thread with two offsets counts twice in "offsets". The threads that show an array are in "shown".
        c = (e.get("offsets") or {}).get(a) or {}
        if not c:
            return "no sample"
        multi = (e.get("multi") or {}).get(a, 0)
        note = "; threads with more than one offset: %d" % multi if multi else ""
        if len(c) <= 3:
            return ", ".join("%s (%d)" % (G.f_int(int(o)), n) for o, n in sorted((int(o), n) for o, n in c.items())) + note
        return "%d offsets in %d threads" % (len(c), (e.get("shown") or {}).get(a, sum(c.values()))) + note

    rws, facts, lost = [], {}, []
    for run, e in sorted(pos.items(), key=lambda kv: (kv[1].get("arm") != "y", kv[1].get("cell") != "T")):
        users_plain = "4 users" if e.get("cell") == "T" else "16 users"
        users = NOWRAP % users_plain
        build = "Nightly build" if e.get("arm") == "y" else "Probe build"
        if "offsets" not in e:
            rws.append([build, users, G.NO_READOUT] + [""] * 8)
            lost.append("%s with %s (no read-out)" % (build.lower(), users_plain))
            continue
        usable = e.get("usable", e.get("complete") and not e.get("problems"))
        if usable:
            word = "result"
            facts[(e.get("arm"), e.get("cell"))] = {a: sorted(int(x) for x in (e["offsets"].get(a) or {})) for a in "QTSPO"}
        elif e.get("problems"):
            word = "void, no result: %s" % G.esc("; ".join(e["problems"]))
            lost.append("%s with %s (void)" % (build.lower(), users_plain))
        else:
            word = "no result: no sample of %s" % ", ".join(e.get("no_sample") or ["an array"])
            lost.append("%s with %s (no sample of %s)" % (build.lower(), users_plain, ", ".join(e.get("no_sample") or ["an array"])))
        rws.append([build, users, "%s and %s" % (G.f_int(e["qk_lines"]), G.f_int(e["pv_lines"])), G.f_int(e["threads"])] +
                   [cellf(e, a) for a in ("T", "S", "P", "O", "Q", "thread pointer")] + [word])
    out.append(G.table(["Build", "Users", "Samples in the first and the second kernel", "Threads", "T", "S", "P", "O", "Q", "Thread pointer", "Use"], rws, num_from=2))
    pn, pd = E.get("placement_n") or {}, E.get("placement_d") or {}
    notes = []
    for arm, name, want, wname in (("y", "The nightly build", pn, "the setting of the second queue for the nightly places"),
                                   ("Y", "The probe build", pd, "the setting of the control of the patch")):
        for cell, users in CELLS:
            f = facts.get((arm, cell))
            if not f or not want:
                continue
            same = all(f[a] == [want[a]] for a in "TSPO")
            diff = [a for a in "TSPO" if f[a] != [want[a]]]
            notes.append(f2("%s with %s: T, S, P and O %s %s%s. Q shows %d %s." % (
                name, users, "stand at the places of" if same else "do NOT all stand at the places of", wname,
                "" if same else " (other: %s)" % ", ".join(diff), len(f["Q"]), "offset" if len(f["Q"]) == 1 else "different offsets")))
    if lost:
        notes.append(f2("No result: %s. The places of these runs enter no sentence of this page." % "; ".join(lost)))
    pc = E.get("positions_check") or {}
    if pc.get("confirmed"):
        notes.append(f2("The read-out compared the places of T, S, P and O of all four runs with the two settings of the second queue. They are equal. So for "
                        "these four arrays the settings \"places of the nightly build\" and \"places of the probe build\" stand at places that one sampled run "
                        "for each build and user count showed (4 and 16 users, prompt 2048). Q is not covered: both builds show Q at many offsets, and "
                        "the switch build puts Q at one place for all workers."))
    elif pc.get("differs"):
        notes.append(f2("The read-out found other places than the settings of the run-list tool in %d of the runs with a result." % len(pc["differs"])))
    out.append("<ul>%s</ul>" % "".join("<li>%s</li>" % x for x in notes))
    return "".join(out)


def chart_rate_note(G, E, f2):
    """The decode rate of the pair comparisons as a chart with its own band."""
    aq = E.get("aq") or {}
    if not any("mean" in (((aq.get(p) or {}).get(c) or {}).get("rate") or {}) for p in ("part_a", "part_c", "part_d", "part_e", "part_f", "part_g") for c, _ in CELLS):
        return ""
    v = verdicts(E)
    rates = pair_words(v, "rate") if v else []
    take = ("Decode rate of the pair comparisons." if not v else
            ("Every interval of the decode rate lies inside its band." if all(w == "same" for w in rates) else
             "%d of %d intervals of the decode rate reach past the band: undecided by the rule." % (sum(1 for w in rates if w != "same"), len(rates))))
    return G.figure(chart_pairs(G, E, "rate", T_RATE, -2.0, 2.0, 0.5, "decode rate, first side minus second side, percent of the second side"), f2(take), f2(
        "Figure 55. Mean and interval of the pair differences of the decode rate. Band: ±0.85 %[[REF10]]."))


def wq_table(G, E, f2):
    """Decode rate against the CPU of the engine thread work_queue, over all runs of build YA of a cell."""
    runs = (E.get("aq") or {}).get("runs") or {}
    rws = []
    for cell, users in CELLS:
        by = {}
        for name, r in runs.items():
            if name.startswith(cell + E.get("arm", "__YB__")) and r.get("tps") and r.get("wq_cpu") is not None:
                by.setdefault(r["wq_cpu"], []).append(r)
        for cpu in sorted(by, key=lambda c: str(c)):
            v = by[cpu]
            rws.append([users, str(cpu), "%d" % len(v), "%.3f tokens/s" % statistics.fmean(x["tps"] for x in v),
                        "%.3f to %.3f" % (min(x["tps"] for x in v), max(x["tps"] for x in v)), "%.2f us" % statistics.fmean(x["layer_us"] for x in v)])
    if not rws:
        return ""
    return ("<p>%s</p>" % f2("The decode rate of all runs of the switch build, grouped by the CPU on which the server thread work_queue ran last. The queue of the items 1 and 3 "
                             "found that the decode rate follows this CPU (section 3.1). The layer time is beside it.") +
            G.table(["Users", "CPU of work_queue", "Runs", "Mean decode rate", "Lowest and highest", "Mean layer time"], rws, num_from=1))

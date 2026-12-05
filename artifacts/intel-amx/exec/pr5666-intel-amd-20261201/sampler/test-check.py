#!/usr/bin/env python3
"""test-check.py: the checks of run-tests.sh. Each check prints one line and exits with 0 (pass) or 1 (fail).

Words: spsample = the tool under test. toy = the test program; it prints the stack pointer (rsp), the address of
its local array, the thread pointer (fs_base) and the value that it keeps in the register r15 (mark) of every
thread that runs the function kernel_fn. Reading = the registers of one thread at one sample. Inside = the
instruction address (rip) of a reading lies in kernel_fn.

Usage: test-check.py CHECK ARGS...      (the checks and their arguments: see the functions check_* below)
"""
import collections
import ctypes
import json
import os
import pty
import re
import select
import signal
import statistics
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 4096
LOOP_CONSTANTS = {6364136223846793005, 1442695040888963407}     # the multiplier and the increment of the toy loop


class Fail(Exception):
    pass


def need(cond, text):
    if not cond:
        raise Fail(text)


def parse_toy(path):
    """The lines that the toy wrote: its processes, its threads and its result lines."""
    toys, threads, results = [], {}, {}
    for line in open(path, errors="replace"):
        f = dict(kv.split("=", 1) for kv in line.split()[1:] if "=" in kv)
        if line.startswith("toy pid="):
            toys.append({"pid": int(f["pid"]), "kernel_fn": int(f["kernel_fn"], 16), "base": int(f["base"], 16)})
        elif line.startswith("thread pid="):
            threads[int(f["tid"])] = {"pid": int(f["pid"]), "late": int(f["late"]), "rsp": int(f["rsp"], 16),
                                      "array": int(f["array"], 16), "fs_base": int(f["fs_base"], 16),
                                      "mark": int(f["mark"], 16), "image": len(toys) - 1}
        elif line.startswith("result pid="):
            results[int(f["pid"])] = {k: int(v) for k, v in f.items()}
    return toys, threads, results


HEADER = ["sample", "t_ns", "pid", "tid", "comm", "rip", "rsp", "fs_base", "wait_ns", "held_ns", "rax", "rbx", "rcx",
          "rdx", "rsi", "rdi", "rbp", "r8", "r9", "r10", "r11", "r12", "r13", "r14", "r15"]


def parse_tsv(path):
    rows = []
    with open(path) as fh:
        head = fh.readline().rstrip("\n").split("\t")
        need(head == HEADER, "%s: wrong header %r" % (path, head))
        for n, line in enumerate(fh, 2):
            p = line.rstrip("\n").split("\t")
            need(len(p) == len(HEADER), "%s line %d: %d fields" % (path, n, len(p)))
            rows.append({k: (v if k == "comm" else int(v, 0)) for k, v in zip(HEADER, p)})
    return rows


def kernel_range(toy_binary):
    """File addresses START and END of kernel_fn, from the symbol table (the way a real program file is read)."""
    out = subprocess.run(["nm", "-S", "--defined-only", toy_binary], capture_output=True, text=True, check=True).stdout
    for line in out.splitlines():
        p = line.split()
        if len(p) == 4 and p[3] == "kernel_fn":
            return int(p[0], 16), int(p[0], 16) + int(p[1], 16)
    raise Fail("no symbol kernel_fn in %s" % toy_binary)


def inside_readings(rows, toys, threads, rng):
    """{tid: set of sample indexes with a reading inside kernel_fn}. Every such reading must show the rsp, the
    fs_base and the r15 value that the toy printed for the thread. This is the core check of the tool: the
    registers are right. Two more checks of the general registers do not depend on the compiler's choices: rbp
    is the frame pointer of kernel_fn (its frame is realigned), so it lies above rsp inside the frame, and the two
    64-bit constants of the loop cannot be instruction operands, so two registers hold them."""
    seen = collections.defaultdict(set)
    for r in rows:
        if not any(t["pid"] == r["pid"] and rng[0] <= r["rip"] - t["base"] < rng[1] for t in toys):
            continue
        th = threads.get(r["tid"])
        need(th is not None, "sample %d: thread %d is inside kernel_fn, and the toy printed no line for it" % (r["sample"], r["tid"]))
        need(r["rsp"] == th["rsp"], "sample %d thread %d: sampled rsp 0x%x, the toy printed 0x%x" % (
            r["sample"], r["tid"], r["rsp"], th["rsp"]))
        need(r["fs_base"] == th["fs_base"], "sample %d thread %d: sampled fs_base 0x%x, the toy printed 0x%x" % (
            r["sample"], r["tid"], r["fs_base"], th["fs_base"]))
        need(r["pid"] == th["pid"], "sample %d thread %d: pid %d, the toy printed %d" % (r["sample"], r["tid"], r["pid"], th["pid"]))
        need(r["r15"] == th["mark"], "sample %d thread %d: sampled r15 0x%x, the toy printed 0x%x" % (
            r["sample"], r["tid"], r["r15"], th["mark"]))
        need(r["rsp"] < r["rbp"] <= r["rsp"] + 8192, "sample %d thread %d: rbp 0x%x is not in the frame above rsp 0x%x" % (
            r["sample"], r["tid"], r["rbp"], r["rsp"]))
        regs = {r[k] for k in HEADER[10:]}
        need(LOOP_CONSTANTS <= regs, "sample %d thread %d: the loop constants are in no general register" % (r["sample"], r["tid"]))
        seen[r["tid"]].add(r["sample"])
    return seen


def load(out, tsv, toy_binary):
    toys, threads, results = parse_toy(out)
    rows = parse_tsv(tsv)
    need(toys and threads, "%s: no toy line or no thread line" % out)
    need(rows, "%s: no reading" % tsv)
    return toys, threads, results, rows, inside_readings(rows, toys, threads, kernel_range(toy_binary))


def all_samples(seen, tids, samples, what):
    for tid in tids:
        missing = sorted(set(samples) - seen.get(tid, set()))
        need(not missing, "%s: thread %d has no reading inside kernel_fn in the samples %s" % (what, tid, missing[:10]))


def held(rows):
    """The two times of the tool per reading: until it saw the stop (wait), and from then to the resume (held)."""
    w = sorted(r["wait_ns"] for r in rows)
    h = sorted(r["held_ns"] for r in rows)
    return "wait for the stop: median %.1f us, max %.1f us; held: median %.1f us, max %.1f us" % (
        w[len(w) // 2] / 1e3, w[-1] / 1e3, h[len(h) // 2] / 1e3, h[-1] / 1e3)


def summary_json(tsv, maps, toy_binary, threads, json_path):
    """Run spsample-summary.py the way a user does: range from nm, frame byte of the array = array - rsp."""
    start, end = kernel_range(toy_binary)
    one = next(iter(threads.values()))
    cmd = [sys.executable, os.path.join(HERE, "spsample-summary.py"), "--tsv", tsv, "--maps", maps, "--program", toy_binary,
           "--func", "kernel_fn=%x:%x" % (start, end), "--array", "work=%d" % (one["array"] - one["rsp"]), "--json", json_path]
    p = subprocess.run(cmd, capture_output=True, text=True)
    need(p.returncode == 0, "spsample-summary.py failed (%d): %s" % (p.returncode, (p.stderr or p.stdout).strip()[-300:]))
    return json.load(open(json_path))


def check_match(out, tsv, maps, toy_binary, nsamples, json_path):
    """Tests a and b: every thread in every sample, registers equal to the printed ones, and the read-out agrees."""
    nsamples = int(nsamples)
    toys, threads, _, rows, seen = load(out, tsv, toy_binary)
    need(len({r["sample"] for r in rows}) == nsamples, "%d samples in the table, expected %d" % (len({r["sample"] for r in rows}), nsamples))
    all_samples(seen, threads, range(nsamples), "all samples")
    js = summary_json(tsv, maps, toy_binary, threads, json_path)
    lab = js["labels"]["kernel_fn"]
    n = nsamples * len(threads)
    need(lab["readings"] == n and lab["threads"] == len(threads), "read-out: %d readings of %d threads, expected %d of %d" % (
        lab["readings"], lab["threads"], n, len(threads)))
    need(js["load_base"] == {str(toys[0]["pid"]): "0x%x" % toys[0]["base"]}, "read-out: load base %s, the toy printed 0x%x" % (
        js["load_base"], toys[0]["base"]))
    want_rsp = collections.Counter(t["rsp"] % PAGE for t in threads.values())
    got_rsp = {c["value"]: c["threads"] for c in lab["rsp_mod_4096"]}
    need(got_rsp == dict(want_rsp), "read-out: rsp modulo 4096 %s, the toy printed %s" % (got_rsp, dict(want_rsp)))
    want_arr = sorted({t["array"] % PAGE for t in threads.values()})
    got_arr = sorted(c["value"] for c in lab["arrays"]["work"]["offset_mod_4096"])
    need(got_arr == want_arr, "read-out: array offsets %s, the toy printed %s" % (got_arr, want_arr))
    want_fs = sorted({t["fs_base"] % PAGE for t in threads.values()})
    got_fs = sorted(c["value"] for c in lab["fs_base_mod_4096"])
    need(got_fs == want_fs, "read-out: fs_base modulo 4096 %s, the toy printed %s" % (got_fs, want_fs))
    return "%d readings inside kernel_fn (%d threads x %d samples), every rsp, fs_base and r15 equals the printed value; " \
           "read-out: rsp modulo 4096 = %s, array offset %s, fs_base modulo 4096 = %s; %s" % (
               n, len(threads), nsamples, sorted(got_rsp), got_arr, got_fs, held(rows))


def check_shift(json_a, json_b, nbytes):
    """Test b: the glibc setting moves the stack frames by exactly nbytes."""
    a, b = (json.load(open(p))["labels"]["kernel_fn"] for p in (json_a, json_b))
    need(len(a["rsp_mod_4096"]) == 1 and len(b["rsp_mod_4096"]) == 1, "more than one rsp value in a run")
    va, vb = a["rsp_mod_4096"][0]["value"], b["rsp_mod_4096"][0]["value"]
    down, up = (va - vb) % PAGE, (vb - va) % PAGE
    need(down == int(nbytes), "rsp modulo 4096: %d by default, %d with the setting: %d bytes down or %d bytes up, expected %s down" % (
        va, vb, down, up, nbytes))
    fa, fb = ([c["value"] for c in x["fs_base_mod_4096"]] for x in (a, b))
    return "rsp modulo 4096: %d by default, %d with the setting 1024: the frames lie %d bytes lower (toward smaller addresses); " \
           "fs_base modulo 4096: %s by default, %s with the setting" % (va, vb, down, fa, fb)


def check_late(out, tsv, toy_binary, late_s):
    """Test c: a thread that starts late is in no sample before its start and in every sample after it."""
    toys, threads, _, rows, seen = load(out, tsv, toy_binary)
    late_ns = float(late_s) * 1e9
    t_of = {}
    for r in rows:
        t_of.setdefault(r["sample"], r["t_ns"])
    before = [s for s, t in t_of.items() if t < late_ns - 0.1e9]
    after = [s for s, t in t_of.items() if t > late_ns + 0.3e9]
    need(len(before) >= 5 and len(after) >= 5, "too few samples before (%d) or after (%d) the late start" % (len(before), len(after)))
    early = [t for t, v in threads.items() if not v["late"]]
    late = [t for t, v in threads.items() if v["late"]]
    need(early and late, "the toy printed no early or no late thread")
    all_samples(seen, early, t_of, "threads of the start")
    all_samples(seen, late, after, "late threads after their start")
    for tid in late:
        early_hit = [r["sample"] for r in rows if r["tid"] == tid and r["sample"] in before]
        need(not early_hit, "late thread %d is in the samples %s before its start" % (tid, early_hit[:5]))
    return "%d threads of the start are in all %d samples; %d late threads are in none of the %d samples before their start " \
           "and in all %d samples after it, with the printed rsp" % (len(early), len(t_of), len(late), len(before), len(after))


def check_timer(out_plain, out_traced, seconds, wall_s):
    """Test f: 1,000 signals per second pass through the tool: the handler count stays, and the run ends in time."""
    plain = list(parse_toy(out_plain)[2].values())[0]["alarm_count"]
    traced = list(parse_toy(out_traced)[2].values())[0]["alarm_count"]
    want = 1000 * float(seconds)
    need(0.9 * want <= plain <= 1.05 * want, "without the tool the handler ran %d times, expected about %d" % (plain, want))
    need(0.9 * plain <= traced <= 1.05 * want, "with the tool the handler ran %d times, without it %d" % (traced, plain))
    need(float(wall_s) < float(seconds) + 1.0, "the traced run took %s s for a toy of %s s" % (wall_s, seconds))
    return "the handler ran %d times with the tool and %d times without it (timer: %d signals in %s s); the traced run took %s s" % (
        traced, plain, want, seconds, wall_s)


def check_fork(out, tsv, maps, toy_binary, nsamples):
    """Test g: the forked process is traced and sampled like the first one."""
    toys, threads, _, rows, seen = load(out, tsv, toy_binary)
    pids = sorted({t["pid"] for t in toys})
    need(len(pids) == 2, "the toy printed %d processes, expected 2" % len(pids))
    all_samples(seen, threads, range(int(nsamples)), "both processes")
    per = collections.Counter(threads[t]["pid"] for t, s in seen.items() for _ in s)
    copies = [int(l.split()[2]) for l in open(maps) if l.startswith("# pid ")]
    need(sorted(copies) == pids, "the maps file holds the processes %s, expected %s" % (copies, pids))
    return "2 processes (%d and %d): %d and %d readings inside kernel_fn, all with the printed rsp; the maps file holds both" % (
        pids[0], pids[1], per[pids[0]], per[pids[1]])


def check_workers(out, tsv, toy_binary, nsamples, key="", minimum="0"):
    """Tests j, k, m, s: the worker threads are in every sample with the printed rsp, whatever else happens."""
    toys, threads, results, rows, seen = load(out, tsv, toy_binary)
    samples = sorted({r["sample"] for r in rows})
    need(len(samples) >= int(nsamples), "%d samples in the table, expected at least %s" % (len(samples), nsamples))
    all_samples(seen, threads, samples, "workers")
    extra = ""
    if key:
        value = list(results.values())[0][key]
        need(value >= int(minimum), "%s = %d, expected at least %s" % (key, value, minimum))
        extra = "; %s = %d" % (key, value)
    per = collections.Counter(r["sample"] for r in rows)
    ins = [r for r in rows if r["tid"] in threads and r["sample"] in seen[r["tid"]]]
    return "%d workers in all %d samples with the printed rsp; %d to %d threads read per sample%s; workers: %s" % (
        len(threads), len(samples), min(per.values()), max(per.values()), extra, held(ins))


def check_counts(out, tsv, toy_binary, nsamples, low, high, *pairs):
    """Tests s64, pipe, dstate, mem: the workers are in every sample, the number of threads read per sample lies
    between low and high, and the toy reports the given values (key=value) in its result line."""
    toys, threads, results, rows, seen = load(out, tsv, toy_binary)
    samples = sorted({r["sample"] for r in rows})
    need(len(samples) == int(nsamples), "%d samples in the table, expected %s" % (len(samples), nsamples))
    all_samples(seen, threads, samples, "workers")
    per = collections.Counter(r["sample"] for r in rows)
    need(int(low) <= min(per.values()) and max(per.values()) <= int(high), "%d to %d threads read per sample, expected %s to %s" % (
        min(per.values()), max(per.values()), low, high))
    need(results, "%s: the toy wrote no result line" % out)
    res = list(results.values())[0]
    for pair in pairs:
        key, value = pair.split("=")
        need(res.get(key) == int(value), "the toy reports %s=%s, expected %s" % (key, res.get(key), value))
    return "%d workers in all %d samples with the printed rsp; %d to %d threads read per sample; the toy reports %s" % (
        len(threads), len(samples), min(per.values()), max(per.values()), " ".join(pairs) or "nothing more")


def maps_ranges(maps_path):
    """[(start, end, base name of the mapped file)] of one maps file of spsample."""
    out = []
    for line in open(maps_path, errors="replace"):
        p = line.split(None, 5)
        if len(p) >= 5 and "-" in p[0] and not line.startswith("#"):
            a, b = (int(v, 16) for v in p[0].split("-"))
            out.append((a, b, os.path.basename(p[5].strip()) if len(p) > 5 else ""))
    return out


def check_recount(out, tsv, maps, toy_binary, json_path):
    """Test out: the numbers of spsample-summary.py against a second count that shares no code with it. The load
    base is the one that the toy printed, the range comes from nm, and the mapped files come from the maps file.
    The toy runs two threads outside its own file (vdso and C library): they must be counted as outside."""
    toys, threads, _, rows, seen = load(out, tsv, toy_binary)
    js = summary_json(tsv, maps, toy_binary, threads, json_path)
    start, end = kernel_range(toy_binary)
    base = toys[0]["base"]
    inside = [r for r in rows if start <= r["rip"] - base < end]
    outside = [r for r in rows if not start <= r["rip"] - base < end]
    lab = js["labels"]["kernel_fn"]
    need(js["load_base"] == {str(toys[0]["pid"]): "0x%x" % base}, "load base %s, the toy printed 0x%x" % (js["load_base"], base))
    need(js["readings"] == len(rows), "read-out: %d readings, the table has %d" % (js["readings"], len(rows)))
    need(lab["readings"] == len(inside), "read-out: %d readings inside, the second count gives %d" % (lab["readings"], len(inside)))
    need(lab["samples"] == len({r["sample"] for r in inside}) and lab["threads"] == len({r["tid"] for r in inside}),
         "read-out: %d samples and %d threads inside, the second count differs" % (lab["samples"], lab["threads"]))
    want = collections.Counter(r["rsp"] % PAGE for r in inside)
    got = {c["value"]: c["readings"] for c in lab["rsp_mod_4096"]}
    need(got == dict(want), "read-out: rsp modulo 4096 %s, the second count gives %s" % (got, dict(want)))
    rsp_values = sorted(got)
    one = next(iter(threads.values()))
    want = collections.Counter((r["rsp"] + one["array"] - one["rsp"]) % PAGE for r in inside)
    got = {c["value"]: c["readings"] for c in lab["arrays"]["work"]["offset_mod_4096"]}
    need(got == dict(want), "read-out: array offsets %s, the second count gives %s" % (got, dict(want)))
    need("outside_every_range" in js, "read-out: the JSON file has no count of the readings outside every range")
    need(js["outside_every_range"]["readings"] == len(outside), "read-out: %d readings outside every range, the second count gives %d" % (
        js["outside_every_range"]["readings"], len(outside)))
    ranges = maps_ranges(maps)
    where = collections.Counter()
    for r in outside:
        names = [n for a, b, n in ranges if a <= r["rip"] < b]
        where[names[0] if names else "(none)"] += 1
    need(js["outside_every_range"]["by_mapped_file"] == dict(where), "read-out: outside by file %s, the second count gives %s" % (
        js["outside_every_range"]["by_mapped_file"], dict(where)))
    libc = sum(n for name, n in where.items() if name.startswith("libc"))
    need(where.get("[vdso]", 0) > 0 and libc > 0, "no reading in the vdso or none in the C library: %s" % dict(where))
    return "%d readings: %d inside kernel_fn (%d threads, %d samples, rsp modulo 4096 = %s) and %d outside every range (%s); " \
           "the read-out and a second count agree on all of these numbers and on the load base 0x%x" % (
               len(rows), len(inside), lab["threads"], lab["samples"], rsp_values, len(outside), ", ".join("%s %d" % kv for kv in where.most_common()), base)


def check_nopie(out, tsv, maps, toy_binary, nsamples, json_path):
    """Test nopie: a program that is not position-independent. Its load base is 0: file addresses are the
    addresses of the running process."""
    toys, threads, _ = parse_toy(out)
    rows = parse_tsv(tsv)
    need(toys and threads and rows, "no toy line, no thread line or no reading")
    js = summary_json(tsv, maps, toy_binary, threads, json_path)
    lab = js["labels"]["kernel_fn"]
    need(js["load_base"] == {str(toys[0]["pid"]): "0x0"}, "load base %s, expected 0x0" % js["load_base"])
    n = int(nsamples) * len(threads)
    need(lab["readings"] == n, "read-out: %d readings inside, expected %d (%d threads x %s samples)" % (lab["readings"], n, len(threads), nsamples))
    want = collections.Counter(t["rsp"] % PAGE for t in threads.values())
    got = {c["value"]: c["threads"] for c in lab["rsp_mod_4096"]}
    need(got == dict(want), "read-out: rsp modulo 4096 %s, the toy printed %s" % (got, dict(want)))
    start, end = kernel_range(toy_binary)
    return "program that is not position-independent (kernel_fn at 0x%x in the file and in the process): load base 0x0, " \
           "%d readings inside (%d threads x %s samples), rsp modulo 4096 = %s as the toy printed" % (
               start, n, len(threads), nsamples, sorted(got))


def check_census(log, mode):
    """Test census: every ptrace request that the tool made, read from an strace log of the tool. The tool may
    attach (PTRACE_SEIZE), ask for a stop (PTRACE_INTERRUPT), read registers (PTRACE_GETREGS) and resume
    (PTRACE_CONT, PTRACE_LISTEN). It must never ask for stops at system calls or for single steps."""
    allowed = {"PTRACE_SEIZE", "PTRACE_INTERRUPT", "PTRACE_GETREGS", "PTRACE_CONT", "PTRACE_LISTEN"}
    want_options = {"PTRACE_O_TRACECLONE", "PTRACE_O_TRACEEXEC", "PTRACE_O_EXITKILL"}
    calls, options, signals = collections.Counter(), None, collections.Counter()
    for line in open(log, errors="replace"):
        m = re.match(r"ptrace\((\w+), \d+(?:, (.*))?\)\s+= ", line)      # strace prints only the arguments in use
        if not m:
            continue
        calls[m.group(1)] += 1
        last = (m.group(2) or "").rsplit(", ", 1)[-1]
        if m.group(1) == "PTRACE_SEIZE":
            options = set(last.split("|"))
        if m.group(1) in ("PTRACE_CONT", "PTRACE_LISTEN"):
            signals[last] += 1
    need(calls, "%s: no ptrace call in the log" % log)
    extra = set(calls) - allowed
    need(not extra, "the tool made other ptrace requests: %s" % sorted(extra))
    need(calls["PTRACE_SEIZE"] == 1 and options == want_options, "PTRACE_SEIZE %d times with the options %s, expected once with %s" % (
        calls["PTRACE_SEIZE"], sorted(options or []), sorted(want_options)))
    need(set(signals) <= {"0", "NULL"}, "the tool resumed threads with signals that the toy never received: %s" % dict(signals))
    if mode == "none":
        need(calls["PTRACE_INTERRUPT"] == 0 and calls["PTRACE_GETREGS"] == 0, "with -n 0 the tool made %d stop requests and %d register reads" % (
            calls["PTRACE_INTERRUPT"], calls["PTRACE_GETREGS"]))
    else:
        need(calls["PTRACE_INTERRUPT"] > 0 and calls["PTRACE_GETREGS"] > 0, "no stop request or no register read in the log")
    return ", ".join("%s %d" % (k, calls[k]) for k in sorted(calls))


def check_exec(out, tsv, toy_binary):
    """Test l: after exec the new program is traced and sampled, and the threads of the old one are gone."""
    toys, threads, _, rows, seen = load(out, tsv, toy_binary)
    need(len(toys) == 2 and toys[0]["pid"] == toys[1]["pid"], "expected two toy lines of one process (before and after exec)")
    old = [t for t, v in threads.items() if v["image"] == 0]
    new = [t for t, v in threads.items() if v["image"] == 1]
    need(old and new, "no thread line before or after exec")
    # The threads of a program do not start and end in the same moment, and a sample can fall in between. So the
    # old program is checked up to the last sample that holds all its threads, and the new one from the first
    # sample that holds all its threads.
    last_old = min(max(seen.get(t, {-1})) for t in old)
    first_any = min(min(seen.get(t, {10 ** 9})) for t in new)
    first_new = max(min(seen.get(t, {10 ** 9})) for t in new)
    need(last_old >= 5, "the old program has readings of all its threads up to sample %d only" % last_old)
    need(first_new <= last_old + 4, "all threads of the new program are first seen in sample %d, those of the old one last in sample %d" % (
        first_new, last_old))
    last = max(r["sample"] for r in rows)
    all_samples(seen, old, range(0, last_old + 1), "old program")
    all_samples(seen, new, range(first_new, last + 1), "new program")
    gone = [r for r in rows if r["tid"] in old and r["sample"] >= first_any]
    need(not gone, "a thread of the old program is in a sample after exec")
    return "old program: %d threads in the samples 0 to %d; new program (same process id, new load base): %d threads in the " \
           "samples %d to %d; every rsp equals the printed value" % (len(old), last_old, len(new), first_new, last)


def check_sleepers(out_all, tsv_all, out_run, tsv_run, toy_binary, nsamples, sleepers):
    """Test n: by default a sample interrupts a sleeping system call (epoll_wait returns EINTR). With -r it does not."""
    nsamples, sleepers = int(nsamples), int(sleepers)
    _, threads_a, res_a, rows_a, seen_a = load(out_all, tsv_all, toy_binary)
    _, threads_r, res_r, rows_r, seen_r = load(out_run, tsv_run, toy_binary)
    all_samples(seen_a, threads_a, range(nsamples), "default")
    all_samples(seen_r, threads_r, range(nsamples), "-r")
    e_all, e_run = list(res_a.values())[0]["epoll_eintr"], list(res_r.values())[0]["epoll_eintr"]
    need(e_all >= 0.8 * nsamples * sleepers, "default: epoll_wait returned EINTR %d times, expected about %d" % (e_all, nsamples * sleepers))
    need(e_run == 0, "-r: epoll_wait returned EINTR %d times, expected 0" % e_run)
    per_a = collections.Counter(r["sample"] for r in rows_a)
    per_r = collections.Counter(r["sample"] for r in rows_r)
    need(max(per_r.values()) <= len(threads_r) + 1, "-r: %d threads read in one sample, more than the running ones" % max(per_r.values()))
    return "default: %d to %d threads read per sample, and epoll_wait returned EINTR %d times (%d samples x %d sleeping threads); " \
           "-r: %d to %d threads read per sample, EINTR 0 times; the %d running threads are in every sample of both runs" % (
               min(per_a.values()), max(per_a.values()), e_all, nsamples, sleepers, min(per_r.values()), max(per_r.values()), len(threads_r))


def read_until(fd, pattern, timeout, buf=b""):
    end = time.time() + timeout
    while not re.search(pattern, buf):
        left = end - time.time()
        if left <= 0 or not select.select([fd], [], [], left)[0]:
            raise Fail("no %r in the output within %s s: %r" % (pattern, timeout, buf[-300:]))
        try:
            chunk = os.read(fd, 65536)
        except OSError:      # the terminal side is closed: the program has ended
            chunk = b""
        if not chunk:
            raise Fail("the output ended before %r: %r" % (pattern, buf[-300:]))
        buf += chunk
    return buf


def check_sigint(spsample, toy, workdir):
    """Test o: SIGINT reaches the toy once. Ctrl-C on a terminal goes to the tool and to the toy at once, so the
    tool must not send it again. kill -INT to the tool alone must be passed on."""
    cmd = [spsample, "-o", os.path.join(workdir, "o.tsv"), "-d", "0.2", "-i", "100", "-n", "5", "--", toy, "-t", "1", "-s", "20", "-g"]
    pid, fd = pty.fork()
    if pid == 0:
        signal.signal(signal.SIGINT, signal.SIG_DFL)
        os.execv(cmd[0], cmd)
    buf = read_until(fd, rb"thread pid=", 10)
    time.sleep(0.5)
    os.write(fd, b"\x03")       # Ctrl-C: the terminal sends SIGINT to the whole foreground process group
    buf = read_until(fd, rb"the program ended with", 10, buf)
    _, status = os.waitpid(pid, 0)
    os.close(fd)
    m = re.search(rb"sigint_count=(\d+)", buf)
    need(m, "terminal: no result line: %r" % buf[-300:])
    need(int(m.group(1)) == 1, "terminal: the toy counted %s SIGINT, expected 1" % m.group(1).decode())
    need(b"came from the terminal" in buf, "terminal: the tool did not say that the signal came from the terminal")
    need(os.WIFEXITED(status) and os.WEXITSTATUS(status) == 0, "terminal: the tool ended with status %d" % status)

    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL))
    out = read_until(p.stdout.fileno(), rb"thread pid=", 10)
    time.sleep(0.5)
    p.send_signal(signal.SIGINT)        # to the tool alone
    rest, err = p.communicate(timeout=10)
    m = re.search(rb"sigint_count=(\d+)", out + rest)
    need(m, "kill: no result line: %r %r" % (rest[-200:], err[-200:]))
    need(int(m.group(1)) == 1, "kill: the toy counted %s SIGINT, expected 1" % m.group(1).decode())
    need(b"passed on to the program" in err, "kill: the tool did not say that it passed the signal on")
    need(p.returncode == 0, "kill: the tool returned %d" % p.returncode)
    return "Ctrl-C on a terminal: the toy counted 1 SIGINT (the tool did not send a second one); " \
           "kill -INT to the tool alone: the toy counted 1 SIGINT (passed on); both runs ended with exit code 0"


def toy_gaps(path):
    """The pauses that the toy threads saw in their own loop: {bucket start in us: (count, sum in us)}."""
    for line in open(path):
        if line.startswith("gaps "):
            return {int(k): (int(c), int(u)) for k, c, u in re.findall(r"us_(\d+)_\w+=(\d+)/(\d+)", line)}
    raise Fail("%s: no gaps line" % path)


def check_overhead(times_file, prefix, toy_binary):
    """Test i: the same fixed work with and without the tool. Lines of the times file: plain|traced <wall ns> <work ns>.
    The toy threads also measure their own pauses, so the cost of one reading is seen from the side of the thread."""
    rows = [l.split() for l in open(times_file) if l.strip()]
    med = {}
    for arm in ("plain", "traced"):
        wall = [int(r[1]) / 1e6 for r in rows if r[0] == arm]
        work = [int(r[2]) / 1e6 for r in rows if r[0] == arm]
        need(len(wall) == 5, "%d runs of arm %s, expected 5" % (len(wall), arm))
        med[arm] = (statistics.median(wall), statistics.median(work), min(wall), max(wall))
    pause = {arm: [sum(u for _, u in toy_gaps("%s.%s.%d.out" % (prefix, arm, n)).values()) for n in range(1, 6)]
             for arm in ("plain", "traced")}
    long_ones = {arm: [sum(c for k, (c, _) in toy_gaps("%s.%s.%d.out" % (prefix, arm, n)).items() if k >= 10) for n in range(1, 6)]
                 for arm in ("plain", "traced")}
    readings, samples = [], []
    for n in range(1, 6):
        _, threads, _, tsv, seen = load("%s.traced.%d.out" % (prefix, n), "%s.%d.tsv" % (prefix, n), toy_binary)
        readings.append(sum(len(v) for v in seen.values()))
        samples.append(len({r["sample"] for r in tsv}))
    extra_us = statistics.median(pause["traced"]) - statistics.median(pause["plain"])
    per_reading = extra_us / statistics.median(readings)
    d_wall = med["traced"][0] - med["plain"][0]
    d_work = med["traced"][1] - med["plain"][1]
    text = "median of 5 runs each: wall time %.1f ms without the tool (%.1f to %.1f) and %.1f ms with it (%.1f to %.1f), " \
           "difference %+.1f ms (%+.2f %%); work time that the toy measures itself: %.1f ms and %.1f ms, difference %+.1f ms " \
           "(%+.2f %%); a traced run took %d samples = %d readings of the 4 working threads; pauses that these threads saw " \
           "in their own loop: %d ms and %d ms per run, so one reading costs a thread est. %.1f us; pauses of 10 us or " \
           "longer per run: %d and %d" % (
               med["plain"][0], med["plain"][2], med["plain"][3], med["traced"][0], med["traced"][2], med["traced"][3], d_wall,
               100 * d_wall / med["plain"][0], med["plain"][1], med["traced"][1], d_work, 100 * d_work / med["plain"][1],
               statistics.median(samples), statistics.median(readings), statistics.median(pause["plain"]) / 1e3,
               statistics.median(pause["traced"]) / 1e3, per_reading, statistics.median(long_ones["plain"]),
               statistics.median(long_ones["traced"]))
    need(d_work < 0.03 * med["plain"][1], text + ": the work time grew by more than 3 %")
    return text


def check_tgkill(pid, signal_number, rounds):
    """No test: send a signal to every thread of a process, one thread at a time (system call tgkill), ROUNDS times
    with 50 ms between the rounds. kill(1) cannot choose the thread that receives a signal."""
    libc = ctypes.CDLL(None, use_errno=True)
    sent = 0
    for _ in range(int(rounds)):
        for tid in os.listdir("/proc/%s/task" % pid):
            if libc.syscall(234, int(pid), int(tid), int(signal_number)) == 0:     # 234 = tgkill on x86-64
                sent += 1
        time.sleep(0.05)
    return "sent %d signals" % sent


def check_times(*tsvs):
    """No test: the times of one or more tables, for the README and for a first run on a new machine. Per table:
    the length of one sample (first stop request to last resume) and the two times of the tool per reading."""
    lines, worst = [], (0, "", 0)
    for path in tsvs:
        rows = parse_tsv(path)
        if not rows:
            lines.append("%s: no reading" % os.path.basename(path))
            continue
        first, last = {}, {}
        for r in rows:
            a, b = r["t_ns"] - r["wait_ns"], r["t_ns"] + r["held_ns"]
            first[r["sample"]] = min(first.get(r["sample"], a), a)
            last[r["sample"]] = max(last.get(r["sample"], b), b)
            if r["held_ns"] > worst[0]:
                worst = (r["held_ns"], os.path.basename(path), r["tid"])
        span = sorted(last[k] - first[k] for k in first)
        w = sorted(r["wait_ns"] for r in rows)
        h = sorted(r["held_ns"] for r in rows)
        q = lambda v, f: v[min(len(v) - 1, int(f * len(v)))] / 1e3
        per = collections.Counter(r["sample"] for r in rows)
        lines.append("%s: %d readings, %d samples of %d to %d threads; one sample: median %.0f us, max %.0f us; wait: median %.1f us, "
                     "95th percentile %.1f us, max %.1f us; held: median %.1f us, 95th percentile %.1f us, max %.1f us; "
                     "readings held above 300 us: %d" % (
                         os.path.basename(path), len(rows), len(span), min(per.values()), max(per.values()), q(span, 0.5), span[-1] / 1e3,
                         q(w, 0.5), q(w, 0.95), w[-1] / 1e3, q(h, 0.5), q(h, 0.95), h[-1] / 1e3, sum(1 for v in h if v > 300000)))
    lines.append("largest held time in these tables: %.1f us (%s, thread %d)" % (worst[0] / 1e3, worst[1], worst[2]))
    return "\n".join(lines)


def main():
    checks = {name[6:]: fn for name, fn in globals().items() if name.startswith("check_")}
    if len(sys.argv) < 2 or sys.argv[1] not in checks:
        sys.exit("usage: test-check.py %s ARGS..." % "|".join(sorted(checks)))
    try:
        print(checks[sys.argv[1]](*sys.argv[2:]))
    except Fail as e:
        print(str(e))
        sys.exit(1)


if __name__ == "__main__":
    main()

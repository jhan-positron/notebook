#!/usr/bin/env python3
"""Design review of the gate-off queue (2026-12-04): did a run of another session touch a run of this queue?

Why: two sessions of the account jhan use the test machine andoria-07. The load check of l2-run.sh
(load-snapshot.py) refuses a run only before its start, and it never calls a process of the own account
"foreign". The lab scripts of the other session (exec/intel-amd-followup-20261203/hello/kvmini4-a07-*.sh) do not
look for a running queue of this record. Their lab CPUs are worker CPUs of the engine on CPU socket 1. So a lab
run can start inside a counted run, and no marker of the queue shows it. This script reads the records afterwards.

Words: run = one start of the two engines with one load (l2-run.sh). Engine = one rinzler process (the production
server of tron, the inference program under test). Run window = the time from the line "start <run>" to the line
"end <run>" of l2-chain.log. busy_all = the busy share of all CPUs in a 5 s sample (first line of the run record:
before the run; line "load after the run": after the engines stopped). Forced switch = the kernel took a worker
thread off its CPU (nonvoluntary_ctxt_switches in logs/<run>.<engine>.switches). A worker thread has its own CPU,
so a high count says that another program ran on worker CPUs.

It prints three checks:
  1. every file of the other folders whose change time lies in a run window (10 s margin on both sides), and every
     time stamp of the form 2026-12-04T05:12:19Z that such a folder holds on a line with "start" or "end" and that
     lies in a run window
  2. per run: busy_all before and after, the largest process of another account, open cards and logins after the run
  3. per run and engine: the forced switches of all worker threads, against the largest value of the reference
     passes (default 501 to 508, the two revert queues of 2026-12-03, which ran alone on the machine)
The last line is "COLLISION-CHECK clean" or "COLLISION-CHECK <n> findings". It reads only; it writes nothing.

Usage: collision-check.py <results folder of the host> <first pass>-<last pass> [--other DIR ...]
           [--reference 501-508] [--shift-hours H]
       --other: folders of other sessions (default: the folder of exec/results/intel-amd-followup-20261203 for
                andoria-07). --shift-hours moves the run windows by H hours. It exists for the self-test only.
"""
import datetime
import os
import re
import sys
from pathlib import Path

OTHER_DEFAULT = "/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07"
MARGIN_S = 10
BUSY_LIMIT = 0.5          # percent of all CPUs: BUSY_LIMIT of settings-andoria-07.sh
SWITCH_FACTOR = 1.25      # a run is flagged above 1.25 times the largest value of the reference passes
STAMP = re.compile(r"(20\d\d-\d\d-\d\dT\d\d:\d\d:\d\d)Z")
UTC = datetime.timezone.utc


def parse(ts):
    return datetime.datetime.strptime(ts, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=UTC)


def windows(res, lo, hi, shift):
    """{run: (start, end)} from l2-chain.log, for the passes lo to hi. The last attempt of a run wins."""
    out, start = {}, {}
    for line in (res / "l2-chain.log").read_text(errors="replace").splitlines():
        m = re.match(r"(\S+)Z start (G__[a-zA-Z]__p(\d+)) ", line)
        if m and lo <= int(m.group(3)) <= hi:
            start[m.group(2)] = parse(m.group(1)) + shift
        m = re.match(r"(\S+)Z end (G__[a-zA-Z]__p(\d+)) rc=", line)
        if m and m.group(2) in start:
            out[m.group(2)] = (start[m.group(2)], parse(m.group(1)) + shift)
    return out


def other_events(folders):
    """List of (time, text): change times of files, and stamps on lines with "start" or "end"."""
    ev = []
    for folder in folders:
        for root, _, files in os.walk(folder):
            for name in files:
                p = os.path.join(root, name)
                try:
                    st = os.stat(p)
                except OSError:
                    continue
                ev.append((datetime.datetime.fromtimestamp(st.st_mtime, UTC), "file changed: " + p))
                if st.st_size > 4_000_000 or not name.endswith((".txt", ".log", ".done", ".not-run")):
                    continue
                try:
                    with open(p, errors="replace") as f:
                        for line in f:
                            if "start" in line or "end" in line or "finished" in line:
                                for s in STAMP.findall(line):
                                    ev.append((parse(s), "stamp in %s: %s" % (p, line.strip()[:110])))
                except OSError:
                    continue
    return sorted(ev)


def worker_switches(res, run):
    out = {}
    for f in sorted((res / "l2" / "logs").glob(run + ".*.switches")):
        total = 0
        for line in f.read_text(errors="replace").splitlines():
            p = line.split()
            m = re.search(r"nonvoluntary_ctxt_switches:?=(\d+)", line)
            if len(p) > 1 and p[1].endswith("worker") and m:
                total += int(m.group(1))
        out[f.name.split(".")[-2]] = total
    return out


def main():
    argv = sys.argv[1:]
    res = Path(argv[0])
    lo, hi = (int(x) for x in argv[1].split("-"))
    others = [argv[i + 1] for i, a in enumerate(argv) if a == "--other"] or [OTHER_DEFAULT]
    ref_lo, ref_hi = (int(x) for x in (argv[argv.index("--reference") + 1] if "--reference" in argv else "501-508").split("-"))
    shift = datetime.timedelta(hours=float(argv[argv.index("--shift-hours") + 1]) if "--shift-hours" in argv else 0)
    win = windows(res, lo, hi, shift)
    findings = 0
    print("runs of the passes %d to %d with a start line and an end line in l2-chain.log: %d" % (lo, hi, len(win)))
    if not win:
        print("COLLISION-CHECK not possible: no run window found")
        sys.exit(2)
    first, last = min(w[0] for w in win.values()), max(w[1] for w in win.values())
    print("first start %s, last end %s (UTC)%s" % (first.strftime("%F %T"), last.strftime("%F %T"),
                                                  "; windows moved by %s for the self-test" % shift if shift else ""))

    print("\n1. events of the other folders inside a run window (margin %d s): %s" % (MARGIN_S, ", ".join(others)))
    margin = datetime.timedelta(seconds=MARGIN_S)
    ev = other_events(others)
    print("   events read: %d; inside the whole queue time: %d" % (len(ev), sum(1 for t, _ in ev if first <= t <= last)))
    hit = 0
    for run, (a, b) in sorted(win.items(), key=lambda x: x[1]):
        inside = [(t, text) for t, text in ev if a - margin <= t <= b + margin]
        for t, text in inside[:6]:
            print("   %s (%s to %s): %s at %s" % (run, a.strftime("%T"), b.strftime("%T"), text, t.strftime("%T")))
        if len(inside) > 6:
            print("   %s: %d more events" % (run, len(inside) - 6))
        hit += bool(inside)
    print("   runs with an event inside their window: %d" % hit)
    findings += hit

    print("\n2. load lines of the run records")
    for run in sorted(win, key=lambda r: win[r][0]):
        f = res / "l2" / (run + ".txt")
        if not f.exists():
            print("   %s: no run record" % run)
            findings += 1
            continue
        text = f.read_text(errors="replace")
        before = re.search(r"^load: busy_all=([\d.]+)%.*?foreign_max=(\S+) cards_open=\[([^\]]*)\].*?users=\[([^\]]*)\]", text, re.M)
        after = re.search(r"^load after the run: busy_all=([\d.]+)%.*?foreign_max=(\S+) cards_open=\[([^\]]*)\].*?users=\[([^\]]*)\]", text, re.M)
        if not before or not after:
            print("   %s: a load line is missing (before: %s, after: %s)" % (run, bool(before), bool(after)))
            findings += 1
            continue
        why = []
        if float(after.group(1)) > BUSY_LIMIT:
            why.append("busy_all after the run %.2f %% is above %.2f %%" % (float(after.group(1)), BUSY_LIMIT))
        if after.group(3).strip():
            why.append("cards open after the run: " + after.group(3))
        if before.group(4).strip() or after.group(4).strip():
            why.append("logins: before [%s], after [%s]" % (before.group(4), after.group(4)))
        if why:
            findings += 1
        print("   %s: busy_all before %s %%, after %s %%; largest foreign process before %s, after %s%s" % (
            run, before.group(1), after.group(1), before.group(2), after.group(2), "   <-- " + "; ".join(why) if why else ""))

    print("\n3. forced switches of the worker threads per engine (reference: passes %d to %d)" % (ref_lo, ref_hi))
    ref = {}
    for run in windows(res, ref_lo, ref_hi, datetime.timedelta(0)):
        for eng, n in worker_switches(res, run).items():
            ref[eng] = max(ref.get(eng, 0), n)
    print("   largest value of the reference passes: %s" % (", ".join("engine %s %d" % x for x in sorted(ref.items())) or "none found"))
    for run in sorted(win, key=lambda r: win[r][0]):
        sw = worker_switches(res, run)
        flags = [e for e, n in sw.items() if e in ref and n > SWITCH_FACTOR * ref[e]]
        if not sw or flags:
            findings += 1
        print("   %s: %s%s" % (run, ", ".join("engine %s %d" % x for x in sorted(sw.items())) or "no switch record",
                               "   <-- above %.2f times the reference on engine %s" % (SWITCH_FACTOR, ", ".join(flags)) if flags else ""))
    print("\nCOLLISION-CHECK %s" % ("clean" if findings == 0 else "%d findings" % findings))
    sys.exit(0 if findings == 0 else 1)


if __name__ == "__main__":
    main()

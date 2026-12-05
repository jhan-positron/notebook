#!/usr/bin/env python3
"""amd-regress-20261127: read the log of one runtron engine and check that a run of a cell is complete.

Words: tron = the inference program under test. runtron = its command-line tool. Engine = one runtron process with
its own FPGA cards. Cell = one model with one load setting. A run of a cell starts one engine per entry of its
engine list, all at the same time. User = one request stream of an engine. TPS = decode tokens per second per user.
TTFT = time to first token.

As a program it checks one run (rule 7 of section 4.5 of status/debug-amd-regression.md):
    python3 -B rtlog.py --users U --len L <engine log> [<engine log> ...]
It prints one summary line and one line per engine. Exit code 0 only when every engine finished every user with the
requested number of generated tokens and no failed request.
"""
import re
import statistics
import sys
from pathlib import Path

GEN = re.compile(r"^\[(\d\d):(\d\d):(\d\d)\.(\d+)\|.*\[Request (\d+)\] Generating (\d+) response tokens with (\d+) context "
                 r"took ([\d.]+) s at ([\d.]+) average tok/s")
REQ = re.compile(r"\[Request (\d+)\] Request with (\d+) tokens in and (\d+) out \(([^)]*)\) saw ([\d.]+) s TTFT and "
                 r"([\d.]+) s TTLT")
LOAD = re.compile(r"\[Load\] type=(\w+) total=(\d+), completed=(\d+), failed=(\d+)")
ONCE = {
    "version": re.compile(r"Version: (\S+) hash: (\S+)"),
    "instance": re.compile(r"Configured instance (\S+) using"),
    "numa": re.compile(r"Memory allocation policy set to numa (\d+)"),
    "app_cpus": re.compile(r"INIT: Pinning application cores to (\S+?)\.?$"),
    "hw_attn": re.compile(r"HW attention ((?:dis|en)abled for model .*)$"),
    "hugepages": re.compile(r"heap_v2: pool expanded by (\d+) hugepages"),
    "server_type": re.compile(r"Found server type: (\w+)"),
}
BITFILE = re.compile(r"Dev (\S+): Bitfile Release Code (\S+) Release Date (\S+)")


def parse(path):
    """Return the facts of one engine log as a dictionary."""
    e = {"path": str(path), "tps": [], "gen_tokens": [], "context": [], "decode_s": [], "decode_end": [],
         "ttft": [], "tokens_in": [], "tokens_out": [], "load": None, "bitfiles": {}}
    for line in Path(path).read_text(errors="replace").splitlines():
        m = GEN.search(line)
        if m:
            h, mi, s, frac = int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4)
            e["decode_end"].append(h * 3600 + mi * 60 + s + float("0." + frac))
            e["gen_tokens"].append(int(m.group(6)))
            e["context"].append(int(m.group(7)))
            e["decode_s"].append(float(m.group(8)))
            e["tps"].append(float(m.group(9)))
            continue
        m = REQ.search(line)
        if m:
            e["tokens_in"].append(int(m.group(2)))
            e["tokens_out"].append(int(m.group(3)))
            e["ttft"].append(float(m.group(5)))
            continue
        m = LOAD.search(line)
        if m:
            e["load"] = {"total": int(m.group(2)), "completed": int(m.group(3)), "failed": int(m.group(4))}
            continue
        m = BITFILE.search(line)
        if m:
            e["bitfiles"][m.group(1)] = m.group(2)
            continue
        for key, rx in ONCE.items():
            if key not in e:
                m = rx.search(line)
                if m:
                    e[key] = m.group(1) if key != "version" else (m.group(1), m.group(2))
    return e


def problems(e, users, length):
    """List why the engine log does not show a complete run. An empty list means complete."""
    out = []
    if len(e["tps"]) != users:
        out.append("%d rate lines for %d users" % (len(e["tps"]), users))
    if len(e["tokens_out"]) != users:
        out.append("%d request lines for %d users" % (len(e["tokens_out"]), users))
    if any(t != length for t in e["tokens_out"]):
        out.append("a request ended with %s generated tokens, not %d" % (sorted(set(e["tokens_out"])), length))
    if e["load"] is None:
        out.append("no [Load] line")
    elif e["load"]["total"] != users or e["load"]["completed"] != users or e["load"]["failed"] != 0:
        out.append("load line %s" % e["load"])
    return out


def overlap(engines):
    """Share of the longest decode phase during which all engines decoded at the same time (1.0 = all of it)."""
    spans = []
    for e in engines:
        if not e["decode_end"]:
            return None
        end, dur = statistics.median(e["decode_end"]), statistics.median(e["decode_s"])
        spans.append((end - dur, end))
    longest = max(b - a for a, b in spans)
    common = min(b for _, b in spans) - max(a for a, _ in spans)
    return max(0.0, common) / longest if longest > 0 else None


def main():
    args = sys.argv[1:]
    users = int(args[args.index("--users") + 1])
    length = int(args[args.index("--len") + 1])
    logs = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in ("--users", "--len"))]
    engines = [parse(p) for p in logs]
    bad = 0
    for e in engines:
        why = problems(e, users, length)
        bad += bool(why)
        rate = "%.3f TPS" % statistics.fmean(e["tps"]) if e["tps"] else "no rate"
        print("engine %s numa %s: %s, users %d, generated tokens in the rate %s, TTFT %s s, image %s, version %s, "
              "attention: %s%s" % (
                  e.get("instance", "?"), e.get("numa", "?"), rate, len(e["tps"]), sorted(set(e["gen_tokens"])),
                  "%.2f" % max(e["ttft"]) if e["ttft"] else "?", sorted(set(e["bitfiles"].values())),
                  e.get("version", ("?",))[0], e.get("hw_attn", "no line"), "" if not why else "  INCOMPLETE: " + "; ".join(why)))
    allt = [t for e in engines for t in e["tps"]]
    ov = overlap(engines)
    print("run: %d engines, %d users, mean %s TPS per user, decode overlap %s, %s" % (
        len(engines), len(allt), "%.3f" % statistics.fmean(allt) if allt else "?",
        "?" if ov is None else "%.3f" % ov, "COMPLETE" if bad == 0 else "INCOMPLETE"))
    sys.exit(0 if bad == 0 else 1)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Table of the nightly decode rate of Muse Glimmer (and llama-3.1-8b at 32 users) from Talos.

Read-only: HTTP GET requests to http://talos:5000 only. Nothing outside this folder is written.

Input:
  sessions.json            raw answer of GET /sessions, saved by fetch_sessions.py
  testruns/<uuid>.json     raw answer of GET /sessions/<uuid>/testruns, fetched here once per session
  nights.json of the watch (read only), to compare the nights that the watch stored

Selection of a night (same rule as watch.py of the PR 5022 nightly watch):
  runner == "system-ci-runner", name starts with "System CI", dut is one of the two machines.
  The date of a night is the UTC date of the session start.

Usage: python3 -B nightly_table.py [first date YYYY-MM-DD] [last date YYYY-MM-DD]
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TALOS_API = "http://talos:5000"
WATCH_NIGHTS = "/home/jhan/workspace/intel-AMX/muse-glimmer/pr5022-nightly-watch/data/nights.json"
MACHINES = {"andoria-b1a3": "AMD", "delphi-3bda": "Intel"}
RUNNER = "system-ci-runner"
GLIMMER = "ingested_meta_models__muse_glimmer_30b_tp4_tps @ 8"
LLAMA32 = "llama_3_1_8b_instruct_good_tp2_tps @ 32"
# same pattern as watch.py
VALUE_RE = re.compile(
    r"([\d.]+) \(std dev ([\d.]+)\) TTFT (\d+)ms, prefill (\d+) tok/s "
    r"\((\d+) observed prompt tok, (\d+)% cached\) (.*)")
NAME_DATE_RE = re.compile(r"\((\d\d)/(\d\d)/(\d{4})\)")


def utc(ts, fmt="%Y-%m-%d"):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime(fmt)


def get(path):
    req = urllib.request.Request(TALOS_API + path, method="GET")
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read()


def testruns(uuid):
    d = os.path.join(HERE, "testruns")
    os.makedirs(d, exist_ok=True)
    f = os.path.join(d, uuid + ".json")
    if not os.path.exists(f):
        raw = get("/sessions/%s/testruns" % uuid)
        with open(f, "wb") as out:
            out.write(raw)
    with open(f) as inp:
        return json.load(inp)["entries"]


def parse(v):
    """(state, record). state: ok, FAILED, missing, unparsed."""
    if v is None:
        return "missing", None
    if not isinstance(v, str):
        return "unparsed", None
    m = VALUE_RE.match(v)
    if not m:
        return ("FAILED" if v.startswith("FAILED") else "unparsed"), {"raw": v[:200]}
    return "ok", {"tps": m.group(1), "sd": m.group(2), "ttft": int(m.group(3)),
                  "prefill": int(m.group(4)), "cfg": m.group(7), "raw": v}


def main():
    first = sys.argv[1] if len(sys.argv) > 1 else "2026-11-20"
    last = sys.argv[2] if len(sys.argv) > 2 else "9999-12-31"
    with open(os.path.join(HERE, "sessions.meta.json")) as f:
        meta = json.load(f)
    with open(os.path.join(HERE, "sessions.json")) as f:
        entries = json.load(f)["entries"]
    print("Source: %s, fetched %s, %d sessions, %d bytes" % (
        meta["url"], meta["fetched"], meta["entries"], meta["bytes"]))

    nights, other = [], []
    for s in entries:
        if not isinstance(s.get("started"), (int, float)):
            continue
        date = utc(s["started"])
        if not (first <= date <= last):
            continue
        if s.get("runner") != RUNNER:
            continue
        name = str(s.get("name", ""))
        if s.get("dut") in MACHINES and name.startswith("System CI"):
            nights.append(s)
        else:
            other.append(s)   # a session of the nightly runner that is not a finished night
    nights.sort(key=lambda s: (s["started"], s["dut"]))

    print("Sessions of runner %s in the range that are NOT a finished night: %d" % (RUNNER, len(other)))
    for s in other:
        print("   ", utc(s["started"], "%Y-%m-%d %H:%M"), repr(s.get("name")), "dut", s.get("dut"), s.get("uuid"))

    try:
        with open(WATCH_NIGHTS) as f:
            watch = json.load(f)
    except (OSError, ValueError) as e:
        watch = {}
        print("watch copy not read:", e)

    rows = []
    for s in nights:
        date = utc(s["started"])
        m = NAME_DATE_RE.search(s["name"])
        name_date = "%s-%s-%s" % (m.group(3), m.group(1), m.group(2)) if m else None
        tr = testruns(s["uuid"])
        out = {}
        for e in tr:
            if not e["name"].startswith("functional_tests/"):
                out[e["name"]] = e.get("outcome")
        outcomes = {}
        for e in tr:
            outcomes[e.get("outcome")] = outcomes.get(e.get("outcome"), 0) + 1
        row = {"date": date, "name": s["name"], "name_date": name_date, "dut": s["dut"], "uuid": s["uuid"],
               "started": utc(s["started"], "%Y-%m-%d %H:%M:%S"),
               "ended": utc(s["ended"], "%Y-%m-%d %H:%M:%S") if isinstance(s.get("ended"), (int, float)) else None,
               "tron_version": s.get("tron_version"), "platformd": s.get("platformd_version"),
               "bitfile": s.get("bitfile_version"), "test_project": str(s.get("test_project") or "")[-40:],
               "functional_fail": s.get("functional_test_n_fail"), "functional_pass": s.get("functional_test_n_pass"),
               "soak_errors": s.get("soak_errors"), "soak_tolerated_errors": s.get("soak_tolerated_errors"),
               "testrun_outcomes": outcomes, "testruns_named": out,
               "perf_outcome": out.get("perf.test_performance"), "mmlu_outcome": out.get("mmlu_pro.test_mmlu"),
               "failed_fields": sorted(k for k, v in s.items() if isinstance(v, str) and v.startswith("FAILED"))}
        for label, key in (("glimmer", GLIMMER), ("llama32", LLAMA32)):
            state, rec = parse(s.get(key))
            row[label + "_state"], row[label] = state, rec
        # compare with the copy of the watch
        w = watch.get(s["uuid"])
        if w is None:
            row["watch"] = "not in the watch copy"
        else:
            diffs = []
            if w.get("tron_version") != s.get("tron_version"):
                diffs.append("tron_version %s" % w.get("tron_version"))
            if w.get("dut") != s.get("dut"):
                diffs.append("dut %s" % w.get("dut"))
            for label, key in (("glimmer", GLIMMER), ("llama32", LLAMA32)):
                ws = w["series"].get(key)
                mine = row[label]
                if (ws is None) != (row[label + "_state"] != "ok"):
                    diffs.append("%s present differs" % label)
                elif ws is not None and (ws["tps"] != float(mine["tps"]) or ws["ttft"] != mine["ttft"]
                                         or ws["sd"] != float(mine["sd"])):
                    diffs.append("%s watch %s/%s" % (label, ws["tps"], ws["ttft"]))
            row["watch"] = "equal" if not diffs else "DIFFERS: " + "; ".join(diffs)
        rows.append(row)

    with open(os.path.join(HERE, "nightly_table.json"), "w") as f:
        json.dump(rows, f, indent=1)

    def table(label, title):
        print()
        print(title)
        print("| night | machine | tron build | decode TPS per user (mean) | std dev TPS | TTFT ms | prefill tok/s "
              "| perf test outcome (Talos testruns) | functional pass/fail | soak errors | session ended UTC | watch copy |")
        print("|---|---|---|---|---|---|---|---|---|---|---|---|")
        for r in rows:
            rec, state = r[label], r[label + "_state"]
            if state == "ok":
                cells = [rec["tps"], rec["sd"], str(rec["ttft"]), str(rec["prefill"])]
            else:
                cells = [state.upper() + (": " + rec["raw"] if rec else ""), "-", "-", "-"]
            print("| %s | %s (%s) | %s | %s | %s | %s | %s | %s | %s/%s | %s | %s | %s |" % (
                r["date"], r["dut"], MACHINES[r["dut"]], r["tron_version"], cells[0], cells[1], cells[2], cells[3],
                r["perf_outcome"], r["functional_pass"], r["functional_fail"], r["soak_errors"],
                (r["ended"] or "-")[5:16], r["watch"]))

    table("glimmer", "TABLE 1: Muse Glimmer 30B tp4, 8 users (field %r)" % GLIMMER)
    table("llama32", "TABLE 2: llama-3.1-8b tp2, 32 users (field %r)" % LLAMA32)

    print()
    print("CHECKS")
    for r in rows:
        notes = []
        if r["name_date"] != r["date"]:
            notes.append("name date %s differs from start date" % r["name_date"])
        if r["failed_fields"]:
            notes.append("FAILED fields: %s" % r["failed_fields"])
        bad = {k: v for k, v in r["testrun_outcomes"].items() if k != "pass"}
        if bad:
            notes.append("testrun outcomes other than pass: %s" % bad)
        if set(r["testruns_named"]) != {"perf.test_performance", "mmlu_pro.test_mmlu"}:
            notes.append("named testruns: %s" % r["testruns_named"])
        for label in ("glimmer", "llama32"):
            if r[label + "_state"] == "ok":
                continue
            notes.append("%s: %s" % (label, r[label + "_state"]))
        print("  %s %-13s start %s end %s uuid %s cfg-glimmer[%s] %s" % (
            r["date"], r["dut"], r["started"][11:16], (r["ended"] or "-")[5:16], r["uuid"],
            (r["glimmer"] or {}).get("cfg", "-"), ("; ".join(notes) or "ok")))
    # one session per night and machine
    seen = {}
    for r in rows:
        seen.setdefault((r["date"], r["dut"]), []).append(r["uuid"])
    dup = {k: v for k, v in seen.items() if len(v) > 1}
    print("  nights with more than one session per machine:", dup or "none")
    if rows:
        d0 = dt.date.fromisoformat(rows[0]["date"])
        d1 = dt.date.fromisoformat(rows[-1]["date"])
        d0 = min(d0, dt.date.fromisoformat(first))
        missing = []
        d = d0
        while d <= d1:
            for dut in MACHINES:
                if (d.isoformat(), dut) not in seen:
                    missing.append((d.isoformat(), dut))
            d += dt.timedelta(days=1)
        print("  missing nights from %s to %s:" % (d0, d1), missing or "none")
    print("  environment values seen:")
    for dut in MACHINES:
        env = {}
        for r in rows:
            if r["dut"] == dut:
                env.setdefault((r["platformd"], r["bitfile"], r["test_project"][:12],
                                (r["glimmer"] or {}).get("cfg"), (r["llama32"] or {}).get("cfg")), []).append(r["date"])
        for k, v in env.items():
            print("   ", dut, "platformd", k[0], "bitfile", k[1], "systems_test", k[2], "nights", v[0], "..", v[-1],
                  "(%d)" % len(v))
            print("       glimmer cfg:", k[3])
            print("       llama32 cfg:", k[4])


if __name__ == "__main__":
    main()

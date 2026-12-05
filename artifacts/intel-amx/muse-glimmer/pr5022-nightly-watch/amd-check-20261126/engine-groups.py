#!/usr/bin/env python3
"""Decode rates of the fastest and of the slowest group of users of a nightly performance test, per round, read from
the per-sample metrics of Talos.

Words: Talos = the CI result service. Engine = one copy of a model on its own FPGA cards (a model on 4 cards has
2 engines on an 8-card machine, a model on 2 cards has 4). TPS = tokens per second per user. Cell = one model with
one number of users. Window = one sample of Talos: the rate of one user over 16 generated tokens.

Why: the nightly summary gives one mean per series. The users of one engine generate in step, so they show the same
rate. The script sorts the users of one round by rate and cuts them in equal groups, one group per engine.

Limits of this read-out:
  - The samples carry no engine ID. The groups are ranks: "the fastest group of this round". A group is the users of
    one engine only when the engines differ by more than the spread inside an engine. The script cannot say which
    engine or which CPU socket a group is. That needs the request routing or the engine logs.
  - The number of engines is an input. The script checks the number of users of every round against the cell. It
    cannot check the number of engines. That number comes from the record of the session (the engine processes).

Per night and cell the script prints and stores:
  rounds, rejected  rounds used, and rounds left out because their user count differs from the cell
  mean              mean over the used rounds and their users (the rate of a user = mean of its windows)
  top, bottom       mean over the rounds of the fastest group and of the slowest group
  top_sd, bottom_sd standard deviation of that group over the rounds
  gap               top - bottom
  win_p05, win_p50, win_p95   5th, 50th and 95th percentile of all windows of the cell
  win_low_share     share of the windows that are more than 3 % below win_p50 (a slow window). A window is the time
                    of 16 tokens as a whole, so it does not give the length of a single pause inside it
  win_low_n         number of these slow windows
  win_min           rate of the slowest window. 16 / win_min is the longest time that 16 tokens took
  win_mean, win_mean_not_low   mean of all windows, and mean of the windows that are not slow

Source: GET http://talos:5000/sessions/<uuid>/metrics (about 17 MB per session, read-only). The script keeps only
the entries of type "tps" in <cache folder>/<machine>-<uuid>.tps.json.

Usage: python3 -B engine-groups.py <machine> <cache folder> <first date YYYY-MM-DD> <last date> [cells]
  cells: comma list of name=model:users:engines. users = users of the cell in total, as Talos stores them.
  Default (the two nightly series on a machine with 8 cards):
    glimmer=ingested-meta-models--Muse-Glimmer-30B-tp4:8:2,llama32=llama-3.1-8b-instruct-good-tp2:32:4
  On a machine with 4 cards the same cells are ...:4:1 and ...:16:2.
"""
import json
import statistics
import sys
import time
import urllib.request
from pathlib import Path

TALOS_API = "http://talos:5000"
NIGHTS = Path(__file__).resolve().parent.parent / "data" / "nights.json"
DEFAULT_CELLS = ("glimmer=ingested-meta-models--Muse-Glimmer-30B-tp4:8:2,"
                 "llama32=llama-3.1-8b-instruct-good-tp2:32:4")


def tps_entries(machine, uuid, cache):
    f = cache / ("%s-%s.tps.json" % (machine, uuid))
    if not f.exists():
        with urllib.request.urlopen("%s/sessions/%s/metrics" % (TALOS_API, uuid), timeout=600) as r:
            entries = json.loads(r.read())["entries"]
        keep = [{k: e.get(k) for k in ("model", "n_users", "round", "user", "sequence_length", "tps", "timestamp")}
                for e in entries if e.get("type") == "tps"]
        f.write_text(json.dumps(keep))
    return json.loads(f.read_text())


def percentile(values, q):
    v = sorted(values)
    k = (len(v) - 1) * q
    lo = int(k)
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (k - lo)


def groups(entries, model, users, engines):
    """Per round: the mean rate of each group of users, fastest group first. Also the rounds that were left out."""
    per = {}
    for e in entries:
        if e["model"] == model and str(e["n_users"]) == str(users):
            per.setdefault(e["round"], {}).setdefault(e["user"], []).append(e["tps"])
    used, rejected = {}, {}
    for rnd, by_user in sorted(per.items()):
        if len(by_user) != users or users % engines:
            rejected[rnd] = len(by_user)  # a round with a missing or an extra user is not counted
            continue
        rates = sorted((statistics.fmean(v) for v in by_user.values()), reverse=True)
        size = users // engines
        used[rnd] = [statistics.fmean(rates[i * size:(i + 1) * size]) for i in range(engines)]
    return used, rejected


def main():
    machine, cache, first, last = sys.argv[1], Path(sys.argv[2]), sys.argv[3], sys.argv[4]
    cells = {}
    for item in (sys.argv[5] if len(sys.argv) > 5 else DEFAULT_CELLS).split(","):
        name, spec = item.split("=")
        model, users, engines = spec.rsplit(":", 2)
        cells[name] = (model, int(users), int(engines))
    cache.mkdir(parents=True, exist_ok=True)
    nights = sorted((n for n in json.loads(NIGHTS.read_text()).values() if n.get("dut") == machine),
                    key=lambda n: n["started"])
    rows = []
    for n in nights:
        date = time.strftime("%Y-%m-%d", time.gmtime(n["started"]))
        if not first <= date <= last:
            continue
        try:
            entries = tps_entries(machine, n["uuid"], cache)
        except Exception as e:
            print(date, n["uuid"], "metrics not read:", e)
            continue
        row = {"night": date, "uuid": n["uuid"], "tron": n.get("tron_version")}
        for name, (model, users, engines) in cells.items():
            used, rejected = groups(entries, model, users, engines)
            if not used:
                if rejected:
                    print(date, name, "no round has %d users; user counts seen: %s" % (users, sorted(set(rejected.values()))))
                continue
            top, bottom = [v[0] for v in used.values()], [v[-1] for v in used.values()]
            windows = [e["tps"] for e in entries if e["model"] == model and str(e["n_users"]) == str(users)]
            p50 = percentile(windows, 0.5)
            not_low = [x for x in windows if x >= 0.97 * p50]
            row[name] = {"model": model, "users": users, "engines": engines,
                         "rounds": len(used), "rejected": {str(r): c for r, c in rejected.items()},
                         "mean": statistics.fmean(x for v in used.values() for x in v),
                         "top": statistics.fmean(top), "bottom": statistics.fmean(bottom),
                         "top_sd": statistics.pstdev(top), "bottom_sd": statistics.pstdev(bottom),
                         "gap": statistics.fmean(top) - statistics.fmean(bottom),
                         "win_n": len(windows), "win_p05": percentile(windows, 0.05), "win_p50": p50,
                         "win_p95": percentile(windows, 0.95),
                         "win_low_share": sum(1 for x in windows if x < 0.97 * p50) / len(windows),
                         "win_low_n": len(windows) - len(not_low), "win_min": min(windows),
                         "win_mean": statistics.fmean(windows), "win_mean_not_low": statistics.fmean(not_low),
                         "blocks": {str(r): [round(x, 3) for x in v] for r, v in used.items()}}
        rows.append(row)
        print(date, (n.get("tron_version") or "").split("-")[-1], " | ".join(
            "%s rounds %d (rejected %d) mean %.2f top %.2f (sd %.2f) bottom %.2f (sd %.2f) gap %.2f, windows p05 %.2f p50 %.2f "
            "p95 %.2f low %.2f %% (%d of %d) slowest %.2f" % (
                k, row[k]["rounds"], len(row[k]["rejected"]), row[k]["mean"], row[k]["top"], row[k]["top_sd"],
                row[k]["bottom"], row[k]["bottom_sd"], row[k]["gap"], row[k]["win_p05"], row[k]["win_p50"],
                row[k]["win_p95"], 100 * row[k]["win_low_share"], row[k]["win_low_n"], row[k]["win_n"],
                row[k]["win_min"])
            for k in cells if k in row))
    out = Path(__file__).resolve().parent / ("engine-groups-%s.json" % machine)
    old = {r["night"]: r for r in json.loads(out.read_text())} if out.exists() else {}
    old.update({r["night"]: r for r in rows})
    out.write_text(json.dumps([old[k] for k in sorted(old)], indent=1))
    print("wrote", out)


main()

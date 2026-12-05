#!/usr/bin/env python3
"""Check whether the slowest-user rate of a nightly performance test is a real slow user or a measuring error of the
test tool.

Words: Talos = the CI result service. TPS = tokens per second per user. Engine = one copy of a model on its own FPGA
cards. The users of one engine generate in step, so they show the same rate. User-round = one request of one user in
one round (the Muse Glimmer test has 8 users and 10 rounds, so 80 user-rounds). Chunk = one message of the token
stream from the server. Capture stretch = the generated tokens 896 to 1024 that the test tool times.

How the test tool measures (testlib/tps.py of positron-ai/systems_test, function get_tps_sample, read at commit
d9cc5be014ac on 2026-11-30):
  - Every chunk carries the number of tokens generated so far.
  - The clock of the capture stretch starts at the chunk whose count is 896, or at the first chunk above 896.
  - It stops at the first chunk whose count is 1024 or more.
  - The rate of the user-round is always 128 tokens / that time. The tool does not use the real counts.
  - So a chunk that carries several tokens over a mark gives a wrong rate. Over the end mark by j tokens: the time of
    128 + j tokens is counted as 128 tokens, and the rate reads low by the factor 128 / (128 + j). Over the start mark
    by j tokens: the rate reads high by 128 / (128 - j).
  - The slowest-user rate of the nightly report is the smallest of these rates over all user-rounds.
  - The tool also stores one sample per 16 tokens inside the stretch (type "tps", with the token count and the rate
    of these 16 tokens). A sample is taken only while the count is 1024 or less. A regular row of samples that ends at
    count 1008 therefore shows that the count passed 1024 inside one chunk.

What the script prints per night:
  mean, min     mean and smallest rate of the user-rounds, from the summary entry that the test tool stored
  single rates  every user-round whose rate has no other rate of its round within 0.3 TPS. Users of one engine show
                the same rate (they differ by about 0.03 TPS), so a single rate is not an engine effect.
                "tokens" is the count error that explains the difference: 128 * (rate of the group / single rate - 1).
                A value near a whole number supports the reading as a count error.
  jump          user-rounds whose stored samples show a chunk of several tokens: a step other than 16 tokens between
                samples, a first sample not at count 928, or a missing sample at count 1024.

Limits:
  - The summary entry lists the rates in the order in which the users finished, without user numbers. The script
    pairs a single rate with a user only through the stored samples (which user of that round has a jump).
  - The size of a jump over the end mark is not stored. "tokens" is computed from the rates.

Source: GET http://talos:5000/sessions/<uuid>/metrics (about 17 MB per session, read-only). The script keeps the
entries of one model in <cache folder>/<machine>-<date>.glimmer-all.json.

Usage: python3 -B slowest-user-check.py <machine> <cache folder> <first date YYYY-MM-DD> <last date> [model] [users]
  Default model: ingested-meta-models--Muse-Glimmer-30B-tp4, default users: 8.
"""
import json
import statistics
import sys
import time
import urllib.request
from pathlib import Path

TALOS_API = "http://talos:5000"
NIGHTS = Path(__file__).resolve().parent / "data" / "nights.json"
DEFAULT_MODEL = "ingested-meta-models--Muse-Glimmer-30B-tp4"
START_CAPTURE = 896
END_CAPTURE = 1024
SAMPLE_INTERVAL = 16
CAPTURE_TOKENS = END_CAPTURE - START_CAPTURE
FIRST_STORED_COUNT = START_CAPTURE + 2 * SAMPLE_INTERVAL
SINGLE_TPS = 0.3


def entries(machine, date, uuid, cache, model, users):
    f = cache / ("%s-%s.glimmer-all.json" % (machine, date))
    if model != DEFAULT_MODEL or users != 8:
        f = cache / ("%s-%s.%s-%d.json" % (machine, date, model, users))
    if not f.exists():
        with urllib.request.urlopen("%s/sessions/%s/metrics" % (TALOS_API, uuid), timeout=600) as r:
            src = json.loads(r.read())["entries"]
        keep = [e for e in src if model in str(e.get("model", "")) and (
            (e.get("type") in ("tps", "ttft") and str(e.get("n_users")) == str(users)) or
            (e.get("type") == "score2" and e.get("score_type") == "perf"))]
        f.write_text(json.dumps(keep))
    return json.loads(f.read_text())


def single_rates(rates, users):
    """Rates that have no other rate of their round within SINGLE_TPS, with the group they most likely belong to."""
    found = []
    for rnd in range(len(rates) // users):
        vals = rates[rnd * users:(rnd + 1) * users]
        alone = [i for i, v in enumerate(vals) if all(abs(v - w) > SINGLE_TPS for j, w in enumerate(vals) if j != i)]
        rest = sorted(v for i, v in enumerate(vals) if i not in alone)
        groups = []
        for v in rest:
            if groups and v - groups[-1][-1] <= SINGLE_TPS:
                groups[-1].append(v)
            else:
                groups.append([v])
        for i in alone:
            v = vals[i]
            best = None
            for g in groups:
                ref = statistics.mean(g)
                tokens = CAPTURE_TOKENS * (ref / v - 1)
                # the right group is the one that makes the count error closest to a whole number of tokens
                miss = abs(tokens - round(tokens))
                if best is None or miss < best[0]:
                    best = (miss, ref, tokens, len(g))
            found.append({"round": rnd, "rate": v, "group_rate": best[1] if best else None,
                          "tokens": best[2] if best else None, "group_size": best[3] if best else 0,
                          "groups": [(len(g), statistics.mean(g)) for g in groups]})
    return found


def jumps(ents):
    """User-rounds whose stored samples show a chunk of several tokens."""
    ttft = {(e["round"], e["user"]): e for e in ents if e.get("type") == "ttft"}
    win = {}
    for e in ents:
        if e.get("type") == "tps":
            win.setdefault((e["round"], e["user"]), []).append(e)
    found = []
    for key in sorted(win):
        w = sorted(win[key], key=lambda e: e["timestamp"])
        prompt = ttft.get(key, {}).get("prompt_tokens")
        if prompt is None:
            continue
        counts = [e["sequence_length"] - prompt for e in w]
        steps = [b - a for a, b in zip(counts, counts[1:])]
        regular = counts[0] == FIRST_STORED_COUNT and all(s == SAMPLE_INTERVAL for s in steps)
        end_missing = counts[-1] + SAMPLE_INTERVAL <= END_CAPTURE
        if regular and not end_missing:
            continue
        what = []
        if counts[0] != FIRST_STORED_COUNT:
            what.append("first sample at count %d" % counts[0])
        what += ["step of %d tokens" % s for s in steps if s != SAMPLE_INTERVAL]
        if end_missing:
            what.append("no sample at count %d: the count passed %d inside one chunk"
                        % (counts[-1] + SAMPLE_INTERVAL, END_CAPTURE))
        found.append({"round": key[0], "user": key[1], "what": what, "end_missing": end_missing,
                      "window_mean": statistics.mean(e["tps"] for e in w)})
    return found, len(win)


def main():
    machine, cache = sys.argv[1], Path(sys.argv[2])
    first, last = sys.argv[3], sys.argv[4]
    model = sys.argv[5] if len(sys.argv) > 5 else DEFAULT_MODEL
    users = int(sys.argv[6]) if len(sys.argv) > 6 else 8
    cache.mkdir(parents=True, exist_ok=True)
    nights = []
    for v in json.loads(NIGHTS.read_text()).values():
        date = time.strftime("%Y-%m-%d", time.gmtime(v["started"]))
        if v["dut"] == machine and first <= date <= last:
            nights.append((date, v["uuid"], v["tron_version"]))
    out = []
    for date, uuid, build in sorted(nights):
        ents = entries(machine, date, uuid, cache, model, users)
        summary = [e for e in ents if e.get("type") == "score2"]
        if len(summary) != 1 or not summary[0].get("tps_results"):
            print("%s %s: no summary entry with the rates of the user-rounds (%d found)" % (date, build, len(summary)))
            continue
        rates = summary[0]["tps_results"]
        singles = single_rates(rates, users)
        jump, n_user_rounds = jumps(ents)
        low = min(rates)
        low_is_single = any(s["rate"] == low for s in singles)
        print("%s %s: %d user-rounds, mean %.2f TPS, min %.2f TPS (%s), smallest rate that is not single %.2f TPS"
              % (date, build, len(rates), statistics.mean(rates), low,
                 "a single rate" if low_is_single else "not a single rate",
                 min(r for r in rates if all(r != s["rate"] for s in singles))))
        for s in singles:
            if s["group_rate"] is None:
                print("    single rate: round %d, %.2f TPS, no group to compare with" % (s["round"], s["rate"]))
                continue
            print("    single rate: round %d, %.2f TPS, group of %d users at %.2f TPS, difference %+.2f TPS = %+.2f tokens"
                  % (s["round"], s["rate"], s["group_size"], s["group_rate"], s["rate"] - s["group_rate"], s["tokens"]))
        print("    jump: %d of %d user-rounds%s" % (len(jump), n_user_rounds, ":" if jump else ""))
        for j in jump:
            print("        round %d user %d (mean of its samples %.2f TPS): %s"
                  % (j["round"], j["user"], j["window_mean"], ", ".join(j["what"])))
        out.append({"date": date, "build": build, "mean": statistics.mean(rates), "min": low,
                    "min_is_single": low_is_single, "single_rates": singles, "jumps": jump})
    f = Path(__file__).resolve().parent / ("slowest-user-check-%s.json" % machine)
    f.write_text(json.dumps(out, indent=1))
    print("wrote", f)


if __name__ == "__main__":
    main()

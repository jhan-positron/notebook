#!/usr/bin/env python3
"""amd-regress-20261127: the load of the nightly performance test for hand-started rinzler engines (level L2 of
status/debug-amd-regression.md).

Copy of 2026-12-03 for exec/intel-amd-followup-20261203/a07. One addition: every request row also holds three
clock times in seconds since 1970 (t0_epoch = the request was sent, first_epoch = its first chunk arrived,
last_epoch = its last chunk arrived). The read-out of the K-row capture needs them to check that every
measurement window lies inside the generation phase of one round. The load itself is unchanged.

Words: tron = the inference program under test. rinzler = its production server, here started by hand from a
nightly package (l2-start.sh). Engine = one rinzler process with its own FPGA cards. User = one request stream.
Round = all users send one request at the same time. TPS = decode tokens per second per user. TTFT = time to first
token. Capture interval = the generated tokens START to END of a request (896 to 1024 in the nightly).
Window = the rate of one user over 16 generated tokens inside the capture interval.

The script rebuilds the measurement of testlib/tps.py of the nightly test project (systems_test, commit d9cc5be)
with the Python standard library:
  - one process per user, a streamed chat request with ignore_eos and with the token counts in every chunk,
  - user i starts i x 0.1 s after the start of the round,
  - the rate of a request is (END - START) / (time between the chunk with START tokens and the chunk with END
    tokens), and the value of a run is the mean of these rates over all requests,
  - a window sample is taken every 16 tokens from START + 16 to END.
Differences from the nightly: the prompt is a list of random English words, not a conversation of the nightly's
data set. Its length is set by a calibration request (the server reports the prompt tokens). The requests go to the
engine ports directly, user i to engine i modulo the number of engines. The nightly sends them through a proxy.

Usage: python3 -B l2-load.py --engines 127.0.0.1:13000,127.0.0.1:13001 --model <served name> --users 8 --rounds 4
           --prompt-length 1024 --generate-length 1536 --out <file.json>
"""
import argparse
import http.client
import json
import multiprocessing as mp
import random
import statistics
import sys
import time

WORDS = ("time year people way day man thing woman life child world school state family student group country "
         "problem hand part place case week company system program question work government number night point home "
         "water room mother area money story fact month lot right study book eye job word business issue side kind "
         "head house service friend father power hour game line end member law car city community name president "
         "team minute idea kid body information back parent face others level office door health person art war "
         "history party result change morning reason research girl guy moment air teacher force education").split()


def stream(host, port, body):
    """Send one streamed chat request. Yield (arrival time, chunk) for every data chunk."""
    conn = http.client.HTTPConnection(host, port, timeout=1800)
    conn.request("POST", "/v1/chat/completions", body=json.dumps(body),
                 headers={"Content-Type": "application/json", "Accept": "text/event-stream"})
    resp = conn.getresponse()
    if resp.status != 200:
        raise RuntimeError("HTTP %d from %s:%d: %s" % (resp.status, host, port, resp.read(300)))
    for raw in resp:
        if not raw.startswith(b"data: "):
            continue
        data = raw[6:].strip()
        if data == b"[DONE]":
            break
        yield time.perf_counter(), json.loads(data)
    conn.close()


def body_of(model, text, max_tokens):
    return {"model": model, "messages": [{"role": "user", "content": text}], "max_tokens": max_tokens, "stream": True,
            "stop": None, "ignore_eos": True, "stream_options": {"include_usage": True, "include_continuous_usage": True}}


def prompt_text(n_words, seed):
    return " ".join(random.Random(seed).choices(WORDS, k=n_words))


def prompt_tokens_of(host, port, model, n_words, seed):
    for _, chunk in stream(host, port, body_of(model, prompt_text(n_words, seed), 1)):
        if chunk.get("usage"):
            return chunk["usage"]["prompt_tokens"]
    raise RuntimeError("no usage in the calibration answer")


def calibrate(host, port, model, target):
    """Number of random words whose prompt has about `target` tokens (the chat template included)."""
    n = target
    for _ in range(5):
        got = prompt_tokens_of(host, port, model, n, 987654321)
        if abs(got - target) <= max(2, target // 500):
            break
        n = max(1, round(n * target / got))
    return n, got


def one_request(host, port, model, text, a):
    """The measurement of get_tps_sample of testlib/tps.py for one request."""
    t0 = time.perf_counter()
    w0 = time.time()
    it = stream(host, port, body_of(model, text, a.generate_length))
    t_first, first = next(it)
    usage = first.get("usage") or {}
    out = {"ttft": t_first - t0, "prompt_tokens": usage.get("prompt_tokens"),
           "cached_tokens": (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0), "windows": []}
    count = usage.get("completion_tokens", 0)
    first_count, capture_start, capture_duration = count, 0.0, 0.0
    last_sampled, prev_sample_time, t_last = a.start_capture, 0.0, t_first
    for now, chunk in it:
        usage = chunk.get("usage")
        if usage and usage.get("completion_tokens", 0) > 0:
            count = usage["completion_tokens"]
        if not chunk.get("choices"):
            continue
        if count == a.start_capture:
            capture_start = now
        elif count > a.start_capture and capture_start == 0:
            capture_start = now
            last_sampled = count
        elif count >= a.end_capture and capture_duration == 0:
            capture_duration = now - capture_start
        if count <= a.end_capture and count >= a.sample_interval + last_sampled:
            if prev_sample_time > 0:
                out["windows"].append((count - last_sampled) / (now - prev_sample_time))
            last_sampled, prev_sample_time = count, now
        t_last = now
    if count < a.generate_length:
        raise RuntimeError("the server stopped at %d of %d generated tokens" % (count, a.generate_length))
    if capture_duration == 0:
        raise RuntimeError("no capture interval")
    out["tps"] = (a.end_capture - a.start_capture) / capture_duration
    out["tps_all_tokens"] = (count - first_count) / (t_last - t_first)
    out["completion_tokens"] = count
    out["t0_epoch"], out["first_epoch"], out["last_epoch"] = w0, w0 + (t_first - t0), w0 + (t_last - t0)
    return out


def worker(index, engines, a, n_words, barrier, results):
    host, port = engines[index % len(engines)]
    for rnd in range(a.rounds):
        try:
            barrier.wait(timeout=3600)
            time.sleep(index * a.stagger)
            r = one_request(host, port, a.model, prompt_text(n_words, 1000003 * rnd + index + a.seed), a)
            r.update(user=index, round=rnd, engine="%s:%d" % (host, port))
            results.put(r)
        except Exception as err:  # a failed request ends the run: the parent sees the error entry
            results.put({"user": index, "round": rnd, "engine": "%s:%d" % (host, port), "error": repr(err)})
            barrier.abort()
            return


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--engines", required=True)
    p.add_argument("--model", required=True)
    p.add_argument("--users", type=int, required=True)
    p.add_argument("--rounds", type=int, default=4)
    p.add_argument("--prompt-length", type=int, default=1024)
    p.add_argument("--generate-length", type=int, default=1536)
    p.add_argument("--start-capture", type=int, default=896)
    p.add_argument("--end-capture", type=int, default=1024)
    p.add_argument("--sample-interval", type=int, default=16)
    p.add_argument("--stagger", type=float, default=0.1)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    engines = [(e.rsplit(":", 1)[0], int(e.rsplit(":", 1)[1])) for e in a.engines.split(",")]
    # warm-up: one short request per engine (the first request of an engine pays for its start)
    for host, port in engines:
        for _ in stream(host, port, body_of(a.model, "Say hello.", 16)):
            pass
    n_words, got = calibrate(engines[0][0], engines[0][1], a.model, a.prompt_length)
    print("prompt: %d random words give %d prompt tokens (target %d)" % (n_words, got, a.prompt_length), flush=True)
    barrier, results = mp.Barrier(a.users), mp.Queue()
    procs = [mp.Process(target=worker, args=(i, engines, a, n_words, barrier, results)) for i in range(a.users)]
    for pr in procs:
        pr.start()
    rows = []
    while len(rows) < a.users * a.rounds:
        try:
            r = results.get(timeout=5)
        except Exception:
            if not any(pr.is_alive() for pr in procs):
                break
            continue
        rows.append(r)
        if "error" in r:
            break
    for pr in procs:
        pr.join(timeout=10)
        if pr.is_alive():
            pr.terminate()
    errors = [r for r in rows if "error" in r]
    good = [r for r in rows if "error" not in r]
    summary = {"model": a.model, "users": a.users, "rounds": a.rounds, "engines": a.engines, "requests": len(good),
               "errors": errors, "prompt_words": n_words, "complete": not errors and len(good) == a.users * a.rounds}
    if good:
        summary.update(
            tps=statistics.fmean(r["tps"] for r in good), tps_all_tokens=statistics.fmean(r["tps_all_tokens"] for r in good),
            ttft=statistics.fmean(r["ttft"] for r in good), prompt_tokens=statistics.fmean(r["prompt_tokens"] for r in good),
            cached_tokens=max(r["cached_tokens"] for r in good),
            per_engine={e: statistics.fmean(r["tps"] for r in good if r["engine"] == e) for e in sorted(set(r["engine"] for r in good))},
            per_round=[statistics.fmean(r["tps"] for r in good if r["round"] == k) for k in sorted(set(r["round"] for r in good))])
    with open(a.out, "w") as f:
        json.dump({"summary": summary, "requests": rows, "args": vars(a)}, f, indent=1)
    if good:
        print("L2-LOAD %s: %d of %d requests, mean %.3f TPS in the capture interval (%.3f TPS over all tokens), TTFT %.2f s, "
              "prompt tokens %.0f, cached %d, per engine %s, per round %s" % (
                  "COMPLETE" if summary["complete"] else "INCOMPLETE", len(good), a.users * a.rounds, summary["tps"],
                  summary["tps_all_tokens"], summary["ttft"], summary["prompt_tokens"], summary["cached_tokens"],
                  " ".join("%s=%.3f" % kv for kv in summary["per_engine"].items()),
                  " ".join("%.3f" % v for v in summary["per_round"])), flush=True)
    for e in errors:
        print("L2-LOAD ERROR user %s round %s: %s" % (e["user"], e["round"], e["error"]), flush=True)
    sys.exit(0 if summary["complete"] else 1)


if __name__ == "__main__":
    main()

#!/usr/bin/env bash
# icap-smoke-check.sh - read the smoke run of the Intel capture (run H__E__p95000) at the desk, before the real
# chain starts. It runs on the agent machine, never on delphi-3b35.
# It prints the checks of the run (tables 0 and 1 of icap_readout.py) and the three numbers that the rule of the
# record uses to decide on a change before the chain:
#   margin   the smallest distance of a window to the edge of the generation phase of its round. Below 2 s: shift
#            the windows in specs/icap.spec.
#   lists    the samples per list. Above about 2,000,000: raise the count between two samples in events-gnr.txt
#            (list kld) or lower KMEM_HZ (list kmem). Below 10,000 K-row loads in kmem: the rule is not met.
#   check    all-loads samples x their count between two samples, against the counted loads. Outside 0.90 to 1.05:
#            samples were lost or the count ran only a part of the window.
# Words: tron = the inference program under test. Build E = its probe build. Window = 12 s inside one round of
# the load. kmem, kld = the two sample lists of window 4 (see icap_readout.py).
set -u
X=/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203
R=${ICAP_RESULTS:-/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35}/tron-cap   # ICAP_RESULTS: another folder, for the desk test
E=/home/jhan/workspace/ai-runs/amd-fix-20261128-stage/unpacked/swdbuild.e-311138e0/opt/positron/bin/rinzler
RUN=${1:-H__E__p95000}
date -u +"%FT%TZ smoke check of $RUN"
[ -e "$R/queue-icapsmoke.done" ] || { echo "NOT READ: no end marker $R/queue-icapsmoke.done"; exit 9; }
echo "queue icapsmoke ended with: $(cat "$R/queue-icapsmoke.done")"
grep -h "^RUN-\|^L2-LOAD\|RUN-ABORTED\|messages of perf record\|counted less than\|^kmem engine\|^kld engine\|^load wall" "$R/l2/$RUN.txt" 2>/dev/null | cut -c1-700
# ICAP_WORK=tokens: the fallback work measure of the record (generated tokens inside a window, not the counter fp512)
# shellcheck disable=SC2086
python3 -B "$X/icap/icap_readout.py" --l2 "$R/l2" --binary "$E" --slow "$RUN" ${ICAP_WORK:+--work $ICAP_WORK} --json "$R/icap-smoke-readout.json" \
  >"$R/icap-smoke-readout.txt" 2>"$R/icap-smoke-readout.err"
echo "read-out exit $?, text $R/icap-smoke-readout.txt"
[ -s "$R/icap-smoke-readout.err" ] && head -5 "$R/icap-smoke-readout.err"
sed -n '/^== 0\./,/^== 2\./p' "$R/icap-smoke-readout.txt" | grep -v "^== 2\." | cut -c1-260
sed -n '/^PROBLEMS/,$p' "$R/icap-smoke-readout.txt" | cut -c1-300
python3 -B - "$R/icap-smoke-readout.json" "$RUN" <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); run = sys.argv[2]
w = d["runs"][run]["windows"]
m = [min(x["margin"]) for x in w.values() if x.get("margin")]
print("margin: %d of %d windows lie inside a round; smallest margin %s s (rule: at least 2 s)" % (
    len(m), len(w), "%.1f" % min(m) if m else "n/a"))
km = d.get("kmem", {}).get(run)
if km:
    print("list kmem: %d samples, %d K-row loads (rule: at most about 2,000,000 samples, at least 10,000 K-row loads)" % (
        km["tot"].get("all_n", 0), km["cls"].get("k", {}).get("n", 0)))
kl = d.get("kld", {}).get(run)
if kl:
    tot = 0
    for e, x in sorted(kl["events"].items()):
        n = x["tot"].get("all_n", 0); tot += n
        print("list kld, event %s: %d samples, %d at the K-row loads" % (e, n, x["cls"].get("k", 0)))
    print("list kld: %d samples in all (rule: at most about 2,000,000)" % tot)
sc = d.get("scale", {}).get(run)
if sc:
    print("check: samples x count / counted loads = %.3f (rule: 0.90 to 1.05); K share %.2f %%; work measure (%s) per K-row read %.5g; K-row reads per generated token %.0f" % (
        sc["check"], 100 * sc["k_share"], d.get("work_mode"), sc["factor"], sc["reads_per_token"] or float("nan")))
PY

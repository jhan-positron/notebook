#!/usr/bin/env bash
# icap-readout-all.sh - the read-outs of the Intel capture (record ../intel-capture.md). It runs at the desk (on
# the agent machine), never on delphi-3b35. It reads the shared results folder and writes text and JSON beside
# the results.
#   bash icap-readout-all.sh          both parts
#   bash icap-readout-all.sh A        part A: tron build E, 4 runs of the queue "icap"
#   bash icap-readout-all.sh B        part B: kvhello, counters at level 1 and level 2, load samples at level 1
# A part without its end marker is not read.
# Words: tron = the inference program under test. Build E = its probe build (array offsets from the environment).
# kvhello = the small test program of ../hello that imitates tron's attention kernel.
set -u
X=/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203
R=${ICAP_RESULTS:-/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35}   # ICAP_RESULTS: another folder, for the desk test
E=/home/jhan/workspace/ai-runs/amd-fix-20261128-stage/unpacked/swdbuild.e-311138e0/opt/positron/bin/rinzler
SLOW=${ICAP_SLOW:-H__E__p95001,H__E__p95004}; FAST=${ICAP_FAST:-H__E__p95002,H__E__p95003}
# ICAP_WORK=tokens: the fallback work measure of the record (generated tokens inside a window, not the counter fp512)
WORK_OPT=${ICAP_WORK:+--work $ICAP_WORK}
date -u +"%FT%TZ read-outs of the Intel capture"
for p in ${*:-A B}; do
  case $p in
    A)
      T=$R/tron-cap
      [ -e "$T/queue-icap.done" ] || { echo "part A: NOT READ, no end marker $T/queue-icap.done"; continue; }
      echo "part A: the queue icap ended with: $(cat "$T/queue-icap.done")"
      # shellcheck disable=SC2086
      python3 -B "$X/icap/icap_readout.py" --l2 "$T/l2" --binary "$E" --slow "$SLOW" --fast "$FAST" $WORK_OPT \
        --json "$T/icap-readout.json" >"$T/icap-readout.txt" 2>"$T/icap-readout.err"
      echo "part A: read-out exit $?, text $T/icap-readout.txt, JSON $T/icap-readout.json"
      [ -s "$T/icap-readout.err" ] && { echo "part A: error output of the read-out:"; head -5 "$T/icap-readout.err"; }
      grep "^VERDICT\|^PROBLEMS" "$T/icap-readout.txt" | cut -c1-600
      ;;
    B)
      H=$R/hello-cap
      [ -e "$H/chain-cap.done" ] || { echo "part B: NOT READ, no end marker $H/chain-cap.done"; continue; }
      echo "part B: the kvhello chain ended with: $(cat "$H/chain-cap.done")"
      for lv in 1 2; do
        python3 -B "$X/hello/perf_kv_intel_report.py" "$H" c1 "$lv" 2304 --json "$H/perf-c1-L$lv.json" \
          >"$H/perf-c1-L$lv.report.txt" 2>"$H/perf-c1-L$lv.report.err"
        echo "part B: counters level $lv: read-out exit $?, text $H/perf-c1-L$lv.report.txt"
        [ -s "$H/perf-c1-L$lv.report.err" ] && head -5 "$H/perf-c1-L$lv.report.err"
        grep "^VERDICT\|^PROBLEMS" "$H/perf-c1-L$lv.report.txt" | cut -c1-400
      done
      python3 -B "$X/hello/mem_kv_intel_report.py" --slow "$H/mem-m1a-L1-o512,$H/mem-m1b-L1-o512" \
        --fast "$H/mem-m1a-L1-o2304,$H/mem-m1b-L1-o2304" --json "$H/mem-m1-L1.json" \
        >"$H/mem-m1-L1.report.txt" 2>"$H/mem-m1-L1.report.err"
      echo "part B: load samples level 1: read-out exit $?, text $H/mem-m1-L1.report.txt"
      [ -s "$H/mem-m1-L1.report.err" ] && head -5 "$H/mem-m1-L1.report.err"
      grep "^VERDICT\|^PROBLEMS" "$H/mem-m1-L1.report.txt" | cut -c1-600
      ;;
    *) echo "unknown part $p (A or B)" ;;
  esac
done

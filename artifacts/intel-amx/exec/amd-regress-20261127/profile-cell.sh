#!/usr/bin/env bash
# amd-regress-20261127: step 4 of section 5.4 of status/debug-amd-regression.md: a profile of the attention worker
# threads of one engine during the decode of cell G (Muse Glimmer, 2 engines of 4 cards, 4 users each), for one arm.
# Words: arm = one runtron build (x, a, b, y). Engine = one runtron process with its own FPGA cards. Worker = a
# thread of the engine that computes attention on the CPU. perf = the Linux profiler. Sample = perf stops a thread
# after a fixed number of CPU cycles (or instructions) and notes the function that runs. The share of the samples
# of a function is its share of the cycles (or instructions) of the workers.
# The run is a pilot run: perf disturbs the engines a little, so its rate is not counted.
# The profile covers SECONDS seconds, starting 3 s after the prefill of all users ended, on the workers of the
# engine of INSTANCE (default 0,2). Events: cycles and instructions in user mode.
# Inputs (environment): SETTINGS, ARM, RUN (default prof-G__<arm>), SECONDS_PROF (default 8), INSTANCE (default 0,2).
# Outputs in exec/results/amd-regress-20261127/<host>/perf/: <RUN>.report.txt (functions by share, both events),
#   <RUN>.txt (the record: rates of the engines, number of worker threads, sample counts).
set -u
HERE=$(dirname "$(readlink -f "$0")")
. "${SETTINGS:?SETTINGS=<settings file> is required}"
ARM=${ARM:?}; RUN=${RUN:-prof-G__$ARM}; SECS=${SECONDS_PROF:-8}; PINST=${INSTANCE:-0,2}
NAME=amd-regress-20261127
RES=/home/jhan/workspace/intel-AMX/exec/results/$NAME/$HOST/perf
LOCAL=$BINROOT/$NAME
WT=$BINROOT/b35-amxoff-$ARM; BIN=$WT/gen/runtron
MODEL=ingested-meta-models--Muse-Glimmer-30B-tp4
mkdir -p "$RES" "$LOCAL/perf"
exec {LOCK_FD}>"$LOCAL/run.lock"
flock -n "$LOCK_FD" || { echo "another run holds $LOCAL/run.lock"; exit 1; }
python3 -B "$HERE/load-snapshot.py" 5 "$FOREIGN_PROC_LIMIT" "$BUSY_LIMIT" $CARDS >"$RES/$RUN.txt" 2>&1 || { echo "RUN-REFUSED $(tail -1 "$RES/$RUN.txt")"; exit 3; }
pids=""; logs=""
for inst in $INST_TP4; do
  log=$LOCAL/perf/$RUN.i${inst/,/-}.log; logs="$logs $log"
  ( cd "$WT" || exit 97; exec {LOCK_FD}>&-
    exec env -i HOME="$HOME" USER="$(id -un)" PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin SYSTEM_CONFIG="--instance $inst" \
      timeout -k 60 900 "$BIN" stream-generate-text -m "$MODEL" -o --prompt-length 1024 -l 1536 -u 4 --dont-stop --nr_hugepages $((4 * HP_PER_SLICE)) ) >"$log" 2>&1 &
  pids="$pids $!"
done
plog=$LOCAL/perf/$RUN.i${PINST/,/-}.log
for i in $(seq 1 600); do [ "$(grep -c 'Parsing the prompt took' "$plog" 2>/dev/null)" -ge 4 ] && break; sleep 0.5; done
sleep 3
epid=""
for t in $pids; do for p in $(pgrep -P "$t"); do grep -q -- "--instance $PINST" <(tr '\0' ' ' </proc/$p/environ) && epid=$p; done; done
tids=$(ps -L -o tid=,comm= -p "$epid" | awk '$2 ~ /worker$/{print $1}' | paste -sd,)
echo "engine $PINST pid $epid: $(tr ',' '\n' <<<"$tids" | grep -c .) worker threads; profile of $SECS s from $(date -u +%T)" >>"$RES/$RUN.txt"
perf record -q -e cycles:u,instructions:u -F 1500 -t "$tids" -o "$LOCAL/perf/$RUN.data" -- sleep "$SECS" >>"$RES/$RUN.txt" 2>&1
for p in $pids; do wait "$p"; done
python3 -B "$HERE/rtlog.py" --users 4 --len 1536 $logs >>"$RES/$RUN.txt" 2>&1
perf report -i "$LOCAL/perf/$RUN.data" --stdio --sort symbol -F overhead,sample,period 2>/dev/null | grep -v "^$" | cut -c1-260 | head -70 >"$RES/$RUN.report.txt"
echo "binary $BIN sha256 $(sha256sum "$BIN" | cut -c1-16)" >>"$RES/$RUN.txt"
tail -4 "$RES/$RUN.txt" | cut -c1-200; grep -E "^# Samples|self_attention|^ +[0-9.]+%" "$RES/$RUN.report.txt" | head -14 | cut -c1-200

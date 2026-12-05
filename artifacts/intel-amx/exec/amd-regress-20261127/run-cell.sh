#!/usr/bin/env bash
# amd-regress-20261127: ONE run of one cell on one arm, on the AMD test machine of the settings file.
# Level L3 of status/debug-amd-regression.md: runtron with our builds, as a user, without root.
# Words: tron = the inference program under test. runtron = its command-line tool. Arm = one build under test
# (x, a, b, y, or z = a second copy of x). Cell = one model with one load setting. Engine = one runtron process
# with its own FPGA cards (FPGA = the accelerator card). A run starts one engine per entry of INSTANCES, all at the
# same time, and each engine serves USERS users. "--instance k,n" = the k-th of n equal parts of the machine.
#
# What the script does, in this order:
#   1. load snapshot (load-snapshot.py). The run is refused (exit 3) when a card is open, when a process of another
#      account is busy, or when the machine is busy. The limits are in the settings file.
#   2. proof of the binary: its sha256 must equal the value of the arm in the settings file (exit 4 if not).
#   3. the engines start with a fixed, minimal environment (env -i). So the start conditions of the process are the
#      same for every arm and every run. USE_HW_ATTN and TRON_AMX_DISABLE are not set, as in the nightly (est.).
#   4. 3 s after the start: the file that each engine process runs, and its SYSTEM_CONFIG, are recorded.
#   5. after the end: rtlog.py checks that every user of every engine finished (rule 7 of the plan).
# The engine logs are written to the local disk and copied to the results folder after the run.
# The script removes no huge page file. tron keeps one file per card in /dev/hugepages and reuses it in the next
# run. restore-hugepages.sh puts these files back to their state of before the session.
#
# Inputs (environment): SETTINGS (settings file), RUN (run name), ARM, MODEL (model slug with tp2 or tp4),
#   INSTANCES (e.g. "0,2 1,2"), USERS (per engine), PROMPT (prompt length in tokens), LEN (generated tokens),
#   HP (huge pages of 1 GB per engine), EXTRA (more runtron arguments, default none), TMO (seconds, default 1500),
#   SAMPLE=1 (pilot runs only: sample-under-load.py reads the engines once during the decode),
#   TREE (the build tree that the arm runs, default: the arm itself; the page-cache test runs one tree as two arms),
#   PRE (state of the binary file before the start: "evict" = the kernel drops its cached pages, "full" = the whole
#   file is read into the page cache by a process on CPU 0, "fresh0" and "fresh1" = both in this order, with the
#   reading process on a CPU of NUMA node 0 or of node 1; default: nothing is done).
# Outputs in exec/results/amd-regress-20261127/<host>/: rt/<RUN>.i<k>-<n>.log, load/<RUN>.txt, proc/<RUN>.txt and
#   one block in rt-results.txt. Exit code 0 only for a complete run.
set -u
HERE=$(dirname "$(readlink -f "$0")")
. "${SETTINGS:?SETTINGS=<settings file> is required}"
RUN=${RUN:?RUN=<run name> is required}
ARM=${ARM:?ARM=x|a|b|y|z is required}
MODEL=${MODEL:?MODEL=<model slug> is required}
INSTANCES=${INSTANCES:?INSTANCES=<list of k,n> is required}
USERS=${USERS:?}; PROMPT=${PROMPT:?}; LEN=${LEN:?}; HP=${HP:?}
EXTRA=${EXTRA:-}; TMO=${TMO:-1500}; NAME=${NAME:-amd-regress-20261127}
RES=/home/jhan/workspace/intel-AMX/exec/results/$NAME/$HOST
LOCAL=$BINROOT/$NAME
TREE=${TREE:-$ARM}; PRE=${PRE:-}
WT=$BINROOT/b35-amxoff-$TREE
BIN=$WT/gen/runtron
ts() { date -u +%FT%TZ; }
[ "$(hostname)" = "$HOST" ] || { echo "the settings file is for $HOST (here: $(hostname))"; exit 1; }
[ -x "$BIN" ] || { echo "$BIN is missing"; exit 1; }
mkdir -p "$RES/rt" "$RES/load" "$RES/proc" "$RES/rt-failed" "$LOCAL/rt"
[ -e "$RES/rt/$RUN.ok" ] && { echo "$(ts) $RUN is already done"; exit 0; }
exec {LOCK_FD}>"$LOCAL/run.lock"
flock -n "$LOCK_FD" || { echo "$(ts) another run-cell.sh holds $LOCAL/run.lock"; exit 1; }
# The state of the huge page files before the first run of the session (restore-hugepages.sh reads it).
[ -e "$RES/hugepages-before.txt" ] || stat -c '%n %s %U %G %a %y' /dev/hugepages/* >"$RES/hugepages-before.txt" 2>/dev/null

# 1. load
python3 -B "$HERE/load-snapshot.py" 5 "$FOREIGN_PROC_LIMIT" "$BUSY_LIMIT" $CARDS >"$RES/load/$RUN.txt" 2>&1
lrc=$?
sha=$(sha256sum "$BIN" | cut -c1-64); want=$(eval echo "\$SHA_$TREE")
{ echo "### run=$RUN arm=$ARM tree=$TREE pre=[$PRE] model=$MODEL instances=[$INSTANCES] users_per_engine=$USERS prompt=$PROMPT len=$LEN hugepages_per_engine=$HP extra=[$EXTRA] bin=$BIN sha256=$sha commit=$(cut -c1-10 "$WT/COMMIT") $(ts)"
  head -1 "$RES/load/$RUN.txt"; } >>"$RES/rt-results.txt"
if [ $lrc -ne 0 ]; then echo "RUN-REFUSED $(tail -1 "$RES/load/$RUN.txt")" | tee -a "$RES/rt-results.txt"; exit 3; fi
# 2. the binary
if [ "$sha" != "$want" ]; then echo "RUN-ABORTED sha256 of $BIN is $sha, the settings file says $want" | tee -a "$RES/rt-results.txt"; exit 4; fi
# A runtron that was killed leaves its statistics mount (FUSE). The next run of the same instance would fail.
if ! pgrep -u "$(id -u)" -f '/gen/runtron stream-generate-text' >/dev/null; then
  for m in "$WT"/stats/instance-*; do
    [ -d "$m" ] && mountpoint -q "$m" && { fusermount3 -u "$m" 2>/dev/null; echo "$(ts) unmounted a stale statistics mount $m"; }
  done
fi

# The page-cache state of the binary file: where the kernel keeps the file in memory when the engines start.
case $PRE in
  evict) pc=$(taskset -c 0 python3 -B "$HERE/filepages.py" --evict "$BIN" 2>&1) ;;
  full) pc=$(taskset -c 0 python3 -B "$HERE/filepages.py" --load "$BIN" 2>&1) ;;
  fresh0|fresh1)  # drop the cached pages, then read the whole file on a CPU of NUMA node 0 (CPU 0) or node 1 (CPU 96)
    taskset -c 0 python3 -B "$HERE/filepages.py" --evict "$BIN" >/dev/null 2>&1
    pc=$(taskset -c "$([ "$PRE" = fresh0 ] && echo 0 || echo "${FRESH1_CPU:-96}")" python3 -B "$HERE/filepages.py" --load "$BIN" 2>&1) ;;
  *) pc=$(taskset -c 0 python3 -B "$HERE/filepages.py" "$BIN" 2>&1) ;;
esac
echo "page cache before the start: $pc" >>"$RES/rt-results.txt"

# 3. the engines
pids=""; logs=""
t0=$(date +%s)
for inst in $INSTANCES; do
  log=$LOCAL/rt/$RUN.i${inst/,/-}.log
  logs="$logs $log"
  ( cd "$WT" || exit 97
    exec {LOCK_FD}>&-
    exec env -i HOME="$HOME" USER="$(id -un)" PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
      SYSTEM_CONFIG="--instance $inst" \
      timeout -k 60 "$TMO" "$BIN" stream-generate-text -m "$MODEL" -o --prompt-length "$PROMPT" -l "$LEN" -u "$USERS" \
      --dont-stop --nr_hugepages "$HP" $EXTRA ) >"$log" 2>&1 &
  pids="$pids $!"
done
# A pilot run can take one sample of the engines under load (SAMPLE=1). Such a run is not counted.
[ "${SAMPLE:-0}" = 1 ] && { python3 -B "$HERE/sample-under-load.py" "$RES/proc/$RUN.sample.txt" "$USERS" "${SAMPLE_WAIT:-8}" $logs & }
# 4. what runs
sleep 3
{ echo "run=$RUN arm=$ARM $(ts) expected binary $BIN sha256 $sha"
  # The engine is the child of the timeout process that this script started. tron renames its main thread after
  # the start, so the process is not searched by name.
  for t in $pids; do for p in $(pgrep -P "$t"); do
    echo "pid $p exe=$(readlink /proc/$p/exe) name=$(cat /proc/$p/comm 2>/dev/null) $(tr '\0' '\n' </proc/$p/environ 2>/dev/null | grep -E '^(SYSTEM_CONFIG|USE_HW_ATTN|TRON_AMX_DISABLE|TRON_ATTN_STATS|POS_[A-Z0-9_]+)=' | tr '\n' ' ')cpus_allowed=$(awk '/Cpus_allowed_list/{print $2}' /proc/$p/status 2>/dev/null)"
  done; done; } >"$RES/proc/$RUN.txt"
nproc_run=$(grep -c "^pid " "$RES/proc/$RUN.txt"); nother=$(grep "^pid " "$RES/proc/$RUN.txt" | grep -c -v "exe=$BIN ")
rcs=""
for p in $pids; do wait "$p"; rcs="$rcs $?"; done
wall=$(( $(date +%s) - t0 ))

# 5. the result
n=0; out=""
for log in $logs; do out="$out $RES/rt/$(basename "$log")"; done
check=$(python3 -B "$HERE/rtlog.py" --users "$USERS" --len "$LEN" $logs 2>&1); crc=$?
ok=1
[ $crc -eq 0 ] || ok=0
for r in $rcs; do [ "$r" -eq 0 ] || ok=0; done
[ "$nother" -eq 0 ] || ok=0
[ "$nproc_run" -eq "$(wc -w <<<"$INSTANCES")" ] || ok=0
{ echo "$check"
  echo "processes: $nproc_run engine processes seen 3 s after the start, $nother of them ran another file; exit codes:$rcs; wall ${wall}s"; } >>"$RES/rt-results.txt"
if [ $ok -eq 1 ]; then
  for log in $logs; do cp "$log" "$RES/rt/" && rm -f "$log"; done
  echo "RUN-OK $RUN wall=${wall}s" | tee -a "$RES/rt-results.txt"
  tail -1 <<<"$check"
  : >"$RES/rt/$RUN.ok"
  exit 0
fi
stamp=$(date -u +%H%M%S)
for log in $logs; do
  cp "$log" "$RES/rt-failed/$(basename "$log" .log).$stamp.log" && rm -f "$log"
  grep -i -m4 -E "error|abort|assert|exception|terminate|not found|unknown model|fatal|out of memory" "$RES/rt-failed/$(basename "$log" .log).$stamp.log" | cut -c1-300
done
echo "RUN-FAILED $RUN exit codes:$rcs wall=${wall}s (logs: $RES/rt-failed/*.$stamp.log)" | tee -a "$RES/rt-results.txt"
echo "$check" | tail -3
exit 1

#!/usr/bin/env bash
# intel-amd-diff-20261202: watch one queue on andoria-b1a3 from the agent machine, through the shared results folder.
# It never logs in to the machine. Words: queue = a list of runs that queue-extra.sh starts one after the other on
# the machine. Watchdog = the helper of a queue that cleans up when the queue has ended. Chain log = the log that
# the run scripts write, one block per run.
# Output (one line per event): every new line of the chain log that tells of a problem (a failed, refused, void or
# stopped run, a second attempt), a progress line every PROGRESS_S seconds (default 600), and a last line
# QUEUE-ENDED with the end marker of the queue and the last line of its watchdog log. Then the script exits.
# The count of complete runs leaves out the smoke runs (pass numbers that end with 991).
# BASE (environment, default 0) = the number of complete runs in the pass range that existed before the queue
# started. The count subtracts it. Use it when the pass range of a queue holds runs of an earlier queue.
# Usage: watch-queue.sh <queue name> <total runs> <first pass> <last pass> [<seconds to watch, default 1700>]
set -u
NAME=${1:?queue name}; TOTAL=${2:?total runs}; LO=${3:?first pass number}; HI=${4:?last pass number}; LIMIT=${5:-1700}
PROGRESS_S=${PROGRESS_S:-600}
BASE=${BASE:-0}
R=/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3
LOG=$R/l2-chain.log
count() { ls "$R/l2" 2>/dev/null | awk -v lo="$LO" -v hi="$HI" -v base="$BASE" 'match($0, /__p[0-9]+\.ok$/) { p = substr($0, RSTART + 3, RLENGTH - 6) + 0; if (p >= lo && p <= hi && p % 1000 != 991) n++ } END { print n + 0 - base }'; }
seen=$(wc -l <"$LOG" 2>/dev/null || echo 0)
t0=$(date +%s); last=$t0
echo "watch of queue $NAME starts $(date -u +%H:%M:%S) UTC: $(count) of $TOTAL runs complete"
while :; do
  now=$(date +%s)
  lines=$(wc -l <"$LOG" 2>/dev/null || echo "$seen")
  if [ "$lines" -gt "$seen" ]; then
    sed -n "$((seen + 1)),${lines}p" "$LOG" | grep -E "rc=[1-9]|RUN-(FAILED|VOID|STOPPED|REFUSED|ABORTED)|refused|void|dropped|another chain|attempt 2|Z: (ended|stopped)" | cut -c1-240 | sed 's/^/PROBLEM LINE: /'
    seen=$lines
  fi
  # The folder is on NFS. A test for a single file name can answer "missing" for minutes after the file appeared
  # (seen 2026-12-02 19:04 UTC). A listing of the folder gives the current names.
  if ls "$R" 2>/dev/null | grep -qx "queue-$NAME.done" && grep -q "watchdog ends" "$R/watchdog-$NAME.log" 2>/dev/null; then
    echo "QUEUE-ENDED $(date -u +%H:%M:%S) UTC: marker [$(head -c 200 "$R/queue-$NAME.done")], $(count) of $TOTAL runs complete, watchdog: $(grep -E 'SWEEP-(CLEAN|NOT-CLEAN)' "$R/watchdog-$NAME.log" | tail -1 | cut -c1-120)"
    exit 0
  fi
  if [ $((now - last)) -ge "$PROGRESS_S" ]; then
    echo "progress $(date -u +%H:%M:%S) UTC: $(count) of $TOTAL runs complete; last line of the chain log: $(tail -1 "$LOG" | cut -c1-110)"
    last=$now
  fi
  if [ $((now - t0)) -ge "$LIMIT" ]; then
    echo "watch ends at its time limit $(date -u +%H:%M:%S) UTC: $(count) of $TOTAL runs complete, the queue still runs"
    exit 0
  fi
  sleep 20
done

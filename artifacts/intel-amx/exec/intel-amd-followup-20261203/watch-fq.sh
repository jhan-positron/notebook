#!/usr/bin/env bash
# intel-amd-followup-20261203: copy of exec/intel-amd-diff-20261202/watch-queue-i3b35.sh of 2026-12-03 for the queue
# "fq" (intel-queue.md in this folder). Change: the results folder of this work.
# Use for the queue fq:  watch-fq.sh fq 112 81001 94006 [<seconds>]
# The count then holds the 112 runs of the parts 1 and 2. It leaves out the 3 reference runs (passes 80901 to 80903)
# and the smoke runs (passes 80991 to 80994). The text of the earlier copy follows.
# intel-amd-diff-20261202: watch one queue on delphi-3b35 (the Intel test machine) from the agent machine, through
# the shared results folder. It never logs in to the machine. It is watch-queue.sh of this folder with the results
# folder of delphi-3b35 and without the watchdog part: the queues of delphi-3b35 have no watchdog, because the
# machine has no stop time.
# Words: queue = a list of runs that queue-extra.sh starts one after the other on the machine. Chain log = the log
# that the run scripts write, one block per run.
# Output (one line per event): every new line of the chain log that tells of a problem (a failed, refused, void or
# stopped run, a second attempt), a progress line every PROGRESS_S seconds (default 600), and a last line
# QUEUE-ENDED with the end marker of the queue. Then the script exits.
# The count of complete runs leaves out the smoke runs (pass numbers that end with 991).
# Usage: watch-queue-i3b35.sh <queue name> <total runs> <first pass> <last pass> [<seconds to watch, default 1700>]
set -u
NAME=${1:?queue name}; TOTAL=${2:?total runs}; LO=${3:?first pass number}; HI=${4:?last pass number}; LIMIT=${5:-1700}
PROGRESS_S=${PROGRESS_S:-600}
R=/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35
LOG=$R/l2-chain.log
count() { ls "$R/l2" 2>/dev/null | awk -v lo="$LO" -v hi="$HI" 'match($0, /__p[0-9]+\.ok$/) { p = substr($0, RSTART + 3, RLENGTH - 6) + 0; if (p >= lo && p <= hi && p % 1000 != 991) n++ } END { print n + 0 }'; }
seen=$(wc -l <"$LOG" 2>/dev/null || echo 0)
t0=$(date +%s); last=$t0
echo "watch of queue $NAME on delphi-3b35 starts $(date -u +%H:%M:%S) UTC: $(count) of $TOTAL runs complete"
while :; do
  now=$(date +%s)
  lines=$(wc -l <"$LOG" 2>/dev/null || echo "$seen")
  if [ "$lines" -gt "$seen" ]; then
    sed -n "$((seen + 1)),${lines}p" "$LOG" | grep -E "rc=[1-9]|RUN-(FAILED|VOID|STOPPED|REFUSED|ABORTED)|refused|void|dropped|another chain|attempt 2|stopped:" | cut -c1-240 | sed 's/^/PROBLEM LINE (delphi-3b35): /'
    seen=$lines
  fi
  # The folder is on NFS. A test for a single file name can answer "missing" for minutes after the file appeared
  # (seen 2026-12-02 19:04 UTC). A listing of the folder gives the current names.
  if ls "$R" 2>/dev/null | grep -qx "queue-$NAME.done"; then
    echo "QUEUE-ENDED (delphi-3b35) $(date -u +%H:%M:%S) UTC: marker [$(head -c 200 "$R/queue-$NAME.done")], $(count) of $TOTAL runs complete"
    exit 0
  fi
  if [ $((now - last)) -ge "$PROGRESS_S" ]; then
    echo "progress (delphi-3b35) $(date -u +%H:%M:%S) UTC: $(count) of $TOTAL runs complete; last line of the chain log: $(tail -1 "$LOG" | cut -c1-110)"
    last=$now
  fi
  if [ $((now - t0)) -ge "$LIMIT" ]; then
    echo "watch ends at its time limit (delphi-3b35) $(date -u +%H:%M:%S) UTC: $(count) of $TOTAL runs complete, the queue still runs"
    exit 0
  fi
  sleep 20
done

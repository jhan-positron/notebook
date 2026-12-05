#!/usr/bin/env bash
# icap-start.sh - start the Intel capture detached on delphi-3b35. It runs ON delphi-3b35:
#   ssh delphi-3b35 'bash <local copy>/icap-start.sh <copy name> smoke'    one smoke run of part A (about 3 min)
#   ssh delphi-3b35 'bash <local copy>/icap-start.sh <copy name> all'      part A (tron), then part B (kvhello)
#   ssh delphi-3b35 'bash <local copy>/icap-start.sh <copy name> A'        part A only
#   ssh delphi-3b35 'bash <local copy>/icap-start.sh <copy name> B'        part B only
# It starts nothing when the queue fq has no end marker, when a process of ours runs (queue, engine, kvhello,
# perf), when kernel.perf_event_paranoid is above 1, or when a run list has an unexpected number of run lines.
# The start command carries no taskset and no extra environment. The sequencer icap-seq.sh writes the end markers.
# Words: part A = queue of 4 capture runs of tron build E (run list specs/icap.spec). Part B = the kvhello chain
# (hello-cap/chain-3b35-cap.sh). Engine = one process of rinzler, the production server of tron.
set -u
COPY=${1:?name of the local copy}; WHAT=${2:?smoke, all, A or B}
D=/var/tmp/jhan/intel-amd-followup-20261203; S=$D/$COPY
R=/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35
date -u +"%T UTC before the start, on $(hostname): capture $WHAT from $S"
case $WHAT in smoke|all|A|B) ;; *) echo "NOT STARTED: unknown part $WHAT"; exit 9 ;; esac
[ -e "$R/queue-fq.done" ] || { echo "NOT STARTED: the end marker $R/queue-fq.done does not exist"; exit 9; }
q=$(ps -u jhan -o args= | grep -c "[q]ueue-extra.sh\|[i]cap-seq.sh"); e=$(ps -u jhan -o args= | grep -c "[b]in/rinzler")
k=$(pgrep -u jhan -x -c kvhello); p=$(pgrep -u jhan -x -c perf)
echo "processes of ours: queue or sequencer $q, engine $e, kvhello $k, perf $p"
[ "$q" = 0 ] && [ "$e" = 0 ] && [ "$k" = 0 ] && [ "$p" = 0 ] || { echo "NOT STARTED: a process of ours runs"; exit 9; }
par=$(cat /proc/sys/kernel/perf_event_paranoid); echo "kernel.perf_event_paranoid = $par"
[ "$par" -le 1 ] || { echo "NOT STARTED: counter access is closed. Command for jhan: sudo sysctl -w kernel.perf_event_paranoid=1"; exit 4; }
n1=$(grep -vc '^#' "$S/specs/icap.spec"); n0=$(grep -vc '^#' "$S/specs/icap-smoke.spec")
echo "run lines as this machine reads them: icap.spec $n1, icap-smoke.spec $n0"
[ "$n1" = 4 ] && [ "$n0" = 1 ] || { echo "NOT STARTED: the run lists do not have 4 and 1 run lines here"; exit 9; }
[ -x "$D/hello-cap/kvhello" ] && [ -r "$D/hello-cap/chain-3b35-cap.sh" ] || { echo "NOT STARTED: the kvhello copy $D/hello-cap is missing"; exit 9; }
(setsid nohup bash "$S/icap-seq.sh" "$COPY" "$WHAT" >/dev/null 2>&1 </dev/null &)
sleep 2
date -u +"%FT%TZ after the start command"
ps -u jhan -o pid=,etime=,args= | grep "[i]cap-seq.sh\|[q]ueue-extra.sh\|[c]hain-3b35-cap.sh" | cut -c1-200

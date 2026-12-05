#!/usr/bin/env bash
# icap-seq.sh - the sequencer of the Intel capture. icap-start.sh starts it detached on delphi-3b35.
# It runs the parts one after the other and writes one end marker of its own:
#   smoke  queue "icapsmoke" (1 run of specs/icap-smoke.spec)    marker of the queue: tron-cap/queue-icapsmoke.done
#   A      queue "icap" (4 runs of specs/icap.spec)              marker of the queue: tron-cap/queue-icap.done
#   B      the kvhello chain hello-cap/chain-3b35-cap.sh         marker of the chain: hello-cap/chain-cap.done
#   all    A, then B. Part B also runs when part A did not end with "done": the two parts are independent.
# Marker of the sequencer: <results>/icap-seq-<part>.done. Log: <results>/icap-seq.log.
# Words: queue = a list of runs of tron (the inference program under test) that queue-extra.sh starts one after the
# other. kvhello = the small test program of ../hello that imitates tron's attention kernel.
set -u
COPY=${1:?name of the local copy}; WHAT=${2:?smoke, all, A or B}
D=/var/tmp/jhan/intel-amd-followup-20261203; S=$D/$COPY
R=/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35
mkdir -p "$R/tron-cap" "$R/hello-cap"
log=$R/icap-seq.log
rm -f "$R/icap-seq-$WHAT.done"
say() { echo "$(date -u +%FT%TZ) $*" >>"$log"; }
say "sequencer $WHAT started from $S, pid $$, kernel.perf_event_paranoid $(cat /proc/sys/kernel/perf_event_paranoid), load average $(cut -d' ' -f1-3 /proc/loadavg)"
queue() { # $1 = run list, $2 = queue name
  rm -f "$R/tron-cap/queue-$2.done"
  bash "$S/queue-extra.sh" "$S" "$S/specs/$1" "$2" >/dev/null 2>&1 </dev/null
  say "queue $2 ended: $(cat "$R/tron-cap/queue-$2.done" 2>/dev/null || echo 'no end marker')"
}
partb() {
  bash "$D/hello-cap/chain-3b35-cap.sh" >"$D/hello-cap/chain-cap.log" 2>&1 </dev/null
  say "kvhello chain ended: $(cat "$R/hello-cap/chain-cap.done" 2>/dev/null || echo 'no end marker')"
}
case $WHAT in
  smoke) queue icap-smoke.spec icapsmoke ;;
  A) queue icap.spec icap ;;
  B) partb ;;
  all) queue icap.spec icap; partb ;;
esac
say "sequencer $WHAT ended; engines of ours $(ps -u jhan -o args= | grep -c '[b]in/rinzler'), kvhello $(pgrep -u jhan -x -c kvhello), perf $(pgrep -u jhan -x -c perf)"
echo "ended $(date -u +%FT%TZ)" >"$R/icap-seq-$WHAT.done"

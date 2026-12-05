#!/bin/bash
# perf-kv-intel.sh - CPU counters on kvhello at single settings, Intel form of perf-kv.sh (which holds AMD events).
# kvhello = the small test program of this folder that imitates tron's attention kernel (see kvhello.c).
# One run = one setting (offset of S = Q = W) with one counter group of events-gnr.txt (Intel Xeon 6962P). Every
# group holds cycles, instructions and the work counter fp512. The read-out divides by the visits that the
# program reports, so the work counter is a check only.
# The runs go in two passes: the offsets in the given order, then in the opposite order.
# perf and the main thread of kvhello stay on PERFCPUS (CPUs of our socket that hold no kvhello thread).
# Environment: BIN OUT TAG CPUS T MEM LEVEL OFFS (list of offsets) [REPS (1000)] [BATCH (1024)] [EXTRA]
#              [KVGROUPS ("g1 g2 g3")] [PERFCPUS (72-74)] [PERFBIN (perf)]
#              [SPRE: text in front of every offset in option -s, for example "2304:2304:". The offsets of the
#               list are then offsets of W alone, with S and Q at 2,304.]
set -u
: "${BIN:?}" "${OUT:?}" "${TAG:?}" "${CPUS:?}" "${T:?}" "${MEM:?}" "${LEVEL:?}" "${OFFS:?}"
REPS=${REPS:-1000}; BATCH=${BATCH:-1024}; EXTRA=${EXTRA:-}; GROUPS_=${KVGROUPS:-"g1 g2 g3"}
PERFCPUS=${PERFCPUS:-72-74}; PERFBIN=${PERFBIN:-perf}
L=$(dirname "$(readlink -f "$0")")
. "$L/icap-events.sh"
log="$OUT/perf-$TAG.log"
echo "start $(date -u +%FT%TZ) host $(hostname) TAG=$TAG LEVEL=$LEVEL T=$T CPUS=$CPUS MEM=$MEM OFFS=[$OFFS] REPS=$REPS BATCH=$BATCH EXTRA=[$EXTRA] SPRE=[${SPRE:-}] KVGROUPS=[$GROUPS_] load $(cut -d' ' -f1-3 /proc/loadavg)" >> "$log"
rev=$(echo $OFFS | tr ' ' '\n' | tac | tr '\n' ' ')
for pass in 1 2; do
  [ $pass = 1 ] && order=$OFFS || order=$rev
  for g in $GROUPS_; do
    ev=$(icap_group "$g")
    for off in $order; do
      base="$OUT/perf-$TAG-L$LEVEL-o$off-$g-p$pass"
      # shellcheck disable=SC2086
      taskset -c "$PERFCPUS" "$PERFBIN" stat -x, -e "$ev" -o "$base.stat" -- "$BIN" -L "$LEVEL" -t "$T" -c "$CPUS" -m "$MEM" -s "${SPRE:-}$off" -n "$BATCH" -r "$REPS" $EXTRA > "$base.txt" 2> "$base.err"
      echo "$(date -u +%FT%TZ) $base exit $? counts $(grep -c '^[0-9][0-9]*,' "$base.stat" 2>/dev/null) of $(icap_group_count "$g")" >> "$log"
    done
  done
done
echo "end $(date -u +%FT%TZ)" >> "$log"
touch "$OUT/perf-$TAG-L$LEVEL.done"

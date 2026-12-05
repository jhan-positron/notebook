#!/bin/bash
# mem-kv-intel.sh - load samples of kvhello at single settings on an Intel CPU (Intel form of ibs-kv.sh).
# kvhello = the small test program of this folder that imitates tron's attention kernel (see kvhello.c).
# PEBS = precise event-based sampling of Intel CPUs: for a sampled load the CPU stores the instruction address, the
# data address, the source of the data (cache level, TLB result) and latencies in clock cycles.
# Per setting (offset of S = Q = W) the program runs twice:
#   mem  perf record of the event mem-loads (latency threshold 3 cycles), HZ samples per second and thread
#   ld   perf record of three precise load events with fixed counts between two samples (events-gnr.txt):
#        all retired loads, loads that missed the first-level cache, loads that missed the first-level data TLB
#        and hit the second level
# perf writes the capture to the local disk. "perf script" turns it into one text line per sample on the CPUs
# SIDE, pebs_parse.py checks the text, and the capture file is removed when the check passes.
# Environment: BIN OUT TAG CPUS T MEM LEVEL OFFS [REPS (1000)] [BATCH (1024)] [EXTRA] [HZ (1000)]
#              [PERFCPUS (72-74)] [SIDE (72-74,216-218)] [PERFBIN (perf)]
#              [SPRE: text in front of every offset in option -s, for example "2304:2304:" (see perf-kv-intel.sh)]
set -u
: "${BIN:?}" "${OUT:?}" "${TAG:?}" "${CPUS:?}" "${T:?}" "${MEM:?}" "${LEVEL:?}" "${OFFS:?}"
REPS=${REPS:-1000}; BATCH=${BATCH:-1024}; EXTRA=${EXTRA:-}; HZ=${HZ:-1000}
PERFCPUS=${PERFCPUS:-72-74}; SIDE=${SIDE:-72-74,216-218}; PERFBIN=${PERFBIN:-perf}
L=$(dirname "$(readlink -f "$0")")
. "$L/icap-events.sh"
TMP=$(dirname "$L")/hello-cap-tmp; mkdir -p "$TMP"
FIELDS1=comm,tid,cpu,period,event,ip,dso,dsoff,addr,weight,ins_lat,data_src
FIELDS2=comm,tid,cpu,period,event,ip,dso,dsoff,addr,weight,data_src
log="$OUT/mem-$TAG.log"
echo "start $(date -u +%FT%TZ) host $(hostname) TAG=$TAG LEVEL=$LEVEL T=$T CPUS=$CPUS MEM=$MEM OFFS=[$OFFS] REPS=$REPS HZ=$HZ EXTRA=[$EXTRA] SPRE=[${SPRE:-}] load $(cut -d' ' -f1-3 /proc/loadavg)" >> "$log"
dump() { # $1 = capture file, $2 = list file (.txt.gz)
  taskset -c "$SIDE" "$PERFBIN" script -i "$1" -F "$FIELDS1" 2> "$1.script.err" | gzip -1 > "$2"
  if [ "$(zcat "$2" 2>/dev/null | head -1000 | wc -l)" -lt 1000 ]; then
    taskset -c "$SIDE" "$PERFBIN" script -i "$1" -F "$FIELDS2" 2> "$1.script.err" | gzip -1 > "$2"
  fi
  taskset -c "$SIDE" python3 -B "$L/pebs_parse.py" --check "$2" --min 1000 > "${2%.txt.gz}.parse" 2>&1
  if grep -q '^PARSE-OK' "${2%.txt.gz}.parse"; then rm -f "$1" "$1.script.err"; return 0; fi
  return 1
}
for off in $OFFS; do
  base="$OUT/mem-$TAG-L$LEVEL-o$off"
  for kind in mem ld; do
    data="$TMP/$TAG-L$LEVEL-o$off.$kind.data"
    rm -f "$data"
    if [ "$kind" = mem ]; then
      # shellcheck disable=SC2086
      taskset -c "$PERFCPUS" "$PERFBIN" record -q -N -m 32 -e "$(icap_sample memld)" -F "$HZ" -d -W --sample-cpu -o "$data" -- "$BIN" -L "$LEVEL" -t "$T" -c "$CPUS" -m "$MEM" -s "${SPRE:-}$off" -n "$BATCH" -r "$REPS" $EXTRA > "$base.$kind.txt" 2> "$base.$kind.err"
    else
      # shellcheck disable=SC2086
      taskset -c "$PERFCPUS" "$PERFBIN" record -q -N -m 32 -e "$(icap_samples all_loads l1_miss stlb_hit_loads)" -d -W --sample-cpu -o "$data" -- "$BIN" -L "$LEVEL" -t "$T" -c "$CPUS" -m "$MEM" -s "${SPRE:-}$off" -n "$BATCH" -r "$REPS" $EXTRA > "$base.$kind.txt" 2> "$base.$kind.err"
    fi
    rc=$?
    size=$(stat -c %s "$data" 2>/dev/null || echo 0)
    if dump "$data" "$base.$kind.txt.gz"; then state="list ok"; else state="LIST-FAILED, capture file kept: $data"; fi
    echo "$(date -u +%FT%TZ) $base.$kind record exit $rc capture $size bytes; $state; $(head -3 "$base.$kind.parse" 2>/dev/null | tr '\n' ';' | cut -c1-300)" >> "$log"
  done
done
echo "end $(date -u +%FT%TZ)" >> "$log"
touch "$OUT/mem-$TAG-L$LEVEL.done"

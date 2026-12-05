#!/bin/bash
# ibs-kv-load.sh - copy of ibs-kv.sh with a memory read load beside the lab threads: when STREAM (a CPU list) is
# set, the memory read test MEMBW runs on these CPUs while kvhello runs, and it is stopped after each run.
# ibs-kv.sh - AMD IBS samples (with the raw registers) of kvhello at single settings.
# One run = one setting. perf writes the capture to the local disk. The dump is turned into one line per sample
# (ibs_parse.py) on CPUs of the other socket, and the capture file is removed.
# Environment: BIN OUT TAG CPUS T MEM LEVEL OFFS [REPS (1500)] [BATCH (1024)] [EXTRA] [PERIOD (4000000)] [SIDE (8-23)] [SETFMT, e.g. 2304:2304:%s = the offset is W, S and Q stay]
set -u
: "${BIN:?}" "${OUT:?}" "${TAG:?}" "${CPUS:?}" "${T:?}" "${MEM:?}" "${LEVEL:?}" "${OFFS:?}"
REPS=${REPS:-1500}; BATCH=${BATCH:-1024}; EXTRA=${EXTRA:-}; PERIOD=${PERIOD:-4000000}; SIDE=${SIDE:-8-23}
L=$(dirname "$(readlink -f "$0")")
TMP=$(dirname "$L")/ibs-tmp; mkdir -p "$TMP"
log="$OUT/ibs-$TAG.log"
echo "start $(date -u +%FT%TZ) host $(hostname) TAG=$TAG LEVEL=$LEVEL T=$T CPUS=$CPUS MEM=$MEM OFFS=[$OFFS] REPS=$REPS PERIOD=$PERIOD EXTRA=[$EXTRA] load $(cut -d' ' -f1-3 /proc/loadavg)" >> "$log"
for off in $OFFS; do
  base="$OUT/ibs-$TAG-L$LEVEL-o$off"
  mp=""
  if [ -n "${STREAM:-}" ]; then
    "${MEMBW:?}" 120 48 "$STREAM" > /dev/null 2>&1 &
    mp=$!
    sleep 1.5
  fi
  # shellcheck disable=SC2086
  perf record -q -e ibs_op/cnt_ctl=1/ -c "$PERIOD" -R -d --sample-cpu -o "$TMP/$TAG-$off.data" -- "$BIN" -L "$LEVEL" -t "$T" -c "$CPUS" -m "$MEM" -s "$(printf "${SETFMT:-%s}" "$off")" -n "$BATCH" -r "$REPS" $EXTRA > "$base.txt" 2> "$base.err"
  rc=$?
  if [ -n "$mp" ]; then
    kill -0 "$mp" 2>/dev/null || echo "$(date -u +%FT%TZ) PROBLEM: the stream load ended before the lab run ($base)" >> "$log"
    kill "$mp" 2>/dev/null; wait "$mp" 2>/dev/null
  fi
  taskset -c "$SIDE" perf script -i "$TMP/$TAG-$off.data" -D 2>/dev/null | taskset -c "$SIDE" python3 "$L/ibs_parse.py" | gzip -1 > "$base.tsv.gz"
  n=$(zcat "$base.tsv.gz" | wc -l)
  rm -f "$TMP/$TAG-$off.data"
  echo "$(date -u +%FT%TZ) $base record exit $rc sample lines $n" >> "$log"
done
echo "end $(date -u +%FT%TZ)" >> "$log"
touch "$OUT/ibs-$TAG-L$LEVEL.done"

#!/bin/bash
# run-ladder.sh - run kvhello at each level with a scan of the array offset.
#
# Settings come from the environment:
#   BIN     path of the kvhello binary (a local copy on the machine)
#   OUT     folder for the result files (must exist)
#   TAG     name part of the result files, e.g. "t16-1g"
#   CPUS    CPU list for the threads, e.g. 96-111
#   T       number of threads
#   MEM     memory kind of the kv blocks: 4k, thp, h2m, h1g, file:<path in hugetlbfs>
#   LEVELS  levels to run, default "0 1 2 3"
#   STEP    step of the offset scan in bytes, default 64
#   BLOCKS  kv blocks per thread (32 KiB each), default 4096
#   BATCH   visits per batch, default 1024
#   REPS    repetitions of the setting list, default 30
#   EXTRA   more kvhello options, e.g. "-x" or "-d 208"
#   STOP_EPOCH  do not start a level after this time (seconds since 1970), default none
set -u
: "${BIN:?}" "${OUT:?}" "${TAG:?}" "${CPUS:?}" "${T:?}" "${MEM:?}"
LEVELS=${LEVELS:-"0 1 2 3"}
STEP=${STEP:-64}
BLOCKS=${BLOCKS:-4096}
BATCH=${BATCH:-1024}
REPS=${REPS:-30}
EXTRA=${EXTRA:-}
STOP_EPOCH=${STOP_EPOCH:-0}

facts="$OUT/facts-$TAG.txt"
{
  echo "start $(date -u +%FT%TZ) host $(hostname) kernel $(uname -r)"
  echo "binary sha256 $(sha256sum "$BIN" | cut -c1-16)"
  grep -m1 'model name' /proc/cpuinfo
  echo "thp $(cat /sys/kernel/mm/transparent_hugepage/enabled)"
  grep -E 'HugePages_(Total|Free)|Hugepagesize' /proc/meminfo
  echo "settings TAG=$TAG CPUS=$CPUS T=$T MEM=$MEM LEVELS=$LEVELS STEP=$STEP BLOCKS=$BLOCKS BATCH=$BATCH REPS=$REPS EXTRA=$EXTRA"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  # CPU use of every listed CPU over one second, from /proc/stat (idle share).
  python3 - "$CPUS" <<'PY'
import sys, time
def cpus(spec):
    out = []
    for part in spec.split(','):
        a, _, b = part.partition('-')
        out += range(int(a), int(b or a) + 1)
    return out
def snap():
    d = {}
    for line in open('/proc/stat'):
        f = line.split()
        if f[0].startswith('cpu') and f[0] != 'cpu':
            v = [int(x) for x in f[1:9]]
            d[int(f[0][3:])] = (sum(v), v[3] + v[4])
    return d
want = cpus(sys.argv[1])
a = snap(); time.sleep(1.0); b = snap()
busy = {c: 100.0 * (1 - (b[c][1] - a[c][1]) / max(1, b[c][0] - a[c][0])) for c in b}
mine = [busy[c] for c in want]
print("busy before the run, our CPUs: mean %.2f %%, max %.2f %%" % (sum(mine) / len(mine), max(mine)))
print("busy before the run, all CPUs: mean %.2f %%" % (sum(busy.values()) / len(busy)))
PY
} > "$facts" 2>&1

for L in $LEVELS; do
  if [ "$STOP_EPOCH" -gt 0 ] && [ "$(date +%s)" -ge "$STOP_EPOCH" ]; then
    echo "stop time reached before level $L" >> "$facts"
    break
  fi
  out="$OUT/ladder-$TAG-L$L.txt"
  echo "level $L start $(date -u +%FT%TZ)" >> "$facts"
  # shellcheck disable=SC2086
  "$BIN" -L "$L" -t "$T" -c "$CPUS" -m "$MEM" -S "$STEP" -b "$BLOCKS" -n "$BATCH" -r "$REPS" $EXTRA > "$out" 2> "$out.err"
  echo "level $L end $(date -u +%FT%TZ) exit $? lines $(grep -c '^R ' "$out")" >> "$facts"
done
echo "end $(date -u +%FT%TZ)" >> "$facts"
touch "$OUT/ladder-$TAG.done"

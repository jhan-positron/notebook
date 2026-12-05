#!/usr/bin/env bash
# intel-amd-followup-20261203, part 3 (intel-queue.md): the "same tokens" check of test build YB against probe build Y
# with runtron on delphi-3b35. It follows exec/amd-fix-20261128/queue-amd-identity.sh.
# Words: tron = the inference program under test. runtron = its command-line tool. AMX = an instruction set of the
# Intel CPU. Build Y = probe build Y (commit 8ea3868a3f). Build YB = build Y plus the patch build-yb.patch, which
# gives each of the five work arrays of the AMX code a switch for its offset (the start address modulo 4,096
# bytes). Placement = one offset for each of the five arrays.
# What runs: one runtron run per line of the list below, Muse Glimmer 30B on our 4 FPGA cards (instance 1,2), 1 user,
# prompt 1024, 256 generated tokens, temperature 0, --pay-for-determinism, seed 1, AMX on. The generated tokens go to
# a file. Then the script writes aq-identity.txt: the sha256 of every token file, whether all are identical, and
# the array addresses that build YB reported in each run.
# The list covers placement 0 of the scan, every array at offset 0, every array at offset 4,032 (the two ends of
# the allowed range, which test the buffer sizes) and placement 2 of the scan.
# It runs detached ON delphi-3b35, from a local copy of this folder (argument 1), and takes the queue lock, so it
# never runs beside a queue. The start command carries no taskset and no extra environment.
# Usage: (setsid nohup bash <local copy>/aq-identity.sh <local copy> >/dev/null 2>&1 </dev/null &)
# Outputs in exec/results/intel-amd-followup-20261203/delphi-3b35/: identity/ (token files, logs, load snapshots),
#   aq-identity.txt, aq-identity.log and the marker aq-identity.done ("ok" or the reason of the failure).
set -u
S=${1:?the local copy of the script folder}
. "$S/settings-$(hostname).sh"
R=/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/$HOST
BUILD=/home/jhan/workspace/ai-runs/amd-mech-20261130-build
BUILDREC=/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/build
L=$BINROOT/intel-amd-followup-20261203
I=$R/identity
mkdir -p "$I" "$L" || exit 1
exec >>"$R/aq-identity.log" 2>&1
ts() { date -u +%FT%TZ; }
[ "$(hostname)" = "$HOST" ] || { echo "the settings file is for $HOST"; exit 1; }
exec {QUEUE_FD}>"$L/queue.lock"
flock "$QUEUE_FD"
# Bracket in the pattern: pgrep must not match itself.
while pgrep -u "$(id -u)" -f "[l]2-chain.sh|[l]2-run.sh" >/dev/null; do sleep 5; done
MARKER=$R/aq-identity.done
rm -f "$MARKER"
finish() { echo "$1" >"$MARKER"; echo "=== identity check finished $(ts): $1 ==="; exit "${2:-0}"; }
echo "=== identity check started $(ts) pid $$ on $HOST from $S ==="
MODEL=ingested-meta-models--Muse-Glimmer-30B-tp4
HP=$((4 * HP_PER_SLICE))
# Every value takes 4 digits, as in the run lists of the queue (the build reads a decimal number).
amx() { printf 'TRON_PROBE_AMX_Q_OFFSET=%04d TRON_PROBE_AMX_T_OFFSET=%04d TRON_PROBE_AMX_S_OFFSET=%04d TRON_PROBE_AMX_P_OFFSET=%04d TRON_PROBE_AMX_O_OFFSET=%04d' "$1" "$2" "$3" "$4" "$5"; }
# run name | build tag | extra environment
RUNS="id-Y|y|
id-YB-placement0|yb|$(amx 3968 64 2880 640 1664)
id-YB-all-0|yb|$(amx 0 0 0 0 0)
id-YB-all-4032|yb|$(amx 4032 4032 4032 4032 4032)
id-YB-placement2|yb|$(amx 384 4032 1920 2752 1664)"
# The files of the two builds go to the local disk, at the relative paths that runtron expects.
for tag in y yb; do
  src=$BUILD/swd-$tag; dst=$BINROOT/swd-amxfix-$tag
  lib=gen/libfuse3_external-prefix/src/libfuse3_external-build/lib
  [ -x "$src/gen/runtron" ] || finish "failed: $src/gen/runtron is missing" 1
  mkdir -p "$dst/gen/src" "$dst/$lib" "$dst/config" || finish "failed: mkdir $dst" 1
  taskset -c "$L2_PREP_CPU" cp "$src/gen/runtron" "$dst/gen/runtron" && cp "$src/gen/src/libversion.so" "$dst/gen/src/" \
    && cp "$src/$lib/libfuse3.so.3.17.4" "$dst/$lib/" && ln -sfn libfuse3.so.3.17.4 "$dst/$lib/libfuse3.so.4" \
    && cp "$src/config/resource-map.yaml" "$dst/config/" || finish "failed: copy of build $tag" 1
  want=$(awk '$2=="gen/runtron"{print $1}' "$BUILDREC/build-$tag.txt" 2>/dev/null)
  got=$(sha256sum "$dst/gen/runtron" | cut -d' ' -f1)
  echo "$(ts) build $tag staged in $dst: runtron sha256 ${got:0:16}, build record ${want:0:16}"
  [ -n "$want" ] && [ "$got" = "$want" ] || finish "failed: runtron of build $tag differs from its build record" 1
done
fails=0
while IFS='|' read -r run tag envx; do
  wt=$BINROOT/swd-amxfix-$tag; bin=$wt/gen/runtron; tok=$I/$run.tokens
  rm -f "$tok"
  for try in $(seq 1 15); do
    # shellcheck disable=SC2086
    if python3 -B "$S/load-snapshot.py" 5 "$FOREIGN_PROC_LIMIT" "$BUSY_LIMIT" $CARDS >"$I/$run.load" 2>&1; then break; fi
    echo "$(ts) run $run refused (try $try): $(tail -1 "$I/$run.load"); waiting 120 s"
    [ "$try" -eq 15 ] && finish "failed: run $run was refused 15 times" 1
    sleep 120
  done
  echo "$(ts) $run: $(head -1 "$I/$run.load")"
  # A runtron that was killed leaves its statistics mount (FUSE). The next run of the same instance would fail.
  for m in "$wt"/stats/instance-*; do
    [ -d "$m" ] && mountpoint -q "$m" && { fusermount3 -u "$m" 2>/dev/null; echo "$(ts) unmounted a stale statistics mount $m"; }
  done
  # shellcheck disable=SC2086
  ( cd "$wt" || exit 97
    exec {QUEUE_FD}>&-
    exec env -i HOME="$HOME" USER="$(id -un)" PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
      SYSTEM_CONFIG="--instance $INST_ONE_TP4" $envx \
      timeout -k 60 900 "$bin" stream-generate-text -m "$MODEL" -o --prompt-length 1024 -l 256 -u 1 --dont-stop --nr_hugepages "$HP" \
      --temperature 0 --pay-for-determinism -s 1 --output-token-file "$tok" ) >"$I/$run.log" 2>&1
  rc=$?
  # Our own huge page files that no process maps any more are removed (tron leaves them behind).
  for f in /dev/hugepages/slice-*-of-8; do
    [ -e "$f" ] && [ -O "$f" ] && ! fuser -s "$f" 2>/dev/null && rm -f "$f" && echo "$(ts) removed huge page file $f (unmapped, ours)"
  done
  echo "$(ts) $run: exit code $rc, $(grep -m1 -E 'average tok/s' "$I/$run.log" | cut -c1-160)"
  if [ $rc -ne 0 ] || [ ! -s "$tok" ]; then fails=$((fails + 1)); grep -i -m6 -E "error|abort|assert|exception|terminate|fatal|amx_probe" "$I/$run.log" | cut -c1-300; fi
  sleep 3
done <<<"$RUNS"
{
  echo "identity check of test build YB against probe build Y, written $(ts) on $HOST"
  echo "runs: Muse Glimmer 30B, instance $INST_ONE_TP4, 1 user, prompt 1024, 256 generated tokens, temperature 0, --pay-for-determinism, seed 1, AMX on"
  ref=$(sha256sum "$I/id-Y.tokens" 2>/dev/null | cut -d' ' -f1); same=1
  while IFS='|' read -r run tag envx; do
    h=$(sha256sum "$I/$run.tokens" 2>/dev/null | cut -d' ' -f1); n=$(wc -w <"$I/$run.tokens" 2>/dev/null)
    [ -n "$h" ] && [ "$h" = "$ref" ] || same=0
    echo "$run: build $tag, token file sha256 ${h:-MISSING} ($n words) $([ -n "$h" ] && [ "$h" = "$ref" ] && echo "equal to id-Y" || echo "DIFFERENT from id-Y")"
    echo "    environment: ${envx:-(none)}"
    echo "    AMX share line and probe lines of the log:"
    grep -E "amx_probe: q_pack offset" "$I/$run.log" | head -1 | sed 's/^/      /' | cut -c1-240
    for name in q_pack s_transposed s_pages p_weights o; do
      echo "      $name: offsets reported at first use (count offset): $(grep -E "amx_probe: tid [0-9]+ first use of $name at" "$I/$run.log" | sed -E 's/.*offset ([0-9]+).*/\1/' | sort -n | uniq -c | tr -s ' ' | tr '\n' ';')"
    done
  done <<<"$RUNS"
  echo "runs that failed: $fails"
  echo "IDENTITY: $([ $same -eq 1 ] && [ $fails -eq 0 ] && echo "all token files are identical" || echo "NOT all identical")"
} >"$R/aq-identity.txt"
cat "$R/aq-identity.txt"
grep -q "^IDENTITY: all token files are identical" "$R/aq-identity.txt" && finish ok 0
finish "failed: see aq-identity.txt" 1

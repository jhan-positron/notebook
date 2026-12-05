#!/usr/bin/env bash
# amd-fix-20261128, step S7 of muse-glimmer/status/fix-amd-regression.md, first part: the exploring scan on the
# Intel test machine. It shows whether the Intel CPU has a stack position effect at all. Without one, a
# difference between the base build and the fixed build cannot be read there.
# It runs ON delphi-3b35, detached, on OUR half only (FPGA cards of SYSTEM_CONFIG="--instance 1,2", CPUs 96 to 143).
# Words: tron = the inference program under test. runtron = its command-line tool. AMX = the tile-matrix
# instructions of the Intel CPU. glibc setting = GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes> (512 by
# default): more bytes move the stack frames of all threads down by the difference. Build m = the base build of
# this work, staged by stage-runtron.sh.
# What runs (level L3, the two settings of the Intel test of 2026-11-27, AMX on unless AMX=off is given):
#   glm   Muse Glimmer 30B on 4 cards, 8 users, prompt 1024, 1536 generated tokens
#   l8b   llama-3.1-8b on 4 cards with CPU attention (USE_HW_ATTN=0), 32 users, prompt 4096, 1536 generated
#         tokens, 64 huge pages
# For every cell: the build at the 8 glibc settings 512 + k x 512 bytes (k = 0 to 7), one run each, in a random
# order (fixed seed), and the default setting once more at the end (run name ...s512r2) as a repeat.
# Every run goes through rt-one.sh: load snapshot first, refusal when our cards are open or our CPUs are busy. A
# refused run waits 120 s and tries again (15 times). No attention timers: the read-out is runtron's decode rate.
# A scan decides nothing. rt-summary.py reads it.
# Inputs (environment): BUILD (default m), AMX (on or off, default on), CELLS (default "glm l8b").
# Outputs in exec/results/amd-fix-20261128/delphi-3b35/: rt/gs-<cell>__<build>__amx<mode>__s<setting>.log, load/,
#   rt-results.txt, the log gscan.log and the marker gscan-<build>-amx<mode>.done.
# Usage: (setsid nohup env BUILD=m bash <local copy>/queue-3b35-gscan.sh >/dev/null 2>&1 </dev/null &)
set -u
HERE=$(dirname "$(readlink -f "$0")")
BUILD=${BUILD:-m}; AMX=${AMX:-on}; CELLS=${CELLS:-"glm l8b"}
RES=/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/delphi-3b35
mkdir -p "$RES" || exit 1
exec >>"$RES/gscan.log" 2>&1
ts() { date -u +%FT%TZ; }
[ "$(hostname)" = delphi-3b35 ] || { echo "this script runs on delphi-3b35 only (here: $(hostname))"; exit 1; }
exec {CHAIN_LOCK_FD}>/var/tmp/jhan/amd-fix-20261128.chain.lock
flock -n "$CHAIN_LOCK_FD" || { echo "$(ts) another chain of this work holds the lock; this copy exits"; exit 1; }
MARKER=$RES/gscan-$BUILD-amx$AMX.done
rm -f "$MARKER"
CELLS_ALL=$'glm|ingested-meta-models--Muse-Glimmer-30B-tp4||8|1024|1536|
l8b|llama-3.1-8b-instruct-good-tp4|USE_HW_ATTN=0|32|4096|1536|--nr_hugepages 64'
T="GLIBC_TUNABLES=glibc.rtld.optional_static_tls"
OFF=""; [ "$AMX" = off ] && OFF="TRON_AMX_DISABLE=1"
echo "=== glibc scan started $(ts) pid $$ BUILD=$BUILD AMX=$AMX CELLS=[$CELLS] ==="
one_run() { # $1 run name, $2 model, $3 users, $4 prompt, $5 generated tokens, $6 environment, $7 extra runtron arguments
  local try rc
  for try in $(seq 1 15); do
    ( exec {CHAIN_LOCK_FD}>&-; exec env "RUN=$1" "TAG=$BUILD" "MODEL=$2" "USERS=$3" "PROMPT=$4" "LEN=$5" "ARMENV=$6" "EXTRA=$7" bash "$HERE/rt-one.sh" ) 2>&1 | tail -6
    rc=${PIPESTATUS[0]}
    [ "$rc" -ne 3 ] && return "$rc"
    echo "$(ts) run $1 refused (try $try); waiting 120 s"; sleep 120
  done
  return 3
}
fails=0
for key in $CELLS; do
  line=$(grep -m1 "^$key|" <<<"$CELLS_ALL") || { echo "unknown cell $key"; fails=$((fails + 1)); continue; }
  IFS='|' read -r _ model cellenv users prompt len extra <<<"$line"
  order=$(python3 -c "import random,sys; a=[512+512*k for k in range(8)]; random.Random(sys.argv[1]).shuffle(a); print(' '.join(map(str,a)))" "gscan-$key-$BUILD-$AMX")
  for s in $order 512r2; do
    run=gs-${key}__${BUILD}__amx${AMX}__s${s}
    echo "$(ts) start $run"
    one_run "$run" "$model" "$users" "$prompt" "$len" "$T=${s%r2} $OFF $cellenv" "$extra" </dev/null
    rc=$?
    echo "$(ts) end $run rc=$rc"
    [ $rc -eq 0 ] || fails=$((fails + 1))
    sleep 5
  done
done
if [ $fails -eq 0 ]; then echo ok >"$MARKER"; else echo "failed runs: $fails" >"$MARKER"; fi
echo "=== glibc scan finished $(ts): $(cat "$MARKER") ==="

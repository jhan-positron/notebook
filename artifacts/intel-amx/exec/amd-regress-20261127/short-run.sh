#!/usr/bin/env bash
# amd-regress-20261127, step 1f of status/debug-amd-regression.md: the short run. Each binary runs once with one user
# per engine and a short prompt (prompt 128, 32 generated tokens), on the cards of the settings file.
# Words: runtron = the command-line tool of tron (the inference program under test). Arm = one build (x, a, b, y,
# and z = a second copy of x). Engine = one runtron process with its own FPGA cards. tp4, tp2 = a model on 4 or 2
# cards.
#   - Muse Glimmer on 4 cards, two engines at once: every arm.
#   - llama-3.1-8b on 2 cards, four engines at once, and on 4 cards, one engine: arm x and arm y.
# The level of the machine is assigned only when all these runs are complete.
# Usage (detached): SETTINGS=<settings file> setsid nohup bash short-run.sh >/dev/null 2>&1 </dev/null &
# Output: exec/results/amd-regress-20261127/<host>/short-run.log and the marker short-run.done ("ok" or the failures).
set -u
HERE=$(dirname "$(readlink -f "$0")")
. "${SETTINGS:?SETTINGS=<settings file> is required}"
RES=/home/jhan/workspace/intel-AMX/exec/results/amd-regress-20261127/$HOST
mkdir -p "$RES"; exec >>"$RES/short-run.log" 2>&1
rm -f "$RES/short-run.done"
fail=""
one() { # $1 run name, $2 arm, $3 model, $4 instances, $5 huge pages per engine
  RUN=$1 ARM=$2 MODEL=$3 INSTANCES=$4 USERS=1 PROMPT=128 LEN=32 HP=$5 TMO=600 bash "$HERE/run-cell.sh" || fail="$fail $1"
}
# Other accounts left huge page files on the machine. Their state of before the first run is recorded here, because
# restore-hugepages.sh puts them back at the end of the session.
[ -e "$RES/hugepages-before.txt" ] || stat -c '%n %s %U %G %a %y' /dev/hugepages/* >"$RES/hugepages-before.txt" 2>/dev/null
echo "=== short run started $(date -u +%FT%TZ) on $(hostname)"
for arm in x a b y z; do one short-glm-tp4-1u-p128__$arm $arm ingested-meta-models--Muse-Glimmer-30B-tp4 "$INST_TP4" $((4 * HP_PER_SLICE)); done
for arm in x y; do
  one short-l8b-tp2-1u-p128__$arm $arm llama-3.1-8b-instruct-good-tp2 "$INST_TP2" $((2 * HP_PER_SLICE))
  one short-l8b-tp4-1u-p128__$arm $arm llama-3.1-8b-instruct-good-tp4 "$INST_ONE_TP4" $((4 * HP_PER_SLICE))
done
echo "=== short run finished $(date -u +%FT%TZ); failed runs: [${fail# }]"
[ -z "$fail" ] && echo ok >"$RES/short-run.done" || echo "failed:$fail" >"$RES/short-run.done"

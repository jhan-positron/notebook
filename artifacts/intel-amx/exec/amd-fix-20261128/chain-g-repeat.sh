#!/usr/bin/env bash
# amd-fix-20261128, step S5 item 5 of muse-glimmer/status/fix-amd-regression.md: the repeat of cell G on the
# optional second AMD test machine. The acceptance checks are read on machine T. This repeat shows whether a
# second machine gives the same differences.
# Words: tron = the inference program under test. Cell G = Muse Glimmer on 4 cards, 2 engines, 8 users, prompt
# 1024. Build M = the base build. Build F = the fixed build. Arm = one file under test with its environment.
# glibc setting = GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes> (512 by default).
# What runs, one queue after the other:
#   1. two sampler runs of build M (specs/s5-pos-G.spec): where its two work arrays lie at the glibc setting 3968
#      and at the default setting. The settings of the arms were selected on machine T, so this run shows whether
#      they put the arrays at the same offsets here.
#   2. the counted passes of cell G with the arms of specs/s5.arms, passes 5101 to 5104
# The read-out of both queues is fixed in the README, table "State", row "Repeat of cell G on andoria-07".
# It runs detached on the test machine, from a local copy of this folder (argument 1).
# Output: the files of the queues, the log chain-g-repeat.log and the marker chain-g-repeat.done in
#   exec/results/amd-fix-20261128/<host>/.
# Usage: (setsid nohup bash <local copy>/chain-g-repeat.sh <local copy> >/dev/null 2>&1 </dev/null &)
set -u
S=${1:?the local copy of the script folder}
. "$S/settings-$(hostname).sh"
R=/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/$HOST
mkdir -p "$R" || exit 1
exec >>"$R/chain-g-repeat.log" 2>&1
ts() { date -u +%FT%TZ; }
rm -f "$R/chain-g-repeat.done"
echo "=== repeat of cell G started $(ts) pid $$ on $HOST from $S ==="
step() { echo "$(ts) start: $*"; "$@"; echo "$(ts) end (exit code $?): $1 $2"; }
step bash "$S/queue-extra.sh" "$S" "$S/specs/s5-pos-G.spec" s5-pos-G
step bash "$S/queue-s5.sh" "$S" "5101 5102 5103 5104" "$S/specs/s5.arms" "x y M N O F J K H Q" "G"
echo ended >"$R/chain-g-repeat.done"
echo "=== repeat of cell G finished $(ts) ==="

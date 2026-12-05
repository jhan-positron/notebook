#!/usr/bin/env bash
# amd-fix-20261128: the queues that follow step S1c on the AMD test machine, one after the other, so that their
# order is fixed. Queues that wait for the queue lock at the same time get it in no fixed order, so this script
# starts each queue only when the one before it has ended.
# Words: tron = the inference program under test. Build M = the base build. Build F = the fixed build of the PR
# branch (the wrapper for both model shapes). Build S = form 1 of decision 2 of the plan
# muse-glimmer/status/fix-amd-regression.md: the wrapper for kv_mul 16 only, llama-3.1-8b unchanged. Build E and
# build I = experimental builds, never merged. Cell G = Muse Glimmer, 8 users. Cell L = llama-3.1-8b, 32 users.
# Pilot comparison, counted pass, sampler run: see queue-pairs.sh, queue-s5.sh and queue-extra.sh.
# What runs, after the marker of step S1c exists (the wait ends after 6 hours without it):
#   1. build S is staged for runtron, then the same-tokens check of builds M and S (queue-amd-identity.sh)
#   2. step S4 check 4 for build S in cell G: build S against build E with both arrays at offset 2304
#   3. the counted passes of step S5 with build S, passes 5201 to 5204 (specs/s5-S.arms)
#   4. the sampler runs of build S (specs/s5S-samplers.spec)
#   5. pilot tests of build I (extra work, no step of the plan): build I against build F in cells G and L, then a
#      scan of build I over 16 glibc settings in each cell
# The read-out of every queue is fixed in the README, table "State", row of 2026-11-29 10:44.
# It runs detached on the test machine, from a local copy of this folder (argument 1).
# Output: the files of the queues, the log chain-after-s1c.log and the marker chain-after-s1c.done in
#   exec/results/amd-fix-20261128/<host>/.
# Usage: (setsid nohup bash <local copy>/chain-after-s1c.sh <local copy> >/dev/null 2>&1 </dev/null &)
set -u
S=${1:?the local copy of the script folder}
. "$S/settings-$(hostname).sh"
R=/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/$HOST
exec >>"$R/chain-after-s1c.log" 2>&1
ts() { date -u +%FT%TZ; }
rm -f "$R/chain-after-s1c.done"
echo "=== chain after S1c started $(ts) pid $$ from $S ==="
WAIT_STEP_S=20
WAIT_LIMIT_STEPS=1080   # 1080 steps of 20 s = 6 hours
n=0
until [ -e "$R/queue-s1c-1401.done" ] || [ "$n" -ge "$WAIT_LIMIT_STEPS" ]; do sleep "$WAIT_STEP_S"; n=$((n + 1)); done
if [ ! -e "$R/queue-s1c-1401.done" ]; then
  echo "$(ts) no marker of step S1c after 6 hours; nothing runs"
  echo "no S1c marker" >"$R/chain-after-s1c.done"
  exit 1
fi
echo "$(ts) marker of step S1c: $(cat "$R/queue-s1c-1401.done")"
step() { echo "$(ts) start: $*"; "$@"; echo "$(ts) end (exit code $?): $1 $2"; }
step bash "$S/stage-runtron.sh" s
rm -f "$R/queue-amd-identity.done"
step bash "$S/queue-amd-identity.sh" "$S" "m s"
step bash "$S/queue-pairs.sh" "$S" G "$S/specs/s4S-G.spec" "961 962 963" s4S-G
step bash "$S/queue-s5.sh" "$S" "5201 5202 5203 5204" "$S/specs/s5-S.arms" "x y M N O S U V H W"
step bash "$S/queue-extra.sh" "$S" "$S/specs/s5S-samplers.spec" s5S-samplers
step bash "$S/queue-pairs.sh" "$S" G "$S/specs/i-G.spec" "964 965 966" i-G
step bash "$S/queue-pairs.sh" "$S" L "$S/specs/i-L.spec" "964 965 966" i-L
step bash "$S/queue-glibc-scan.sh" "$S" G I "" 5300 "971 972 973" iscan-G
step bash "$S/queue-glibc-scan.sh" "$S" L I "" 5300 "971 972 973" iscan-L
echo ended >"$R/chain-after-s1c.done"
echo "=== chain after S1c finished $(ts) ==="

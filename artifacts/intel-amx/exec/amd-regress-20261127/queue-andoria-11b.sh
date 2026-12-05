#!/usr/bin/env bash
# amd-regress-20261127: the work queue of andoria-11 after the first look of level L2 (it replaces
# queue-andoria-11.sh). It waits until no chain and no run of this account is active and then runs:
#   1. pilot runs with tron's trace capture, nightly files x and y, cell L (2 repeats)
#   2. pilot runs with a perf profile of all threads of the engines, the same arms, cell L
#   3. the second block of the comparison of the nightly files (passes 5 to 8, the same cells and settings as
#      block 1), with the arms x, y, z (second copy of x) and our own builds X and Y of the same two commits.
#      The plan asks for this block because cell G and cell C were "open" at the first look.
# Words: level L2 = the rinzler file started by hand with the load of the nightly test. Arm = one rinzler file.
# Pilot run = a run that is not counted, because the measurement tool disturbs the engines.
# It runs from the second copy of the scripts (scripts-l2b), detached. Log: <results>/andoria-11/l2-chain.log.
set -u
R=/home/jhan/workspace/intel-AMX/exec/results/amd-regress-20261127/andoria-11
S=/var/tmp/jhan/amd-regress-20261127/scripts-l2b
echo $$ >/var/tmp/jhan/amd-regress-20261127/queue.pid
# Bracket in the pattern: pgrep must not match itself.
while pgrep -u "$(id -u)" -f "[l]2-chain.sh|[l]2-run.sh|/[c]hain.sh|[r]un-cell.sh" >/dev/null; do sleep 5; done
sleep 5
export SETTINGS=$S/settings-andoria-11.sh
ROUNDS=2 CELLS=L ARMS="x y" CAPTURE=90:1500 PASSES="21 22" TAG=l2capL bash "$S/l2-chain.sh"
ROUNDS=2 CELLS=L ARMS="x y" PERF=88:15 PERF_THREADS='.' PASSES="31 32" TAG=l2perfL bash "$S/l2-chain.sh"
ARMS="x y z X Y" bash "$S/l2-prepare-arms.sh" >/var/tmp/jhan/amd-regress-20261127/l2-prepare-arms.out 2>&1
ROUNDS=4 CELLS="G L C" ARMS="x y z X Y" PASSES="5 6 7 8" TAG=l2block2 bash "$S/l2-chain.sh"
echo done >"$R/queue-andoria-11b.done"

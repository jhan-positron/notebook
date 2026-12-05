#!/usr/bin/env bash
# amd-regress-20261127: the work queue of andoria-11 after its first block of level L2 (chain l2block1).
# It waits for the marker of that block and then runs, one after the other:
#   1. pilot runs with tron's trace capture, nightly files x and y, cells G and L (2 repeats each)
#   2. pilot runs with a perf profile of the worker threads, the same arms and cells
#   3. the counted comparison of the nightly files x and y with our own builds X and Y of the same commits,
#      cells G and L, 4 passes (pass numbers 11 to 14)
# Words: level L2 = the rinzler file started by hand with the load of the nightly test. Arm = one rinzler file.
# Pilot run = a run that is not counted, because the measurement tool disturbs the engines.
# It runs from the second copy of the scripts (scripts-l2b), detached. Log: <results>/andoria-11/l2-chain.log.
set -u
R=/home/jhan/workspace/intel-AMX/exec/results/amd-regress-20261127/andoria-11
S=/var/tmp/jhan/amd-regress-20261127/scripts-l2b
while [ ! -e "$R/chain-l2block1.done" ]; do sleep 20; done
sleep 5
export SETTINGS=$S/settings-andoria-11.sh
ROUNDS=2 CELLS=G ARMS="x y" CAPTURE=32:1500 PASSES="21 22" TAG=l2capG bash "$S/l2-chain.sh"
ROUNDS=2 CELLS=L ARMS="x y" CAPTURE=90:1500 PASSES="21 22" TAG=l2capL bash "$S/l2-chain.sh"
ROUNDS=2 CELLS=G ARMS="x y" PERF=29:15 PASSES="31 32" TAG=l2perfG bash "$S/l2-chain.sh"
ROUNDS=2 CELLS=L ARMS="x y" PERF=88:15 PASSES="31 32" TAG=l2perfL bash "$S/l2-chain.sh"
ARMS="x y X Y" bash "$S/l2-prepare-arms.sh" >/var/tmp/jhan/amd-regress-20261127/l2-prepare-arms.out 2>&1
ROUNDS=2 CELLS=L ARMS="x y X Y" PASSES="11 12 13 14" TAG=l2eaL bash "$S/l2-chain.sh"
ROUNDS=4 CELLS=G ARMS="x y X Y" PASSES="11 12 13 14" TAG=l2eaG bash "$S/l2-chain.sh"
echo done >"$R/queue-andoria-11.done"

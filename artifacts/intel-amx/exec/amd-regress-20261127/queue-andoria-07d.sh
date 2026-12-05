#!/usr/bin/env bash
# amd-regress-20261127: the last part of the work queue of andoria-07 (it replaces queue-andoria-07c.sh).
# It waits for the marker of the pilot chain l2stat2 and then runs, one after the other:
#   1. profile pilots of ALL hot threads of the engines (pool workers, the thread of the forward pass, the driver
#      threads), cell G, arms x y (nightly files) and X Y (own builds), 2 repeats
#   2. counter pilots of the thread of the forward pass alone
#   3. one pilot run per nightly file with "perf c2c" (cache lines that several cores share)
#   4. counter pilots of the pool workers: where cache lines come from
#   5. the page-cache test of level L3 (chain d2): cell L, the two copies of build x in three file states
# Words: level L2 = the rinzler file started by hand with the load of the nightly test. Level L3 = runtron with our
# own builds. Pilot run = a run that is not counted, because the measurement tool disturbs the engines.
# It runs from the second copy of the scripts (scripts-l2b), detached.
set -u
R=/home/jhan/workspace/intel-AMX/exec/results/amd-regress-20261127/andoria-07
S=/var/tmp/jhan/amd-regress-20261127/scripts-l2b
echo $$ >/var/tmp/jhan/amd-regress-20261127/queue.pid
while [ ! -e "$R/chain-l2stat2.done" ]; do sleep 20; done
sleep 5
export SETTINGS=$S/settings-andoria-07.sh
CELLS=G ARMS="x y X Y" ROUNDS=2 PERF=29:15 PERF_THREADS='worker$|^rinzler$|TX-|RX-' PASSES="35 36" TAG=l2perfall bash "$S/l2-chain.sh"
CELLS=G ARMS="x y X Y" ROUNDS=2 PERFSTAT=29:15 PERF_THREADS='^rinzler$' \
  PERFSTAT_EVENTS="cycles:u,instructions:u,branch-misses:u,L1-dcache-load-misses:u,cache-misses:u" \
  PASSES="45 46" TAG=l2statmain bash "$S/l2-chain.sh"
CELLS=G ARMS="x y" ROUNDS=2 PERFC2C=29:12 PASSES="71" TAG=l2c2c bash "$S/l2-chain.sh"
CELLS=G ARMS="x y X Y" ROUNDS=2 PERFSTAT=29:15 \
  PERFSTAT_EVENTS="cycles:u,ls_any_fills_from_sys.near_cache:u,ls_any_fills_from_sys.far_cache:u,ls_any_fills_from_sys.local_ccx:u,ls_any_fills_from_sys.dram_io_near:u" \
  PASSES="61 62" TAG=l2stat3 bash "$S/l2-chain.sh"
PASSES="11 12 13 14" CELLS="L" ARMS="x z f g e h" ARMDEFS="x=x:fresh0 z=z:fresh0 f=x:fresh1 g=z:fresh1 e=x:evict h=z:evict" TAG=d2 bash "$S/chain.sh"
echo done >"$R/queue-andoria-07d.done"

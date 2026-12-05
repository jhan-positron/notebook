#!/usr/bin/env bash
# amd-regress-20261127: the last part of the work queue of andoria-07 (it replaces the earlier queue scripts). It waits until no chain and no run of this account is
# active and then runs, one after the other:
#   1. counter pilots of ALL threads of the engines: CPU cycles in user mode and in kernel mode, page faults,
#      thread switches, moves between CPUs. Cell G, arms x y (nightly files) and X Y (own builds), 2 repeats.
#   2. pilot runs with tron's own attention statistics switched on (TRON_ATTN_STATS=1)
#   3. one pilot run per nightly file with "perf c2c" (cache lines that several cores share)
#   4. the page-cache test of level L3 (chain d2): cell L, the two copies of build x in three file states
# Words: level L2 = the rinzler file started by hand with the load of the nightly test. Level L3 = runtron with our
# own builds. Pilot run = a run that is not counted, because the measurement tool disturbs the engines.
# It runs from the second copy of the scripts (scripts-l2b), detached.
set -u
R=/home/jhan/workspace/intel-AMX/exec/results/amd-regress-20261127/andoria-07
S=/var/tmp/jhan/amd-regress-20261127/scripts-l2b
echo $$ >/var/tmp/jhan/amd-regress-20261127/queue.pid
# Bracket in the pattern: pgrep must not match itself.
while pgrep -u "$(id -u)" -f "[l]2-chain.sh|[l]2-run.sh|/[c]hain.sh|[r]un-cell.sh" >/dev/null; do sleep 5; done
sleep 5
export SETTINGS=$S/settings-andoria-07.sh
CELLS=G ARMS="x y X Y" ROUNDS=2 PERFSTAT=29:15 PERF_THREADS='.' \
  PERFSTAT_EVENTS="cycles:u,cycles:k,page-faults,context-switches,cpu-migrations" \
  PASSES="47 48" TAG=l2statk bash "$S/l2-chain.sh"
# tron's own attention statistics: wall time per layer and per worker, without perf and without the tracer
ENVX="TRON_ATTN_STATS=1" CELLS=G ARMS="x y X Y" ROUNDS=2 PASSES="57 58" TAG=l2attn bash "$S/l2-chain.sh"
CELLS=G ARMS="x y" ROUNDS=2 PERFC2C=29:12 PASSES="71" TAG=l2c2c bash "$S/l2-chain.sh"
PASSES="11 12 13 14" CELLS="L" ARMS="x z f g e h" ARMDEFS="x=x:fresh0 z=z:fresh0 f=x:fresh1 g=z:fresh1 e=x:evict h=z:evict" TAG=d2 bash "$S/chain.sh"
echo done >"$R/queue-andoria-07h.done"

#!/usr/bin/env bash
# amd-regress-20261127: memory-read samples at swapped stack positions on andoria-07, after queue-andoria-07k.sh.
# It waits until no chain and no run of this account is active and then runs three pilot runs with a sampling of
# the memory accesses of the pool workers (hook PERFMEM of l2-run.sh, AMD IBS):
#   pass 82: the slow nightly file y with 1152 spare bytes in the thread-local storage block = at the fast position
#   pass 83: our build Y with 3968 spare bytes = at the slow position of the nightly file
#   pass 84: the nightly file y at its own (slow) position, pool workers only, as the reference of the two
# Together with pass 81 (y and Y at their own positions) this gives both files at both positions.
# Words: level L2 = the rinzler file started by hand with the load of the nightly test. Pilot run = a run that is
# not counted as a rate. IBS = instruction-based sampling of AMD CPUs.
# It runs from the third copy of the scripts (scripts-l2c), detached.
set -u
R=/home/jhan/workspace/intel-AMX/exec/results/amd-regress-20261127/andoria-07
S=/var/tmp/jhan/amd-regress-20261127/scripts-l2c
# Bracket in the pattern: pgrep must not match itself.
while pgrep -u "$(id -u)" -f "[l]2-chain.sh|[l]2-run.sh|/[c]hain.sh|[r]un-cell.sh|[q]ueue-andoria-07k.sh" >/dev/null; do sleep 5; done
echo $$ >/var/tmp/jhan/amd-regress-20261127/queue.pid
sleep 5
export SETTINGS=$S/settings-andoria-07.sh
T="GLIBC_TUNABLES=glibc.rtld.optional_static_tls"
ENVX="$T=1152" CELLS=G ARMS="y" ROUNDS=2 PERFMEM=29:8 PASSES="82" TAG=l2mem82 bash "$S/l2-chain.sh"
ENVX="$T=3968" CELLS=G ARMS="Y" ROUNDS=2 PERFMEM=29:8 PASSES="83" TAG=l2mem83 bash "$S/l2-chain.sh"
CELLS=G ARMS="y" ROUNDS=2 PERFMEM=29:8 PASSES="84" TAG=l2mem84 bash "$S/l2-chain.sh"
echo done >"$R/queue-andoria-07l.done"

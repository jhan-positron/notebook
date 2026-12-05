#!/usr/bin/env bash
# amd-regress-20261127: the position scan and the counted position test on andoria-07, after queue-andoria-07j.sh.
# It waits until no chain and no run of this account is active and then runs, one after the other:
#   1. The position scan: the slow nightly file y (Nov 26) at 32 positions of the stack frames of its worker
#      threads, 128 bytes apart over one page of 4096 bytes. The position is set with spare bytes in the
#      thread-local storage block (GLIBC_TUNABLES=glibc.rtld.optional_static_tls, see queue-andoria-07j.sh).
#      Stack pointer of file y inside the attention kernel, modulo 4096 = (3136 - (spare - 512)) modulo 4096.
#      Every run is a pilot run with tron's own attention timers (TRON_ATTN_STATS=1), 1 round. The order of the
#      positions is random (fixed seed). Pass number = 300 + position / 64.
#   2. The counted position test: cell G, arms x (nightly file of Nov 25), y (nightly file of Nov 26) and t (the
#      same file as y, started with 1152 spare bytes, which puts its stack frames where our own build has them).
#      4 passes of 4 rounds, as the counted blocks before. No measurement tool is attached.
# Words: level L2 = the rinzler file started by hand with the load of the nightly test. Pilot run = a run that is
# not counted as a rate. It runs from the third copy of the scripts (scripts-l2c), detached.
set -u
R=/home/jhan/workspace/intel-AMX/exec/results/amd-regress-20261127/andoria-07
S=/var/tmp/jhan/amd-regress-20261127/scripts-l2c
echo $$ >/var/tmp/jhan/amd-regress-20261127/queue.pid
# Bracket in the pattern: pgrep must not match itself.
while pgrep -u "$(id -u)" -f "[l]2-chain.sh|[l]2-run.sh|/[c]hain.sh|[r]un-cell.sh|[q]ueue-andoria-07j.sh" >/dev/null; do sleep 5; done
sleep 5
export SETTINGS=$S/settings-andoria-07.sh
T="GLIBC_TUNABLES=glibc.rtld.optional_static_tls"
for pos in $(python3 -c "import random; a=[64+128*k for k in range(32)]; random.Random(5022).shuffle(a); print(' '.join(map(str,a)))"); do
  spare=$(( 512 + (3136 - pos + 4096) % 4096 ))
  ENVX="TRON_ATTN_STATS=1 $T=$spare" CELLS=G ARMS="y" ROUNDS=1 PASSES="$((300 + pos / 64))" TAG="l2scan$pos" bash "$S/l2-chain.sh"
done
echo done >"$R/queue-andoria-07k-scan.done"
. "$SETTINGS"
export L2_VER_t=$L2_VER_y L2_SHA_t=$L2_SHA_y L2_ENV_t="$T=1152"
ROUNDS=4 CELLS=G ARMS="x y t" PASSES="401 402 403 404" TAG=l2fix bash "$S/l2-chain.sh"
echo done >"$R/queue-andoria-07k.done"

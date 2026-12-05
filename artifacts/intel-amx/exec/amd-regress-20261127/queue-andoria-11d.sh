#!/usr/bin/env bash
# amd-regress-20261127: a short position scan of the llama-3.1-8b attention kernel on andoria-11, after
# queue-andoria-11c.sh. It waits until no chain and no run of this account is active and then runs pilot runs in
# cell L (llama-3.1-8b, 32 users) with tron's own attention timers (TRON_ATTN_STATS=1), 1 round each:
#   pass 500: the nightly file x (Nov 25) as shipped, as the reference level
#   passes 504 to 560: the nightly file y (Nov 26) at 8 positions of the stack frames of its worker threads, 512
#     bytes apart. Stack pointer of file y inside the llama-3.1-8b kernel, modulo 4096 = (2304 - (spare - 512))
#     modulo 4096, where "spare" is the value of GLIBC_TUNABLES=glibc.rtld.optional_static_tls. Pass = 500 + position / 64.
#   pass 501: the nightly file x again at the end (drift check)
# The question: is there a position at which the Nov 26 file is as fast as the Nov 25 file in this cell?
# Words: level L2 = the rinzler file started by hand with the load of the nightly test. Pilot run = a run that is
# not counted as a rate. It runs from the third copy of the scripts (scripts-l2c), detached.
set -u
R=/home/jhan/workspace/intel-AMX/exec/results/amd-regress-20261127/andoria-11
S=/var/tmp/jhan/amd-regress-20261127/scripts-l2c
# Bracket in the pattern: pgrep must not match itself.
while pgrep -u "$(id -u)" -f "[l]2-chain.sh|[l]2-run.sh|/[c]hain.sh|[r]un-cell.sh|[q]ueue-andoria-11c.sh" >/dev/null; do sleep 5; done
echo $$ >/var/tmp/jhan/amd-regress-20261127/queue.pid
sleep 5
export SETTINGS=$S/settings-andoria-11.sh
T="GLIBC_TUNABLES=glibc.rtld.optional_static_tls"
ENVX="TRON_ATTN_STATS=1" CELLS=L ARMS="x" ROUNDS=1 PASSES="500" TAG=l2lscan500 bash "$S/l2-chain.sh"
for pos in $(python3 -c "import random; a=[256+512*k for k in range(8)]; random.Random(5022).shuffle(a); print(' '.join(map(str,a)))"); do
  spare=$(( 512 + (2304 - pos + 4096) % 4096 ))
  ENVX="TRON_ATTN_STATS=1 $T=$spare" CELLS=L ARMS="y" ROUNDS=1 PASSES="$((500 + pos / 64))" TAG="l2lscan$pos" bash "$S/l2-chain.sh"
done
ENVX="TRON_ATTN_STATS=1" CELLS=L ARMS="x" ROUNDS=1 PASSES="501" TAG=l2lscan501 bash "$S/l2-chain.sh"
echo done >"$R/queue-andoria-11d.done"

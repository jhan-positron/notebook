#!/usr/bin/env bash
# amd-regress-20261127: the stack position test and more pilot runs on andoria-07, after queue-andoria-07h.sh.
# It waits until no chain and no run of this account is active and then runs, one after the other:
#   1. The stack position test. The rinzler files differ in the size of their thread-local storage (TLS). glibc puts
#      the TLS block at the top of every thread stack, so the size sets where the stack frames of all threads lie.
#      The glibc setting glibc.rtld.optional_static_tls (environment variable GLIBC_TUNABLES) adds spare bytes to that
#      block. With it the stack frames of one file can be moved to the position that they have in another file,
#      without any change of the file. Every run has tron's own attention timers on (TRON_ATTN_STATS=1) and a
#      low-rate sample of the stack pointer of the workers (PERFSP), which proves the position.
#      The attention kernel (apply_page_range) keeps its local arrays in a stack frame that is aligned to 64 bytes:
#      9,408 bytes in commit x and 13,824 bytes in commit y. Position of that frame modulo 4096, relative to a
#      constant of the commit: nightly x 1408, our X 704, nightly y 3072, our Y 2432.
#        pass 101: x y X Y with the default (512 spare bytes)
#        pass 104: Y with 3968 spare bytes = our build at the frame position of the slow nightly file (3072)
#        pass 109: y with 1152 spare bytes = the slow nightly file at the frame position of our build (2432)
#        pass 107: y with 4608 spare bytes = its own position, one page lower: a control of the setting itself
#        pass 102: y with 2496 spare bytes = frame position 1088               pass 112: the same again
#        pass 106: y with 576 spare bytes  = frame position 3008, 64 bytes from its own
#        pass 114: y with 640 spare bytes  = frame position 2944, 128 bytes from its own
#        pass 110: y with 768 spare bytes  = frame position 2816, 256 bytes from its own (does the effect repeat
#                  every 256 bytes, the size of one Q vector and of one K row, or only every 4096 bytes?)
#        pass 103: x with 2624 spare bytes = frame position 3392               pass 113: the same again
#        pass 105: X with 1920 spare bytes = frame position 3392 (same code and same position as pass 103)
#        pass 108: x with 4608 spare bytes = its own position, one page lower
#   2. one pilot run per binary with a sampling of the memory accesses of ALL engine threads (PERFMEM)
#   3. two pilot runs per binary with counters of the pool workers for misses of the address translation caches
# Cell G (Muse Glimmer), arms x y (nightly files of Nov 25 and Nov 26) and X Y (our builds of the same commits).
# Words: level L2 = the rinzler file started by hand with the load of the nightly test. Pilot run = a run that is
# not counted as a rate. TLS sizes of the files, rounded to 64 bytes: x 17,856, y 19,968, X 14,464, Y 16,512 bytes.
# It runs from the third copy of the scripts (scripts-l2c), detached.
set -u
R=/home/jhan/workspace/intel-AMX/exec/results/amd-regress-20261127/andoria-07
S=/var/tmp/jhan/amd-regress-20261127/scripts-l2c
echo $$ >/var/tmp/jhan/amd-regress-20261127/queue.pid
# Bracket in the pattern: pgrep must not match itself.
while pgrep -u "$(id -u)" -f "[l]2-chain.sh|[l]2-run.sh|/[c]hain.sh|[r]un-cell.sh|[q]ueue-andoria-07h.sh" >/dev/null; do sleep 5; done
sleep 5
export SETTINGS=$S/settings-andoria-07.sh
perf list 2>/dev/null >"$R/perf-list.txt"
T="GLIBC_TUNABLES=glibc.rtld.optional_static_tls"
one() {  # one <pass> <arms> <spare bytes or "default">
  local envx="TRON_ATTN_STATS=1"; [ "$3" = default ] || envx="$envx $T=$3"
  ENVX="$envx" CELLS=G ARMS="$2" ROUNDS=2 PERFSP=29:4 PASSES="$1" TAG="l2tls$1" bash "$S/l2-chain.sh"
}
one 101 "x y X Y" default
one 104 "Y" 3968
one 109 "y" 1152
one 107 "y" 4608
one 102 "y" 2496
one 106 "y" 576
one 114 "y" 640
one 110 "y" 768
one 103 "x" 2624
one 105 "X" 1920
one 108 "x" 4608
one 112 "y" 2496
one 113 "x" 2624
echo done >"$R/queue-andoria-07j-tls.done"
CELLS=G ARMS="x y X Y" ROUNDS=2 PERFMEM=29:8 PERF_THREADS='.' PASSES="81" TAG=l2mem bash "$S/l2-chain.sh"
CELLS=G ARMS="x y X Y" ROUNDS=2 PERFSTAT=29:15 PERFSTAT_EVENTS="dTLB-loads:u,dTLB-load-misses:u,iTLB-load-misses:u,L1-dcache-prefetches:u,cycles:u" \
  PASSES="91 92" TAG=l2stat3 bash "$S/l2-chain.sh"
echo done >"$R/queue-andoria-07j.done"

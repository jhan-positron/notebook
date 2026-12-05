#!/usr/bin/env bash
# amd-regress-20261127: the last part of the work queue of andoria-07. It waits for the marker of the pilot chain
# l2stat2 and then runs, one after the other:
#   1. pilot runs that count where cache lines come from (another core, another group of cores, memory), cell G,
#      arms x y (nightly files) and X Y (own builds), 2 repeats
#   2. pilot runs that count misaligned memory reads, and pilot runs that count misses of the instruction fetch
#   3. one pilot run per nightly file with "perf c2c" (cache lines that several cores share)
#   4. the page-cache test of level L3 (chain d2): cell L, the two copies of build x in three file states
# Words: level L2 = the rinzler file started by hand with the load of the nightly test. Level L3 = runtron with our
# own builds. Pilot run = a run that is not counted, because the measurement tool disturbs the engines.
# It runs from the second copy of the scripts (scripts-l2b), detached.
set -u
R=/home/jhan/workspace/intel-AMX/exec/results/amd-regress-20261127/andoria-07
S=/var/tmp/jhan/amd-regress-20261127/scripts-l2b
while [ ! -e "$R/chain-l2stat2.done" ]; do sleep 20; done
sleep 5
export SETTINGS=$S/settings-andoria-07.sh
CELLS=G ARMS="x y X Y" ROUNDS=2 PERFSTAT=29:15 \
  PERFSTAT_EVENTS="cycles:u,ls_any_fills_from_sys.near_cache:u,ls_any_fills_from_sys.far_cache:u,ls_any_fills_from_sys.local_ccx:u,ls_any_fills_from_sys.dram_io_near:u" \
  PASSES="61 62" TAG=l2stat3 bash "$S/l2-chain.sh"
# misaligned memory reads (a read that crosses a cache line or a page) and store-to-load conflicts
CELLS=G ARMS="x y X Y" ROUNDS=2 PERFSTAT=29:15 \
  PERFSTAT_EVENTS="cycles:u,ls_misal_loads.ma64:u,ls_misal_loads.ma4k:u,ls_bad_status2.stli_other:u,ls_stlf:u" \
  PASSES="81 82" TAG=l2stat4 bash "$S/l2-chain.sh"
# instruction fetch: misses of the cache of decoded instructions, of the instruction cache, of the instruction TLB
CELLS=G ARMS="x y X Y" ROUNDS=2 PERFSTAT=29:15 \
  PERFSTAT_EVENTS="cycles:u,op_cache_hit_miss.op_cache_miss:u,ic_tag_hit_miss.instruction_cache_miss:u,bp_l1_tlb_miss_l2_tlb_miss.all:u,bp_de_redirect:u" \
  PASSES="91 92" TAG=l2stat5 bash "$S/l2-chain.sh"
CELLS=G ARMS="x y" ROUNDS=2 PERFC2C=29:12 PASSES="71" TAG=l2c2c bash "$S/l2-chain.sh"
PASSES="11 12 13 14" CELLS="L" ARMS="x z f g e h" ARMDEFS="x=x:fresh0 z=z:fresh0 f=x:fresh1 g=z:fresh1 e=x:evict h=z:evict" TAG=d2 bash "$S/chain.sh"
echo done >"$R/queue-andoria-07c.done"

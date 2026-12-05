#!/bin/bash
# perf-kv.sh - CPU counters on kvhello at single settings (AMD Zen 4 event names of perf 6.8).
# One run = one setting (offset of S = Q = W) with one group of events. Every group holds the work counter
# ls_dispatch.store_dispatch (stores sent to the load-store unit: a fixed number per visit) and 4 more events.
# The runs go in two passes: the offsets in the given order, then in the opposite order.
# Environment: BIN OUT TAG CPUS T MEM LEVEL OFFS (list of offsets) [REPS (1500)] [BATCH (1024)] [EXTRA] [SETFMT, e.g. 2304:2304:%s]
set -u
: "${BIN:?}" "${OUT:?}" "${TAG:?}" "${CPUS:?}" "${T:?}" "${MEM:?}" "${LEVEL:?}" "${OFFS:?}"
REPS=${REPS:-1500}; BATCH=${BATCH:-1024}; EXTRA=${EXTRA:-}
W=ls_dispatch.store_dispatch:u
GROUPS_=(
 "g1|$W,cycles:u,instructions:u,ls_dispatch.ld_dispatch:u,ex_no_retire.load_not_complete:u"
 "g2|$W,ls_stlf:u,ls_bad_status2.stli_other:u,ls_misal_loads.ma4k:u,ls_misal_loads.ma64:u"
 "g3|$W,ls_l1_d_tlb_miss.all:u,ls_l1_d_tlb_miss.all_l2_miss:u,ls_l1_d_tlb_miss.tlb_reload_4k_l2_hit:u,ls_l1_d_tlb_miss.tlb_reload_1g_l2_hit:u"
 "g4|$W,ls_mab_alloc.load_store_allocations:u,ls_mab_alloc.hardware_prefetcher_allocations:u,ls_dmnd_fills_from_sys.all:u,ls_hw_pf_dc_fills.all:u"
 "g5|$W,ls_dmnd_fills_from_sys.local_l2:u,ls_dmnd_fills_from_sys.local_ccx:u,ls_dmnd_fills_from_sys.dram_io_near:u,ls_hw_pf_dc_fills.dram_io_near:u"
 "g6|$W,l2_pf_hit_l2.l1_stride:u,l2_pf_hit_l2.l1_stream:u,l2_pf_hit_l2.l1_region:u,l2_pf_hit_l2.l2_stream:u"
 "g7|$W,l2_pf_miss_l2_l3.l1_stride:u,l2_pf_miss_l2_l3.l1_stream:u,l2_pf_miss_l2_l3.l1_region:u,l2_pf_miss_l2_l3.l2_stream:u"
 "g8|$W,l2_pf_miss_l2_hit_l3.l1_stride:u,l2_pf_miss_l2_hit_l3.l1_stream:u,de_dis_dispatch_token_stalls1.load_queue_rsrc_stall:u,de_dis_dispatch_token_stalls1.store_queue_rsrc_stall:u"
 "g9|$W,l2_cache_req_stat.ls_rd_blk_c:u,l2_cache_req_stat.dc_hit_in_l2:u,ls_hw_pf_dc_fills.local_l2:u,ls_hw_pf_dc_fills.local_ccx:u"
)
[ -n "${ONLY:-}" ] && GROUPS_=("${GROUPS_[@]:0:$ONLY}")
log="$OUT/perf-$TAG.log"
echo "start $(date -u +%FT%TZ) host $(hostname) TAG=$TAG LEVEL=$LEVEL T=$T CPUS=$CPUS MEM=$MEM OFFS=[$OFFS] REPS=$REPS BATCH=$BATCH EXTRA=[$EXTRA] load $(cut -d' ' -f1-3 /proc/loadavg)" >> "$log"
rev=$(echo $OFFS | tr ' ' '\n' | tac | tr '\n' ' ')
for pass in 1 2; do
  [ $pass = 1 ] && order=$OFFS || order=$rev
  for g in "${GROUPS_[@]}"; do
    name=${g%%|*}; ev=${g#*|}
    for off in $order; do
      base="$OUT/perf-$TAG-L$LEVEL-o$off-$name-p$pass"
      # shellcheck disable=SC2086
      perf stat -x, -e "$ev" -o "$base.stat" -- "$BIN" -L "$LEVEL" -t "$T" -c "$CPUS" -m "$MEM" -s "$(printf "${SETFMT:-%s}" "$off")" -n "$BATCH" -r "$REPS" $EXTRA > "$base.txt" 2> "$base.err"
      echo "$(date -u +%FT%TZ) $base exit $?" >> "$log"
    done
  done
done
echo "end $(date -u +%FT%TZ)" >> "$log"
touch "$OUT/perf-$TAG.done"

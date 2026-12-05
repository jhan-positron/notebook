#!/bin/bash
# perf-kv-pf.sh - as perf-kv.sh, but the groups count every class of hardware prefetcher (AMD Zen 4 event names of
# perf 6.8): the 5 classes of the second-level cache (stream, next line, up/down, burst, stride) and the 3 classes of
# the first-level cache (stream, stride, region), each split by where the request found the line (L2, L3, memory).
# One run = one setting (offset of S = Q = W) with one group of events. Every group holds the work counter
# ls_dispatch.store_dispatch (stores sent to the load-store unit: a fixed number per visit) and 4 more events.
# The runs go in two passes: the offsets in the given order, then in the opposite order.
# Environment: BIN OUT TAG CPUS T MEM LEVEL OFFS (list of offsets) [REPS (1500)] [BATCH (1024)] [EXTRA] [SETFMT, e.g. 2304:2304:%s]
set -u
: "${BIN:?}" "${OUT:?}" "${TAG:?}" "${CPUS:?}" "${T:?}" "${MEM:?}" "${LEVEL:?}" "${OFFS:?}"
REPS=${REPS:-1500}; BATCH=${BATCH:-1024}; EXTRA=${EXTRA:-}
W=ls_dispatch.store_dispatch:u
GROUPS_=(
 "g21|$W,l2_pf_miss_l2_l3.l2_stream:u,l2_pf_miss_l2_l3.l2_next_line:u,l2_pf_miss_l2_l3.l2_up_down:u,l2_pf_miss_l2_l3.l2_burst:u"
 "g22|$W,l2_pf_miss_l2_l3.l2_stride:u,l2_pf_miss_l2_l3.l1_stream:u,l2_pf_miss_l2_l3.l1_stride:u,l2_pf_miss_l2_l3.l1_region:u"
 "g23|$W,l2_pf_hit_l2.l2_stream:u,l2_pf_hit_l2.l2_next_line:u,l2_pf_hit_l2.l2_up_down:u,l2_pf_hit_l2.l2_burst:u"
 "g24|$W,l2_pf_hit_l2.l2_stride:u,l2_pf_hit_l2.l1_stream:u,l2_pf_hit_l2.l1_stride:u,l2_pf_hit_l2.l1_region:u"
 "g25|$W,l2_pf_miss_l2_hit_l3.l2_stream:u,l2_pf_miss_l2_hit_l3.l2_next_line:u,l2_pf_miss_l2_hit_l3.l2_up_down:u,l2_pf_miss_l2_hit_l3.l2_burst:u"
 "g26|$W,l2_pf_miss_l2_hit_l3.l2_stride:u,l2_pf_miss_l2_hit_l3.l1_stream:u,l2_pf_miss_l2_hit_l3.l1_stride:u,l2_pf_miss_l2_hit_l3.l1_region:u"
 "g27|$W,l2_pf_hit_l2.all:u,l2_pf_miss_l2_hit_l3.all:u,l2_pf_miss_l2_l3.all:u,l2_cache_req_stat.ls_rd_blk_c:u"
 "g28|$W,cycles:u,ex_no_retire.load_not_complete:u,ls_dmnd_fills_from_sys.dram_io_near:u,ls_hw_pf_dc_fills.dram_io_near:u"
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

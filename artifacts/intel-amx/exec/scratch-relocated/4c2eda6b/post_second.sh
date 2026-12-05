#!/usr/bin/env bash
# Read the second look of the revert runs (passes 505 to 508). Argument: the results folder of one host.
set -u
A=${1:?results folder of one host}
X=/home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202
echo "queue marker: $(cat "$A/queue-counted-505.done" 2>/dev/null || echo none)"
echo "counted runs of the passes 505 to 508 with the marker ok: $(ls "$A"/l2/G__*__p50[5-8].ok 2>/dev/null | wc -l)"
tail -n 1 "$A/queue-counted.log" | cut -c1-200
date -u +"analysis started %FT%TZ"
echo "===== the rule: the open pairs over the 8 passes 501 to 508 (file analysis-revert-second.json)"
python3 -B "$X/analyze.py" "$A" 501-508 --level L2 --pairs D:E,D:f,C:D,C:E,C:f,E:f,D:h,D:m,C:h,C:m,E:h,E:m \
  --two-sided D:E,D:f,E:f,D:h,D:m,E:h,E:m --json "$A/analysis-revert-second.json" | grep -v '^   arm ' | cut -c1-200
python3 -B "$X/pairs-table.py" "$A/analysis-revert-second.json"
echo "===== the passes 505 to 508 alone, with the fresh copies r and s (file analysis-revert-copies2.json)"
python3 -B "$X/analyze.py" "$A" 505-508 --level L2 \
  --pairs C:D,C:E,C:r,C:s,C:f,C:h,C:m,D:E,D:r,D:s,E:s,r:s,E:r,D:f,D:h,D:m,E:f,E:h,E:m,s:f,s:h,s:m,r:f,r:h,r:m \
  --two-sided D:E,D:r,D:s,E:s,r:s,E:r,D:f,D:h,D:m,E:f,E:h,E:m,s:f,s:h,s:m,r:f,r:h,r:m --json "$A/analysis-revert-copies2.json" | grep -v '^   arm ' | cut -c1-200
python3 -B "$X/pairs-table.py" "$A/analysis-revert-copies2.json"
echo "===== load (file load-revert-second.json)"
python3 -B "$X/load-summary.py" "$A" 505-508 --json "$A/load-revert-second.json"
echo "===== the two engines read apart (appended to engine-split.txt)"
echo "engine split appended $(date -u +%FT%TZ)"
python3 -B "$X/engine-split.py" "$A" 505-508 "C:D,D:E,D:r,D:s,E:s,r:s,D:f,D:h,D:m,E:f,E:h,E:m" | tee -a "$A/engine-split.txt"
grep -n 'pass 50[5-8] cell G arm order' "$A/l2-chain.log" | cut -c1-120

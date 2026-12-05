#!/usr/bin/env bash
# amd-regress-20261127: per-function profiles (perf-funcs.py) for every profile file of one host and one cell.
# Runs on the agent machine, at most NPAR at a time (default 5; the account may use 6 CPUs there).
# Words: arm = one rinzler file under test (x, y, u, v = nightly files; X, A, B, Y = our own builds).
# A nightly file has no function names; its samples take the names of our own build of the same commit.
# Usage: HOST=andoria-07 CELL=G [PASSES="31 32"] bash perf-all.sh
set -u
HOST=${HOST:?}; CELL=${CELL:-G}; PASSES=${PASSES:-"31 32"}; NPAR=${NPAR:-5}
S=$(dirname "$(readlink -f "$0")")
L=/home/jhan/workspace/intel-AMX/exec/results/amd-regress-20261127/$HOST/l2/logs
U=/home/jhan/workspace/ai-runs/amd-regress-20261127-debs/unpacked
C=/home/jhan/workspace/intel-AMX/exec/results/amd-regress-20261127/packages
bin() { case $1 in
  x|z) echo "$U/2026.11.25-73ab1891" ;; y) echo "$U/2026.11.26-d78690db" ;; u) echo "$U/2026.11.27-d78690db" ;; v) echo "$U/2026.11.28-d78690db" ;;
  X) echo "$U/b35build.x-73ab1891" ;; A) echo "$U/b35build.a-1a7e0b63" ;; B) echo "$U/b35build.b-67a380d9" ;; Y) echo "$U/b35build.y-d78690db" ;; esac; }
names() { case $1 in x|z|X) echo "$U/b35build.x-73ab1891" ;; A) echo "$U/b35build.a-1a7e0b63" ;; B) echo "$U/b35build.b-67a380d9" ;; *) echo "$U/b35build.y-d78690db" ;; esac; }
n=0
for p in $PASSES; do
  for f in "$L"/${CELL}__?__p${p}.*.perf.ips.gz; do
    [ -e "$f" ] || continue
    out=${f%.perf.ips.gz}.perf.funcs.json
    [ -s "$out" ] && continue
    arm=$(basename "$f" | sed -E 's/^[A-Z0-9]+__(.)__.*/\1/')
    nice -n 10 python3 -B "$S/perf-funcs.py" --binary "$(bin "$arm")/opt/positron/bin/rinzler" --names "$(names "$arm")/opt/positron/bin/rinzler" \
      --ips "$f" --json "$out" --top 30 --cache "$C/linenames-$(basename "$(bin "$arm")").json" >"${f%.perf.ips.gz}.perf.funcs.txt" 2>&1 &
    n=$((n + 1)); [ $((n % NPAR)) -eq 0 ] && wait
  done
done
wait
ls "$L" | grep -c "perf.funcs.json"

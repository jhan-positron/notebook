#!/bin/bash
# perf-chain-a07-8.sh - CPU counters of kvhello LEVEL 4 (binary kvhello.h4) on andoria-07 under two more kinds of
# stream load, with the load program streamw (the stream threads of kvmini4_load3.c as a program of their own, so
# the counters count the lab program only):
#   part n  non-temporal store streams on 6 cache groups (24 stream threads), 12 lab threads: NO delay in run11
#   part f  ordinary-store streams ("fill") on 3 cache groups (12 stream threads), 6 lab threads: +162 % in run11
# Setting as perf-chain-a07-7.sh: far walk, exp results in W, S and Q at 2,304, W at 64 (slow) and at 1,088 (fast).
#   c8n, c8f  the 9 counter groups of perf-kv.sh (cycles, fills by source, TLB, stalls)
#   p8n, p8f  the 8 counter groups of perf-kv-pf.sh (prefetch requests by prefetcher class)
# Each group runs at both offsets in two passes. 100 batches per run. est. 5 minutes.
# Pages of 1 GiB: 2 (a file in /dev/hugepages, removed at the end of each part).
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
export BIN=$L/h4/kvhello OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/perf
export MEM=file:/dev/hugepages/jhan-kvhello SETFMT="2304:2304:%s" EXTRA="-d 211 -x" LEVEL=4 REPS=100
[ -e "$OUT/perf-chain-8.start" ] && { echo "chain 8 has run here"; exit 3; }
cp "$SRC/streamw" "$L/streamw" && chmod +x "$L/streamw"
[ "$(sha256sum "$L/streamw" | cut -c1-16)" = 0b8a29a5f012cbe3 ] || { echo "streamw has the wrong sha256" > "$OUT/perf-chain-8.not-run"; exit 3; }
echo "binary $(sha256sum "$BIN" | cut -c1-16) streamw $(sha256sum "$L/streamw" | cut -c1-16) start $(date -u +%FT%TZ) load $(cut -d' ' -f1-3 /proc/loadavg)" > $OUT/perf-chain-8.start
part() { # part <letter> <stream mode> <lab CPUs> <lab threads> <stream CPUs>
  export CPUS=$3 T=$4
  "$L/streamw" 900 "$2" "$5" > "$OUT/perf-chain-8-streamw-$1.txt" 2>&1 &
  local mp=$!
  sleep 1.5
  TAG=c8$1 OFFS="64 1088" bash $L/perf-kv.sh
  TAG=p8$1 OFFS="64 1088" bash $L/perf-kv-pf.sh
  if kill -0 "$mp" 2>/dev/null; then echo "part $1: stream load ($2 on $5) alive at the end $(date -u +%FT%TZ)" >> $OUT/perf-chain-8.start
  else echo "PROBLEM: part $1: the stream load ended before the end $(date -u +%FT%TZ)" >> $OUT/perf-chain-8.start; fi
  kill "$mp" 2>/dev/null; wait "$mp" 2>/dev/null
  rm -f /dev/hugepages/jhan-kvhello
  sleep 2
}
part n nt   98-99,106-107,114-115,122-123,130-131,138-139 12 100-103,108-111,116-119,124-127,132-135,140-143
part f fill 98-99,106-107,114-115 6 100-103,108-111,116-119
echo "chain end $(date -u +%FT%TZ) load $(cut -d' ' -f1-3 /proc/loadavg)" > $OUT/perf-chain-8.done

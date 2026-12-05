#!/usr/bin/env bash
# amd-regress-20261127: memory read throughput per CPU socket of an AMD test machine of the type genoa96
# (2 sockets with 96 cores each). It runs membw.c on the CPU cores that tron (the inference program under test)
# gives to its engines, so the numbers show what two engines on one socket can get.
# Words: engine = one runtron process with its own FPGA cards. Half A, half B = the cores of the first and of the
# second engine of 2 cards on a socket (tron's resource map, server type genoa96). NUMA node = the memory of one
# CPU socket. The test uses 48 MiB of ordinary memory per thread for 3 s per step and opens no card.
# It must not run while engines run. Usage: bash membw.sh > membw-<host>.txt
set -u
HERE=$(dirname "$(readlink -f "$0")")
BIN=${BIN:-/var/tmp/jhan/amd-regress-20261127/membw}
mkdir -p "$(dirname "$BIN")"
gcc -O3 -march=znver3 -pthread "$HERE/membw.c" -o "$BIN" || { echo "compile failed"; exit 1; }
S0A="1,3,8-10,16-21,24-29,4,6-7,12-14,32-37,40-45"
S0B="48,50-51,56-58,64-69,72-77,52,54-55,60-62,80-85,88-93"
S1A="96,98-99,104-106,112-117,120-125,100,102-103,108-110,128-133,136-141"
S1B="144,146-147,152-154,160-165,168-173,148,150-151,156-158,176-181,184-189"
echo "# memory read throughput on $(hostname) at $(date -u +%FT%TZ); 48 MiB per thread, 3 s per step"
for n in 0 1; do echo "# node$n: $(awk '/MemTotal|MemFree/{printf "%s %.1f GiB  ", $3, $4/1048576}' /sys/devices/system/node/node$n/meminfo)"; done
step() { # $1 label, $2 CPU list, $3 optional: boundary CPU for the split into two halves
  local out; out=$("$BIN" 3 48 "$2")
  local nodes; nodes=$(awk '$1=="cpu"{n[$4]++} END{for(k in n) printf "node%s=%d ", k, n[k]}' <<<"$out")
  if [ -n "${3:-}" ]; then
    echo "$1: $(awk -v b="$3" '$1=="cpu"{if($2<b){a+=$5;na++}else{c+=$5;nc++}} END{printf "half A %.1f GB/s (%d threads), half B %.1f GB/s (%d threads), together %.1f GB/s", a, na, c, nc, a+c}' <<<"$out"); buffers on $nodes"
  else
    echo "$1: $(tail -1 <<<"$out" | cut -d'(' -f1); per thread $(awk '$1=="cpu"{s+=$5;n++} END{printf "%.2f GB/s", s/n}' <<<"$out"); buffers on $nodes"
  fi
}
step "socket 0, one core" "8"
step "socket 1, one core" "104"
step "socket 0, half A alone" "$S0A"
step "socket 0, half B alone" "$S0B"
step "socket 0, both halves" "$S0A,$S0B" 48
step "socket 1, half A alone" "$S1A"
step "socket 1, half B alone" "$S1B"
step "socket 1, both halves" "$S1A,$S1B" 144
step "socket 0 half A and socket 1 half A" "$S0A,$S1A" 96

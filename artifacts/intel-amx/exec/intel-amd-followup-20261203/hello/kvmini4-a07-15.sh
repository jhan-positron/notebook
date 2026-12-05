#!/bin/bash
# kvmini4-a07-15.sh - run15 on andoria-07: the AMD side of the control of the copy load, lab copy kvmini4.load5.
# Why: in the stream mode "copy" the compiled program calls the C library memcpy for each 1 MiB (the compiler
# replaced the store loop of the source by that call). The C library chooses its copy code at run time from the
# CPU vendor and the cache sizes. So the copy threads of the runs 11 to 14 here and of the runs 6 to 9 on the
# Intel machine may have run different instructions. kvmini4.load5 adds three stream modes whose instructions
# are fixed in the program itself:
#   cploop  load 64 bytes, ordinary store of 64 bytes (the CPU reads the target line first)
#   cpnt    load 64 bytes, non-temporal store of 64 bytes (the target line is not read first)
#   movsb   one "rep movsb" instruction for each 1 MiB (the copy code of the CPU itself)
# Parts (the copy state of run12 to run14: 4 loaded cache groups, 8 lab and 16 stream threads):
#   B1  machine facts: C library version, cache sizes, tunables of the C library; a copy of libc.so.6 for objdump
#   B2  W 2,560 against 1,088 and its control under each of the four copy modes; swapped pair and prefetch request
#       under cploop and movsb; W 64 under each mode; repeats at the end; kvmini4.load3 as the link to run 11 to 14
#   B3  which instructions run in the mode "copy": the tool spsample reads the instruction pointer of the running
#       threads 30 times. These two runs are not timed steps. The mode "movsb" is the control of the method.
# 27 timed runs and 2 sampled runs, est. 2 minutes. Pages of 1 GiB: at most 2 (anonymous).
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello
NAME=${KVMINI_NAME:-kvmini4-run15}
GB=/sys/kernel/mm/hugepages/hugepages-1048576kB
WANT="kvmini4.load3:aae441b431669c25 kvmini4.load5:a327b78a702ded61 spsample:6c9feae0d18f2549"
lab() { # lab <first cache group> <number of groups> <first CPU of group 0>: 2 lab CPUs per group
  local out="" g b
  for g in $(seq "$1" $(( $1 + $2 - 1 ))); do b=$(( $3 + 8 * g )); out="$out${out:+,}$(( b + 2 ))-$(( b + 3 ))"; done
  echo "$out"
}
str() { # str <first cache group> <number of groups> <first CPU of group 0>: 4 stream CPUs per group
  local out="" g b
  for g in $(seq "$1" $(( $1 + $2 - 1 ))); do b=$(( $3 + 8 * g )); out="$out${out:+,}$(( b + 4 ))-$(( b + 7 ))"; done
  echo "$out"
}

busy=$(pgrep -u "$(id -un)" -x -c 'kvhello(\..*)?|kvmini4?(\..*)?|perf|membw|spsample')
if [ "$busy" -ne 0 ] || [ -e "$OUT/$NAME.txt" ]; then
  [ -e "$OUT/$NAME.txt" ] && have="exists already" || have="not present"
  echo "$(date -u +%FT%TZ) $NAME not run: $busy kvhello, kvmini, membw, spsample or perf processes of ours; output file $NAME.txt $have" |
    tee "$OUT/$NAME.not-run"
  exit 3
fi
for w in $WANT; do
  f=${w%%:*}
  cp "$SRC/$f" "$L/$f" && chmod +x "$L/$f"
  got=$(sha256sum "$L/$f" | cut -c1-16)
  if [ "$got" != "${w#*:}" ]; then
    echo "$(date -u +%FT%TZ) $NAME not run: $f has sha256 $got, expected ${w#*:}" | tee "$OUT/$NAME.not-run"
    exit 3
  fi
done

full() { # full <label> <extra arrays> <stream mode> <program> <arguments>: one run, all output lines
  echo "== $1"; local e=$2 m=$3 p=$4; shift 4
  KV_EXTRA=$e KV_STREAM=$m "$L/$p" "$@" || echo "PROBLEM: exit $?"
}
P3=kvmini4.load3; P5=kvmini4.load5
{
  echo "start $(date -u +%FT%TZ) host $(hostname)"
  echo "binaries: kvmini4.load3 $(sha256sum "$L/kvmini4.load3" | cut -c1-16), kvmini4.load5 $(sha256sum "$L/kvmini4.load5" | cut -c1-16), spsample $(sha256sum "$L/spsample" | cut -c1-16)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "pages of 1 GiB: $(cat $GB/nr_hugepages) in all, $(cat $GB/free_hugepages) free; node 0 free $(cat /sys/devices/system/node/node0/hugepages/hugepages-1048576kB/free_hugepages), node 1 free $(cat /sys/devices/system/node/node1/hugepages/hugepages-1048576kB/free_hugepages)"
  A4=$(lab 0 4 96); S4=$(str 0 4 96)
  echo "CPU lists: lab $A4, stream $S4"
  echo "#### part B1: machine facts"
  echo "C library: $(getconf GNU_LIBC_VERSION)"
  echo "cache sizes by getconf, bytes: first level data $(getconf LEVEL1_DCACHE_SIZE), second level $(getconf LEVEL2_CACHE_SIZE), third level $(getconf LEVEL3_CACHE_SIZE)"
  LIBC=$(ldd "$L/kvmini4.load5" | awk '/libc\.so/{print $3}')
  LD=$(ldd "$L/kvmini4.load5" | awk '/ld-linux/{print $1}')
  echo "C library file: $LIBC, loader: $LD"
  echo "tunables of the C library (x86):"
  "$LD" --list-tunables 2>&1 | grep -E 'x86_|hwcaps' || echo "(the loader gives no list of tunables)"
  mkdir -p "$OUT/libc"
  cp -L "$LIBC" "$OUT/libc/libc.so.6" && echo "copy of the C library for objdump: $OUT/libc/libc.so.6, sha256 $(sha256sum "$OUT/libc/libc.so.6" | cut -c1-16), $(stat -c %s "$OUT/libc/libc.so.6") bytes"
  echo "#### part B2: the four copy modes"
  full "B: 8 lab threads, no stream threads" 0 read $P5 "$A4" -
  for m in copy cploop cpnt movsb; do
    full "B: ONE stream thread on CPU 100, mode $m" 0 $m $P5 "$A4" 100
  done
  for m in copy cploop cpnt movsb; do
    full "B: $m 4 groups, W 2560 against 1088" 0 $m $P5 "$A4" "$S4" 2560 1088
    full "B: $m 4 groups, control W 1088 against 1088" 0 $m $P5 "$A4" "$S4" 1088 1088
  done
  full "B: cploop 4 groups, pair swapped, W 1088 against 2560" 0 cploop $P5 "$A4" "$S4" 1088 2560
  full "B: movsb 4 groups, pair swapped, W 1088 against 2560" 0 movsb $P5 "$A4" "$S4" 1088 2560
  full "B: cploop 4 groups, W 2560 against 1088, prefetch request 8 rows ahead" 0 cploop $P5 "$A4" "$S4" 2560 1088 8
  full "B: movsb 4 groups, W 2560 against 1088, prefetch request 8 rows ahead" 0 movsb $P5 "$A4" "$S4" 2560 1088 8
  for m in copy cploop cpnt movsb; do
    full "B: $m 4 groups, W 64 against 1088" 0 $m $P5 "$A4" "$S4"
  done
  for m in copy cploop cpnt movsb; do
    full "B: $m 4 groups, W 2560 against 1088, repeat" 0 $m $P5 "$A4" "$S4" 2560 1088
  done
  full "B: load3 copy 4 groups, W 2560 against 1088" 0 copy $P3 "$A4" "$S4" 2560 1088
  full "B: 8 lab threads, no stream threads, at the end" 0 read $P5 "$A4" -
  echo "#### part B3: instruction pointer samples (not timed steps)"
  for m in copy movsb; do
    echo "== S: instruction pointer samples, mode $m, 2 lab threads on 98-99, 4 stream threads on 100-103"
    KV_EXTRA=0 KV_STREAM=$m "$L/spsample" -r -m -o "$OUT/$NAME.ip-$m.tsv" -d 1.0 -i 50 -n 30 -- "$L/kvmini4.load5" 98-99 100-103 2560 1088 || echo "PROBLEM: exit $?"
    echo "sample table: $NAME.ip-$m.tsv, $(wc -l < "$OUT/$NAME.ip-$m.tsv") lines"
  done
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
echo "end $(date -u +%FT%TZ); runs $(grep -c '^== B' "$OUT/$NAME.txt") of 27 timed and $(grep -c '^== S' "$OUT/$NAME.txt") of 2 sampled; with a problem: $(grep -c '^PROBLEM' "$OUT/$NAME.txt"); without 1 GiB pages: $(grep -c 'no 1 GiB pages' "$OUT/$NAME.txt")" | tee "$OUT/$NAME.done"

#!/bin/bash
# kvmini4-3b35-10.sh - control of the copy load on delphi-3b35 (Intel Xeon 6962P), lab copy kvmini4.load5.
# Why: in the stream mode "copy" the compiled program calls the C library memcpy for each 1 MiB (the compiler
# replaced the store loop of the source by that call). The C library chooses its copy code at run time from the
# CPU vendor and the cache sizes. So the copy threads of the runs 6 to 9 here and of the runs 11 to 14 on the AMD
# machine may have run different instructions. kvmini4.load5 adds three stream modes whose instructions are
# fixed in the program itself:
#   cploop  load 64 bytes, ordinary store of 64 bytes (the CPU reads the target line first)
#   cpnt    load 64 bytes, non-temporal store of 64 bytes (the target line is not read first)
#   movsb   one "rep movsb" instruction for each 1 MiB (the copy code of the CPU itself)
# Parts (12 lab threads on 96-107; "72" = 72 stream threads on 36 cores, both hardware threads of each core):
#   N1  machine facts: C library version, cache sizes, tunables of the C library; a copy of libc.so.6 for objdump
#   N2  W 2,560 against 1,088 and its control under each of the four copy modes; swapped pair and prefetch request
#       under cploop and movsb; W 64 under each mode; repeats at the end; kvmini4.load3 as the link to run 7 to 9
#   N3  which instructions run in the mode "copy": the tool spsample reads the instruction pointer of the running
#       threads 30 times. These two runs are not timed steps. The mode "movsb" is the control of the method (its
#       samples must lie at the rep movsb instruction of the program).
# 27 timed runs and 2 sampled runs, est. 2 minutes. Pages of 1 GiB in use at one time: at most 2 (anonymous).
# Start it through icap/h3b35.sh m10 (pins this script to our side CPUs; the threads pin themselves).
# The script does not run when a kvhello, kvmini, membw or perf process of ours runs, or when its output exists.
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35/hello
NAME=${KVMINI_NAME:-kvmini4-run10}
NODES=/sys/devices/system/node
WANT="kvmini4.load3:aae441b431669c25 kvmini4.load5:a327b78a702ded61 spsample:6c9feae0d18f2549"
mkdir -p "$L" "$OUT"

busy=$(pgrep -u "$(id -un)" -x -c 'kvhello(\..*)?|kvmini4?(\..*)?|perf|membw(\..*)?|spsample')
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
sib() { # sib <first> <last>: the second hardware threads of the cores first..last, as a comma list
  local out="" c s
  for c in $(seq "$1" "$2"); do
    s=$(tr ',-' '  ' < /sys/devices/system/cpu/cpu$c/topology/thread_siblings_list | awk -v c="$c" '{for(i=1;i<=NF;i++) if($i!=c) print $i}')
    out="$out${out:+,}$s"
  done
  echo "$out"
}
LAB12=96-107; S36=108-143; S72=$S36,$(sib 108 143)
for c in $(echo "$S72" | tr ',' ' '); do # every stream CPU must be one of ours
  for x in $(seq ${c%-*} ${c#*-}); do
    if ! { [ "$x" -ge 96 ] && [ "$x" -le 143 ]; } && ! { [ "$x" -ge 240 ] && [ "$x" -le 287 ]; }; then
      echo "$(date -u +%FT%TZ) $NAME not run: stream CPU $x is not one of our CPUs 96-143 and 240-287" | tee "$OUT/$NAME.not-run"
      exit 3
    fi
  done
done
free_gb() { for d in "$NODES"/node[0-9]*; do echo -n "${d##*/} $(cat "$d/hugepages/hugepages-1048576kB/free_hugepages") "; done; }
TMP=$L/$NAME.step.tmp

step() { # step <label> <program> <extra arrays> <stream mode> <lab CPU list> <stream CPU list or -> [lab arguments...]
  local label=$1 prog=$2 extra=$3 mode=$4 lab=$5 load=$6; shift 6
  echo "== $label"
  local t1 t2
  t1=$(date -u +%s.%N)
  KV_EXTRA=$extra KV_STREAM=$mode "$L/$prog" "$lab" "$load" "$@" > "$TMP" 2>&1 || echo "PROBLEM: exit $?"
  t2=$(date -u +%s.%N)
  cat "$TMP"
  echo "step times (UTC, s): start $t1, end $t2"
}
P3=kvmini4.load3; P5=kvmini4.load5
{
  echo "start $(date -u +%FT%TZ) host $(hostname), this script on the CPUs $(taskset -cp $$ | sed 's/.*: //')"
  echo "binaries: kvmini4.load3 $(sha256sum "$L/kvmini4.load3" | cut -c1-16), kvmini4.load5 $(sha256sum "$L/kvmini4.load5" | cut -c1-16), spsample $(sha256sum "$L/spsample" | cut -c1-16)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "free pages of 1 GiB per memory node: $(free_gb)"
  echo "CPU lists: LAB12=$LAB12 S72=$S72"
  echo "#### part N1: machine facts"
  echo "C library: $(getconf GNU_LIBC_VERSION)"
  echo "cache sizes by getconf, bytes: first level data $(getconf LEVEL1_DCACHE_SIZE), second level $(getconf LEVEL2_CACHE_SIZE), third level $(getconf LEVEL3_CACHE_SIZE)"
  LIBC=$(ldd "$L/kvmini4.load5" | awk '/libc\.so/{print $3}')
  LD=$(ldd "$L/kvmini4.load5" | awk '/ld-linux/{print $1}')
  echo "C library file: $LIBC, loader: $LD"
  echo "tunables of the C library (x86):"
  "$LD" --list-tunables 2>&1 | grep -E 'x86_|hwcaps' || echo "(the loader gives no list of tunables)"
  mkdir -p "$OUT/libc"
  cp -L "$LIBC" "$OUT/libc/libc.so.6" && echo "copy of the C library for objdump: $OUT/libc/libc.so.6, sha256 $(sha256sum "$OUT/libc/libc.so.6" | cut -c1-16), $(stat -c %s "$OUT/libc/libc.so.6") bytes"
  echo "#### part N2: the four copy modes"
  step "N: 12 lab threads, no stream threads" $P5 0 read $LAB12 -
  for m in copy cploop cpnt movsb; do
    step "N: ONE stream thread on CPU 120, mode $m" $P5 0 $m $LAB12 120
  done
  for m in copy cploop cpnt movsb; do
    step "N: $m 72, W 2560 against 1088" $P5 0 $m $LAB12 $S72 2560 1088
    step "N: $m 72, control W 1088 against 1088" $P5 0 $m $LAB12 $S72 1088 1088
  done
  step "N: cploop 72, pair swapped, W 1088 against 2560" $P5 0 cploop $LAB12 $S72 1088 2560
  step "N: movsb 72, pair swapped, W 1088 against 2560" $P5 0 movsb $LAB12 $S72 1088 2560
  step "N: cploop 72, W 2560 against 1088, prefetch request 8 rows ahead" $P5 0 cploop $LAB12 $S72 2560 1088 8
  step "N: movsb 72, W 2560 against 1088, prefetch request 8 rows ahead" $P5 0 movsb $LAB12 $S72 2560 1088 8
  for m in copy cploop cpnt movsb; do
    step "N: $m 72, W 64 against 1088" $P5 0 $m $LAB12 $S72
  done
  for m in copy cploop cpnt movsb; do
    step "N: $m 72, W 2560 against 1088, repeat" $P5 0 $m $LAB12 $S72 2560 1088
  done
  step "N: load3 copy 72, W 2560 against 1088" $P3 0 copy $LAB12 $S72 2560 1088
  step "N: 12 lab threads, no stream threads, at the end" $P5 0 read $LAB12 -
  echo "#### part N3: instruction pointer samples (not timed steps)"
  for m in copy movsb; do
    echo "== S: instruction pointer samples, mode $m, 2 lab threads on 96-97, 8 stream threads on 108-115"
    KV_EXTRA=0 KV_STREAM=$m "$L/spsample" -r -m -o "$OUT/$NAME.ip-$m.tsv" -d 1.0 -i 50 -n 30 -- "$L/kvmini4.load5" 96-97 108-115 2560 1088 > "$TMP" 2>&1 || echo "PROBLEM: exit $?"
    cat "$TMP"
    echo "sample table: $NAME.ip-$m.tsv, $(wc -l < "$OUT/$NAME.ip-$m.tsv") lines"
  done
  echo "free pages of 1 GiB per memory node: $(free_gb)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
rm -f "$TMP"
echo "end $(date -u +%FT%TZ); steps $(grep -c '^== N' "$OUT/$NAME.txt") of 27 timed and $(grep -c '^== S' "$OUT/$NAME.txt") of 2 sampled; with a problem: $(grep -c '^PROBLEM' "$OUT/$NAME.txt"); without 1 GiB pages: $(grep -c 'no 1 GiB pages' "$OUT/$NAME.txt")" | tee "$OUT/$NAME.done"

#!/bin/bash
# kvmini4-3b35-9.sh - test of the cache-ways hypothesis on delphi-3b35 (Intel Xeon 6962P) with the lab copy
# kvmini4.load4 (KV_EXTRA=n keeps n extra 4 KiB arrays in the first-level data cache of every lab thread).
# Why: under a copy load the Intel CPU shows the place effect at about one twentieth of the AMD size. Hypothesis:
# the first-level data cache of the AMD core has 8 ways, that of the Intel core 12, and one visit keeps 8 lines
# per set in use (4 of the V rows, one each of W, S, Q and the V sums). With 4 extra arrays the Intel core has 8
# ways left. If the hypothesis holds, the Intel effect grows with KV_EXTRA=4.
# Parts (12 lab threads on 96-107; "copy 72" = 72 stream threads that copy memory):
#   M1  validity: kvmini4.load3 and kvmini4.load4 with 0 extra arrays must give the same pair value
#   M2  4 extra arrays: control, W 2,560, 64, 0 against 1,088; then 1, 2, 3, 5, 6, 8 extra arrays at W 2,560
#   M3  4 extra arrays without stream threads: control, W 2,560, 64, 0
#   M4  scan with 4 extra arrays under the copy load: W at 34 offsets against 1,088
#   M5  4 extra arrays with the prefetch request 8 rows ahead; 0 extra arrays at the end
# 60 runs, est. 4 minutes. Pages of 1 GiB in use at one time: at most 2 (anonymous, no file stays).
# Start it through icap/h3b35.sh m9 (pins this script to our side CPUs; the threads pin themselves).
# The script does not run when a kvhello, kvmini, membw or perf process of ours runs, or when its output exists.
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35/hello
NAME=${KVMINI_NAME:-kvmini4-run9}
NODES=/sys/devices/system/node
WANT="kvmini4.load3:aae441b431669c25 kvmini4.load4:03c640e7a63e5fcd"
mkdir -p "$L" "$OUT"

busy=$(pgrep -u "$(id -un)" -x -c 'kvhello(\..*)?|kvmini4?(\..*)?|perf|membw(\..*)?')
if [ "$busy" -ne 0 ] || [ -e "$OUT/$NAME.txt" ]; then
  [ -e "$OUT/$NAME.txt" ] && have="exists already" || have="not present"
  echo "$(date -u +%FT%TZ) $NAME not run: $busy kvhello, kvmini, membw or perf processes of ours; output file $NAME.txt $have" |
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
P3=kvmini4.load3; P4=kvmini4.load4
{
  echo "start $(date -u +%FT%TZ) host $(hostname), this script on the CPUs $(taskset -cp $$ | sed 's/.*: //')"
  echo "binaries: kvmini4.load3 $(sha256sum "$L/kvmini4.load3" | cut -c1-16), kvmini4.load4 $(sha256sum "$L/kvmini4.load4" | cut -c1-16)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "free pages of 1 GiB per memory node: $(free_gb)"
  echo "CPU lists: LAB12=$LAB12 S72=$S72"
  echo "#### part M1: validity"
  step "M: load3, 12 lab threads, no stream threads" $P3 0 read $LAB12 -
  step "M: load4 extra 0, ONE stream thread on CPU 120, mode copy" $P4 0 copy $LAB12 120
  step "M: load3, copy 72, W 2560 against 1088" $P3 0 copy $LAB12 $S72 2560 1088
  step "M: load4 extra 0, copy 72, W 2560 against 1088" $P4 0 copy $LAB12 $S72 2560 1088
  step "M: load4 extra 0, copy 72, control W 1088 against 1088" $P4 0 copy $LAB12 $S72 1088 1088
  step "M: load4 extra 0, no stream threads, W 2560 against 1088" $P4 0 read $LAB12 - 2560 1088
  echo "#### part M2: extra arrays under the copy load"
  step "M: load4 extra 4, copy 72, control W 1088 against 1088" $P4 4 copy $LAB12 $S72 1088 1088
  step "M: load4 extra 4, copy 72, W 2560 against 1088" $P4 4 copy $LAB12 $S72 2560 1088
  step "M: load4 extra 4, copy 72, W 64 against 1088" $P4 4 copy $LAB12 $S72 64 1088
  step "M: load4 extra 4, copy 72, W 0 against 1088" $P4 4 copy $LAB12 $S72 0 1088
  for e in 1 2 3 5 6 8; do
    step "M: load4 extra $e, copy 72, W 2560 against 1088" $P4 $e copy $LAB12 $S72 2560 1088
  done
  echo "#### part M3: 4 extra arrays without stream threads"
  step "M: load4 extra 4, no stream threads, control W 1088 against 1088" $P4 4 read $LAB12 - 1088 1088
  step "M: load4 extra 4, no stream threads, W 2560 against 1088" $P4 4 read $LAB12 - 2560 1088
  step "M: load4 extra 4, no stream threads, W 64 against 1088" $P4 4 read $LAB12 - 64 1088
  step "M: load4 extra 4, no stream threads, W 0 against 1088" $P4 4 read $LAB12 - 0 1088
  echo "#### part M4: scan with 4 extra arrays under the copy load"
  for o in 0 64 $(seq 128 128 3968) 4032; do
    step "M: scan load4 extra 4, copy 72, W $o against 1088" $P4 4 copy $LAB12 $S72 $o 1088
  done
  echo "#### part M5"
  step "M: load4 extra 4, copy 72, control W 1088 against 1088, prefetch request 8 rows ahead" $P4 4 copy $LAB12 $S72 1088 1088 8
  step "M: load4 extra 4, copy 72, W 2560 against 1088, prefetch request 8 rows ahead" $P4 4 copy $LAB12 $S72 2560 1088 8
  step "M: load4 extra 4, copy 72, W 2560 against 1088, repeat" $P4 4 copy $LAB12 $S72 2560 1088
  step "M: load4 extra 4, copy 72, control W 1088 against 1088, repeat" $P4 4 copy $LAB12 $S72 1088 1088
  step "M: load4 extra 0, copy 72, W 2560 against 1088, at the end" $P4 0 copy $LAB12 $S72 2560 1088
  step "M: load3, 12 lab threads, no stream threads, at the end" $P3 0 read $LAB12 -
  echo "free pages of 1 GiB per memory node: $(free_gb)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
rm -f "$TMP"
echo "end $(date -u +%FT%TZ); steps $(grep -c '^== ' "$OUT/$NAME.txt") of 60; with a problem: $(grep -c '^PROBLEM' "$OUT/$NAME.txt"); without 1 GiB pages: $(grep -c 'no 1 GiB pages' "$OUT/$NAME.txt")" | tee "$OUT/$NAME.done"

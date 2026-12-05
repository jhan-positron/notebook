#!/bin/bash
# kvmini4-3b35-11.sh - the place of the query row source (qsrc) on delphi-3b35 (Intel Xeon 6962P), lab copy
# kvmini4.load6.
# Why: a check of the runs 7 and 8 found that the size of the place effect of W differs between the 12 lab threads
# by 1.7 to 2.3 times in an order that repeats, and that this order follows the place of qsrc inside its 4 KiB
# page (qsrc = 4 KiB on the heap with the source of the 16 query rows, copied into Q in the prepare step of every
# visit). The places of qsrc were read on another machine, so that was an inference. kvmini4.load6 prints the
# addresses in the run itself (lines "A") and can put qsrc of every lab thread at one place (KV_QSRC).
# Questions: 1  does the order of the threads follow the place of qsrc on this machine (qsrc where malloc puts it)?
#            2  does the effect of W move when the place of qsrc is set, and how large does it get?
# Steps (12 lab threads on 96-107; "72" = 72 stream threads on 36 cores, both hardware threads of each core;
# stream mode cploop = load 64 bytes, ordinary store of 64 bytes):
#   link    kvmini4.load5 and kvmini4.load6 with qsrc where malloc puts it (the two must agree)
#   scan    KV_QSRC at 15 places, W 2,560 against 1,088 (the order of the places is mixed against a drift)
#   controls: W 1,088 on both sides; no stream threads; prefetch request 8 rows ahead; stream mode movsb;
#           the pair swapped; repeats at the end
# 38 runs, est. 2 minutes. Pages of 1 GiB in use at one time: at most 2 (anonymous, no file stays).
# Start it through icap/h3b35.sh m11 (pins this script to our side CPUs; the threads pin themselves).
# The script does not run when a kvhello, kvmini, membw or perf process of ours runs, or when its output exists.
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35/hello
NAME=${KVMINI_NAME:-kvmini4-run11}
NODES=/sys/devices/system/node
WANT="kvmini4.load5:a327b78a702ded61 kvmini4.load6:65c1085115e2c52b"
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

step() { # step <label> <program> <KV_QSRC or -1> <stream mode> <lab CPU list> <stream CPU list or -> [lab arguments...]
  local label=$1 prog=$2 q=$3 mode=$4 lab=$5 load=$6; shift 6
  echo "== $label"
  local t1 t2
  t1=$(date -u +%s.%N)
  KV_QSRC=$q KV_EXTRA=0 KV_STREAM=$mode "$L/$prog" "$lab" "$load" "$@" > "$TMP" 2>&1 || echo "PROBLEM: exit $?"
  t2=$(date -u +%s.%N)
  cat "$TMP"
  echo "step times (UTC, s): start $t1, end $t2"
}
P5=kvmini4.load5; P6=kvmini4.load6
{
  echo "start $(date -u +%FT%TZ) host $(hostname), this script on the CPUs $(taskset -cp $$ | sed 's/.*: //')"
  echo "binaries: kvmini4.load5 $(sha256sum "$L/kvmini4.load5" | cut -c1-16), kvmini4.load6 $(sha256sum "$L/kvmini4.load6" | cut -c1-16)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "free pages of 1 GiB per memory node: $(free_gb)"
  echo "CPU lists: LAB12=$LAB12 S72=$S72"
  echo "#### part Q: the place of qsrc"
  step "Q: 12 lab threads, no stream threads" $P6 -1 read $LAB12 -
  step "Q: ONE stream thread on CPU 120, mode cploop" $P6 -1 cploop $LAB12 120
  step "Q: ONE stream thread on CPU 120, mode movsb" $P6 -1 movsb $LAB12 120
  step "Q: load5 cploop 72, W 2560 against 1088" $P5 -1 cploop $LAB12 $S72 2560 1088
  step "Q: cploop 72, qsrc where malloc puts it, W 2560 against 1088" $P6 -1 cploop $LAB12 $S72 2560 1088
  for q in 1088 3072 64 2304 576 4032 1600 0 2560 832 3584 320 2048 1344 2816; do
    step "Q: cploop 72, qsrc at $q, W 2560 against 1088" $P6 $q cploop $LAB12 $S72 2560 1088
  done
  for q in 64 1088 2560; do
    step "Q: cploop 72, qsrc at $q, control W 1088 against 1088" $P6 $q cploop $LAB12 $S72 1088 1088
  done
  for q in 64 1088 2560; do
    step "Q: no stream threads, qsrc at $q, W 2560 against 1088" $P6 $q read $LAB12 - 2560 1088
  done
  for q in 64 1088; do
    step "Q: cploop 72, qsrc at $q, W 2560 against 1088, prefetch request 8 rows ahead" $P6 $q cploop $LAB12 $S72 2560 1088 8
  done
  for q in 64 1088; do
    step "Q: movsb 72, qsrc at $q, W 2560 against 1088" $P6 $q movsb $LAB12 $S72 2560 1088
  done
  for q in 64 1088; do
    step "Q: cploop 72, qsrc at $q, pair swapped, W 1088 against 2560" $P6 $q cploop $LAB12 $S72 1088 2560
  done
  for q in 64 1088 2560; do
    step "Q: cploop 72, qsrc at $q, W 2560 against 1088, repeat" $P6 $q cploop $LAB12 $S72 2560 1088
  done
  step "Q: cploop 72, qsrc where malloc puts it, W 2560 against 1088, repeat" $P6 -1 cploop $LAB12 $S72 2560 1088
  step "Q: load5 cploop 72, W 2560 against 1088, repeat" $P5 -1 cploop $LAB12 $S72 2560 1088
  step "Q: 12 lab threads, no stream threads, at the end" $P6 -1 read $LAB12 -
  echo "free pages of 1 GiB per memory node: $(free_gb)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
rm -f "$TMP"
echo "end $(date -u +%FT%TZ); steps $(grep -c '^== Q' "$OUT/$NAME.txt") of 38; with a problem: $(grep -c '^PROBLEM' "$OUT/$NAME.txt"); without 1 GiB pages: $(grep -c 'no 1 GiB pages' "$OUT/$NAME.txt")" | tee "$OUT/$NAME.done"

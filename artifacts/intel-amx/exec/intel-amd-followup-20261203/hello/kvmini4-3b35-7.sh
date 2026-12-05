#!/bin/bash
# kvmini4-3b35-7.sh - second heavy-load test on delphi-3b35 (Intel Xeon 6962P) with the lab copy kvmini4.load3,
# in the stream modes that give the delay on the AMD CPU: copy, fill and read.
# Why: run11 on andoria-07 showed that the AMD delay comes with stream threads that READ lines through the caches
# (read streams, and ordinary stores, which read each line before they own it), and not with non-temporal stores.
# The first heavy-load test (kvmini4-3b35-6.sh) chose its heaviest state by the lab visit, and that was the mode
# nt. Its parts C, D and E therefore ran in a mode that shows no delay on the AMD CPU. Its part B has one value
# to follow up: 12 lab threads with 72 copy stream threads gave W 64 against 1,088 = +0.68 % (every lab thread
# +0.55 to +0.88 %), the largest Intel pair value so far.
# Parts:
#   F  copy mode, 72 stream threads: W 64 three times, control twice, W 0, 512, 1,600 (a fast place on AMD), 2,560
#   G  fill mode, 72 stream threads: W 64 twice, control, W 0
#   H  6 lab threads with 84 stream threads: reference, then copy and fill, each with W 64 and control
#   I  fewer stream threads in copy mode (12 and 24 on one hardware thread per core): W 64
#   J  scan in copy mode with 72 stream threads: W at 34 offsets against 1,088
# 60 runs, est. 6 minutes. Pages of 1 GiB in use at one time: at most 2 (anonymous, no file stays).
# Start it through icap/h3b35.sh m7 (pins this script to our side CPUs; the threads pin themselves).
# The script does not run when a kvhello, kvmini, membw or perf process of ours runs, or when its output exists.
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35/hello
NAME=${KVMINI_NAME:-kvmini4-run7}
NODES=/sys/devices/system/node
WANT="kvmini4.load3:aae441b431669c25"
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
LAB6=96-101;  S84=102-143,$(sib 102 143)
for c in $(echo "$S72,$S84" | tr ',' ' '); do # every stream CPU must be one of ours
  for x in $(seq ${c%-*} ${c#*-}); do
    if ! { [ "$x" -ge 96 ] && [ "$x" -le 143 ]; } && ! { [ "$x" -ge 240 ] && [ "$x" -le 287 ]; }; then
      echo "$(date -u +%FT%TZ) $NAME not run: stream CPU $x is not one of our CPUs 96-143 and 240-287" | tee "$OUT/$NAME.not-run"
      exit 3
    fi
  done
done
free_gb() { for d in "$NODES"/node[0-9]*; do echo -n "${d##*/} $(cat "$d/hugepages/hugepages-1048576kB/free_hugepages") "; done; }
TMP=$L/$NAME.step.tmp

step() { # step <label> <stream mode> <lab CPU list> <stream CPU list or -> [lab arguments...]
  local label=$1 mode=$2 lab=$3 load=$4; shift 4
  echo "== $label"
  local t1 t2
  t1=$(date -u +%s.%N)
  KV_STREAM=$mode "$L/kvmini4.load3" "$lab" "$load" "$@" > "$TMP" 2>&1 || echo "PROBLEM: exit $?"
  t2=$(date -u +%s.%N)
  cat "$TMP"
  echo "step times (UTC, s): start $t1, end $t2"
}
fastvisit() { awk '/^W at offset/ && /fast/ {print $NF}' "$TMP"; } # lab visit with W at the second offset, ns
{
  echo "start $(date -u +%FT%TZ) host $(hostname), this script on the CPUs $(taskset -cp $$ | sed 's/.*: //')"
  echo "binary kvmini4.load3 $(sha256sum "$L/kvmini4.load3" | cut -c1-16)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "free pages of 1 GiB per memory node: $(free_gb)"
  echo "CPU lists: LAB12=$LAB12 S36=$S36 S72=$S72 LAB6=$LAB6 S84=$S84"
  echo "#### part F: copy mode, 72 stream threads"
  step "F: 12 lab threads, no stream threads" read $LAB12 -
  step "F: ONE stream thread on CPU 120, mode copy" copy $LAB12 120
  step "F: ONE stream thread on CPU 120, mode fill" fill $LAB12 120
  step "F: copy 72, W 64 against 1088" copy $LAB12 $S72
  step "F: copy 72, control W 1088 against 1088" copy $LAB12 $S72 1088 1088
  step "F: copy 72, W 0 against 1088" copy $LAB12 $S72 0 1088
  step "F: copy 72, W 2560 against 1088" copy $LAB12 $S72 2560 1088
  step "F: copy 72, W 1600 against 1088 (a fast place on the AMD CPU)" copy $LAB12 $S72 1600 1088
  step "F: copy 72, W 512 against 1088" copy $LAB12 $S72 512 1088
  step "F: copy 72, W 64 against 1088, repeat" copy $LAB12 $S72
  step "F: copy 72, control W 1088 against 1088, repeat" copy $LAB12 $S72 1088 1088
  step "F: copy 72, W 64 against 1088, second repeat" copy $LAB12 $S72
  echo "#### part G: fill mode, 72 stream threads"
  step "G: fill 72, W 64 against 1088" fill $LAB12 $S72
  step "G: fill 72, control W 1088 against 1088" fill $LAB12 $S72 1088 1088
  step "G: fill 72, W 0 against 1088" fill $LAB12 $S72 0 1088
  step "G: fill 72, W 64 against 1088, repeat" fill $LAB12 $S72
  echo "#### part H: 6 lab threads, 84 stream threads"
  step "H: 6 lab threads, no stream threads" read $LAB6 -
  step "H: 6 lab threads, copy 84, W 64 against 1088" copy $LAB6 $S84
  step "H: 6 lab threads, copy 84, control W 1088 against 1088" copy $LAB6 $S84 1088 1088
  step "H: 6 lab threads, fill 84, W 64 against 1088" fill $LAB6 $S84
  step "H: 6 lab threads, fill 84, control W 1088 against 1088" fill $LAB6 $S84 1088 1088
  echo "#### part I: fewer stream threads, copy mode"
  step "I: copy 12 (CPUs 132-143), W 64 against 1088" copy $LAB12 132-143
  step "I: copy 24 (CPUs 120-143), W 64 against 1088" copy $LAB12 120-143
  step "I: copy 36 (CPUs 108-143), W 64 against 1088" copy $LAB12 $S36
  echo "#### part J: scan in copy mode with 72 stream threads"
  for o in 0 64 $(seq 128 128 3968) 4032; do
    step "J: scan copy 72, W $o against 1088" copy $LAB12 $S72 $o 1088
  done
  echo "#### end"
  step "F: copy 72, W 64 against 1088, at the end" copy $LAB12 $S72
  step "F: 12 lab threads, no stream threads, at the end" read $LAB12 -
  echo "free pages of 1 GiB per memory node: $(free_gb)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
rm -f "$TMP"
echo "end $(date -u +%FT%TZ); steps $(grep -c '^== ' "$OUT/$NAME.txt") of 60; with a problem: $(grep -c '^PROBLEM' "$OUT/$NAME.txt"); without 1 GiB pages: $(grep -c 'no 1 GiB pages' "$OUT/$NAME.txt")" | tee "$OUT/$NAME.done"

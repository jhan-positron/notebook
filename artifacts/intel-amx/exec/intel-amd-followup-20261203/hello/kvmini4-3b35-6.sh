#!/bin/bash
# kvmini4-3b35-6.sh - heavy-load test on delphi-3b35 (Intel Xeon 6962P) with the lab copy kvmini4.load3: lab
# threads plus stream threads in one program, and the stream threads can WRITE (KV_STREAM=fill, nt, copy).
# Why: in the matched-load test (kvmini4-3b35-5.sh) the read streams did not bring the memory path of the socket
# to its limit. 36 stream cores kept 12.4 GB/s each, and the lab visit rose by 1.13 to 1.16 times only (the AMD
# state with the delay has 2.2 times). A write stream puts 2 or 3 line transfers on the memory path for each line
# that it handles, so the same cores can ask for more than the path gives.
# Lab CPUs: 96-107 (12 threads) or 96-101 (6 threads). Stream CPUs: the other cores of 96-143, and in the heavy
# steps also their second hardware threads (read from sysfs). No CPU outside our 48 cores 96-143 and their second
# hardware threads is used by a lab or stream thread. The script and the waiting main thread stay on 72-74.
# Parts:
#   A  reference without stream threads; ONE stream thread per mode (the rate of a stream thread alone)
#   B  12 lab threads with 36 and with 72 stream threads, in each of the 4 modes (W at 64 against 1,088)
#   C  the heaviest state of part B (largest lab visit with W at 1,088): control, W at 0, W at 2,560, repeat
#   D  6 lab threads with 84 stream threads in the mode of part C, with control and reference
#   E  scan in the heaviest state of part B: W at 34 offsets against 1,088
# 56 runs, est. 6 minutes. Pages of 1 GiB in use at one time: at most 2 (anonymous, no file stays).
# Start it through icap/h3b35.sh m6 (pins this script to our side CPUs; the threads pin themselves).
# The script does not run when a kvhello, kvmini, membw or perf process of ours runs, or when its output exists.
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35/hello
NAME=${KVMINI_NAME:-kvmini4-run6}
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
  echo "#### part A"
  step "A: 12 lab threads, no stream threads" read $LAB12 -
  for m in read fill nt copy; do
    step "A: 12 lab threads, ONE stream thread on CPU 120, mode $m" $m $LAB12 120
  done
  echo "#### part B"
  best=0; bestmode=read; bestlist=$S72; bestname=S72
  for m in read fill nt copy; do
    step "B: 12 lab threads, 36 stream threads, mode $m" $m $LAB12 $S36
    v=$(fastvisit); if awk -v a="$v" -v b="$best" 'BEGIN{exit !(a>b)}'; then best=$v; bestmode=$m; bestlist=$S36; bestname=S36; fi
    step "B: 12 lab threads, 72 stream threads (both hardware threads of 36 cores), mode $m" $m $LAB12 $S72
    v=$(fastvisit); if awk -v a="$v" -v b="$best" 'BEGIN{exit !(a>b)}'; then best=$v; bestmode=$m; bestlist=$S72; bestname=S72; fi
  done
  echo "#### part C: heaviest state of part B = mode $bestmode with the stream list $bestname (lab visit $best ns with W at 1,088)"
  step "C: heaviest state, control W 1088 against 1088" $bestmode $LAB12 $bestlist 1088 1088
  step "C: heaviest state, W 0 against 1088" $bestmode $LAB12 $bestlist 0 1088
  step "C: heaviest state, W 2560 against 1088" $bestmode $LAB12 $bestlist 2560 1088
  step "C: heaviest state, W 64 against 1088, repeat" $bestmode $LAB12 $bestlist
  echo "#### part D"
  step "D: 6 lab threads, no stream threads" read $LAB6 -
  step "D: 6 lab threads, 84 stream threads (both hardware threads of 42 cores), mode $bestmode" $bestmode $LAB6 $S84
  step "D: 6 lab threads, 84 stream threads, mode $bestmode, control W 1088 against 1088" $bestmode $LAB6 $S84 1088 1088
  step "D: 6 lab threads, 84 stream threads, mode $bestmode, W 0 against 1088" $bestmode $LAB6 $S84 0 1088
  echo "#### part E: scan in the heaviest state of part B (mode $bestmode, stream list $bestname)"
  for o in 0 64 $(seq 128 128 3968) 4032; do
    step "E: scan W $o against 1088" $bestmode $LAB12 $bestlist $o 1088
  done
  echo "#### end"
  step "A: 12 lab threads, no stream threads, at the end" read $LAB12 -
  echo "free pages of 1 GiB per memory node: $(free_gb)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
rm -f "$TMP"
echo "end $(date -u +%FT%TZ); steps $(grep -c '^== ' "$OUT/$NAME.txt") of 56; with a problem: $(grep -c '^PROBLEM' "$OUT/$NAME.txt"); without 1 GiB pages: $(grep -c 'no 1 GiB pages' "$OUT/$NAME.txt")" | tee "$OUT/$NAME.done"

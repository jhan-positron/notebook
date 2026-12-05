#!/bin/bash
# kvmini4-3b35-8.sh - controls of the copy-load effect on delphi-3b35 (Intel Xeon 6962P), lab copy kvmini4.load3.
# Why: kvmini4-3b35-7.sh showed a place effect on the Intel CPU under a copy load (12 lab threads, 72 stream
# threads that copy memory): W at 2,560 against 1,088 = +2.07 and +2.06 %, control -0.03 %. Three checks are open:
#   1  the same pairs WITHOUT stream threads with the same 12 lab threads (the earlier scan without load had 24)
#   2  the pair swapped (W 1,088 against 2,560): the sign must turn, or the effect belongs to the pair position
#   3  the prefetch request 8 rows ahead (argument PREFETCH-ROWS = 8): on the AMD CPU it removes most of the delay
#      (run10: +144.78 % without, +37.58 % with it). Does the Intel effect answer in the same way?
# 16 runs, est. 1 minute. Pages of 1 GiB in use at one time: at most 2 (anonymous, no file stays).
# Start it through icap/h3b35.sh m8 (pins this script to our side CPUs; the threads pin themselves).
# The script does not run when a kvhello, kvmini, membw or perf process of ours runs, or when its output exists.
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35/hello
NAME=${KVMINI_NAME:-kvmini4-run8}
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
{
  echo "start $(date -u +%FT%TZ) host $(hostname), this script on the CPUs $(taskset -cp $$ | sed 's/.*: //')"
  echo "binary kvmini4.load3 $(sha256sum "$L/kvmini4.load3" | cut -c1-16)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "free pages of 1 GiB per memory node: $(free_gb)"
  echo "CPU lists: LAB12=$LAB12 S72=$S72"
  echo "#### part K: controls of the copy-load effect"
  step "K: 12 lab threads, no stream threads" read $LAB12 -
  step "K: no stream threads, W 0 against 1088" read $LAB12 - 0 1088
  step "K: no stream threads, W 2560 against 1088" read $LAB12 - 2560 1088
  step "K: no stream threads, control W 1088 against 1088" read $LAB12 - 1088 1088
  step "K: ONE stream thread on CPU 120, mode copy" copy $LAB12 120
  step "K: copy 72, W 2560 against 1088" copy $LAB12 $S72 2560 1088
  step "K: copy 72, pair swapped, W 1088 against 2560" copy $LAB12 $S72 1088 2560
  step "K: copy 72, control W 1088 against 1088" copy $LAB12 $S72 1088 1088
  step "K: copy 72, control W 1088 against 1088, prefetch request 8 rows ahead" copy $LAB12 $S72 1088 1088 8
  step "K: copy 72, W 2560 against 1088, prefetch request 8 rows ahead" copy $LAB12 $S72 2560 1088 8
  step "K: copy 72, W 0 against 1088, prefetch request 8 rows ahead" copy $LAB12 $S72 0 1088 8
  step "K: copy 72, W 64 against 1088, prefetch request 8 rows ahead" copy $LAB12 $S72 64 1088 8
  step "K: copy 72, W 2560 against 1088, repeat" copy $LAB12 $S72 2560 1088
  step "K: copy 72, W 2560 against 1088, prefetch request 8 rows ahead, repeat" copy $LAB12 $S72 2560 1088 8
  step "K: no stream threads, W 2560 against 1088, prefetch request 8 rows ahead" read $LAB12 - 2560 1088 8
  step "K: 12 lab threads, no stream threads, at the end" read $LAB12 -
  echo "free pages of 1 GiB per memory node: $(free_gb)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
rm -f "$TMP"
echo "end $(date -u +%FT%TZ); steps $(grep -c '^== ' "$OUT/$NAME.txt") of 16; with a problem: $(grep -c '^PROBLEM' "$OUT/$NAME.txt"); without 1 GiB pages: $(grep -c 'no 1 GiB pages' "$OUT/$NAME.txt")" | tee "$OUT/$NAME.done"

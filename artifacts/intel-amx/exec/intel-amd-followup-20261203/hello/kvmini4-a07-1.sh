#!/bin/bash
# kvmini4-a07-1.sh - first runs of kvmini4 on andoria-07 (started through start-a07-script.sh).
# kvmini4 is the short program with the softmax step in the form of tron's compiled kernel (kvhello level 4).
# The default pair is W at offset 64 (slow in kvhello level 4) against W at offset 1,088 (fast there).
# 1. default pair, 24 threads (2 per third-level cache group), 3 runs
# 2. scan: 32 offsets of W (0 to 3,968 in steps of 128 bytes), each against W at 1,088, 24 threads
# 3. default pair with a prefetch request 8 rows ahead, 24 threads
# 4. default pair with 1 thread (CPU 98), 12 threads (1 per cache group), 48 threads (CPUs 96-143)
#    and 48 threads as 4 per cache group
# 40 runs, est. 1 to 3 minutes. Pages of 1 GiB in use at one time: 3 (24 threads), 1, 2 and 6 (48 threads).
# Check sums that the first line of a full run must show (sums of the kvhello level 4 files of chains 4 and 4b;
# equal up to 1 in the last digit): 24 threads 5.76513e+06, 1 thread 242581, 12 threads 2.88617e+06, 48 threads
# 1.16053e+07.
# The script does not run when a kvhello, kvmini or perf process of ours runs, or when its output file exists.
# It then writes the reason into <name>.not-run beside the output file.
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello
NAME=${KVMINI_NAME:-kvmini4-run1}
C24=98-99,106-107,114-115,122-123,130-131,138-139,146-147,154-155,162-163,170-171,178-179,186-187
C12=98,106,114,122,130,138,146,154,162,170,178,186
GB=/sys/kernel/mm/hugepages/hugepages-1048576kB

busy=$(pgrep -u "$(id -un)" -x -c 'kvhello(\..*)?|kvmini4?(\..*)?|perf')
if [ "$busy" -ne 0 ] || [ -e "$OUT/$NAME.txt" ]; then
  [ -e "$OUT/$NAME.txt" ] && have="exists already" || have="not present"
  echo "$(date -u +%FT%TZ) $NAME not run: $busy kvhello, kvmini or perf processes of ours; output file $NAME.txt $have" |
    tee "$OUT/$NAME.not-run"
  exit 3
fi
cp "$SRC/kvmini4" "$L/kvmini4"

full() { # full <label> <arguments of kvmini4>: one run, all output lines
  echo "== $1"; shift
  "$L/kvmini4" "$@" || echo "PROBLEM: exit $?"
}
last3() { # last3 <label> <arguments of kvmini4>: one run, the two rows and the difference line
  echo "== $1"; shift
  "$L/kvmini4" "$@" | tail -3
  [ "${PIPESTATUS[0]}" -eq 0 ] || echo "PROBLEM: exit code not 0"
}
{
  echo "start $(date -u +%FT%TZ) host $(hostname)"
  echo "binary kvmini4 $(sha256sum "$L/kvmini4" | cut -c1-16)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "pages of 1 GiB: $(cat $GB/nr_hugepages) in all, $(cat $GB/free_hugepages) free"
  for i in 1 2 3; do full "kvmini4 run $i: default pair, 24 threads" $C24; done
  for w in $(seq 0 128 3968); do last3 "kvmini4 scan: W at $w against 1088" $C24 $w 1088; done
  full "kvmini4 prefetch 8: default pair, 24 threads" $C24 64 1088 8
  full "kvmini4 1 thread (CPU 98): default pair" 98
  full "kvmini4 12 threads (1 per cache group): default pair" $C12
  full "kvmini4 48 threads (CPUs 96-143): default pair" 96-143
  full "kvmini4 48 threads (4 per cache group): default pair" 98-101,106-109,114-117,122-125,130-133,138-141,146-149,154-157,162-165,170-173,178-181,186-189
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
echo "end $(date -u +%FT%TZ); runs $(grep -c '^== ' "$OUT/$NAME.txt") of 40; with a problem: $(grep -c '^PROBLEM' "$OUT/$NAME.txt"); without 1 GiB pages: $(grep -c 'no 1 GiB pages' "$OUT/$NAME.txt")" > "$OUT/$NAME.done"

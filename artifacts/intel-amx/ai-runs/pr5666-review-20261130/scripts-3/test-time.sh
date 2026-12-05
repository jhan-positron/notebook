#!/usr/bin/env bash
# pr5666-review-20261130: wall time of the test program t_amx_dispatch_dtype before and after the change of tron
# PR 5666, on delphi-3b35 (Intel Xeon 6962P), on our CPUs only (96 to 143).
# Words: tron = the inference program under test. Tree s = the build of the PR commit 986cdca562 (the program has
# 1 test case). Tree r = the build of the review round head (2 test cases). Both trees lie in the shared folder
# ~/workspace/ai-runs/amd-fix-20261128-build. The test scheduler of tron (bin/slice) keeps a run time per test
# program and warns when a run differs by more than 30 % (DRIFT_TEST_PCT in bin/slice).
# The script runs each program RUNS times, in turn, and prints every wall time in milliseconds, the median, and
# the load of the machine before and after (load average, and the busy share of our CPUs over one second).
# Usage: ssh delphi-3b35 'bash <copy>/test-time.sh' > results/pr5666-review-20261130/test-time-delphi-3b35.txt
set -u
RUNS=${RUNS:-11}
B=/home/jhan/workspace/ai-runs/amd-fix-20261128-build
busy() {  # busy share of CPUs 96 to 143 over one second, in percent
  python3 - <<'PY'
import time
def snap():
    tot = idle = 0
    for line in open('/proc/stat'):
        p = line.split()
        if p[0].startswith('cpu') and p[0][3:].isdigit() and 96 <= int(p[0][3:]) <= 143:
            v = list(map(int, p[1:9])); tot += sum(v); idle += v[3] + v[4]
    return tot, idle
a = snap(); time.sleep(1); b = snap()
print('%.1f' % (100.0 * (1 - (b[1] - a[1]) / max(1, b[0] - a[0]))))
PY
}
one() {  # wall time of one run in ms; the exit code of the test must be 0
  local s e
  s=$(date +%s%N)
  env SYSTEM_CONFIG="--instance 1,2" nice -n10 taskset -c 96-143 "$1" >/dev/null 2>&1 || { echo FAIL; return; }
  e=$(date +%s%N)
  echo $(( (e - s) / 1000000 ))
}
med() { tr ' ' '\n' | grep -E '^[0-9]+$' | sort -n | awk '{a[NR]=$1} END {print a[int((NR+1)/2)]}'; }
echo "=== test time on $(hostname) $(date -u +%FT%TZ), $RUNS runs per program, in turn ==="
echo "load before: $(cut -d' ' -f1-3 /proc/loadavg) (whole machine), our CPUs 96-143 busy: $(busy) %"
old=""; new=""
for i in $(seq "$RUNS"); do
  old="$old $(one $B/swd-s/gen/t_amx_dispatch_dtype)"
  new="$new $(one $B/swd-r/gen/t_amx_dispatch_dtype)"
done
echo "tree s ($(git -C $B/swd-s rev-parse --short=10 HEAD), sha256 $(sha256sum $B/swd-s/gen/t_amx_dispatch_dtype | cut -c1-16)), ms:$old; median $(echo $old | med)"
echo "tree r ($(git -C $B/swd-r rev-parse --short=10 HEAD), sha256 $(sha256sum $B/swd-r/gen/t_amx_dispatch_dtype | cut -c1-16)), ms:$new; median $(echo $new | med)"
echo "load after: $(cut -d' ' -f1-3 /proc/loadavg) (whole machine), our CPUs 96-143 busy: $(busy) %"

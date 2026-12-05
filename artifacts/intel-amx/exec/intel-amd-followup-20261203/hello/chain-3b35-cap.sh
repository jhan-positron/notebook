#!/bin/bash
# chain-3b35-cap.sh - part B of the Intel capture (record ../intel-capture.md): counters and load samples on kvhello
# on delphi-3b35. kvhello = the small test program of this folder that imitates tron's attention kernel.
# It runs detached from the local copy /var/tmp/jhan/intel-amd-followup-20261203/hello-cap (made by
# ../icap/icap-stage.sh). Our CPUs 96-143 (48 threads), 1 GiB pages through the file path of chain-3b35-h1.sh.
#   counters  level 1 at the offsets 512, 2304, 2816, 3904 and level 2 at 512, 2304, 3776 (the settings of the AMD
#             chain perf-chain-a07-1.sh), 3 counter groups, 2 passes
#   samples   level 1 at 512 and 2304, in the order slow, fast, fast, slow
# End marker: <results>/hello-cap/chain-cap.done
set -u
L=/var/tmp/jhan/intel-amd-followup-20261203/hello-cap
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35/hello-cap
mkdir -p "$OUT"
rm -f "$OUT/chain-cap.done"
export BIN=$L/kvhello OUT CPUS=96-143 T=48 MEM=file:/dev/hugepages/jhan-kvhello REPS=1000
{
  echo "start $(date -u +%FT%TZ) host $(hostname) kernel $(uname -r)"
  echo "binary sha256 $(sha256sum "$BIN" | cut -c1-16)"
  echo "perf: $(command -v "${PERFBIN:-perf}") $("${PERFBIN:-perf}" --version 2>&1 | head -1); kernel.perf_event_paranoid $(cat /proc/sys/kernel/perf_event_paranoid)"
  grep -m1 'model name' /proc/cpuinfo
  grep -E 'HugePages_(Total|Free)|Hugepagesize' /proc/meminfo
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  # CPU use of our CPUs and of all CPUs over one second, from /proc/stat.
  python3 - "$CPUS" <<'PY'
import sys, time
def cpus(spec):
    out = []
    for part in spec.split(','):
        a, _, b = part.partition('-')
        out += range(int(a), int(b or a) + 1)
    return out
def snap():
    d = {}
    for line in open('/proc/stat'):
        f = line.split()
        if f[0].startswith('cpu') and f[0] != 'cpu':
            v = [int(x) for x in f[1:9]]
            d[int(f[0][3:])] = (sum(v), v[3] + v[4])
    return d
want = cpus(sys.argv[1])
a = snap(); time.sleep(1.0); b = snap()
busy = {c: 100.0 * (1 - (b[c][1] - a[c][1]) / max(1, b[c][0] - a[c][0])) for c in b}
mine = [busy[c] for c in want]
print("busy before the chain, our CPUs: mean %.2f %%, max %.2f %%" % (sum(mine) / len(mine), max(mine)))
print("busy before the chain, all CPUs: mean %.2f %%" % (sum(busy.values()) / len(busy)))
PY
} > "$OUT/facts-cap.txt" 2>&1
TAG=c1 LEVEL=1 OFFS="512 2304 2816 3904" bash "$L/perf-kv-intel.sh"
TAG=c1 LEVEL=2 OFFS="512 2304 3776" bash "$L/perf-kv-intel.sh"
TAG=m1a LEVEL=1 OFFS="512 2304" bash "$L/mem-kv-intel.sh"
TAG=m1b LEVEL=1 OFFS="2304 512" bash "$L/mem-kv-intel.sh"
echo "end $(date -u +%FT%TZ)" >> "$OUT/facts-cap.txt"
left=$(ls /dev/hugepages/jhan-kvhello* 2>/dev/null | wc -l)
echo "chain end $(date -u +%FT%TZ); kvhello huge page files left: $left; capture files left: $(ls "$(dirname "$L")/hello-cap-tmp" 2>/dev/null | wc -l)" > "$OUT/chain-cap.done"

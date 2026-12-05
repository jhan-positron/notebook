#!/bin/bash
# chain-3b35-cap2.sh - counters and load samples on kvhello on delphi-3b35 (Intel Xeon 6962P), at the settings that
# are slow and fast on the AMD CPU. kvhello = the small test program of this folder that imitates tron's attention
# kernel. 24 threads on our CPUs 96-119, kv blocks on 1 GiB pages, far walk (-d 211). The arrays S and Q stay at
# offset 2,304. The offset of W (the array that the softmax step writes, option -x) changes.
#   part 1  level 4 (binary kvhello.h4: tron's exact step after the row loop): W at 64 against W at 1,088.
#           On the AMD CPU the offset 64 is slow (+6 % of the visit in chain 4) and 1,088 is fast.
#   part 2  level 3 (binary of chain 3): W at 3,008 against W at 1,600, the two settings of kvmini.
# Each part: 3 counter groups in 2 passes (12 runs, perf-kv-intel.sh), then load samples in the order slow, fast,
# fast, slow (8 runs, mem-kv-intel.sh). It runs detached from the local copy that ../icap/icap-stage.sh makes.
# End marker: <results>/hello-cap/chain-cap2.done
set -u
L=/var/tmp/jhan/intel-amd-followup-20261203/hello-cap
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35/hello-cap
mkdir -p "$OUT"
rm -f "$OUT/chain-cap2.done"
export OUT CPUS=96-119 T=24 MEM=file:/dev/hugepages/jhan-kvhello REPS=${CAP2_REPS:-700} SPRE=2304:2304: EXTRA="-x -d 211"
{
  echo "start $(date -u +%FT%TZ) host $(hostname) kernel $(uname -r)"
  echo "binary of chain 3 sha256 $(sha256sum "$L/kvhello" | cut -c1-16); binary of chain 4 sha256 $(sha256sum "$L/kvhello.h4" | cut -c1-16)"
  echo "perf: $(command -v "${PERFBIN:-perf}") $("${PERFBIN:-perf}" --version 2>&1 | head -1); kernel.perf_event_paranoid $(cat /proc/sys/kernel/perf_event_paranoid)"
  grep -m1 'model name' /proc/cpuinfo
  grep -E 'HugePages_(Total|Free)|Hugepagesize' /proc/meminfo
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
} > "$OUT/facts-cap2.txt" 2>&1
if [ "${CAP2_PARTS:-1 2}" != "2" ]; then
  BIN=$L/kvhello.h4 TAG=c4 LEVEL=4 OFFS="64 1088" bash "$L/perf-kv-intel.sh"
  BIN=$L/kvhello.h4 TAG=m4a LEVEL=4 OFFS="64 1088" bash "$L/mem-kv-intel.sh"
  BIN=$L/kvhello.h4 TAG=m4b LEVEL=4 OFFS="1088 64" bash "$L/mem-kv-intel.sh"
fi
if [ "${CAP2_PARTS:-1 2}" != "1" ]; then
  BIN=$L/kvhello TAG=c3 LEVEL=3 OFFS="3008 1600" bash "$L/perf-kv-intel.sh"
  BIN=$L/kvhello TAG=m3a LEVEL=3 OFFS="3008 1600" bash "$L/mem-kv-intel.sh"
  BIN=$L/kvhello TAG=m3b LEVEL=3 OFFS="1600 3008" bash "$L/mem-kv-intel.sh"
fi
echo "end $(date -u +%FT%TZ)" >> "$OUT/facts-cap2.txt"
left=$(ls /dev/hugepages/jhan-kvhello* 2>/dev/null | wc -l)
echo "chain end $(date -u +%FT%TZ); kvhello huge page files left: $left; capture files left: $(ls "$(dirname "$L")/hello-cap-tmp" 2>/dev/null | wc -l)" > "$OUT/chain-cap2.done"

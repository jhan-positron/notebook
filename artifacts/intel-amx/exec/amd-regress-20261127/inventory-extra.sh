#!/usr/bin/env bash
# amd-regress-20261127, step 1b: the items of the read-only inventory that machine-profile.sh does not print.
# It reads only. It starts nothing and opens no card.
echo "## Access and limits"
echo "account: $(id -un), groups: $(id -Gn | tr ' ' ',')"
echo "sudo group members: $(getent group sudo | cut -d: -f4) (sudo itself is not tried)"
echo "locked-memory limit of the account, kB (soft / hard): $(ulimit -S -l) / $(ulimit -H -l)"
echo "CI lease file: $(ls /run/lock/systems-test-ci.lease 2>/dev/null || echo none); nightly timers: $(systemctl list-timers --all 2>/dev/null | grep -c -i -E 'nightly|systems')"
echo "last logins: $(last -n 6 -F 2>/dev/null | head -6 | awk '{print $1, $5, $6, $7}' | tr '\n' ';')"
echo "## Requirements of the binaries"
echo "CPU flags (count of CPUs): $(grep -o -w -E 'avx512f|avx512dq|avx512bw|avx512vl|avx512_bf16|avx512_vpopcntdq|bmi2|clflushopt' /proc/cpuinfo | sort | uniq -c | awk '{printf "%s=%s ", $2, $1}')"
echo "shared libraries: $(for l in libz.so.1 libunwind.so.8 libtbb.so.12 libpci.so.3 libhwloc.so.15 libjemalloc.so.2 libstdc++.so.6 liblzma.so.5 libudev.so.1; do ldconfig -p | grep -q "$l " && printf "%s=ok " $l || printf "%s=MISSING " $l; done)"
echo "fusermount3: $(command -v fusermount3 || echo none); gcc: $(command -v gcc || echo none); perf: $(command -v perf || echo none)"
echo "weights: $(ls /opt/positron/weights/huggingface/_promoted/ 2>/dev/null | grep -c -E 'Muse-Glimmer-30B-ingest-best-gptq--2026-08-30$|Llama-3.1-8B-Instruct-tron-good-gptq--2026-06-13$') of 2 expected folders found; weights file system: $(df -hT /opt/positron/weights 2>/dev/null | tail -1 | awk '{print $1, $2}')"
echo "local disk: $(df -h /var/tmp | tail -1 | awk '{print $4 " free on " $6}'); /var/tmp/jhan: $(ls -d /var/tmp/jhan 2>/dev/null || echo absent)"

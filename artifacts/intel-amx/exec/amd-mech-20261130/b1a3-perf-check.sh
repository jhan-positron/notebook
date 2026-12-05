#!/usr/bin/env bash
# amd-mech-20261130: can the jhan account count the events of step 2 on andoria-b1a3? And facts for the settings
# file of the run scripts. Run from the agent machine:
#   bash b1a3-perf-check.sh > ../results/amd-mech-20261130/andoria-b1a3-perf-check-<date>.txt
# Words: event group = the 4 events that one run of step 2 counts (file specs/c1.spec). perf = the Linux tool that
# creates and reads CPU counters. IBS = instruction-based sampling of AMD CPUs (perf event ibs_op).
# What it starts on the machine: one short busy loop per event group (est. 0.3 s each, on CPU 0, which carries no
# engine thread) under "perf stat", and one "perf record" of the command "true". Everything else only reads files.
# It changes no setting, opens no FPGA card, starts no tron program and touches no huge page file.
set -u
HOST=${HOST:-jhan@andoria-b1a3}
HERE=$(dirname "$(readlink -f "$0")")
# The run list to test: specs/c1-b1a3.spec by default (raw event codes). The first run of this check, at
# 2026-12-01 00:50 UTC, used specs/c1.spec: perf 5.15 refused every group, because it lacks the Zen 4 event names.
SPEC=${SPEC:-$HERE/specs/c1-b1a3.spec}
GROUPS_TXT=$(grep -o 'PERFSTAT_EVENTS=[^ |]*' "$SPEC" | sort -u | sed 's/^PERFSTAT_EVENTS=//')
timeout 170 ssh -o BatchMode=yes -o ConnectTimeout=15 "$HOST" 'bash -s' <<EOF 2>&1
echo "=== host and time"; hostname; date -u "+%F %T UTC"
echo "=== lease"; cat /run/lock/systems-test-ci.lease 2>/dev/null || echo "lease absent"
echo "=== settings (read only)"
for f in kernel/perf_event_paranoid kernel/nmi_watchdog kernel/numa_balancing kernel/randomize_va_space kernel/kptr_restrict kernel/perf_event_mlock_kb; do echo "\$f=\$(cat /proc/sys/\$f 2>&1)"; done
echo "transparent_hugepage=\$(cat /sys/kernel/mm/transparent_hugepage/enabled 2>&1)"
echo "=== perf"; perf --version
echo "=== event groups of step 2: one busy loop per group on CPU 0; columns of perf stat -x: count,unit,event,time counted,share of the time"
while read -r g; do
  [ -n "\$g" ] || continue
  echo "--- \$g"
  taskset -c 0 perf stat -x, -e "\$g" -- sh -c 'i=0; while [ \$i -lt 200000 ]; do i=\$((i+1)); done' 2>&1 | cut -c1-160
done <<'GROUPS'
$GROUPS_TXT
GROUPS
echo "=== 5 events in one group (expected: not all counted all the time)"
taskset -c 0 perf stat -x, -e cpu/event=0x03,umask=0x10,name=fp_ret_sse_avx_ops.bfloat_mac_flops/u,cycles:u,instructions:u,cpu/event=0x29,umask=0x01,name=ls_dispatch.ld_dispatch/u,cpu/event=0x29,umask=0x02,name=ls_dispatch.store_dispatch/u -- sh -c 'i=0; while [ \$i -lt 200000 ]; do i=\$((i+1)); done' 2>&1 | cut -c1-160
echo "=== cross-check of the raw form: two names that perf 5.15 knows, each counted together with its raw code (the two counts of a pair must be equal)"
taskset -c 0 perf stat -x, -e ls_dispatch.ld_dispatch:u,cpu/event=0x29,umask=0x01,name=raw_ld_dispatch/u,ls_stlf:u,cpu/event=0x35,name=raw_ls_stlf/u -- sh -c 'i=0; while [ \$i -lt 200000 ]; do i=\$((i+1)); done' 2>&1 | cut -c1-160
echo "=== counting the threads of another process of the own account (the form that the run script uses: -t <tid>)"
sh -c 'i=0; while [ \$i -lt 2000000 ]; do i=\$((i+1)); done' & bp=\$!
taskset -cp 0 \$bp >/dev/null 2>&1
perf stat -x, -e cycles:u,instructions:u -t \$bp -- sleep 0.5 2>&1 | cut -c1-160
kill \$bp 2>/dev/null; wait \$bp 2>/dev/null
echo "=== IBS sampling of the own command (perf record -e ibs_op// -d)"
d=\$(mktemp -d /tmp/jhan-perfcheck.XXXXXX)
perf record -q -e ibs_op// -c 100000 -d -o "\$d/ibs.data" -- true 2>&1 | head -4; echo "exit code of perf record: \${PIPESTATUS[0]}"
perf script -i "\$d/ibs.data" -F ip,addr,data_src 2>&1 | head -3
rm -rf "\$d"
echo "=== no process of this check is left"; pgrep -u "\$(id -u)" -fa '[p]erf |while \\[' || echo "none"
EOF
echo "exit code of ssh: $?"

#!/usr/bin/env bash
# amd-regress-20261127: machine profile (section 4.3 of status/debug-amd-regression.md).
# It records the state of one machine at one time: identity, CPU state, topology, memory, software, engines, load
# and error counters. It only reads. It starts nothing, opens no card and needs no root.
# An item that the account cannot read is printed as "NOT READABLE without root".
# Words: tron = the inference program under test. rinzler = its production server. runtron = its command-line tool.
# Engine = one rinzler or runtron process with its FPGA cards (FPGA = the accelerator card). NUMA node = the CPU
# cores and the memory of one CPU socket. Huge page = a memory page of 1 GB. SMT = two threads per CPU core.
# Usage: bash machine-profile.sh > profile-<host>-<time>.txt     (two profiles can be compared with diff)
set -u
nr() { echo "NOT READABLE without root"; }
rd() { cat "$1" 2>/dev/null || nr; }
sec() { echo; echo "## $1"; }

echo "# machine profile of $(hostname) at $(date -u +%FT%TZ), account $(id -un)"

sec "Identity"
echo "host: $(hostname)"
lscpu | grep -E "^(Model name|Socket\(s\)|Core\(s\) per socket|Thread\(s\) per core|CPU\(s\)|NUMA node\(s\)|CPU max MHz|CPU min MHz):" | sed -E 's/:\s+/: /'
echo "cpu family/model/stepping: $(awk -F: '/^cpu family/{f=$2} /^model\t/{m=$2} /^stepping/{s=$2; print f","m","s; exit}' /proc/cpuinfo | tr -d ' ')"
echo "microcode: $(awk -F: '/^microcode/{print $2; exit}' /proc/cpuinfo | tr -d ' ')"
echo "kernel: $(uname -r)"
echo "boot time: $(uptime -s)"
echo "os: $(. /etc/os-release; echo "$PRETTY_NAME"), glibc $(ldd --version | head -1 | awk '{print $NF}')"
echo "board: $(rd /sys/class/dmi/id/board_vendor) $(rd /sys/class/dmi/id/board_name), product $(rd /sys/class/dmi/id/product_name)"
echo "bios: $(rd /sys/class/dmi/id/bios_version) of $(rd /sys/class/dmi/id/bios_date)"

sec "CPU state"
echo "frequency driver: $(sort -u /sys/devices/system/cpu/cpu*/cpufreq/scaling_driver 2>/dev/null | tr '\n' ' ')"
echo "governor (count of CPUs): $(sort /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor 2>/dev/null | uniq -c | tr -s ' ' | tr '\n' ';')"
echo "boost switch: $(rd /sys/devices/system/cpu/cpufreq/boost)"
echo "SMT active: $(rd /sys/devices/system/cpu/smt/active)"
echo "idle states of cpu0 (name=disabled?): $(for s in /sys/devices/system/cpu/cpu0/cpuidle/state*; do [ -d "$s" ] && printf '%s=%s ' "$(cat "$s/name")" "$(cat "$s/disable")"; done)"
echo "core frequency now, MHz (min / median / max over all CPUs): $(awk -F: '/^cpu MHz/{print $2+0}' /proc/cpuinfo | sort -n | awk '{a[NR]=$1} END{printf "%.0f / %.0f / %.0f", a[1], a[int((NR+1)/2)], a[NR]}')"
echo "kernel command line: $(cat /proc/cmdline)"
for k in kernel.numa_balancing vm.zone_reclaim_mode kernel.randomize_va_space kernel.perf_event_paranoid kernel.sched_autogroup_enabled vm.swappiness; do echo "sysctl $k: $(sysctl -n $k 2>/dev/null || nr)"; done
echo "transparent huge pages: $(rd /sys/kernel/mm/transparent_hugepage/enabled), defrag $(rd /sys/kernel/mm/transparent_hugepage/defrag)"

sec "Topology"
for n in /sys/devices/system/node/node[0-9]*; do echo "$(basename "$n"): cpus $(cat "$n/cpulist")"; done
echo "FPGA cards (PCI address, NUMA node, driver, open flag, link):"
for d in /sys/bus/pci/devices/*; do
  [ "$(cat "$d/vendor" 2>/dev/null)" = 0x8200 ] || continue
  echo "  $(basename "$d") device $(cat "$d/device") rev $(cat "$d/revision") numa $(cat "$d/numa_node") driver $(basename "$(readlink "$d/driver" 2>/dev/null)" 2>/dev/null) enable $(cat "$d/enable") link $(cat "$d/current_link_speed" 2>/dev/null) x$(cat "$d/current_link_width" 2>/dev/null) iommu_group $(basename "$(readlink "$d/iommu_group" 2>/dev/null)" 2>/dev/null)"
done
echo "card device files: $(ls -la /dev/vfio 2>/dev/null | awk '$1 ~ /^c/ && $NF != "vfio" {printf "%s(%s %s %s) ", $NF, $1, $3, $4}')"

sec "Memory"
for n in /sys/devices/system/node/node[0-9]*; do
  awk -v n="$(basename "$n")" '/MemTotal|MemFree|FilePages|AnonPages|SReclaimable/{printf "%s %s %.1f GiB; ", n, $3, $4/1048576} END{print ""}' "$n/meminfo"
  echo "$(basename "$n") huge pages of 1 GB: total $(cat "$n/hugepages/hugepages-1048576kB/nr_hugepages") free $(cat "$n/hugepages/hugepages-1048576kB/free_hugepages")"
done
awk '/^(MemTotal|MemFree|MemAvailable|Cached|SwapTotal|HugePages_Total|HugePages_Free):/{printf "%s %s %s; ", $1, $2, $3} END{print ""}' /proc/meminfo
echo "memory pressure: $(tr '\n' ';' < /proc/pressure/memory 2>/dev/null || nr)"
echo "huge page files:"; ls -la --time-style=long-iso /dev/hugepages 2>/dev/null | tail -n +2 | awk '{print "  " $0}'

sec "Software"
dpkg-query -W -f='package ${Package} ${Version} ${db:Status-Abbrev}\n' tron platformd 'archer*' 'cardtest*' 2>/dev/null
echo "packaged rinzler: $(ls -la --time-style=long-iso /opt/positron/bin/rinzler 2>/dev/null | awk '{print $5, $6, $7}') sha256 $(sha256sum /opt/positron/bin/rinzler 2>/dev/null | cut -c1-64)"
echo "platform service status: $(curl -s -m 5 http://localhost:8080/api/inference/status 2>/dev/null | python3 -c 'import json,sys; d=json.load(sys.stdin); r=d.get("results",{}); print("engines", len(r.get("engines",[])), "activity", r.get("activity"), "errors", len(d.get("errors",[])))' 2>/dev/null || echo "no answer")"
echo "FPGA image: not readable without opening the cards. The runtron log of a run gives it (line 'Bitfile Release Code')."
echo "system packages changed in the last 7 days (from /var/log/dpkg.log*):"
if [ -r /var/log/dpkg.log ]; then
  since=$(date -u -d '7 days ago' +%F)
  { zcat -f /var/log/dpkg.log.1 2>/dev/null; cat /var/log/dpkg.log; } | awk -v s="$since" '$1 >= s && ($3=="upgrade" || $3=="install" || $3=="remove"){print "  " $1, $2, $3, $4, $5, $6}' | sort -u | head -200
else nr; fi

sec "Engines"
# The search is by command line: tron renames its main thread after the start.
pids=$(pgrep -f '(^|/)(rinzler|runtron)( |$)')
[ -z "$pids" ] && echo "no rinzler or runtron process runs"
for p in $pids; do
  echo "pid $p user $(ps -o user= -p "$p") started $(ps -o lstart= -p "$p")"
  echo "  command: $(tr '\0' ' ' < /proc/$p/cmdline 2>/dev/null | cut -c1-300)"
  echo "  binary: $(readlink /proc/$p/exe 2>/dev/null || nr) sha256 $(sha256sum /proc/$p/exe 2>/dev/null | cut -c1-64 || nr)"
  echo "  $(grep -E "Cpus_allowed_list|Mems_allowed_list" /proc/$p/status 2>/dev/null | tr '\n\t' '  ')"
  if [ -r /proc/$p/environ ]; then echo "  variables: $(tr '\0' '\n' < /proc/$p/environ | grep -E '^(USE_HW_ATTN|TRON_AMX_DISABLE|SYSTEM_CONFIG|POS_1GB_PER_NUMA|POS_NR_HUGEPAGE)=' | tr '\n' ' ')"; else echo "  variables: $(nr)"; fi
  if [ -r /proc/$p/numa_maps ]; then echo "  huge-page memory per NUMA node, in pages of 1 GB: $(awk '/huge/{for(i=1;i<=NF;i++) if($i ~ /^N[0-9]+=/){split($i,a,"="); s[a[1]]+=a[2]}} END{for(k in s) printf "%s=%d ", k, s[k]}' /proc/$p/numa_maps)"; else echo "  huge-page memory per NUMA node: $(nr)"; fi
done

sec "Load"
echo "load average: $(cat /proc/loadavg)"
echo "logged-in users: $(who | awk '{print $1}' | sort | uniq -c | tr -s ' ' | tr '\n' ';')"
echo "processes above 1 % of one CPU in a 5 s sample (user pid percent command):"
top -b -n 2 -d 5 -w 200 2>/dev/null | awk 'BEGIN{it=0} /^top -/{it++} it==2 && $1 ~ /^[0-9]+$/ && $9+0 > 1.0 {print "  " $2, $1, $9, $12}' | head -40

sec "Errors"
if ls /sys/devices/system/edac/mc/mc*/ce_count >/dev/null 2>&1; then
  for m in /sys/devices/system/edac/mc/mc*; do echo "memory controller $(basename "$m"): corrected errors $(cat "$m/ce_count"), uncorrected errors $(cat "$m/ue_count")"; done
else echo "memory error counters (EDAC): no counter files on this machine"; fi
for d in /sys/bus/pci/devices/*; do
  [ "$(cat "$d/vendor" 2>/dev/null)" = 0x8200 ] || continue
  [ -r "$d/aer_dev_correctable" ] && echo "card $(basename "$d") PCI errors: correctable $(awk '/^TOTAL_ERR_COR/{print $2}' "$d/aer_dev_correctable") fatal $(awk '/^TOTAL_ERR_FATAL/{print $2}' "$d/aer_dev_fatal") nonfatal $(awk '/^TOTAL_ERR_NONFATAL/{print $2}' "$d/aer_dev_nonfatal")"
done
if dmesg >/dev/null 2>&1; then echo "kernel log, lines about machine checks or hardware errors: $(dmesg | grep -c -i -E 'mce|machine check|hardware error')"; else echo "kernel log: $(nr)"; fi
echo "# end of profile"

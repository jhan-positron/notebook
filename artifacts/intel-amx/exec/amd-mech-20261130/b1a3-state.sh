#!/usr/bin/env bash
# amd-mech-20261130: read-only state of andoria-b1a3, the AMD machine of the nightly tests.
# Words: lease = the file /run/lock/systems-test-ci.lease that the nightly test writes while it holds the machine.
# Engines = the two production servers rinzler@0 and rinzler@1 that stay up between two nightly tests.
# The 02:45 step = the root timer nightly-prepare (02:45 UTC), which prepares the machine for the nightly test.
# This script changes nothing on the machine. It starts no test. Run it from the agent machine:
#   bash b1a3-state.sh > ../results/amd-mech-20261130/andoria-b1a3-state-<date>.txt
# Use it before every run window, and keep its output with the results (the load belongs in every report).
# Exit code: 0 = the lease is not busy. 3 = the lease is busy (the nightly test holds the machine). 1 = no answer.
set -u
HOST=${HOST:-jhan@andoria-b1a3}
out=$(timeout 90 ssh -o BatchMode=yes -o ConnectTimeout=15 "$HOST" 'bash -s' <<'EOF' 2>&1
echo "=== host and time"; hostname; date -u "+%F %T UTC"; uptime
echo "=== lease"
python3 - <<'PY'
import json, time
p = "/run/lock/systems-test-ci.lease"
try:
    raw = open(p).read()
except OSError:
    print("LEASE absent: the nightly test does not hold the machine")
else:
    try:
        d = json.loads(raw)
        left = float(d.get("expires_at_epoch", 0)) - time.time()
        busy = str(d.get("state", "")).lower() == "busy" and left > 0
        print("LEASE %s: state=%s owner=%s lease_id=%s, expires in %.0f s" % (
            "BUSY" if busy else "not busy (expired or not in state busy)", d.get("state"), d.get("owner"),
            d.get("lease_id"), left))
    except ValueError:
        print("LEASE BUSY (assumed): the file exists and is not JSON:", raw[:200].replace("\n", " "))
PY
ls -l --time-style=full-iso /run/lock/ 2>&1 | grep -E 'lease|nightly'
echo "=== next 02:45 step"; systemctl list-timers --all --no-pager 2>&1 | grep -E 'NEXT|nightly-prepare'
echo "=== engines"; for i in 0 1 2 3; do echo "rinzler@$i $(systemctl is-active rinzler@$i 2>&1)"; done
ps -eo pid,user,nlwp,pcpu,etime,comm --sort=-pcpu | awk 'NR==1 || $6 ~ /rinzler|runtron|platformd/' | head -8
tail -c 200000 /opt/positron/alderaan.log 2>/dev/null | grep -a 'SYSTEM_STATS' | tail -n 2 | cut -c1-175
echo "=== busy threads (above 50 % CPU) per process"
ps -eLo pcpu=,pid= | awk '$1>50{n[$2]++} END{for(k in n) print n[k], k}' | sort -rn | head -6 | while read -r count pid; do
  echo "$count threads: pid $pid $(ps -o user=,args= -p "$pid" | cut -c1-100)"
done
echo "=== cores with a spinning thread (above 50 % CPU); core = CPU number modulo 192, socket = core / 96"
ps -eLo psr=,pcpu= | awk '$2>50{c[$1%192]=1} END{for(s=0;s<2;s++){n=0; list=""; for(k=s*96;k<s*96+96;k++){if(k in c){n++}else{list=list" "k}}; printf "socket %d: %d of 96 cores carry a spinning thread. Cores without one (%d):%s\n", s, n, 96-n, list}}'
echo "=== processes of other accounts above 5 % CPU (not the engines)"; ps -eo user,pcpu,etime,comm --sort=-pcpu | awk 'NR==1 || ($2>5 && $4!~/rinzler/ && $1!="jhan")' | head -8
echo "=== processes of jhan"; ps -u jhan -o pid,pcpu,etime,args 2>/dev/null | grep -v -E 'sshd|bash -s|ps -u|grep|cut -c|head -' | cut -c1-160 | head -12
echo "=== logged in"; who -u 2>&1 | head -8; echo "(end of list)"
echo "=== huge pages"; grep -E 'HugePages_(Total|Free)' /proc/meminfo | tr '\n' ' '; echo; ls -l /dev/hugepages 2>&1 | awk 'NR>1{print $3":"$4, $1, $5, $9}' | head -10
echo "=== counter access"; echo "kernel.perf_event_paranoid=$(cat /proc/sys/kernel/perf_event_paranoid)"; perf stat -e instructions:u -- true 2>&1 | grep -m1 -E 'Access to performance|instructions'
echo "=== kernel and tron package"; uname -r; dpkg -l tron 2>/dev/null | awk 'END{print $2, $3}'
EOF
) || { echo "$out"; echo "NO ANSWER from $HOST"; exit 1; }
echo "$out"
if grep -q '^LEASE BUSY' <<<"$out"; then exit 3; fi
grep -q '^LEASE ' <<<"$out" || exit 1
exit 0

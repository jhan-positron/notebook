#!/usr/bin/env bash
# kprefetch-pr-20261204: start the waiting wrappers of the queues that need an arms file (kq4 to kq7), in a pause
# between two queues on andoria-b1a3. One call by ssh from the agent machine:
#   ssh jhan@andoria-b1a3 bash /home/jhan/workspace/intel-AMX/exec/kprefetch-pr-20261204/b1a3/start-arms-wrappers.sh
# Words: tron = the inference program under test. rinzler = its production server. Engine = one rinzler process.
# Queue = a list of runs that b1a3/queue-extra.sh works off. Wrapper = b1a3/wait-spec-arms.sh: it waits for the run
# list and the arms file of one queue in the shared folder, and then starts the queue. Lease file = the file with
# which the nightly test says that it holds the machine.
# The script refuses when a queue, a chain, a watchdog or an engine of ours runs, and when the lease file exists.
# It changes nothing on the machine apart from one new file in our script copy and the wrapper processes.
set -u
L=/var/tmp/jhan/amd-mech-20261130
SRC=/home/jhan/workspace/intel-AMX/exec/kprefetch-pr-20261204/b1a3
SP=/home/jhan/workspace/intel-AMX/exec/kprefetch-pr-20261204/specs
STOP=1796435700   # 2026-12-05 01:55:00 UTC, the stop time of every queue of this run window
QUEUES=${QUEUES:-kq4 kq5 kq6 kq7}
date -u +"%FT%TZ start-arms-wrappers on $(hostname); load: $(cut -d' ' -f1-3 /proc/loadavg); users logged in: $(who | wc -l)"
[ "$(hostname)" = andoria-b1a3 ] || { echo "REFUSED: this is not andoria-b1a3"; exit 2; }
# Brackets in the patterns: pgrep must not match itself.
busy=$(pgrep -u "$(id -u)" -f "[q]ueue-extra.sh|[q]ueue-pairs.sh|[l]2-chain.sh|[l]2-run.sh|[w]atchdog-b1a3.sh|bin/[r]inzler" | tr '\n' ' ')
[ -z "$busy" ] || { echo "REFUSED: processes of ours run: [$busy]"; exit 3; }
if [ -e /run/lock/systems-test-ci.lease ]; then echo "REFUSED: the lease file exists:"; head -c 300 /run/lock/systems-test-ci.lease; exit 4; fi
echo "lease file: absent"
[ "$(date +%s)" -lt $((STOP - 600)) ] || { echo "REFUSED: less than 10 minutes to the stop time"; exit 5; }
cp "$SRC/wait-spec-arms.sh" "$L/scripts-27/wait-spec-arms.sh" || { echo "copy failed"; exit 1; }
d=$(diff -rq "$SRC" "$L/scripts-27" 2>&1 | grep -v "start-arms-wrappers.sh")
[ -z "$d" ] && echo "scripts-27 equals the source folder (with wait-spec-arms.sh)" || { echo "REFUSED: scripts-27 differs from the source folder:"; echo "$d" | head -n 5; exit 1; }
for q in $QUEUES; do
  if pgrep -u "$(id -u)" -f "[w]ait-spec-arms.sh .*/$q.spec $q " >/dev/null; then echo "wrapper of $q runs already"; continue; fi
  GUARD_STOP_EPOCH=$STOP setsid nohup bash "$L/scripts-27/wait-spec-arms.sh" "$L/scripts-27" "$SP/$q.spec" "$q" "$SP/$q.arms" >/dev/null 2>&1 </dev/null &
done
sleep 2
date -u +"%FT%TZ wrappers started"
ps -u "$(id -u)" -o pid=,sid=,etimes=,args= | grep -E "[w]ait-spec" | awk '{print "  pid " $1 " session " $2 " age " $3 " s: " $5 " ... " $(NF-1) " " $NF}' | cut -c1-200
# Read only: the run files of the two engine starts that failed with "Permission denied" (runs 80015 and 81031).
ls -la /var/log/positron/rinzler-1747467.run /var/log/positron/rinzler-1880748.run 2>&1 | cut -c1-160
# Read only: the installed nightly package and the size of its thread-local block (program header TLS). The C
# library puts this block at the top of every thread stack, so its size decides where the stack arrays of the
# attention kernel lie in the nightly test of today.
dpkg-query -W -f='installed package: ${Package} ${Version}\n' tron 2>&1 | head -n 2
readelf -lW /opt/positron/bin/rinzler 2>/dev/null | grep -E "^ +TLS" | sed 's/^ */installed rinzler, program header: /'
sha256sum /opt/positron/bin/rinzler 2>/dev/null | cut -c1-16 | sed 's/^/installed rinzler sha256 (first 16): /'

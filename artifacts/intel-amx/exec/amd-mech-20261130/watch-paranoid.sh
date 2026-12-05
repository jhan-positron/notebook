#!/usr/bin/env bash
# amd-mech-20261130: wait until kernel.perf_event_paranoid on andoria-b1a3 is no longer 4.
# Words: kernel.perf_event_paranoid = the kernel setting that decides which CPU counters an account without
# root rights may create. With 4 the tool perf refuses the jhan account. The request to the owner is the value 1.
# Read only: one ssh login per poll, which reads one file under /proc. It starts no test and changes nothing.
# Usage: bash watch-paranoid.sh [seconds between polls, default 600] [hours to wait at most, default 72]
# Output: one line when the value changed, or when the wait ended. Every poll is logged to $LOG.
# Exit code: 0 = the value changed. 2 = the wait ended and the value is still 4.
set -u
HOST=${HOST:-jhan@andoria-b1a3}
POLL=${1:-600}
HOURS=${2:-72}
LOG=${LOG:-/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/watch-paranoid.log}
end=$(( $(date +%s) + HOURS * 3600 ))
while [ "$(date +%s)" -lt "$end" ]; do
  v=$(timeout 40 ssh -o BatchMode=yes -o ConnectTimeout=15 "$HOST" 'cat /proc/sys/kernel/perf_event_paranoid' 2>/dev/null) || v="no-answer"
  # Only a plain number counts as a reading. Any other text counts as "no answer".
  [[ "$v" =~ ^-?[0-9]+$ ]] || v="no-answer"
  echo "$(date -u '+%F %T UTC') $v" >> "$LOG"
  if [ "$v" != "4" ] && [ "$v" != "no-answer" ]; then
    echo "CHANGED: kernel.perf_event_paranoid=$v on $HOST at $(date -u '+%F %T UTC')"
    exit 0
  fi
  sleep "$POLL"
done
echo "WAIT ENDED after $HOURS h: the value is still 4, or the host gave no answer (see $LOG)"
exit 2

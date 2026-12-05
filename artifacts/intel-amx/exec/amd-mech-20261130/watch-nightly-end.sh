#!/usr/bin/env bash
# amd-mech-20261130: wait until the nightly test of one night has released andoria-b1a3. Run it on the agent machine.
# Words: nightly test = the GitHub workflow system_ci_genoa96_rinzler.yaml of positron-ai/systems_test. It starts at
# about 03:05 UTC and drives andoria-b1a3 over ssh for about 8.6 hours. Lease = the file
# /run/lock/systems-test-ci.lease on the machine, which the nightly test writes while it holds the machine.
# Read only. While the nightly test runs, this script asks GitHub and does not log in on the machine: a login would
# be a small load during a performance test. When GitHub says that the run of the night is completed, the lease is
# read over ssh, twice, 60 s apart.
# Usage: bash watch-nightly-end.sh <date of the night in UTC, e.g. 2026-12-01> [hours to wait at most, default 20]
# Last line and exit code:
#   NIGHTLY-ENDED  0  the run of that night is completed, and the lease is not busy
#   NO-NIGHTLY     3  no run of that night exists on GitHub by 04:30 UTC
#   WAIT-ENDED     2  the wait ended first
# Every poll is logged to $LOG.
set -u
NIGHT=${1:?date of the night in UTC, e.g. 2026-12-01}
HOURS=${2:-20}
HOST=${HOST:-jhan@andoria-b1a3}
REPO=positron-ai/systems_test
WORKFLOW=system_ci_genoa96_rinzler.yaml
LOG=${LOG:-/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/watch-nightly-end-$NIGHT.log}
since=$(date -u -d "$NIGHT 02:30:00" +%s)
giveup_no_run=$(date -u -d "$NIGHT 04:30:00" +%s)
end=$(( $(date +%s) + HOURS * 3600 ))
lease() {  # prints "free" or "busy" or "no-answer"
  timeout 40 ssh -o BatchMode=yes -o ConnectTimeout=15 "$HOST" 'python3 - <<"PY"
import json, time
try:
    d = json.loads(open("/run/lock/systems-test-ci.lease").read())
    print("busy" if str(d.get("state", "")).lower() == "busy" and time.time() < float(d.get("expires_at_epoch", 0)) else "free")
except FileNotFoundError:
    print("free")
except Exception:
    print("busy")
PY' 2>/dev/null || echo no-answer
}
while [ "$(date +%s)" -lt "$end" ]; do
  j=$(timeout 60 gh run list -R "$REPO" --workflow "$WORKFLOW" --limit 5 --json databaseId,status,conclusion,createdAt,updatedAt 2>/dev/null) || j=""
  run=$(SINCE=$since python3 -c '
import json, os, sys, calendar, time
try:
    runs = json.loads(sys.stdin.read() or "[]")
except ValueError:
    print("gh-failed"); sys.exit()
since = int(os.environ["SINCE"])
new = [r for r in runs if calendar.timegm(time.strptime(r["createdAt"], "%Y-%m-%dT%H:%M:%SZ")) >= since]
if not new:
    print("none")
else:
    r = max(new, key=lambda r: r["createdAt"])
    print(r["databaseId"], r["status"], r.get("conclusion") or "-", r["createdAt"], r["updatedAt"])
' <<<"$j")
  echo "$(date -u '+%F %T UTC') $run" >>"$LOG"
  set -- $run
  if [ "${2:-}" = completed ]; then
    a=$(lease); sleep 60; b=$(lease)
    echo "$(date -u '+%F %T UTC') lease: $a, 60 s later: $b" >>"$LOG"
    if [ "$a" = free ] && [ "$b" = free ]; then
      echo "NIGHTLY-ENDED: run $1 of $NIGHT is completed (conclusion $3, started $4, ended $5). The lease is not busy at $(date -u '+%F %T UTC')"
      exit 0
    fi
  elif [ "$run" = none ] && [ "$(date +%s)" -ge "$giveup_no_run" ]; then
    echo "NO-NIGHTLY: GitHub shows no run of the nightly workflow since $NIGHT 02:30 UTC at $(date -u '+%F %T UTC'). Lease: $(lease)"
    exit 3
  fi
  sleep 180
done
echo "WAIT-ENDED after $HOURS h: the nightly run of $NIGHT is not completed, or the lease is busy (see $LOG)"
exit 2

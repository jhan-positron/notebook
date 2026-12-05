#!/usr/bin/env bash
# kprefetch-pr-20261204: like wait-spec.sh, for a queue that needs an arms file (builds that the settings file
# does not name). It starts a queue of queue-extra.sh as soon as its run list AND its arms file exist in the shared
# folder and the queue before it has ended with its sweep.
# Words: arm = one rinzler file under test (rinzler = the production server of tron, the inference program under
# test). Arms file = a shell file with the lines L2_VER_<arm>=<name of the staged build> and
# L2_SHA_<arm>=<first 16 characters of the sha256 of its rinzler file>. queue-extra.sh puts these variables into
# the environment of its runs and copies the builds to the local disk before the first run.
# Why this script: the exploring builds of the prefetch distance are ready only while measured runs are active,
# and no command of ours is sent to the machine during a measured run. So this wrapper is started in a pause
# between two queues, and the run list and the arms file are written later from the agent machine.
# The waits and the reasons for them: see wait-spec.sh. The wait ends without a start at the stop time
# (GUARD_STOP_EPOCH, seconds since 1970), or when the file <run list>.skip exists.
# Usage (with setsid, so that the queue leads a session of its own, as queue-extra.sh demands):
#   GUARD_STOP_EPOCH=<epoch> setsid nohup bash <local copy>/wait-spec-arms.sh <local copy> <run list> <name> <arms file> >/dev/null 2>&1 </dev/null &
set -u
S=${1:?the local copy of the script folder}; SPEC=${2:?run list (spec file)}; NAME=${3:?name of the queue}; ARMSFILE=${4:?arms file}
. "$S/settings-$(hostname).sh"
dir=$(dirname "$SPEC"); base=$(basename "$SPEC"); arms=$(basename "$ARMSFILE")
[ "$(dirname "$ARMSFILE")" = "$dir" ] || exit 2   # both files in one folder: one listing shows both
while :; do
  [ "$(date +%s)" -lt "${GUARD_STOP_EPOCH:?}" ] || exit 6
  list=$(ls "$dir" 2>/dev/null)
  grep -qx "$base.skip" <<<"$list" && exit 0
  grep -qx "$base" <<<"$list" && grep -qx "$arms" <<<"$list" && break
  sleep 20
done
# The search runs on the CPUs of the load client, where no engine thread runs. Brackets: pgrep must not match itself.
while taskset -c "$L2_CLIENT_CPUS" pgrep -u "$(id -u)" -f "[w]atchdog-b1a3.sh|[q]ueue-extra.sh|[q]ueue-pairs.sh" >/dev/null; do
  [ "$(date +%s)" -lt "$GUARD_STOP_EPOCH" ] || exit 6
  sleep 10
done
exec bash "$S/queue-extra.sh" "$S" "$SPEC" "$NAME" "$ARMSFILE"

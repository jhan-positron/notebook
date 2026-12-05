#!/usr/bin/env bash
# pr5022-bisect-20261202: run ON the test machine. Makes a fresh local copy of this folder and starts one sampler
# queue (queue-extra.sh) and one counted queue (queue-counted.sh) from it. The two queues share a lock, so the
# sampler runs go first and the counted passes follow.
# Words: sampler queue = single runs with the stack pointer sampler, never counted. Counted queue = the passes that
# the analysis reads. Arm = one build with its environment. Cell G = Muse Glimmer, 2 engines, 8 users.
# The script refuses when the copy exists (a running copy is never edited) or when a queue or a run of ours is
# active on the machine.
# Usage: start-queues.sh <copy number> <spec name> <arms file name> "<passes>" "<arms>"
#   e.g. start-queues.sh 02 sp-search search "201 202 203 204" "C D E S T U"
# The spec name "none" starts no sampler queue (added 2026-12-03 for the second look of the revert runs).
set -u
SRC=$(dirname "$(readlink -f "$0")")
N=${1:?copy number}; SPEC=${2:?spec name}; ARMSF=${3:?arms file name}; PASSES=${4:?passes}; ARMS=${5:?arms}
S=/var/tmp/jhan/pr5022-bisect-20261202/scripts-$N
[ -e "$S" ] && { echo "REFUSED: $S exists"; exit 1; }
if pgrep -u "$(id -u)" -f "[l]2-chain.sh|[l]2-run.sh|[q]ueue-counted.sh|[q]ueue-extra.sh" >/dev/null; then
  echo "REFUSED: a queue or a run of ours is active"; exit 1
fi
mkdir -p "$S" && cp -r "$SRC"/. "$S"/ || { echo "REFUSED: the copy failed"; exit 1; }
rm -rf "$S/__pycache__"
[ "$SPEC" = none ] || [ -r "$S/specs/$SPEC.spec" ] || { echo "REFUSED: no spec file"; exit 1; }
[ -r "$S/arms/$ARMSF.arms" ] || { echo "REFUSED: no arms file"; exit 1; }
echo "copy $S: $(find "$S" -type f | wc -l) files; disk of /var/tmp: $(df -h /var/tmp | tail -n 1)"
if [ "$SPEC" != none ]; then
  (setsid nohup bash "$S/queue-extra.sh" "$S" "$S/specs/$SPEC.spec" "$SPEC" "$S/arms/$ARMSF.arms" >/dev/null 2>&1 </dev/null &)
  sleep 4
fi
(setsid nohup bash "$S/queue-counted.sh" "$S" "$PASSES" "$S/arms/$ARMSF.arms" "$ARMS" "G" >/dev/null 2>&1 </dev/null &)
sleep 2
pgrep -u "$(id -u)" -af "queue-(extra|counted).sh" | cut -c1-220
date -u +"started %Y-%m-%d %H:%M:%S UTC"

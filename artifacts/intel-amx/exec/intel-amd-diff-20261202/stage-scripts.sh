#!/usr/bin/env bash
# intel-amd-diff-20261202: make a new copy of the run scripts on andoria-b1a3 and check it.
# Words: shared folder = exec/amd-mech-20261130/b1a3 on the network file system, which the agent machine edits.
# Script copy = a folder /var/tmp/jhan/amd-mech-20261130/scripts-<n> on the test machine. A queue runs from a script
# copy, so an edit of the shared folder never changes a running queue.
# The script only copies files and reads them. It starts nothing and it changes no setting of the machine.
# Usage (on andoria-b1a3, with no queue running): bash stage-scripts.sh <new number> <number of the copy before>
set -u
NEW=${1:?new number}; OLD=${2:?number of the copy before}
SRC=/home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/b1a3
ROOT=/var/tmp/jhan/amd-mech-20261130
DST=$ROOT/scripts-$NEW
date -u +"%FT%TZ on $(hostname): script copy scripts-$NEW from the shared folder"
[ "$(hostname)" = andoria-b1a3 ] || { echo "NOT COPIED: this is not andoria-b1a3"; exit 9; }
pgrep -u "$(id -u)" -f 'queue-extra.sh|watchdog-b1a3.sh' >/dev/null && { echo "NOT COPIED: a queue of ours runs"; exit 9; }
[ -e "$DST" ] && { echo "NOT COPIED: $DST exists"; exit 9; }
[ -d "$ROOT/scripts-$OLD" ] || { echo "NOT COPIED: $ROOT/scripts-$OLD is missing"; exit 9; }
mkdir "$DST" && cp -r "$SRC"/. "$DST"/ || { echo "COPY-FAILED"; exit 1; }
echo "copied: $(ls "$DST" | wc -l) entries, $(ls "$DST"/*.sh | wc -l) shell scripts"
if diff -r "$SRC" "$DST" >/dev/null; then echo "COPY-IDENTICAL to the shared folder"; else echo "COPY-DIFFERS from the shared folder"; exit 1; fi
bad=0; for f in "$DST"/*.sh; do bash -n "$f" || { echo "SYNTAX-ERROR $f"; bad=1; }; done
[ $bad -eq 0 ] && echo "syntax of every shell script: ok"
echo "=== what differs between scripts-$OLD and scripts-$NEW"
diff -rq "$ROOT/scripts-$OLD" "$DST" | grep -v __pycache__
echo "=== line by line"
diff -r -x __pycache__ "$ROOT/scripts-$OLD" "$DST" | cut -c1-200
echo "=== end of the differences"
exit $bad

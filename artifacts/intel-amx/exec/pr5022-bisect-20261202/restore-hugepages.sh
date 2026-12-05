#!/usr/bin/env bash
# pr5022-bisect-20261202: copied from exec/amd-fix-20261128 on 2026-12-02 for the block search of tron PR 5022.
# Changed: the results folder is exec/results/pr5022-bisect-20261202, the local folder on the test machine is
# /var/tmp/jhan/pr5022-bisect-20261202. The text of the fix work follows; "amd-fix-20261128" in it names the source.
# amd-fix-20261128 (copied from exec/amd-regress-20261127 on 2026-11-28; the engine check also covers rinzler
# engines of the arm trees): put the huge page files of the test machine back to their state of before the session
# (rule 8 of section 4.5 of status/debug-amd-regression.md: a session ends with the machine as it was).
# Words: tron = the inference program under test. Huge page = a memory page of 1 GB. tron keeps one file per FPGA
# card in /dev/hugepages (slice-<k>-of-8) and reuses it in every run, whoever owns it. The files of other accounts
# on the test machines were left there by earlier runs of those accounts. Our runs changed their sizes.
# What the script does with a file that no process uses:
#   - a file that existed before the session: its size is set back to the recorded size (truncate). A file that
#     grows this way gets no pages until a process writes to it.
#   - a file of this account that did not exist before the session: removed.
# It never removes a file of another account and never touches a file that a process has mapped.
# Input: SETTINGS (settings file). The record of before is <results>/<host>/hugepages-before.txt, written by
# l2-run.sh before the first run. Output: hugepages-after.txt beside it.
set -u
. "${SETTINGS:?SETTINGS=<settings file> is required}"
RES=/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/$HOST
before=$RES/hugepages-before.txt
[ "$(hostname)" = "$HOST" ] || { echo "the settings file is for $HOST (here: $(hostname))"; exit 1; }
[ -e "$before" ] || { echo "no record $before"; exit 1; }
if pgrep -u "$(id -u)" -f '[/]gen/runtron stream-generate-text|/l2-arm-[^/]*/tron-[^/]*/bin/[r]inzler' >/dev/null; then echo "engines of this account still run; nothing was changed"; exit 1; fi
for f in /dev/hugepages/*; do
  [ -e "$f" ] || continue
  if fuser -s "$f" 2>/dev/null; then echo "$f is mapped by a process; left as it is"; continue; fi
  old=$(awk -v f="$f" '$1==f{print $2}' "$before")
  now=$(stat -c %s "$f")
  if [ -z "$old" ]; then
    if [ -O "$f" ]; then rm -f "$f" && echo "$f: removed (ours, it did not exist before the session)"; else echo "$f: not in the record and not ours; left as it is"; fi
  elif [ "$now" != "$old" ]; then
    truncate -s "$old" "$f" && echo "$f: size set back from $now to $old bytes"
  else
    echo "$f: size unchanged ($now bytes)"
  fi
done
{ stat -c '%n %s %U %G %a %y' /dev/hugepages/* 2>/dev/null
  for n in /sys/devices/system/node/node[0-9]*; do echo "$(basename "$n") free huge pages: $(cat "$n/hugepages/hugepages-1048576kB/free_hugepages")"; done; } >"$RES/hugepages-after.txt"
echo "--- before"; cat "$before"; echo "--- after"; cat "$RES/hugepages-after.txt"

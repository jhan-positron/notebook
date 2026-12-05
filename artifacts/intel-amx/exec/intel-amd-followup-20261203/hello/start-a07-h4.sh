#!/bin/bash
# start-a07-h4.sh [chain name] - run ON andoria-07. It starts kvhello chain 4 (design: ../README.md, "Chain 4").
# Steps: look at the machine (our processes, other accounts, load, huge pages) and write that look to the results
# folder; copy the binary and the scripts of chain 4 to the local disk; run the binary once with 1 thread for a
# fraction of a second (self-test); start chain-h4.sh detached.
# It starts nothing when a kvhello, kvmini, perf or tron process of ours still runs, when a script of ours still runs
# from the local copy folder (a chain between two of its runs), when another account is busy, when a chain of this
# name has run already, when the copy of the binary differs from the recorded sha256, or when the self-test fails.
#   - The local copy has its own folder (.../hello/h4). The binary of chain 3 in .../hello stays as it is.
#   - The copy of the binary is named kvhello. So the look of the other start scripts (pgrep -x kvhello) sees a
#     running chain 4, and this look sees their runs.
# Settings from the environment (all optional):
#   H4_DRY=1                  look, copy and self-test, then print the start command and do not start
#   FORCE_GAP, BUDGET, SCAN_LIMIT   passed on to chain-h4.sh (see its head)
#   H4_SRC, H4_R, H4_L, H4_MACHINE, H4_LBASE  other folders and another machine set (for the test on the agent
#                             machine)
set -u
NAME=${1:-h4}
MACHINE=${H4_MACHINE:-a07}
SRC=${H4_SRC:-$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello}
R=${H4_R:-$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07}
L=${H4_L:-/var/tmp/jhan/intel-amd-followup-20261203/hello/h4}
ME=$(id -un)
LOOK=$R/look-and-start-$NAME.txt
mkdir -p "$R/hello"
# The chains and run scripts of this work start from this folder, as "bash <folder>/<script>.sh ...".
LBASE=${H4_LBASE:-/var/tmp/jhan/intel-amd-followup-20261203/hello}
ours=$(pgrep -u "$ME" -x -c 'kvhello|kvmini.*|perf')
scripts=$(pgrep -u "$ME" -f -c "^(/[^ ]*/)?bash $LBASE/[^ ]*\\.sh")
tron=$(ps -u "$ME" -o args= | grep -c -E '^[^ ]*(runtron|rinzler)( |$)')
busy=$(ps -eo user:12,pcpu,comm | awk -v me="$ME" 'NR>1 && $1!=me && $1!="root" && $2>5.0' | wc -l)
{
  echo "$(date -u +%FT%TZ) on $(hostname): look before chain $NAME (kvhello chain 4, machine set $MACHINE)"
  echo "kvhello, kvmini and perf processes of ours: $ours, scripts of ours running from $LBASE: $scripts, tron processes of ours: $tron, busy processes of other accounts (not root): $busy"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "processes of other accounts above 5 % CPU:"
  ps -eo user:12,pid,pcpu,etime,args --sort=-pcpu | awk -v me="$ME" 'NR>1 && $1!=me && $3>5.0 {print substr($0,1,150)}'
  echo "huge page files:"
  for f in /dev/hugepages/*; do [ -e "$f" ] && echo "  $f $(stat -c '%s %U' "$f")"; done
  grep -E 'HugePages_(Total|Free)|Hugepagesize' /proc/meminfo | tr -s ' ' | tr '\n' ' '; echo
  for d in /sys/devices/system/node/node*/hugepages/hugepages-1048576kB; do
    [ -r "$d/free_hugepages" ] && echo "  $(echo "$d" | cut -d/ -f6): $(cat "$d/free_hugepages") of $(cat "$d/nr_hugepages") pages of 1 GiB free"
  done
  echo "chain 4 needs 4 pages of 1 GiB for 24 threads, 7 for 48 threads and 9 for 71 threads (128 MiB per thread plus 4 KiB, rounded up to whole pages)"
} > "$LOOK" 2>&1
cat "$LOOK"
say() { echo "$*" | tee -a "$LOOK"; }
if [ "$ours" -ne 0 ] || [ "$scripts" -ne 0 ] || [ "$tron" -ne 0 ] || [ "$busy" -ne 0 ]; then
  say "NOT STARTED: ours=$ours scripts=$scripts tron=$tron busy-others=$busy"; exit 3
fi
if [ -e "$R/hello/chain-$NAME.done" ] || [ -e "$R/hello/chain-$NAME.log" ]; then
  say "NOT STARTED: a chain named $NAME has run already ($R/hello/chain-$NAME.log). Give another name, e.g. ${NAME}b"; exit 3
fi
mkdir -p "$L"
cp "$SRC/kvhello.h4" "$L/kvhello" && cp "$SRC/run-ladder.sh" "$SRC/chain-h4.sh" "$SRC/h4_tools.py" "$L/" || {
  say "NOT STARTED: the copy to $L failed"; exit 3; }
want=$(cut -c1-64 "$SRC/kvhello.h4.sha256")
have=$(sha256sum "$L/kvhello" | cut -c1-64)
say "binary $L/kvhello sha256 $(echo "$have" | cut -c1-16) (recorded: $(echo "$want" | cut -c1-16))"
if [ "$want" != "$have" ]; then say "NOT STARTED: the copy of the binary differs from the recorded sha256"; exit 3; fi
# Self-test: level 5 with 1 thread, 8 kv blocks on 4 KiB pages, 16 visits. It shows that the binary runs here.
"$L/kvhello" -L 5 -t 1 -b 8 -d 3 -n 8 -r 1 -w 1 > "$L/selftest.txt" 2> "$L/selftest.err"
rc=$?
say "self-test (level 5, 1 thread): exit $rc, R lines $(grep -c "^R " "$L/selftest.txt"), C library $(getconf GNU_LIBC_VERSION 2>/dev/null)"
if [ "$rc" -ne 0 ]; then say "NOT STARTED: the self-test failed: $(head -c 300 "$L/selftest.err")"; exit 3; fi
nlist=$(python3 "$L/h4_tools.py" list --machine "$MACHINE" --gap 50us 2> "$L/listtest.err" | grep -c '^h4-')
say "list test (h4_tools.py with python3): $nlist scans for the gap 50us"
if [ "$nlist" -eq 0 ]; then say "NOT STARTED: h4_tools.py gave no list: $(head -c 300 "$L/listtest.err")"; exit 3; fi
CMD="OUT=$R/hello nohup setsid bash $L/chain-h4.sh $NAME $MACHINE > $L/chain-$NAME.out 2>&1 < /dev/null &"
if [ -n "${H4_DRY:-}" ]; then say "DRY RUN, not started. Start command: $CMD"; exit 0; fi
OUT=$R/hello nohup setsid bash "$L/chain-h4.sh" "$NAME" "$MACHINE" > "$L/chain-$NAME.out" 2>&1 < /dev/null &
sleep 1
say "$(date -u +%FT%TZ) chain $NAME started. est. 6 to 9 minutes; no scan starts later than ${BUDGET:-600} s after the start. Log $R/hello/chain-$NAME.log, end marker $R/hello/chain-$NAME.done"

#!/bin/bash
# start-a07-chain.sh <list file name in hello/> <chain name>
# Run ON andoria-07. It looks at the machine first (our processes, other users, load, huge page files), writes that
# look to the results folder, copies the list and the scripts to the local disk, and starts the chain detached.
# It starts nothing when a kvhello, perf or tron process of ours still runs, or when another user is busy.
set -u
LISTNAME=${1:?list file name}; NAME=${2:?chain name}
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
R=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
LOOK=$R/look-and-start-$NAME.txt
{
  echo "$(date -u +%FT%TZ) on $(hostname): look before chain $NAME"
  ours=$(( $(pgrep -u "$USER" -x -c kvhello) + $(pgrep -u "$USER" -x -c perf) ))
  tron=$(ps -u "$USER" -o args= | grep -c -E '^[^ ]*(runtron|rinzler)( |$)')
  echo "kvhello and perf processes of ours: $ours, tron processes of ours: $tron"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "processes of other users above 5 % CPU:"
  ps -eo user:12,pid,pcpu,etime,args --sort=-pcpu | awk -v me="$USER" 'NR>1 && $1!=me && $3>5.0 {print substr($0,1,150)}'
  busy=$(ps -eo user:12,pcpu,comm | awk -v me="$USER" 'NR>1 && $1!=me && $1!="root" && $2>5.0' | wc -l)
  echo "busy processes of other accounts (not root): $busy"
  for f in /dev/hugepages/*; do [ -e "$f" ] && echo "$f $(stat -c '%s %U' "$f")"; done
  grep -E 'HugePages_(Total|Free)' /proc/meminfo | tr '\n' ' '; echo
} > "$LOOK" 2>&1
cat "$LOOK"
ours=$(( $(pgrep -u "$USER" -x -c kvhello) + $(pgrep -u "$USER" -x -c perf) ))
tron=$(ps -u "$USER" -o args= | grep -c -E '^[^ ]*(runtron|rinzler)( |$)')
busy=$(ps -eo user:12,pcpu,comm | awk -v me="$USER" 'NR>1 && $1!=me && $1!="root" && $2>5.0' | wc -l)
if [ "$ours" -ne 0 ] || [ "$tron" -ne 0 ] || [ "$busy" -ne 0 ]; then
  echo "NOT STARTED: ours=$ours tron=$tron busy-others=$busy" | tee -a "$LOOK"; exit 3
fi
mkdir -p "$L" "$R/hello"
cp "$SRC/$LISTNAME" "$SRC/chain-list.sh" "$SRC/run-ladder.sh" "$L/"
[ -n "${BINNAME:-}" ] && cp "$SRC/$BINNAME" "$L/kvhello"
echo "binary $(sha256sum "$L/kvhello" | cut -c1-16)" | tee -a "$LOOK"
OUT=$R/hello nohup setsid bash "$L/chain-list.sh" "$L/$LISTNAME" "$NAME" > "$L/chain-$NAME.log" 2>&1 < /dev/null &
sleep 1
echo "$(date -u +%FT%TZ) chain $NAME started" | tee -a "$LOOK"

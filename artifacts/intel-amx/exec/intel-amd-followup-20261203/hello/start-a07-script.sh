#!/bin/bash
# start-a07-script.sh <script name in hello/> <name>: run ON andoria-07. Look first (as start-a07-chain.sh), copy the
# scripts of hello/ to the local disk, start the script detached. Starts nothing when we or another account are busy.
set -u
SCRIPT=${1:?script}; NAME=${2:?name}
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
R=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
LOOK=$R/look-and-start-$NAME.txt
ours=$(( $(pgrep -u "$USER" -x -c kvhello) + $(pgrep -u "$USER" -x -c perf) ))
tron=$(ps -u "$USER" -o args= | grep -c -E '^[^ ]*(runtron|rinzler)( |$)')
busy=$(ps -eo user:12,pcpu,comm | awk -v me="$USER" 'NR>1 && $1!=me && $1!="root" && $2>5.0' | wc -l)
{
  echo "$(date -u +%FT%TZ) on $(hostname): look before $NAME"
  echo "kvhello and perf processes of ours: $ours, tron processes of ours: $tron, busy processes of other accounts (not root): $busy"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  ps -eo user:12,pid,pcpu,etime,args --sort=-pcpu | awk -v me="$USER" 'NR>1 && $1!=me && $3>5.0 {print substr($0,1,150)}'
  for f in /dev/hugepages/*; do [ -e "$f" ] && echo "$f $(stat -c '%s %U' "$f")"; done
  grep -E 'HugePages_(Total|Free)' /proc/meminfo | tr '\n' ' '; echo
} > "$LOOK" 2>&1
cat "$LOOK"
if [ "$ours" -ne 0 ] || [ "$tron" -ne 0 ] || [ "$busy" -ne 0 ]; then echo "NOT STARTED" | tee -a "$LOOK"; exit 3; fi
mkdir -p "$L" "$R/perf"
cp "$SRC"/*.sh "$SRC"/*.py "$L/"
echo "binary $(sha256sum "$L/kvhello" | cut -c1-16)" | tee -a "$LOOK"
nohup setsid bash "$L/$SCRIPT" > "$L/$NAME.log" 2>&1 < /dev/null &
sleep 1
echo "$(date -u +%FT%TZ) $NAME started" | tee -a "$LOOK"

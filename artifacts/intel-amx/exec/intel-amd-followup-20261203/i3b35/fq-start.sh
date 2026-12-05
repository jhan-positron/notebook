#!/usr/bin/env bash
# intel-amd-followup-20261203: start one queue detached on delphi-3b35. It runs ON delphi-3b35:
#   ssh delphi-3b35 'bash <local copy>/fq-start.sh <local copy> <spec file> <queue name> <expected run lines>'
# The pattern of the start command of queue k10i (exec/intel-amd-diff-20261202/README.md), as a file. It starts
# nothing in three cases. The run list has another number of run lines. A wrap program of the run list (hook WRAP
# of a position run) or the sampler spsample beside it is not an executable file here. A queue or an engine of ours
# runs. The start command carries no taskset and no extra environment.
set -u
S=${1:?local copy of the script folder}; P=${2:?spec file}; NAME=${3:?queue name}; WANT=${4:?expected run lines}
date -u +"%T UTC before the start, on $(hostname), queue $NAME from $S"
n=$(grep -vc '^#' "$P"); echo "run lines of the run list as this machine reads it: $n"
[ "$n" = "$WANT" ] || { echo "NOT STARTED: the run list does not have $WANT run lines here"; exit 9; }
w=$(grep -v '^#' "$P" | awk -F'|' '{print $6}' | tr ' ' '\n' | sed -n 's/^WRAP=//p' | sort -u | tr '\n' ' ')
echo "wrap programs of the run list: ${w:-none}"
for f in $w; do
  [ -x "$f" ] && [ -x "$(dirname "$f")/spsample" ] && continue
  echo "NOT STARTED: $f or the sampler spsample beside it is not an executable file here"; exit 9
done
q=$(ps -u jhan -o args= | grep -c "[q]ueue-extra.sh"); e=$(ps -u jhan -o args= | grep -c "[b]in/rinzler")
echo "queue processes of ours: $q, engine processes of ours: $e"
[ "$q" = 0 ] && [ "$e" = 0 ] || { echo "NOT STARTED: a queue or an engine of ours runs"; exit 9; }
(setsid nohup bash "$S/queue-extra.sh" "$S" "$P" "$NAME" >/dev/null 2>&1 </dev/null &)
sleep 2
date -u +"%FT%TZ after the start command"
ps -u jhan -o pid=,etime=,args= | grep "[q]ueue-extra.sh" | cut -c1-200

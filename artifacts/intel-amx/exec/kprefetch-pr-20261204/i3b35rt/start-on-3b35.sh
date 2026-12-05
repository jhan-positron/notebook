#!/usr/bin/env bash
# kprefetch-pr-20261204: start one runtron queue detached. It runs ON delphi-3b35:
#   bash <local copy>/start-on-3b35.sh <local copy> <on|off> "<passes>" "<cells>" [<identity: 0, 1 or only> ["<builds>"]]
# <builds>: the build tags of the queue (default "u k").
# It starts nothing when a queue, an engine or a runtron of our account runs, or when a staged build is missing.
set -u
S=${1:?local copy of the script folder}; AMX=${2:?on or off}; PASSES=${3:?passes}; CELLS=${4:?cells}; IDENTITY=${5:-0}; BUILDS=${6:-"u k"}
date -u +"%FT%TZ on $(hostname): start of the runtron queue, builds [$BUILDS], AMX $AMX, passes [$PASSES], cells [$CELLS], identity runs [$IDENTITY], from $S"
n=$(ps -u "$(id -u)" -o args= | grep -c -E "[q]ueue-extra.sh|[l]2-chain.sh|[b]in/rinzler|[g]en/runtron|[q]ueue-3b35-s7.sh")
echo "processes of a queue, an engine or a runtron of our account: $n"
[ "$n" = 0 ] || { echo "NOT STARTED: the machine is in use by our account"; exit 9; }
for tag in $BUILDS; do
  [ -x "/var/tmp/jhan/swd-kprfix-$tag/gen/runtron" ] || { echo "NOT STARTED: no staged runtron of build $tag"; exit 9; }
  echo "build $tag: $(head -1 /var/tmp/jhan/swd-kprfix-$tag/BUILD-INFO), runtron sha256 $(sha256sum /var/tmp/jhan/swd-kprfix-$tag/gen/runtron | cut -c1-16)"
done
who | awk '{print $1}' | sort | uniq -c | tr '\n' ';'; echo
uptime | sed 's/.*load average/load average/'
(setsid nohup env BUILDS="$BUILDS" AMX="$AMX" PASSES="$PASSES" CELLS="$CELLS" IDENTITY="$IDENTITY" bash "$S/queue-3b35-s7.sh" >/dev/null 2>&1 </dev/null &)
sleep 2
date -u +"%FT%TZ after the start command"
ps -u "$(id -u)" -o pid=,etime=,args= | grep "[q]ueue-3b35-s7.sh" | cut -c1-200

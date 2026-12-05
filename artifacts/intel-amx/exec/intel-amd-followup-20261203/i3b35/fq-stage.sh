#!/usr/bin/env bash
# intel-amd-followup-20261203: stage a local copy of this script folder on delphi-3b35 and print the state of the
# machine. It runs ON delphi-3b35:  ssh delphi-3b35 'bash <shared folder>/i3b35/fq-stage.sh scripts-01'
# The pattern of the staging commands of the earlier queues (exec/intel-amd-diff-20261202/README.md), as a file,
# so that no process search can match the ssh command line.
set -u
COPY=${1:?name of the local copy, for example scripts-01}
D=/var/tmp/jhan/intel-amd-followup-20261203
I=/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/i3b35
date -u +"%FT%TZ on $(hostname): stage the script copy $COPY"
q=$(ps -u jhan -o args= | grep -c "[q]ueue-extra.sh"); e=$(ps -u jhan -o args= | grep -c "[b]in/rinzler")
echo "queue processes of ours: $q, engine processes of ours: $e"
[ -e "$D/$COPY" ] && { echo "$COPY exists already"; exit 9; }
mkdir -p "$D" && cp -r "$I" "$D/$COPY" && diff -rq "$I" "$D/$COPY" && echo "COPY-IDENTICAL to the shared folder"
bad=0; for f in "$D/$COPY"/*.sh; do bash -n "$f" || bad=1; done; echo "syntax errors: $bad"
chmod +x "$D/$COPY/spwrap.sh" "$D/$COPY/spwrap-x.sh" "$D/$COPY/spsample"
echo "--- sampler: sha256 $(sha256sum "$D/$COPY/spsample" | cut -c1-16)"
echo "--- arm trees on the local disk:"; ls -d /var/tmp/jhan/l2-arm-*/tron-* 2>/dev/null | tr '\n' ' '; echo
echo "--- free huge pages of 1 GiB per NUMA node:"; cat /sys/devices/system/node/node*/hugepages/hugepages-1048576kB/free_hugepages | tr '\n' ' '; echo
ls -la /dev/hugepages/ | tail -n +2 | cut -c1-120
echo "--- free space of the local disk:"; df -h /var/tmp | tail -1

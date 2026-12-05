#!/usr/bin/env bash
# intel-amd-followup-20261203: stage a script copy, or take the load snapshot and start one queue, on delphi-3b35.
# It runs on the agent machine and sends ONE ssh command. The remote commands are the ones of the queue aq
# (README row of 2026-12-04 18:47 UTC), as a file, so that no part is typed by hand.
#   start-queue-3b35.sh stage scripts-04
#   start-queue-3b35.sh start scripts-04 aq2p 4        (copy, queue name, expected run lines)
#   start-queue-3b35.sh look scripts-05 after-aq3      (read-only look after a queue: copy with the snapshot tool, label)
# The start carries no taskset and no extra environment. The load snapshot runs on our side CPUs 72-74.
set -u
RES=/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35
MODE=${1:?stage or start}; COPY=${2:?name of the script copy}
case "$MODE" in
  stage)
    OUT=$RES/stage-$COPY-$(date -u +%Y%m%d-%H%M).txt
    ssh -o BatchMode=yes -o ConnectTimeout=15 delphi-3b35 "bash /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/i3b35/fq-stage.sh $COPY" > "$OUT" 2>&1
    echo "ssh exit: $? (output: $OUT)"; cut -c1-200 "$OUT" ;;
  start)
    Q=${3:?queue name}; N=${4:?expected run lines}
    ssh -o BatchMode=yes -o ConnectTimeout=15 delphi-3b35 "C=/var/tmp/jhan/intel-amd-followup-20261203/$COPY; Q=$Q; N=$N; "'R=/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35; . $C/settings-delphi-3b35.sh; date -u +%FT%TZ; F=$R/load-snapshot-$(date -u +%Y%m%d-%H%M)-before-$Q.txt; taskset -c 72-74 python3 -B $C/load-snapshot.py 10 "$FOREIGN_PROC_LIMIT" "$BUSY_LIMIT" $CARDS > $F 2>&1; echo "snapshot exit: $? ($F)"; head -4 $F | cut -c1-600; who | awk "{print \$1}" | sort | uniq -c | tr "\n" ";"; echo; uptime | sed "s/.*load average/load average/"; date -u +%FT%TZ; sha256sum $C/specs/$Q.spec | cut -c1-16; bash $C/fq-start.sh $C $C/specs/$Q.spec $Q $N 2>&1 | tail -8'
    echo "ssh exit: $?" ;;
  look)
    # the look after a queue: start-queue-3b35.sh look scripts-05 after-aq2     (copy with the snapshot tool, label)
    L=${3:?label of the look}
    OUT=$RES/look-$(date -u +%Y%m%d-%H%M)-$L.txt
    ssh -o BatchMode=yes -o ConnectTimeout=15 delphi-3b35 "C=/var/tmp/jhan/intel-amd-followup-20261203/$COPY; "'. $C/settings-delphi-3b35.sh; date -u +%FT%TZ; echo "queue processes of ours: $(ps -u jhan -o args= | grep -c "[q]ueue-extra.sh"), engine processes of ours: $(ps -u jhan -o args= | grep -c "[b]in/rinzler"), samplers of ours: $(ps -u jhan -o comm= | grep -c "^[s]psample")"; echo "free huge pages of 1 GiB per NUMA node: $(cat /sys/devices/system/node/node*/hugepages/hugepages-1048576kB/free_hugepages | tr "\n" " ")"; ls -la /dev/hugepages/ | tail -n +2 | cut -c1-120; echo "kernel.perf_event_paranoid: $(cat /proc/sys/kernel/perf_event_paranoid)"; taskset -c 72-74 python3 -B $C/load-snapshot.py 10 "$FOREIGN_PROC_LIMIT" "$BUSY_LIMIT" $CARDS 2>&1 | head -6 | cut -c1-600; who | awk "{print \$1}" | sort | uniq -c | tr "\n" ";"; echo; uptime | sed "s/.*load average/load average/"; date -u +%FT%TZ' > "$OUT" 2>&1
    echo "ssh exit: $? (output: $OUT)"; cut -c1-220 "$OUT" ;;
  *) echo "unknown mode $MODE"; exit 2 ;;
esac

#!/usr/bin/env bash
# kprefetch-pr-20261204: stage the runtron builds, start one queue, or look at delphi-3b35 after a queue.
# It runs on the agent machine and sends ONE ssh command. No part of a remote command is typed by hand.
#   start-rt-3b35.sh stage rt-01 ["u k s"]                              (script copy, build tags; default "u k")
#   start-rt-3b35.sh start rt-01 on "1 2 3 4" "glm l8b" [0|1|only] ["u k s"]   (script copy, AMX on or off, passes, cells, token identity runs, build tags)
#   start-rt-3b35.sh look rt-01 after-p1                     (read-only look: processes, cards, huge pages)
#   start-rt-3b35.sh unit rt-01                              (unit tests of the head text of the PR on the Intel CPU, 3 test programs, about 10 s)
#   start-rt-3b35.sh cleanup rt-01                           (after the last queue: remove our unmapped huge page files)
# Words: runtron = the command-line tool of tron (the inference program under test). Cell glm = Muse Glimmer 30B on
# 4 cards, 8 users, prompt 1024. Cell l8b = llama-3.1-8b on 4 cards with CPU attention, 32 users, prompt 4096.
# The queue (i3b35rt/queue-3b35-s7.sh) takes a load snapshot before every run and refuses a run when our cards are
# open or our CPUs are busy. The start carries no taskset and no extra environment besides the inputs of the queue.
set -u
RES=/home/jhan/workspace/intel-AMX/exec/results/kprefetch-pr-20261204/delphi-3b35
SH=/home/jhan/workspace/intel-AMX/exec/kprefetch-pr-20261204/i3b35rt
MODE=${1:?stage, start, look, unit or cleanup}; COPY=${2:?name of the script copy}
mkdir -p "$RES"
case "$MODE" in
  stage)
    OUT=$RES/stage-$COPY-$(date -u +%Y%m%d-%H%M).txt
    TAGS=${3:-"u k"}
    ssh -o BatchMode=yes -o ConnectTimeout=15 delphi-3b35 "bash $SH/stage-rt.sh $COPY '$TAGS'" > "$OUT" 2>&1
    echo "ssh exit: $? (output: $OUT)"; cut -c1-200 "$OUT" ;;
  start)
    AMX=${3:?on or off}; PASSES=${4:?passes, for example \"1 2 3 4\"}; CELLS=${5:?cells, for example \"glm l8b\"}; IDENTITY=${6:-0}; BUILDS=${7:-"u k"}
    OUT=$RES/start-$COPY-amx$AMX-p$(tr ' ' '\n' <<<"$PASSES" | head -1)-$(date -u +%Y%m%d-%H%M).txt
    ssh -o BatchMode=yes -o ConnectTimeout=15 delphi-3b35 "bash /var/tmp/jhan/kprefetch-pr-20261204/$COPY/start-on-3b35.sh /var/tmp/jhan/kprefetch-pr-20261204/$COPY $AMX '$PASSES' '$CELLS' $IDENTITY '$BUILDS'" > "$OUT" 2>&1
    echo "ssh exit: $? (output: $OUT)"; cut -c1-200 "$OUT" ;;
  look)
    L=${3:?label of the look}
    OUT=$RES/look-$(date -u +%Y%m%d-%H%M)-$L.txt
    ssh -o BatchMode=yes -o ConnectTimeout=15 delphi-3b35 "bash /var/tmp/jhan/kprefetch-pr-20261204/$COPY/look-on-3b35.sh" > "$OUT" 2>&1
    echo "ssh exit: $? (output: $OUT)"; cut -c1-220 "$OUT" ;;
  unit)
    ssh -o BatchMode=yes -o ConnectTimeout=15 delphi-3b35 "bash /home/jhan/workspace/intel-AMX/exec/kprefetch-pr-20261204/unit-tests-3b35.sh"
    echo "ssh exit: $? (output: $RES/n-unit-test-intel.txt)"; cut -c1-260 "$RES/n-unit-test-intel.txt" ;;
  cleanup)
    OUT=$RES/cleanup-$(date -u +%Y%m%d-%H%M).txt
    ssh -o BatchMode=yes -o ConnectTimeout=15 delphi-3b35 "bash $SH/cleanup-on-3b35.sh" > "$OUT" 2>&1
    echo "ssh exit: $? (output: $OUT)"; cut -c1-220 "$OUT" ;;
  *) echo "unknown mode $MODE"; exit 2 ;;
esac

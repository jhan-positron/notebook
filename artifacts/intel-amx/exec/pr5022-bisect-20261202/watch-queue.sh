#!/usr/bin/env bash
# pr5022-bisect-20261202: watch one sampler queue and one counted queue from the agent machine, through the shared
# results folder. No connection to the test machine is made, so the watch cannot disturb a run.
# Words: queue = queue-extra.sh (sampler runs) or queue-counted.sh (counted passes) on the test machine. Pass = every
# arm runs once. Arm = one build with its environment. Marker = the file <run>.ok that l2-run.sh writes for a run
# that counts, and the file queue-<name>.done that a queue writes at its end.
# Prints one line for: every pass that became complete, every line of the chain log that names a failed, void,
# refused or aborted run, and every queue marker. Ends when the counted queue has written its marker.
# A pass that is complete at the start is not printed again (the watch can be started again after a time limit).
# Usage: watch-queue.sh <results folder of the host> "<passes>" "<arms>" <name of the sampler queue> <first pass>
set -u
R=${1:?results folder}; PASSES=${2:?passes}; ARMS=${3:?arms}; SP=${4:?name of the sampler queue}; FIRST=${5:?first pass}
want=$(wc -w <<<"$ARMS")
n=$(wc -l <"$R/l2-chain.log" 2>/dev/null || echo 0)
complete() { k=0; for a in $ARMS; do [ -e "$R/l2/G__${a}__p$1.ok" ] && k=$((k + 1)); done; [ "$k" -eq "$want" ]; }
done_p=""; seen=""
for p in $PASSES; do complete "$p" && done_p="$done_p $p"; done
for f in "$R/queue-$SP.done" "$R/queue-counted-$FIRST.done"; do [ -e "$f" ] && seen="$seen $f"; done
while true; do
  ls "$R" "$R/l2" >/dev/null 2>&1
  m=$(wc -l <"$R/l2-chain.log" 2>/dev/null || echo "$n")
  if [ "$m" -gt "$n" ]; then
    sed -n "$((n + 1)),${m}p" "$R/l2-chain.log" | grep -E "RUN-(FAILED|VOID|REFUSED|ABORTED)|MISMATCH|refused|void|dropped|failed|Traceback|No such file" | cut -c1-300
    n=$m
  fi
  for p in $PASSES; do
    case " $done_p " in *" $p "*) continue ;; esac
    if complete "$p"; then
      echo "pass $p complete at $(date -u +%H:%M:%S) UTC: $(for a in $ARMS; do printf '%s=%s ' "$a" "$(grep -o 'mean [0-9.]* TPS' "$R/l2/G__${a}__p$p.txt" | head -n 1 | cut -d' ' -f2)"; done)"
      done_p="$done_p $p"
    fi
  done
  for f in "$R/queue-$SP.done" "$R/queue-counted-$FIRST.done"; do
    if [ -e "$f" ]; then
      case " $seen " in *" $f "*) ;; *) echo "$(basename "$f") at $(date -u +%H:%M:%S) UTC: $(head -c 200 "$f")"; seen="$seen $f" ;; esac
    fi
  done
  [ -e "$R/queue-counted-$FIRST.done" ] && break
  sleep 20
done

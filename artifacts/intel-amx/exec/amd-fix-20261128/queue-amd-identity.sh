#!/usr/bin/env bash
# amd-fix-20261128, step S5 item 2 of muse-glimmer/status/fix-amd-regression.md (check A10 on the AMD machine):
# the "same tokens" check of two builds with runtron on the AMD test machine.
# Words: tron = the inference program under test. runtron = its command-line tool. Engine = one runtron process
# with its own FPGA cards. Build tag = the letter of a build of this work (m = the base build, f = the fixed
# build); its files are staged under /var/tmp/jhan/swd-amxfix-<tag> by stage-runtron.sh.
# What runs: for every cell and every build of BUILDS one runtron run with 1 user, temperature 0,
# --pay-for-determinism, seed 1 and 256 generated tokens. The generated tokens go to a file.
#   glm   Muse Glimmer 30B on 4 cards (the first half of the machine), prompt 1024
#   l8b   llama-3.1-8b on 2 cards (the first quarter of the machine), prompt 4096
# The AMD CPU has no AMX, so there is one mode only.
# Every run: load snapshot first (the limits of the settings file), then the sha256 of the binary against the build
# record, then the run with a minimal environment. A refused run waits 120 s and tries again (30 times).
# Then the script writes amd-identity.txt: per cell the sha256 of the token file of every build, and whether all
# are identical.
# The queue runs detached on the test machine, from a local copy of this folder (argument 1), and takes the queue
# lock, so it never runs beside a pass.
# Inputs: argument 2 = the build tags, e.g. "m f".
# Outputs in exec/results/amd-fix-20261128/<host>/: tokens/, amd-identity.txt, amd-identity.log, rt/, load/ and
#   the marker queue-amd-identity.done ("ok" or the number of failed runs).
# Usage: (setsid nohup bash <local copy>/queue-amd-identity.sh <local copy> "m f" >/dev/null 2>&1 </dev/null &)
set -u
S=${1:?the local copy of the script folder}; BUILDS=${2:?build tags, e.g. "m f"}
. "$S/settings-$(hostname).sh"
R=/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/$HOST
BUILDREC=/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/build
L=$BINROOT/amd-fix-20261128
mkdir -p "$R/tokens" "$R/rt" "$R/load" "$L" || exit 1
exec >>"$R/amd-identity.log" 2>&1
ts() { date -u +%FT%TZ; }
exec {QUEUE_FD}>"$L/queue.lock"
flock "$QUEUE_FD"
# Bracket in the pattern: pgrep must not match itself.
while pgrep -u "$(id -u)" -f "[l]2-chain.sh|[l]2-run.sh" >/dev/null; do sleep 5; done
echo $$ >"$L/queue.pid"
MARKER=$R/queue-amd-identity.done
rm -f "$MARKER"
# cell key | model | instance | huge pages of 1 GB | prompt length
CELLS_ALL="glm|ingested-meta-models--Muse-Glimmer-30B-tp4|0,2|$((4 * HP_PER_SLICE))|1024
l8b|llama-3.1-8b-instruct-good-tp2|0,4|$((2 * HP_PER_SLICE))|4096"
echo "=== AMD identity queue started $(ts) pid $$ on $HOST, builds [$BUILDS] ==="
[ -e "$R/hugepages-before.txt" ] || stat -c '%n %s %U %G %a %y' /dev/hugepages/* >"$R/hugepages-before.txt" 2>/dev/null
# The files of the builds are copied to the local disk here, inside the queue lock: no run is active now.
# shellcheck disable=SC2086
( exec {QUEUE_FD}>&-; bash "$S/stage-runtron.sh" $BUILDS ) || { echo "staging failed" >"$MARKER"; rm -f "$L/queue.pid"; exit 1; }
one_run() { # $1 run name, $2 build tag, $3 model, $4 instance, $5 huge pages, $6 prompt length, $7 token file
  local try wt=/var/tmp/jhan/swd-amxfix-$2 bin sha want rc
  bin=$wt/gen/runtron
  sha=$(sha256sum "$bin" | cut -d' ' -f1); want=$(awk '$2=="gen/runtron"{print $1}' "$BUILDREC/build-$2.txt" 2>/dev/null)
  [ -n "$want" ] && [ "$sha" = "$want" ] || { echo "$(ts) $1: sha256 of $bin is ${sha:0:16}, the build record says ${want:0:16}"; return 4; }
  for try in $(seq 1 30); do
    # shellcheck disable=SC2086
    if python3 -B "$S/load-snapshot.py" 5 "$FOREIGN_PROC_LIMIT" "$BUSY_LIMIT" $CARDS >"$R/load/$1.txt" 2>&1; then break; fi
    echo "$(ts) run $1 refused (try $try): $(tail -1 "$R/load/$1.txt"); waiting 120 s"
    [ "$try" -eq 30 ] && return 3
    sleep 120
  done
  echo "$(ts) $1: $(head -1 "$R/load/$1.txt")"
  # A runtron that was killed leaves its statistics mount (FUSE). The next run of the same instance would fail.
  for m in "$wt"/stats/instance-*; do
    [ -d "$m" ] && mountpoint -q "$m" && { fusermount3 -u "$m" 2>/dev/null; echo "$(ts) unmounted a stale statistics mount $m"; }
  done
  ( cd "$wt" || exit 97
    exec {QUEUE_FD}>&-
    exec env -i HOME="$HOME" USER="$(id -un)" PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
      SYSTEM_CONFIG="--instance $4" \
      timeout -k 60 900 "$bin" stream-generate-text -m "$3" -o --prompt-length "$6" -l 256 -u 1 --dont-stop --nr_hugepages "$5" \
      --temperature 0 --pay-for-determinism -s 1 --output-token-file "$7" ) >"$R/rt/$1.log" 2>&1
  rc=$?
  echo "$(ts) $1: exit code $rc, binary sha256 ${sha:0:16}, $(grep -m1 -E 'average tok/s' "$R/rt/$1.log" | cut -c1-160)"
  return $rc
}
fails=0
while IFS='|' read -r key model inst hp prompt; do
  for b in $BUILDS; do
    run=amdid-${key}__${b}
    tok=$R/tokens/$run.tokens
    rm -f "$tok"
    one_run "$run" "$b" "$model" "$inst" "$hp" "$prompt" "$tok" </dev/null
    rc=$?
    if [ $rc -ne 0 ] || [ ! -s "$tok" ]; then fails=$((fails + 1)); echo "$(ts) $run FAILED (exit code $rc)"; fi
    sleep 5
  done
done <<<"$CELLS_ALL"
{
  echo "### same-tokens check on $HOST (runtron, 1 user, temperature 0, 256 tokens), written $(ts)"
  while IFS='|' read -r key model inst hp prompt; do
    echo "cell $key ($model, prompt $prompt, instance $inst):"
    first=""; same=yes; n=0
    for b in $BUILDS; do
      f=$R/tokens/amdid-${key}__${b}.tokens
      [ -s "$f" ] || { echo "  build $b: no token file"; same=no; continue; }
      h=$(sha256sum "$f" | cut -d' ' -f1)
      echo "  build $b: $h ($(wc -w <"$f") tokens)"
      [ -z "$first" ] && first=$h; [ "$h" = "$first" ] || same=no; n=$((n + 1))
    done
    echo "  $n builds: $([ $same = yes ] && echo "all identical" || echo DIFFERENT)"
  done <<<"$CELLS_ALL"
} >"$R/amd-identity.txt"
cat "$R/amd-identity.txt"
grep -q DIFFERENT "$R/amd-identity.txt" && fails=$((fails + 1))
if [ $fails -eq 0 ]; then echo ok >"$MARKER"; else echo "failed: $fails" >"$MARKER"; fi
echo "=== AMD identity queue finished $(ts): $(cat "$MARKER") ==="
rm -f "$L/queue.pid"

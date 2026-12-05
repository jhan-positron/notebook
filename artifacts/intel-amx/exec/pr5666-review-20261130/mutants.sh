#!/usr/bin/env bash
# pr5666-review-20261130: mutation check of the test case "the dotter work arrays of the Muse Glimmer kernel keep
# their offset inside a memory page" (t/t_amx_dispatch_dtype.cpp of tron PR 5666).
# Words: tron = the inference program under test. Mutant = a copy of the source with one planted defect. The test
# is good when it fails on the mutant. Build tree = ~/workspace/ai-runs/amd-fix-20261128-build/swd-<tag>, made by
# build-swdev.sh of exec/amd-fix-20261128. Dotter loop = the loop of the attention kernel (apply_page_tok) that
# computes the dot products on the CPU.
# It runs INSIDE the container claude-dev on sw-dev-01, after the tree was built:
#   ssh jhan@sw-dev-01 'podman exec -d claude-dev env TAG=r bash <copy>/mutants.sh'
# Method: the kernel of the test is compiled from the header inside the test's own source file (its model types
# exist in no other file). So one mutant needs one compile of that source file and one link. The mutated header
# lies in a folder of its own, which the compile command searches first. The build tree is not changed.
# The mutant "nomacro" changes no source line. It compiles the test without the macro TRON_ATTN_WORK_ARRAY_PROBE,
# as a registration that lost its DEFINES entry would. The test must fail then too.
# Inputs (environment): TAG (the letter of the build tree), MUTANTS (default: all), JOBS (default 4 at once).
# Output: exec/results/pr5666-review-20261130/mutants-<TAG>.txt with one line per mutant and a last line
#   "MUTANTS-OK" (the control passes and every mutant is caught) or "MUTANTS-FAILED <n>".
set -u
TAG=${TAG:?TAG=<letter of the build tree> is required}
MUTANTS=${MUTANTS:-"none s_plain q_plain both noalign nolead noentry nomacro"}
JOBS=${JOBS:-4}
HERE=$(cd "$(dirname "$0")" && pwd)
WT=/home/jhan/workspace/ai-runs/amd-fix-20261128-build/swd-$TAG
RES=/home/jhan/workspace/intel-AMX/exec/results/pr5666-review-20261130
WORK=$RES/mutants-$TAG.work
OUT=$RES/mutants-$TAG.txt
TEST=t_amx_dispatch_dtype
CASE='the dotter work arrays of the Muse Glimmer kernel keep their offset inside a memory page'
[ "$(hostname)" = claude-sw-dev-01 ] || { echo "this script runs inside the container claude-dev on sw-dev-01"; exit 1; }
mkdir -p "$WORK" || exit 1
rm -f "$OUT"
exec >"$OUT.part" 2>&1
ts() { date -u +%FT%TZ; }
echo "=== mutation check started $(ts) on $(hostname), tree $TAG ($(git -C "$WT" rev-parse --short=10 HEAD)), changed source lines in the tree: $(git -C "$WT" diff -- . ':(exclude)models.amxoff.yaml' | grep -c -E '^[+-][^+-]') ==="
cd "$WT/gen" || { echo "no build tree $WT/gen"; mv "$OUT.part" "$OUT"; exit 1; }
COMPILE=$(ninja -t commands $TEST 2>/dev/null | grep -E "$TEST\.cpp\.o -c ")
LINK=$(ninja -t commands $TEST 2>/dev/null | grep -E -- "-o $TEST ")
[ -n "$COMPILE" ] && [ -n "$LINK" ] || { echo "no compile or link command for $TEST"; mv "$OUT.part" "$OUT"; exit 1; }
OBJ=t/CMakeFiles/$TEST.dir/$TEST.cpp.o

one() {
  local name=$1 dir=$WORK/$1 t0 rc
  rm -rf "$dir"; mkdir -p "$dir/h/tron/models" || return 1
  local source_mutant=$name; [ "$name" = nomacro ] && source_mutant=none
  python3 -B "$HERE/make_mutant.py" "$source_mutant" "$WT/h/tron/models/self_attention.hpp" "$dir/h/tron/models/self_attention.hpp" \
    >"$dir/mutant.log" 2>&1 || { echo "mutant $name: NOT MADE: $(head -1 "$dir/mutant.log")" >"$dir/line"; return 1; }
  diff "$WT/h/tron/models/self_attention.hpp" "$dir/h/tron/models/self_attention.hpp" >"$dir/source.diff"
  # The mutated header goes first on the include path. Object, dependency file and binary go to the mutant folder
  # or get a name of their own, so the files of the build tree stay as they are.
  local cmd=${COMPILE/clang++-19 /clang++-19 -I$dir/h }
  cmd=${cmd//-MF $OBJ.d/-MF $dir/t.o.d}
  cmd=${cmd//-o $OBJ/-o $dir/t.o}
  cmd=${cmd#ccache }
  [ "$name" = nomacro ] && cmd=${cmd/-DTRON_ATTN_WORK_ARRAY_PROBE /}
  t0=$(date +%s)
  nice -n10 bash -c "$cmd" >"$dir/compile.log" 2>&1; rc=$?
  if [ $rc -ne 0 ]; then
    echo "mutant $name: changed lines $(grep -c '^[<>]' "$dir/source.diff"); compile FAILED in $(( $(date +%s) - t0 )) s: $(grep -m1 -E 'error' "$dir/compile.log" | cut -c1-200)" >"$dir/line"
    return 0
  fi
  local link=${LINK/$OBJ/$dir/t.o}
  link=${link/-o $TEST /-o mut-$TAG-$name-$TEST }
  bash -c "$link" >"$dir/link.log" 2>&1 || { echo "mutant $name: link FAILED: $(grep -m1 error "$dir/link.log" | cut -c1-200)" >"$dir/line"; return 0; }
  env -u SYSTEM_CONFIG "./mut-$TAG-$name-$TEST" "$CASE" >"$dir/run.log" 2>&1; rc=$?
  rm -f "./mut-$TAG-$name-$TEST"
  echo "mutant $name: changed lines $(grep -c '^[<>]' "$dir/source.diff"); compile and link ok in $(( $(date +%s) - t0 )) s; test case exit code $rc; failed checks of s_pages: $(grep -A1 -E '^t/.*FAILED' "$dir/run.log" | grep -c 's_pages_offset'), of dot_q: $(grep -A1 -E '^t/.*FAILED' "$dir/run.log" | grep -c 'dot_q_offset'), of the moved stack pointer: $(grep -A1 -E '^t/.*FAILED' "$dir/run.log" | grep -c 'stack_pointer_moved'), of the report count: $(grep -A1 -E '^t/.*FAILED' "$dir/run.log" | grep -c 'work_arrays.reports'); $(grep -E 'All tests passed|^test cases:|^assertions:' "$dir/run.log" | tr '\n' ' ' | cut -c1-200)" >"$dir/line"
}

running=0
for m in $MUTANTS; do
  one "$m" &
  running=$((running + 1))
  if [ $running -ge "$JOBS" ]; then wait -n; running=$((running - 1)); fi
done
wait
bad=0
for m in $MUTANTS; do
  line=$(cat "$WORK/$m/line" 2>/dev/null || echo "mutant $m: no result")
  echo "$line"
  case $m in
    none) grep -q 'exit code 0;' <<<"$line" || bad=$((bad + 1)) ;;
    *) grep -q -E 'compile FAILED|exit code [1-9]' <<<"$line" || bad=$((bad + 1)) ;;
  esac
done
echo "offsets that the mutants reported (first failed check of each array):"
for m in $MUTANTS; do
  [ -f "$WORK/$m/run.log" ] || continue
  echo "  $m: $(grep -A3 -E 'CHECK\( work_arrays\.(s_pages|dot_q)_offset' "$WORK/$m/run.log" | grep -E '==' | grep -v CHECK | sort | uniq -c | sort -rn | head -6 | tr -s ' ' | tr '\n' ';' | cut -c1-260)"
done
if [ $bad -eq 0 ]; then echo "MUTANTS-OK $(ts)"; else echo "MUTANTS-FAILED $bad $(ts)"; fi
mv "$OUT.part" "$OUT"

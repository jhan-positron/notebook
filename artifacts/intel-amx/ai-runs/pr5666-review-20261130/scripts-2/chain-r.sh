#!/usr/bin/env bash
# pr5666-review-20261130: one detached chain in the container claude-dev on sw-dev-01 for the head of the review
# round of tron PR 5666: move the build tree swd-r to the commit, build, run the unit tests, run the mutation check.
# Words: tron = the inference program under test. Build tree = ~/workspace/ai-runs/amd-fix-20261128-build/swd-r.
# Usage: ssh jhan@sw-dev-01 'podman exec -d claude-dev env REF=<commit> bash <copy>/chain-r.sh'
# Output: exec/results/pr5666-review-20261130/chain-r.txt, last line "CHAIN-OK" or "CHAIN-FAILED <step>".
set -u
REF=${REF:?REF=<commit> is required}
HERE=$(cd "$(dirname "$0")" && pwd)
FIX=/home/jhan/workspace/ai-runs/amd-fix-20261128-build/scripts-6
WT=/home/jhan/workspace/ai-runs/amd-fix-20261128-build/swd-r
RES=/home/jhan/workspace/intel-AMX/exec/results
OUT=$RES/pr5666-review-20261130/chain-r.txt
mkdir -p "$RES/pr5666-review-20261130" || exit 1
rm -f "$OUT"
exec >"$OUT.part" 2>&1
ts() { date -u +%FT%TZ; }
done_line() { echo "$1 $(ts)"; mv "$OUT.part" "$OUT"; exit 0; }
echo "=== chain started $(ts) on $(hostname), ref $REF ==="
SHA=$(git -C /home/jhan/workspace/tron rev-parse "$REF^{commit}") || done_line "CHAIN-FAILED ref"
git -C "$WT" checkout -q --detach "$SHA" || done_line "CHAIN-FAILED checkout"
echo "$(ts) tree at $(git -C "$WT" rev-parse --short=10 HEAD)"
env TAG=r REF="$SHA" TARGETS="runtron rinzler t_amx_dispatch_dtype t_llama_unit t_amx_numerics" bash "$FIX/build-swdev.sh"
echo "$(ts) build: $(cat "$RES/amd-fix-20261128/build/build-r.done" 2>/dev/null)"
grep -q '^ok' "$RES/amd-fix-20261128/build/build-r.done" 2>/dev/null || done_line "CHAIN-FAILED build"
env TAGS=r bash "$FIX/unit-tests.sh"
echo "$(ts) unit tests: $(tail -1 "$RES/amd-fix-20261128/build/tests-claude-sw-dev-01-r.txt" 2>/dev/null)"
grep -q '^TESTS-OK' "$RES/amd-fix-20261128/build/tests-claude-sw-dev-01-r.txt" 2>/dev/null || done_line "CHAIN-FAILED unit tests"
env TAG=r JOBS=4 bash "$HERE/mutants.sh"
echo "$(ts) mutation check: $(tail -1 "$RES/pr5666-review-20261130/mutants-r.txt" 2>/dev/null)"
grep -q '^MUTANTS-OK' "$RES/pr5666-review-20261130/mutants-r.txt" 2>/dev/null || done_line "CHAIN-FAILED mutation check"
done_line "CHAIN-OK"

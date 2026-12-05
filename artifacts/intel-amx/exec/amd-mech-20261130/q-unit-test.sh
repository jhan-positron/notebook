#!/usr/bin/env bash
# amd-mech-20261130: functional test of probe build Q on the build machine, before any run on a test machine.
# Words: tron = the inference program under test. Build Q = the probe build in which the dot-product loop of the
# attention kernel writes its scores to an array of its own (w_scores), with a layout that is set at process start
# (TRON_PROBE_W_LAYOUT) at an offset that is set at process start (TRON_PROBE_W_OFFSET). t_llama_unit = a unit test
# of tron that drives the attention kernel (apply_page_range, apply_page_tok) on a model state and compares the
# result with a reference.
# The test binary is run once per layout and offset. Expected: every real layout passes, and the layout
# "wrong-copy" (the copy to s_pages takes the tokens in reverse order) fails. The second part shows that the test
# can see a wrong layout at all.
# One test case of the binary is left out: "attn-stats FUSE leaves ...". It needs a FUSE mount, which the container
# does not have. It ends with an abort signal there, also with an unchanged kernel, and an abort would end the run
# before the later test cases (first try of this script, 2026-12-01 12:48 UTC).
# It runs INSIDE the container claude-dev on sw-dev-01, after build-swdev.sh built the target t_llama_unit:
#   ssh jhan@sw-dev-01 'podman exec claude-dev bash <this file> q'
# Output: exec/results/amd-mech-20261130/build/q-unit-test.txt. Last line: "Q-UNIT-TEST: ok" or "Q-UNIT-TEST: FAILED <n>".
set -u
TAG=${1:?the letter of the build tree}
WT=/home/jhan/workspace/ai-runs/amd-mech-20261130-build/swd-$TAG
RES=/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/build
OUT=$RES/$TAG-unit-test.txt
WORK=$RES/$TAG-unit-test.logs
[ "$(hostname)" = claude-sw-dev-01 ] || { echo "this script runs inside the container claude-dev on sw-dev-01"; exit 1; }
BIN=$WT/gen/t_llama_unit
[ -x "$BIN" ] || BIN=$WT/gen/t/t_llama_unit
[ -x "$BIN" ] || { echo "no test binary t_llama_unit under $WT/gen"; exit 1; }
mkdir -p "$WORK"
exec >"$OUT" 2>&1
echo "=== functional test of build $TAG, $(date -u +%FT%TZ), tree at $(git -C "$WT" rev-parse --short=10 HEAD), binary $BIN"
echo "sha256 of the test binary: $(sha256sum "$BIN" | cut -c1-16)"
bad=0
one() {  # one <layout> <offset of w_scores> <expected: pass or fail>
  local layout=$1 off=$2 want=$3 log=$WORK/$1-w$2-s${S_OFF:-2304}-r${ROT:-0}${EXTRA:+-$(tr -c 'A-Za-z0-9\n' '_' <<<"$EXTRA")}.log t0 rc got
  t0=$(date +%s)
  # shellcheck disable=SC2086
  ( cd "$WT/gen" && env ${EXTRA:-} TRON_PROBE_W_ROTATE=${ROT:-0} TRON_PROBE_W_LAYOUT=$layout TRON_PROBE_W_OFFSET=$off TRON_PROBE_S_OFFSET=${S_OFF:-2304} nice -n10 timeout 900 "$BIN" '~"attn-stats FUSE leaves*"' ) >"$log" 2>&1; rc=$?
  if [ $rc -eq 0 ]; then got=pass; else got=fail; fi
  local line="layout $layout, w_scores at $off, s_pages at ${S_OFF:-2304}, rotation ${ROT:-0}${EXTRA:+, $EXTRA}: exit code $rc in $(( $(date +%s) - t0 )) s, $(grep -E 'test cases|All tests passed' "$log" | tail -1 | cut -c1-120); probe lines: $(grep -c '^attn_probe:' "$log")"
  if [ "$got" = "$want" ]; then echo "OK   (expected $want) $line"; else echo "BAD  (expected $want) $line"; bad=$((bad + 1)); fi
  if [ "$got" = fail ]; then
    echo "        failed test cases: $(grep -c 'Catch2 failed' "$log")"
    grep 'Catch2 failed' "$log" | sed -E 's/^\[[^]]*\] \[error\] //' | head -8 | cut -c1-200 | sed 's/^/        /'
    grep -m3 -E 'SIGABRT|SIGSEGV|fatal error' "$log" | cut -c1-200 | sed 's/^/        /'
  fi
}
for layout in rows rows-down rows-320 token-line; do
  one "$layout" 2304 pass
done
# The edges of the offset range, for the largest layout and for the plain one.
one rows-320 0 pass
one rows-320 4032 pass
one rows 0 pass
one rows 4032 pass
one token-line 512 pass
one rows-down 512 pass
S_OFF=512 one rows 2304 pass
# The control: a wrong copy must make the test fail.
one wrong-copy 2304 fail
# Build R only: the rotated pass order (TRON_PROBE_W_ROTATE). The model of this unit test has 2 query heads per key
# head, so the rotation 1 runs head 1 before head 0, and the rotation 3 is the same order (3 modulo 2).
if grep -q 'TRON_PROBE_W_ROTATE' "$WT/h/tron/models/self_attention.hpp"; then
  for layout in rows rows-down rows-320 token-line; do ROT=1 one "$layout" 2304 pass; done
  ROT=1 one rows 512 pass
  ROT=3 one rows 2304 pass
  ROT=1 one wrong-copy 2304 fail
  echo "probe line of the rotation: $(grep -h 'pass order rotated' "$WORK/rows-w2304-s2304-r1.log" | sort | uniq -c | cut -c1-120)"
fi
# Build T only: the two switches that give a role back to s_pages.
if grep -q 'TRON_PROBE_W_IS_S' "$WT/h/tron/models/self_attention.hpp"; then
  EXTRA="TRON_PROBE_W_IS_S=1" one rows 2304 pass
  EXTRA="TRON_PROBE_W_IS_S=1" S_OFF=512 one rows 2304 pass
  EXTRA="TRON_PROBE_W_IS_S=1" S_OFF=0 one rows 2304 pass
  EXTRA="TRON_PROBE_W_IS_S=1" S_OFF=4032 one rows 2304 pass
  EXTRA="TRON_PROBE_W_IS_S=1" ROT=1 one rows 2304 pass
  EXTRA="TRON_PROBE_FILL_S=1" one rows 2304 pass
  EXTRA="TRON_PROBE_FILL_S=1" S_OFF=512 one token-line 512 pass
  EXTRA="TRON_PROBE_FILL_S=1" ROT=1 one rows-320 0 pass
  EXTRA="TRON_PROBE_FILL_S=1" one wrong-copy 2304 fail
  EXTRA="TRON_PROBE_W_IS_S=0 TRON_PROBE_FILL_S=0" one rows 2304 pass
  echo "probe line of the roles: $(grep -h 'the loop writes' "$WORK"/rows-w2304-s2304-r0-TRON_PROBE_W_IS_S_1.log | sort | uniq -c | cut -c1-120)"
  # W_IS_S with another layout than rows must stop the program at start (exit code not 0, no test case run).
  ( cd "$WT/gen" && TRON_PROBE_W_IS_S=1 TRON_PROBE_W_LAYOUT=token-line timeout 60 "$BIN" '~"attn-stats FUSE leaves*"' ) >"$WORK/w-is-s-token-line.log" 2>&1; rc=$?
  if [ $rc -ne 0 ] && grep -q 'needs the layout rows' "$WORK/w-is-s-token-line.log"; then echo "OK   W_IS_S with the layout token-line stops at start (exit code $rc)"; else echo "BAD  W_IS_S with the layout token-line did not stop at start (exit code $rc)"; bad=$((bad + 1)); fi
fi
# Build U only: the rotated head order of the softmax step (TRON_PROBE_S_ROTATE). The model of this unit test has
# 2 query heads per key head, so the rotation 1 lets the softmax step work on head 1 before head 0.
if grep -q 'TRON_PROBE_S_ROTATE' "$WT/h/tron/models/self_attention.hpp"; then
  EXTRA="TRON_PROBE_S_ROTATE=1" one rows 2304 pass
  EXTRA="TRON_PROBE_S_ROTATE=1 TRON_PROBE_W_IS_S=1" one rows 2304 pass
  EXTRA="TRON_PROBE_S_ROTATE=1 TRON_PROBE_W_IS_S=1" S_OFF=512 one rows 2304 pass
  EXTRA="TRON_PROBE_S_ROTATE=1 TRON_PROBE_W_IS_S=1" ROT=1 one rows 2304 pass
  EXTRA="TRON_PROBE_S_ROTATE=3" one token-line 512 pass
  EXTRA="TRON_PROBE_S_ROTATE=1" one wrong-copy 2304 fail
  echo "probe line of the softmax rotation: $(grep -h 'head order of the softmax step' "$WORK"/rows-w2304-s2304-r0-TRON_PROBE_S_ROTATE_1.log | sort | uniq -c | cut -c1-120)"
fi
# Build V only: the two variants of the prefetch request. A prefetch request changes no result.
if grep -q 'TRON_PROBE_V_PREFETCH' "$WT/h/tron/models/self_attention.hpp"; then
  EXTRA="TRON_PROBE_K_PREFETCH=8" one rows 2304 pass
  EXTRA="TRON_PROBE_K_PREFETCH=8 TRON_PROBE_K_PREFETCH_IN_PAGE=1 TRON_PROBE_W_IS_S=1" one rows 2304 pass
  EXTRA="TRON_PROBE_V_PREFETCH=8 TRON_PROBE_W_IS_S=1" one rows 2304 pass
  EXTRA="TRON_PROBE_V_PREFETCH=16 TRON_PROBE_K_PREFETCH=16" S_OFF=512 one rows-320 0 pass
  EXTRA="TRON_PROBE_V_PREFETCH=8" one wrong-copy 2304 fail
  echo "probe lines of the prefetch variants: $(grep -h 'K prefetch requests behind\|V prefetch for' "$WORK"/rows-w2304-s2304-r0-TRON_PROBE_V_PREFETCH_8_TRON_PROBE_W_IS_S_1.log | sort | uniq -c | tr '\n' ';' | cut -c1-200)"
fi
# Build W only: the memory fence and the second score write.
if grep -q 'TRON_PROBE_BARRIER' "$WT/h/tron/models/self_attention.hpp"; then
  EXTRA="TRON_PROBE_BARRIER=1 TRON_PROBE_W_IS_S=1" one rows 2304 pass
  EXTRA="TRON_PROBE_BARRIER=2 TRON_PROBE_W_IS_S=1" S_OFF=512 one rows 2304 pass
  EXTRA="TRON_PROBE_BARRIER=3" one rows 2304 pass
  EXTRA="TRON_PROBE_DOT_ALSO_S=1" one rows 2304 pass
  EXTRA="TRON_PROBE_DOT_ALSO_S=1" S_OFF=512 one rows 1280 pass
  EXTRA="TRON_PROBE_DOT_ALSO_S=1 TRON_PROBE_BARRIER=1" one token-line 512 pass
  EXTRA="TRON_PROBE_DOT_ALSO_S=1" one wrong-copy 2304 fail
  echo "probe lines of build W: $(grep -h 'memory fence\|second score write' "$WORK"/rows-w2304-s2304-r0-TRON_PROBE_DOT_ALSO_S_1.log | sort | uniq -c | tr '\n' ';' | cut -c1-220)"
  ( cd "$WT/gen" && TRON_PROBE_DOT_ALSO_S=1 TRON_PROBE_W_IS_S=1 timeout 60 "$BIN" '~"attn-stats FUSE leaves*"' ) >"$WORK/dot-also-s-one-array.log" 2>&1; rc=$?
  if [ $rc -ne 0 ] && grep -q 'needs two arrays' "$WORK/dot-also-s-one-array.log"; then echo "OK   DOT_ALSO_S with one array stops at start (exit code $rc)"; else echo "BAD  DOT_ALSO_S with one array did not stop at start (exit code $rc)"; bad=$((bad + 1)); fi
fi
echo "probe lines of the first run:"; grep '^attn_probe:' "$WORK/rows-w2304-s2304-r0.log" | sort | uniq -c | cut -c1-160
echo "test cases of the first run that name the attention kernel or its page loop:"
grep 'Catch2 passed' "$WORK/rows-w2304-s2304-r0.log" | grep -i -E 'attention|apply_page|softmax|page range|sliding' | sed -E 's/^\[[^]]*\] \[info\] //' | sort | uniq -c | head -30 | cut -c1-200
if [ $bad -eq 0 ]; then echo "Q-UNIT-TEST: ok"; else echo "Q-UNIT-TEST: FAILED $bad"; fi

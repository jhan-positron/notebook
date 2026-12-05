#!/bin/bash
# TEST ONLY: runs aq-readout.py on changed copies of the realistic test folder and checks the lines that each case must show.
X=/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203
S=$(dirname "$(readlink -f "$0")")     # the folder of rf.py
T=${OUT:?set OUT to a scratch folder for the case folders (about 1 GB), for example OUT=/some/scratch/cases bash cases.sh}
mkdir -p "$T"
RO=${RO:-$X/aq-readout.py}
# the pick of the test folder: the two ends of its scan (the test folder holds copies of real runs under other names)
rm -rf $T/c-pick; python3 -B $S/rf.py $T/c-pick no-aq2 no-aq2p >/dev/null
PICK=$(python3 -B $RO --l2 $T/c-pick/l2 --pick | sed -n 's/^PICK //p' | tr ' ' ',')
echo "pick of the test folder: $PICK"
fail=0
check() {   # case name, then pairs: + pattern that must occur, - pattern that must not occur
  local c=$1; shift
  local f=$T/c-$c/out.txt
  while [ $# -gt 0 ]; do
    if [ "$1" = "+" ]; then grep -q -- "$2" $f || { echo "  CASE $c FAILED: missing: $2"; fail=1; }
    else grep -q -- "$2" $f && { echo "  CASE $c FAILED: must not occur: $2"; fail=1; }; fi
    shift 2
  done
}
run() {     # case name, rf.py arguments
  local c=$1; shift
  rm -rf $T/c-$c; python3 -B $S/rf.py $T/c-$c "$@" >/dev/null || { echo "  CASE $c: the builder failed"; fail=1; return; }
  python3 -B $RO --l2 $T/c-$c/l2 --json $T/c-$c/out.json > $T/c-$c/out.txt 2> $T/c-$c/out.err
  echo "case $c: exit $?, $(wc -l < $T/c-$c/out.txt) lines, stderr $(wc -c < $T/c-$c/out.err) bytes, json $([ -s $T/c-$c/out.json ] && echo yes || echo NO)"
}
run clean pick=$PICK
check clean - "VOID" - "WARNING" - "NOT COMPLETE" - "no verdict (" - "no word of the scan" - "NO VALID" - "NO VERDICT" + "4 of 4 runs give a result" + "equal the settings N and DB" \
  + "The queue aq is complete and not noisy" + "The reference runs of the queue aq2 are complete and not noisy" + "The queue aq2: 87 of 87" \
  + "part G, cell X, the nightly layout with the score array at 512 - the same with the score array at 2304: layer time" + "part A, cell T, SA - SB: layer time"
run no-aq2 no-aq2 pick=$PICK
check no-aq2 + "part C: no run list yet" + "4 of 4 runs give a result" - "SUMMARY of the queue aq2" - "VOID" + "The queue aq: 123 of 123"
run no-aq2p no-aq2p pick=$PICK
check no-aq2p - "position run" + "SUMMARY of the queue aq2" + "part D, cell T, test build YB at the offsets of build Y - build Y: layer time"
run env-dy env-dy pick=$PICK
check env-dy + "VOID RUN T__Y__p99403: environment is not the planned one (lacks: no word; has in addition: TRON_PROBE_K_PREFETCH=8)" \
  + "part D, cell T, test build YB at the offsets of build Y - build Y: no verdict (void run T__Y__p99403)" + "part D, cell X, .*: layer time" \
  + "part E, cell T, .*: layer time" + "VOID RUNS: T__Y__p99403"
# The order of the environment words is not compared (corrected 2026-12-04 22:26 UTC: a bash wrap script passes the words on in its own order).
run env-order env-order pick=$PICK
check env-order - "VOID" + "part C, cell T, .*: layer time" + "part C, cell X, .*: layer time"
run env-twice env-twice pick=$PICK
check env-twice + "VOID RUN T__YB__p99002: environment is not the planned one (a planned word is there more than once or less often than planned)" \
  + "part C, cell T, .*: no verdict (void run T__YB__p99002)" + "part C, cell X, .*: layer time"
run ref2-missing ref2-missing pick=$PICK
check ref2-missing + "NO VERDICT of the parts C to G yet: the reference runs of the queue aq2 are not complete (2 of 3)" \
  + "part C, cell T, .*: no verdict (the reference runs of the queue aq2 are not complete)" + "part G, cell X, .*: no verdict" \
  + "part A, cell T, SA - SB: layer time" + "The queue aq2: 86 of 87" + "WORDS WITHOUT A VERDICT (the reference runs of the queue aq2 are not complete)"
run ref2-void ref2-void pick=$PICK
check ref2-void + "VOID RUN H__y__p80915: AMX is off; environment is not the planned one" + "NO VALID VERDICT of the parts C to G: void reference run H__y__p80915" \
  + "part F, cell T, .*: no verdict (void reference run H__y__p80915 of the queue aq2)" + "part B, cell T: layer time"
run pos-nosample pos-nosample pick=$PICK
check pos-nosample + "NO SAMPLE of O: no result, the run counts as not complete" + "3 of 4 runs give a result" + "not confirmed yet" - "THE PLACES DIFFER"
run pos-sha pos-sha pick=$PICK
check pos-sha + "X__y__p80922 (nightly build y, 16 users), sha256 0123456789abcdef.*VOID (no result): sha256 0123456789abcdef, planned 83fc3961befa17d9" \
  + "3 of 4 runs give a result" + "not confirmed yet"
run pos-moved pos-moved pick=$PICK
check pos-moved + "T NOT as in setting DB: T at 4032" + "THE PLACES DIFFER FROM THE SETTINGS OF THE RUN-LIST TOOL in T__Y__p80923" + "4 of 4 runs give a result"
run pos-damaged pos-damaged pick=$PICK
check pos-damaged + "X__Y__p80924 (probe build Y, 16 users): NOT READ: the sample files cannot be read" + "3 of 4 runs give a result" + "SUMMARY of the queue aq2"
run pick-other pick=T:6:9,X:11:3
check pick-other + "WARNING: the run list of part C names placement 6 (CS) and placement 9 (CF)" + "PART C IS NOT THE SLOWEST AGAINST THE FASTEST PLACEMENT OF THE SCAN in cell T and X" \
  + "(NOT the two ends of the scan)"
run bad-line bad-line pick=$PICK
check bad-line + "VOID RUN T__YB__p95002: the log line contradicts itself" + "part A, cell T, SA - SB: no verdict (void run T__YB__p95002)" + "part A, cell X, SA - SB: layer time"
run no-rate no-rate pick=$PICK
check no-rate + "RUN T__YB__p97103: marker of a complete run, but no decode rate" + "THE QUEUE aq IS NOT COMPLETE" + "part B, cell T: no word of the scan (not complete)" \
  + "part B, cell X: layer time" + "The queue aq: 122 of 123"
run aq-missing aq-missing pick=$PICK
check aq-missing + "THE QUEUE aq IS NOT COMPLETE" + "part A, cell T, SA - SB: no verdict (the reference runs of the queue aq are not complete)" \
  + "part B, cell X: no word of the scan (the reference runs of the queue aq are not complete)" + "part C, cell T, .*: layer time"
# the queue aq3: the second pass of the scan
run aq3 aq3=T pick=$PICK
check aq3 - "VOID" - "NOT COMPLETE" + "second pass of the scan (queue aq3) for the cells: T" + "The queue aq3: 51 of 51" \
  + "The reference runs of the queue aq3 are complete and not noisy" + "WORD OF THE TWO PASSES" + "  second pass, cell T: layer time of 40 placements" \
  + "  both passes, cell T: largest mean of the two differences" + "correlation of the differences of the first pass with those of the second pass over 40 placements" \
  + "The queue aq2: 87 of 87" + "part A, cell T, SA - SB: layer time"
run aq3-both aq3=T,X pick=$PICK
check aq3-both - "VOID" + "second pass of the scan (queue aq3) for the cells: T X" + "The queue aq3: 99 of 99" + "  both passes, cell X: largest mean of the two differences" \
  + "  both passes, cell T: largest mean of the two differences"
run aq3-ref-void aq3=T aq3-ref-void pick=$PICK
check aq3-ref-void + "VOID RUN H__y__p80918: AMX is off; environment is not the planned one" + "NO VALID VERDICT of the second pass: void reference run H__y__p80918" \
  + "  second pass, cell T: no word of the scan (void reference run H__y__p80918 of the queue aq3)" + "  both passes, cell T: no word (void reference run H__y__p80918 of the queue aq3)" \
  + "part B, cell T: layer time" + "part C, cell T, .*: layer time"
run aq3-missing aq3=T aq3-missing pick=$PICK
check aq3-missing + "The queue aq3: 50 of 51 runs of its run list are complete. NOT COMPLETE: T__YB__p97317" + "  second pass, cell T: no word of the scan (not complete)" \
  + "  both passes, cell T: no word (not complete)" + "part B, cell T: layer time"
run aq3-env aq3=T aq3-env pick=$PICK
check aq3-env + "VOID RUN T__YB__p97203: environment is not the planned one" + "  second pass, cell T: no word of the scan (void run T__YB__p97203)" \
  + "  both passes, cell T: no word (void run T__YB__p97203)" + "VOID RUNS: T__YB__p97203" + "part B, cell T: layer time"
[ $fail = 0 ] && echo "ALL CASES AS EXPECTED" || echo "SOME CASE FAILED"

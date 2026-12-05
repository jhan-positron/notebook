#!/usr/bin/env bash
# amd-mech-20261130: dry tests of the run scripts for andoria-b1a3. They run on the agent machine, without any test
# machine, FPGA card or tron program. Each test prints PASS or FAIL. The last line is "DRY-TESTS: all passed" or
# "DRY-TESTS: <n> failed".
# Words: lease = the file that the nightly test writes while it holds the machine. Stop time = the time after which
# nothing of ours may run (GUARD_STOP_EPOCH). Stop flag = the file that a script writes when a rule forbids the next
# run. Watchdog = watchdog-b1a3.sh, which ends a queue at the stop time. Stand-in = a small script that takes the
# place of the real run (it starts no engine, it sleeps and writes the marker of a complete run).
# What is tested:
#   T1  the syntax of every script
#   T2  the lease read on made-up lease files, against the lease read of exec/lib-guard.sh (the delphi-3bda library)
#   T3  the rules before a run with a made-up clock: stop time, lease, nightly engines, stop flag
#   T4  the watchdog ends a queue that hangs at the stop time, with its child processes. Control: without the
#       watchdog the same queue is still alive after the stop time, so the test can fail.
#   T5  a full dry queue (queue-extra.sh, l2-chain.sh, the guard part of l2-run.sh, the watchdog) with a stand-in:
#       a run that does not fit before the stop time is not started, and the queue ends with "stopped".
#   T6  the same dry queue: the lease turns busy after the first run, and the queue ends before its second run.
#   T7  the same dry queue with enough time: all runs run.
#   T8  the queue of the test program (queue-kloop.sh) with a stand-in for the binary: both runs run, a wrong sha256
#       of the binary refuses the queue, and a run whose time limit does not fit before the stop time is not started.
#   T9  the driver of run window 1 (window1.sh) with stand-in queues: the order of the queues, the gate of V1
#       (C1 and P1 run only after "differs, side A is slower"), and its end when a rule of the machine stopped a queue.
#   T10 the second driver (window1b.sh) with stand-in queues and made-up verdicts: 4 more pairs for V1, the gate with
#       8 pairs, and one more queue with 4 more pairs for every open comparison of P1.
# Usage: bash dry-tests.sh    (takes est. 2 minutes; work folder under $TMPDIR or /tmp, removed at the end)
set -u
HERE=$(dirname "$(readlink -f "$0")")
T=$(mktemp -d "${TMPDIR:-/tmp}/b1a3-dry.XXXXXX")
fails=0
pass() { echo "PASS $*"; }
fail() { echo "FAIL $*"; fails=$((fails + 1)); }
check() { local name=$1 want=$2 got=$3; if [ "$want" = "$got" ]; then pass "$name (got $got)"; else fail "$name (expected $want, got $got)"; fi; }
hostn=$(hostname)
cpus=$(taskset -cp $$ 2>/dev/null | sed 's/.*: //' | cut -d, -f1 | cut -d- -f1)

echo "=== T1 syntax"
for f in "$HERE"/*.sh; do bash -n "$f" 2>"$T/err" && pass "bash -n $(basename "$f")" || fail "bash -n $(basename "$f"): $(head -2 "$T/err")"; done
for f in "$HERE"/*.py; do python3 -B -c "import ast,sys; ast.parse(open(sys.argv[1]).read())" "$f" 2>"$T/err" && pass "python syntax $(basename "$f")" || fail "python syntax $(basename "$f"): $(tail -1 "$T/err")"; done

# A copy of the script folder with a settings file for this host. BINROOT is inside the work folder.
S=$T/scripts; mkdir -p "$S"; cp "$HERE"/*.sh "$HERE"/*.py "$S/"
cat >"$S/settings-$hostn.sh" <<EOF
HOST=$hostn
BINROOT=$T/binroot
CARDS=""
INST_TP4="0,2 1,2"; INST_TP2="0,4 1,4 2,4 3,4"; HP_PER_SLICE=11
FOREIGN_PROC_LIMIT=50; BUSY_LIMIT=0.5
L2_VER_E=dry; L2_SHA_E=dry
L2_PORT_BASE=13100; L2_AFF_TP4="$cpus $cpus"; L2_AFF_TP2="$cpus $cpus $cpus $cpus"; L2_CLIENT_CPUS="$cpus"
EOF
BINROOT=$T/binroot; GUARD_NAME=amd-mech-20261130; mkdir -p "$BINROOT/$GUARD_NAME"
R=/home/jhan/workspace/intel-AMX/exec/results/$GUARD_NAME/$hostn
export GUARD_ENGINES=inactive GUARD_LEASE_FILE=$T/lease
. "$S/guard-b1a3.sh"

echo "=== T2 lease read"
now=$(date +%s)
ref_busy() { GUARD_LEASE_FILE=$1 bash -c '. /home/jhan/workspace/intel-AMX/exec/lib-guard.sh >/dev/null 2>&1; ci_lease_busy' ; }
lease_case() {  # name, content ("-" = no file), expected (busy or free), compare with the reference (yes or no)
  rm -f "$T/lease"; [ "$2" = - ] || printf '%s' "$2" >"$T/lease"
  if guard_lease_busy; then got=busy; else got=free; fi
  check "lease $1" "$3" "$got"
  if [ "$4" = yes ]; then if ref_busy "$T/lease"; then r=busy; else r=free; fi; check "lease $1, same as lib-guard.sh" "$r" "$got"; fi
}
lease_case "file absent" - free yes
lease_case "busy, expires in 600 s" "{\"state\": \"busy\", \"owner\": \"system_ci\", \"lease_id\": \"a1\", \"updated_at_epoch\": $now, \"expires_at_epoch\": $((now + 600))}" busy yes
lease_case "busy, expired 60 s ago" "{\"state\": \"busy\", \"owner\": \"system_ci\", \"expires_at_epoch\": $((now - 60))}" free yes
lease_case "busy, expiry with a fraction" "{\"state\":\"busy\",\"expires_at_epoch\":$((now + 300)).731}" busy yes
lease_case "state idle, expiry in the future" "{\"state\": \"idle\", \"expires_at_epoch\": $((now + 600))}" free yes
lease_case "state BUSY in capitals" "{\"state\": \"BUSY\", \"expires_at_epoch\": $((now + 600))}" busy yes
lease_case "empty file (counts as busy)" "" busy no
lease_case "not JSON (counts as busy)" "nightly running" busy no
lease_case "busy, no expiry key (counts as busy)" "{\"state\": \"busy\"}" busy no
rm -f "$T/lease"

echo "=== T3 the rules before a run, with a made-up clock"
export GUARD_FLAG=$T/flag
rule() {  # name, expected return code, then the environment of the call
  local name=$1 want=$2; shift 2
  rm -f "$GUARD_FLAG"
  ( for kv in "$@"; do export "$kv"; done; guard_run_allowed 180 >"$T/out" 2>&1 ); got=$?
  check "rule: $name" "$want" "$got"
}
rule "run of 180 s, stop time 1000 s away" 0 GUARD_NOW=100000 GUARD_STOP_EPOCH=101000
rule "run of 180 s plus 120 s margin ends exactly at the stop time" 0 GUARD_NOW=100000 GUARD_STOP_EPOCH=100300
rule "run of 180 s, stop time 299 s away" 12 GUARD_NOW=100000 GUARD_STOP_EPOCH=100299
[ -s "$GUARD_FLAG" ] && pass "rule: a refused run writes the stop flag" || fail "rule: a refused run writes the stop flag"
rule "stop time in the past" 13 GUARD_NOW=100000 GUARD_STOP_EPOCH=99999
rule "stop time not set" 13 GUARD_NOW=100000 GUARD_STOP_EPOCH=
rule "stop time 24 hours away (more than one run window)" 13 GUARD_NOW=100000 GUARD_STOP_EPOCH=186400
rule "nightly engine up" 11 GUARD_NOW=100000 GUARD_STOP_EPOCH=101000 GUARD_ENGINES=active
printf '{"state": "busy", "expires_at_epoch": 100600}' >"$T/lease"
rule "lease busy" 10 GUARD_NOW=100000 GUARD_STOP_EPOCH=101000
rule "lease expired on the made-up clock" 0 GUARD_NOW=100700 GUARD_STOP_EPOCH=101000
rm -f "$T/lease"; echo "set by a test" >"$GUARD_FLAG"
( export GUARD_NOW=100000 GUARD_STOP_EPOCH=101000; guard_run_allowed 180 >/dev/null 2>&1 ); check "rule: stop flag already set" 14 $?
rm -f "$GUARD_FLAG"
unset GUARD_FLAG

echo "=== T4 the watchdog ends a queue that hangs at the stop time"
# A made-up queue: a shell that leads its own process group, with one child and one grandchild that would sleep for
# 10 minutes. Its command line names the script folder, as the command line of a real queue does.
cat >"$S/fake-queue.sh" <<'EOF'
#!/usr/bin/env bash
# dry test only: a queue that hangs
( sleep 600 & sleep 600 ) &
sleep 600
EOF
rm -f "$R"/watchdog-dry-*.log "$R"/queue-dry-*.done
hang_test() {  # $1 = yes: with the watchdog. Prints the number of processes of the made-up queue 14 s after the stop time.
  local stop=$(( $(date +%s) + 6 )) q
  setsid bash "$S/fake-queue.sh" </dev/null >/dev/null 2>&1 &
  q=$!; sleep 1
  if [ "$1" = yes ]; then ( GUARD_STOP_EPOCH=$stop GUARD_FLAG=$BINROOT/$GUARD_NAME/stop.flag setsid bash "$S/watchdog-b1a3.sh" "$S" "$q" "dry-hang" </dev/null >/dev/null 2>&1 & ); fi
  sleep 19
  pgrep -g "$q" | wc -l
  kill -KILL -- "-$q" 2>/dev/null
}
check "with the watchdog: processes of the queue left after the stop time" 0 "$(hang_test yes)"
grep -q "SWEEP-CLEAN" "$R/watchdog-dry-hang.log" 2>/dev/null && pass "the watchdog wrote SWEEP-CLEAN" || fail "the watchdog wrote SWEEP-CLEAN ($(tail -2 "$R/watchdog-dry-hang.log" 2>&1 | tr '\n' ' '))"
check "the marker of the queue" "stopped: the stop time is reached" "$(cat "$R/queue-dry-hang.done" 2>/dev/null)"
left=$(hang_test no)
[ "$left" -ge 3 ] && pass "control without the watchdog: the queue is still alive after the stop time ($left processes), so the test can fail" || fail "control without the watchdog: expected 3 or more processes, got $left"

echo "=== T5 and T6 a full dry queue with a stand-in for the run"
# The stand-in keeps the real l2-run.sh up to the end of its rule block, so the real rule code runs. Then it sleeps
# 2 s and writes the marker of a complete run. l2-prepare-arms.sh (a copy of large files) is replaced as well.
awk '{print} /^# The sizes of the huge page files before the first run/ {exit}' "$HERE/l2-run.sh" >"$S/l2-run.sh"
cat >>"$S/l2-run.sh" <<'EOF'
# ---- stand-in of the dry test: no engine, no load
sleep 2; [ -n "${DRY_AFTER_RUN:-}" ] && eval "$DRY_AFTER_RUN"
echo "RUN-OK $RUN (stand-in)" | tee -a "$rec"; : >"$RES/$RUN.ok"; exit 0
EOF
printf '#!/usr/bin/env bash\nexit 0\n' >"$S/l2-prepare-arms.sh"
cat >"$T/dry.spec" <<'EOF'
# dry test: three runs of one round each (est. 120 s per run in the rule)
7001|G|E|1|TRON_PROBE_S_OFFSET=512|X=1|dry run 1
7002|G|E|1|TRON_PROBE_S_OFFSET=2304|X=1|dry run 2
7003|G|E|1|TRON_PROBE_S_OFFSET=512|X=1|dry run 3
EOF
dry_queue() {  # name, seconds from now to the stop time, extra environment
  local name=$1 stop=$(( $(date +%s) + $2 )); shift 2
  rm -f "$R"/l2/G__E__p700?.* "$R/queue-$name.done" "$R/chain-extra-$name.done" "$R/watchdog-$name.log"
  ( for kv in "$@"; do export "$kv"; done
    GUARD_STOP_EPOCH=$stop GUARD_MARGIN_S=0 setsid bash "$S/queue-extra.sh" "$S" "$T/dry.spec" "$name" </dev/null >/dev/null 2>&1 & )
  for i in $(seq 1 60); do [ -e "$R/queue-$name.done" ] && break; sleep 1; done
  # The watchdog looks every 10 s whether the queue has ended. Then it sweeps and writes its last line.
  for i in $(seq 1 40); do grep -q "watchdog ends" "$R/watchdog-$name.log" 2>/dev/null && break; sleep 1; done
}
# T5: the stop time is 123 s away and the margin is 0. Run 1 (est. 120 s) fits. Run 2 would end after the stop time.
dry_queue dry-stop 123
check "T5 run 1 ran" yes "$([ -e "$R/l2/G__E__p7001.ok" ] && echo yes || echo no)"
check "T5 run 2 did not run" no "$([ -e "$R/l2/G__E__p7002.ok" ] && echo yes || echo no)"
case $(cat "$R/queue-dry-stop.done" 2>/dev/null) in "stopped before the end of the list:"*"does not end before the stop time"*) pass "T5 the queue ended with: $(cut -c1-110 "$R/queue-dry-stop.done")" ;; *) fail "T5 marker of the queue: $(cat "$R/queue-dry-stop.done" 2>&1)" ;; esac
grep -q "SWEEP-CLEAN" "$R/watchdog-dry-stop.log" 2>/dev/null && pass "T5 the watchdog swept after the queue" || fail "T5 the watchdog swept after the queue"
# T6: enough time for all three runs. The stand-in writes a busy lease at the end of run 1.
dry_queue dry-lease 2000 "DRY_AFTER_RUN=printf '{\"state\": \"busy\", \"expires_at_epoch\": %s}' \$(( \$(date +%s) + 900 )) >$T/lease"
check "T6 run 1 ran" yes "$([ -e "$R/l2/G__E__p7001.ok" ] && echo yes || echo no)"
check "T6 run 2 did not run" no "$([ -e "$R/l2/G__E__p7002.ok" ] && echo yes || echo no)"
case $(cat "$R/queue-dry-lease.done" 2>/dev/null) in *"lease"*) pass "T6 the queue ended with: $(cut -c1-110 "$R/queue-dry-lease.done")" ;; *) fail "T6 marker of the queue: $(cat "$R/queue-dry-lease.done" 2>&1)" ;; esac
rm -f "$T/lease"
# T7: all three runs fit, and nothing stops the queue.
dry_queue dry-full 2000
check "T7 all three runs ran" 3 "$(ls "$R"/l2/G__E__p700?.ok 2>/dev/null | wc -l)"
check "T7 marker of the queue" "done" "$(cat "$R/queue-dry-full.done" 2>/dev/null)"
for n in dry-stop dry-lease dry-full; do
  grep -q "SWEEP-CLEAN" "$R/watchdog-$n.log" 2>/dev/null && pass "the watchdog of queue $n wrote SWEEP-CLEAN" || fail "the watchdog of queue $n wrote SWEEP-CLEAN ($(tail -1 "$R/watchdog-$n.log" 2>&1 | cut -c1-200))"
done

echo "=== T8 the queue of the test program with a stand-in binary"
cat >"$T/fake-kloop" <<'EOF'
#!/usr/bin/env bash
# dry test only: stands in for attn-kloop
echo "# stand-in, options: $*"; sleep 4; echo "P 0 0 512 512 1 1.00 1.00 0.000000"
EOF
chmod +x "$T/fake-kloop"
sha256sum "$T/fake-kloop" | cut -c1-64 >"$S/kloop.sha256"
cat >"$T/kloop.spec" <<'EOF'
# dry test: two runs, 5 s limit each
dry-k1|5|-|--rows 16 --s-offsets 512
dry-k2|5|-|--rows 16 --s-offsets 2304
EOF
kloop_queue() {  # name, seconds from now to the stop time
  local name=$1 stop=$(( $(date +%s) + $2 ))
  rm -f "$R"/kloop/dry-k?.* "$R/queue-$name.done" "$R/watchdog-$name.log"
  ( KLOOP_SRC_BIN=$T/fake-kloop GUARD_STOP_EPOCH=$stop GUARD_MARGIN_S=0 setsid bash "$S/queue-kloop.sh" "$S" "$T/kloop.spec" "$name" </dev/null >/dev/null 2>&1 & )
  for i in $(seq 1 60); do [ -e "$R/queue-$name.done" ] && break; sleep 1; done
  for i in $(seq 1 40); do grep -q "watchdog ends" "$R/watchdog-$name.log" 2>/dev/null && break; sleep 1; done
}
kloop_queue dry-kloop 2000
check "T8 both runs ran" 2 "$(ls "$R"/kloop/dry-k?.ok 2>/dev/null | wc -l)"
check "T8 marker of the queue" "done" "$(cat "$R/queue-dry-kloop.done" 2>/dev/null)"
grep -q "^P 0 0 512" "$R/kloop/dry-k1.txt" 2>/dev/null && pass "T8 the output of run 1 holds its point line" || fail "T8 the output of run 1 holds its point line"
grep -q "SWEEP-CLEAN" "$R/watchdog-dry-kloop.log" 2>/dev/null && pass "T8 the watchdog swept after the queue" || fail "T8 the watchdog swept after the queue"
# The stop time is 8 s away, and the stand-in takes 4 s. Run 1 (limit 5 s) fits when it starts in the first 3 s.
# Run 2 starts after 4 s or more, so its limit ends after the stop time.
kloop_queue dry-kloop-stop 8
check "T8 stop time: run 1 ran" yes "$([ -e "$R/kloop/dry-k1.ok" ] && echo yes || echo no)"
check "T8 stop time: run 2 did not run" no "$([ -e "$R/kloop/dry-k2.ok" ] && echo yes || echo no)"
case $(cat "$R/queue-dry-kloop-stop.done" 2>/dev/null) in "stopped before the end of the list:"*) pass "T8 stop time: the queue ended with stopped" ;; *) fail "T8 stop time: marker $(cat "$R/queue-dry-kloop-stop.done" 2>&1)" ;; esac
echo "0000000000000000000000000000000000000000000000000000000000000000" >"$S/kloop.sha256"
kloop_queue dry-kloop-sha 2000
case $(cat "$R/queue-dry-kloop-sha.done" 2>/dev/null) in "the binary has sha256"*) pass "T8 a wrong sha256 refuses the queue" ;; *) fail "T8 wrong sha256: marker $(cat "$R/queue-dry-kloop-sha.done" 2>&1)" ;; esac
check "T8 wrong sha256: no run ran" 0 "$(ls "$R"/kloop/dry-k?.ok 2>/dev/null | wc -l)"
rm -rf "$R"/kloop/dry-k?.* 

echo "=== T9 the driver of run window 1 with stand-in queues"
# The stand-in takes the place of every queue script: it notes its name, waits 1 s, and writes the marker of the
# queue and the last lines of a watchdog. STANDIN_MARK_<name> sets another marker text.
mkdir -p "$T/queues"
cat >"$T/queues/standin.sh" <<EOF
#!/usr/bin/env bash
name=\${@: -1}
echo "\$name" >>"$T/order.txt"
sleep 1
printf 'SWEEP-CLEAN\nwatchdog ends\n' >"$R/watchdog-\$name.log"
var=STANDIN_MARK_\$name
echo "\${!var:-done}" >"$R/queue-\$name.done"
EOF
for q in queue-pairs.sh queue-kloop.sh queue-extra.sh; do cp "$T/queues/standin.sh" "$T/queues/$q"; done
cp "$HERE/window1.sh" "$S/window1.sh"
window() {  # verdict of V1, then more environment
  local verdict=$1; shift
  rm -f "$T/order.txt" "$R/window1.done" "$R/window1.log"
  ( for kv in "$@"; do export "$kv"; done
    WINDOW_QUEUE_DIR=$T/queues WINDOW_VERDICT="$verdict" GUARD_STOP_EPOCH=$(( $(date +%s) + 2000 )) setsid bash "$S/window1.sh" "$S" </dev/null >/dev/null 2>&1 & )
  for i in $(seq 1 90); do [ -e "$R/window1.done" ] && break; sleep 1; done
}
window "differs, side A is slower"
check "T9 gate passed: order of the queues" "v1 k1 c1 p1" "$(tr '\n' ' ' <"$T/order.txt" | sed 's/ $//')"
check "T9 gate passed: end marker" "all queues done: V1, K1, C1, P1" "$(cat "$R/window1.done" 2>/dev/null)"
window "same"
check "T9 verdict same: order of the queues" "v1 k1" "$(tr '\n' ' ' <"$T/order.txt" | sed 's/ $//')"
case $(cat "$R/window1.done" 2>/dev/null) in "V1 gate not passed"*) pass "T9 verdict same: C1 and P1 do not run" ;; *) fail "T9 verdict same: marker $(cat "$R/window1.done" 2>&1)" ;; esac
window "differs, side A is slower" "STANDIN_MARK_v1=stopped: the lease is busy"
check "T9 V1 stopped by a rule: order of the queues" "v1" "$(tr '\n' ' ' <"$T/order.txt" | sed 's/ $//')"
case $(cat "$R/window1.done" 2>/dev/null) in "stopped after V1"*) pass "T9 V1 stopped by a rule: the driver ends" ;; *) fail "T9 V1 stopped: marker $(cat "$R/window1.done" 2>&1)" ;; esac
window "differs, side A is slower" "STANDIN_MARK_k1=failed runs: 2"
check "T9 K1 with failed runs has no gate: order of the queues" "v1 k1 c1 p1" "$(tr '\n' ' ' <"$T/order.txt" | sed 's/ $//')"
( GUARD_STOP_EPOCH=$(( $(date +%s) - 5 )) WINDOW_QUEUE_DIR=$T/queues setsid bash "$S/window1.sh" "$S" </dev/null >/dev/null 2>&1 & ); sleep 3
case $(cat "$R/window1.done" 2>/dev/null) in "refused:"*) pass "T9 a stop time in the past refuses the driver" ;; *) fail "T9 stop time in the past: marker $(cat "$R/window1.done" 2>&1)" ;; esac
rm -f "$R/window1.done" "$R/window1.log" "$R"/queue-v1.done "$R"/queue-k1.done "$R"/queue-c1.done "$R"/queue-p1.done "$R"/watchdog-v1.log "$R"/watchdog-k1.log "$R"/watchdog-c1.log "$R"/watchdog-p1.log

echo "=== T10 the second driver of run window 1 (window1b.sh) with stand-in queues"
# Made-up verdicts, one letter per comparison in the order V1 with 8 pairs, 9301, 9401, 9501 (d = differs and side A
# is slower, s = same, o = open). The stand-in queues of T9 are used again.
mkdir -p "$S/specs"; cp "$HERE"/specs/*.spec "$S/specs/"
cp "$HERE/window1b.sh" "$S/window1b.sh"
window1b() {  # made-up verdicts, then more environment
  local verdicts=$1; shift
  rm -f "$T/order.txt" "$R/window1b.done" "$R/window1b.log" "$R/queue-p1b-made.spec"
  ( for kv in "$@"; do export "$kv"; done
    WINDOW_QUEUE_DIR=$T/queues WINDOW_VERDICTS="$verdicts" GUARD_STOP_EPOCH=$(( $(date +%s) + 2000 )) setsid bash "$S/window1b.sh" "$S" </dev/null >/dev/null 2>&1 & )
  for i in $(seq 1 90); do [ -e "$R/window1b.done" ] && break; sleep 1; done
}
window1b "d s o d"
check "T10 one open comparison of P1: order of the queues" "v1b c1 p1 p1b" "$(tr '\n' ' ' <"$T/order.txt" | sed 's/ $//')"
check "T10 one open comparison of P1: the made spec has the passes after the first 8" "9409" "$(cut -d'|' -f1 "$R/queue-p1b-made.spec" 2>/dev/null | tr '\n' ' ' | sed 's/ $//')"
check "T10 one open comparison of P1: the made spec keeps the two sides" "$(grep '^9401|' "$HERE/specs/p1-G.spec" | cut -d'|' -f2-5)" "$(cut -d'|' -f2-5 "$R/queue-p1b-made.spec" 2>/dev/null)"
case $(cat "$R/window1b.done" 2>/dev/null) in "all queues done: V1b, C1, P1, P1b (4 more pairs for: 9401)") pass "T10 one open comparison of P1: end marker" ;; *) fail "T10 one open comparison: marker $(cat "$R/window1b.done" 2>&1)" ;; esac
window1b "d o o o"
check "T10 three open comparisons of P1: passes of the made spec" "9309 9409 9509" "$(cut -d'|' -f1 "$R/queue-p1b-made.spec" 2>/dev/null | tr '\n' ' ' | sed 's/ $//')"
window1b "d d s d"
check "T10 no open comparison of P1: order of the queues" "v1b c1 p1" "$(tr '\n' ' ' <"$T/order.txt" | sed 's/ $//')"
check "T10 no open comparison of P1: end marker" "all queues done: V1b, C1, P1. No comparison of P1 is open" "$(cat "$R/window1b.done" 2>/dev/null)"
window1b "o d d d"
check "T10 V1 still open with 8 pairs: order of the queues" "v1b" "$(tr '\n' ' ' <"$T/order.txt" | sed 's/ $//')"
case $(cat "$R/window1b.done" 2>/dev/null) in "V1 gate not passed with 8 pairs"*) pass "T10 V1 still open with 8 pairs: C1 and P1 do not run" ;; *) fail "T10 V1 open: marker $(cat "$R/window1b.done" 2>&1)" ;; esac
window1b "s d d d"
check "T10 V1 same with 8 pairs: order of the queues" "v1b" "$(tr '\n' ' ' <"$T/order.txt" | sed 's/ $//')"
window1b "d s s s" "STANDIN_MARK_c1=stopped: the lease is busy"
check "T10 C1 stopped by a rule: order of the queues" "v1b c1" "$(tr '\n' ' ' <"$T/order.txt" | sed 's/ $//')"
case $(cat "$R/window1b.done" 2>/dev/null) in "stopped after C1"*) pass "T10 C1 stopped by a rule: the driver ends" ;; *) fail "T10 C1 stopped: marker $(cat "$R/window1b.done" 2>&1)" ;; esac
window1b "d s s s" "STANDIN_MARK_v1b=failed chains: 1"
check "T10 V1b with a failed run: order of the queues" "v1b" "$(tr '\n' ' ' <"$T/order.txt" | sed 's/ $//')"
( GUARD_STOP_EPOCH=$(( $(date +%s) - 5 )) WINDOW_QUEUE_DIR=$T/queues setsid bash "$S/window1b.sh" "$S" </dev/null >/dev/null 2>&1 & ); sleep 3
case $(cat "$R/window1b.done" 2>/dev/null) in "refused:"*) pass "T10 a stop time in the past refuses the driver" ;; *) fail "T10 stop time in the past: marker $(cat "$R/window1b.done" 2>&1)" ;; esac
rm -f "$R/window1b.done" "$R/window1b.log" "$R/queue-p1b-made.spec" "$R"/queue-v1b.done "$R"/queue-c1.done "$R"/queue-p1.done "$R"/queue-p1b.done "$R"/watchdog-v1b.log "$R"/watchdog-c1.log "$R"/watchdog-p1.log "$R"/watchdog-p1b.log

echo "=== left over"
sleep 2
# The bracket keeps the search from matching the shell that runs it.
left=$(pgrep -u "$(id -u)" -af "[${T:0:1}]${T:1}/" | grep -v "dry-tests.sh")
check "processes of the dry tests that are still alive" 0 "$(grep -c . <<<"$left")"
[ -z "$left" ] || echo "$left" | cut -c1-200
mkdir -p "$R/dry-test-files"; mv "$R"/watchdog-dry-*.log "$R"/queue-dry-*.done "$R"/queue-extra-dry-*.spec "$R"/queue-kloop-dry-*.spec "$R"/hugepages-dry-* "$R/dry-test-files/" 2>/dev/null
rm -rf "$T"
if [ $fails -eq 0 ]; then echo "DRY-TESTS: all passed"; else echo "DRY-TESTS: $fails failed"; fi
exit $((fails > 0))

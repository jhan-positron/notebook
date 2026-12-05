#!/usr/bin/env bash
# Proof run, on the agent machine. One root (window_exec.py) runs a stand-in for a queue that starts four kinds of
# children. A bystander of the same account runs outside the root. The shutdown ends the descendants of the root
# and nothing else. Usage: bash proof.sh    Last line: PROOF-PASS or PROOF-FAIL.
set -u
HERE=$(dirname "$(readlink -f "$0")")
T=$(mktemp -d); fail=0
say() { echo "$*"; }
ok() { if [ "$2" = "$3" ]; then say "PASS $1 (got $3)"; else say "FAIL $1 (expected $2, got $3)"; fail=1; fi; }
# The bystander: a process of the same account, in a session of its own, started outside the root.
setsid sleep 600 </dev/null >/dev/null 2>&1 &
BY=$!
cat >"$T/queue.sh" <<'Q'
sleep 601 &                                                                   # a plain child
python3 -c 'import signal,time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(602)' &   # ignores TERM
( setsid nohup sleep 603 >/dev/null 2>&1 & )                                  # own session, and its parent ends at once
env -i sleep 604 &                                                            # empty environment
sleep 605
Q
setsid python3 "$HERE/window_exec.py" "$T/root" bash "$T/queue.sh" </dev/null >/dev/null 2>&1 &
sleep 2
read -r ROOT _ <"$T/root"
QSID=$(ps -o sid= -p "$ROOT" | tr -d ' ')
python3 "$HERE/owned.py" "$T/root" >"$T/owned1"
say "--- descendants of the root $ROOT (pid, session, command); the session of the queue is $QSID"
cat "$T/owned1"
ok "descendants found" 6 "$(wc -l <"$T/owned1")"
ok "the child in a session of its own is a descendant" 1 "$(grep -c 'sleep 603' "$T/owned1")"
ok "that child is outside the session of the queue (a search by session misses it)" 1 "$(awk -v s="$QSID" '/sleep 603/ && $2 != s' "$T/owned1" | wc -l)"
ok "the child with the empty environment is a descendant" 1 "$(grep -c 'sleep 604' "$T/owned1")"
ok "the bystander is not a descendant" 0 "$(awk -v p="$BY" '$1 == p' "$T/owned1" | wc -l)"
# Shutdown: TERM to every descendant, 3 s, then KILL to those that are left. Each list is read afresh.
python3 "$HERE/owned.py" "$T/root" | while read -r pid _; do kill -TERM "$pid" 2>/dev/null; done
sleep 3
python3 "$HERE/owned.py" "$T/root" >"$T/owned2"
say "--- left after TERM and 3 s:"; cat "$T/owned2"
ok "the process that ignores TERM is still there" 1 "$(grep -c 'signal.SIGTERM' "$T/owned2")"
python3 "$HERE/owned.py" "$T/root" | while read -r pid _; do kill -KILL "$pid" 2>/dev/null; done
sleep 2
ok "the root ended by itself when its last child was gone" ROOT-GONE "$(python3 "$HERE/owned.py" "$T/root" | head -1)"
# The pids of the first list are tested one by one. A search by a text of the command line would also match the
# shell that runs this test.
ok "processes of the stand-in that are left" 0 "$(while read -r pid _; do kill -0 "$pid" 2>/dev/null && echo "$pid"; done <"$T/owned1" | wc -l)"
ok "the bystander is alive" yes "$(kill -0 "$BY" 2>/dev/null && echo yes || echo no)"
# A stale root file: a pid that is alive with another start time is not taken for the root.
echo "$$ 1" >"$T/root"
ok "a root file with a wrong start time is refused" ROOT-GONE "$(python3 "$HERE/owned.py" "$T/root" | head -1)"
kill "$BY" 2>/dev/null; rm -rf "$T"
[ $fail -eq 0 ] && say "PROOF-PASS" || say "PROOF-FAIL"

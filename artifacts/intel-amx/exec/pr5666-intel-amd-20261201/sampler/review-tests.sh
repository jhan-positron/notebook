#!/bin/bash
# review-tests.sh: the extra tests of the final review of spsample (2026-12-01). They are not part of run-tests.sh.
#
# Words: spsample = the tool under test. It starts a program and reads the registers of its threads by ptrace (the
# kernel interface of debuggers). toy = the test program toy.c. Reading = the registers of one thread at one sample.
# Core dump = the copy of the memory of a program that the kernel writes when a signal like SIGSEGV or SIGABRT ends
# the program. On this machine the kernel sends it to a helper program (file /proc/sys/kernel/core_pattern).
#
# Usage:  review-tests.sh [TEST ...]     no argument: all tests. Run run-tests.sh first: it builds the programs.
# Output: one line "PASS <test>: <what was observed>" or "FAIL <test>: <reason>" per check. Exit code 1 when a check
#         fails. Files of the tests: build/review-out/ (emptied at every start).
# Load:   at most 5 busy threads at a time. Duration: about 1 minute.
#
# The tests, and why each one exists:
#   core   The program ends by a signal with a core dump while samples are taken (a tron engine ends in this way:
#          its SIGSEGV handler calls abort). During the dump the kernel parks every other thread, and no stop
#          request is answered. The tool must not hang, must return 128 + signal number, and must leave no process.
#   big    More than 1,024 threads with the normal build of the tool (its lists start with room for 1,024 threads).
#   stopr  SIGSTOP and SIGCONT from outside while the tool samples with -r (the option of the engine runs).
#   share  The tool and a spinning thread of the program on the same CPU: how long is a thread held then?
#   tmo    How often a program receives SIGTERM when "timeout" ends a run, with and without --foreground.

set -u
HERE=$(dirname "$(readlink -f "$0")")
B=$HERE/build
O=$B/review-out
SP=$B/spsample
TOY=$B/toy
CHK="python3 $HERE/test-check.py"
FAILED=0
COUNT=0

pass() { echo "PASS $1: $2"; COUNT=$((COUNT + 1)); }
fail() { echo "FAIL $1: $2"; COUNT=$((COUNT + 1)); FAILED=1; }
result() { if [ "$2" = 0 ]; then pass "$1" "$3"; else fail "$1" "$3"; fi; }
now_ns() { date +%s%N; }
toy_pids() { sed -n 's/^toy pid=\([0-9]*\) .*/\1/p' "$1" | sort -u; }
state() { sed 's/.*) //' "/proc/$1/stat" 2>/dev/null | cut -c1; }
gone() { local s; s=$(state "$1"); [ -z "$s" ] || [ "$s" = Z ]; }
wait_gone() { local i; for ((i = 0; i < $2 * 20; i++)); do gone "$1" && return 0; sleep 0.05; done; return 1; }
wait_lines() { local i; for ((i = 0; i < $4 * 20; i++)); do [ "$(grep -c "$2" "$1" 2>/dev/null)" -ge "$3" ] 2>/dev/null && return 0; sleep 0.05; done; return 1; }
last_note() { grep '^spsample:' "$1" | tail -1; }
field() { sed -n "s/^result .* $2=\\([0-9]*\\).*/\\1/p" "$1" | head -1; }
left_out() { sed -n 's/^spsample:.* \([0-9]*\) left out.*/\1/p' "$1" | tail -1; }
table_ok() { [ -s "$1" ] && [ "$(awk -F'\t' 'NF != 25' "$1" | wc -l)" = 0 ]; }
readings() { grep '^spsample:.*samples' "$1" | tail -1 | sed 's/^spsample: //'; }

# core: 65 threads (4 spin, 30 sleep in epoll_wait, 30 wait on a futex, the first thread). A signal with a core dump
# goes straight to the toy, as a fault of the program would. The test measures the time from the signal until the
# toy process is gone: that is the length of the dump on this machine. Arms: the toy alone with SIGTERM (no dump)
# and with SIGSEGV, the tool without samples, the tool with samples of all threads, the tool with -r (SIGSEGV and
# SIGABRT). CORE_REPEATS=N repeats every arm N times (default 1). Every dump starts the helper program of the
# core pattern once.
test_core() {
    local id ok text
    python3 - "$SP" "$TOY" "$O" "${CORE_REPEATS:-1}" > "$O/core.result" <<'EOF'
import os, signal, subprocess, sys, time
sp, toy_path, O, reps = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
toy = [toy_path, "-t", "4", "-s", "60", "-b", "30", "-F", "30"]
sampling = ["-d", "0.2", "-i", "2", "-n", "100000", "-m"]


def run(name, pre, sig):
    """Start the toy (under the tool when pre is given). Send sig to the toy 0.6 s after its threads run. Returns
    (ms until the toy process is gone or a zombie, wait status of the started process, hung, toy process id)."""
    out, err, tsv = ("%s/%s.%s" % (O, name, e) for e in ("out", "err", "tsv"))
    cmd = ([sp] + pre + ["-o", tsv, "--"] if pre is not None else []) + toy
    with open(out, "w") as fo, open(err, "w") as fe:
        p = subprocess.Popen(cmd, stdout=fo, stderr=fe)
    pid = None
    for _ in range(500):
        text = open(out).read()
        if text.count("\nthread ") >= 4:
            pid = int(text.split("pid=")[1].split()[0])
            break
        time.sleep(0.02)
    if pid is None:
        p.kill()
        os.waitpid(p.pid, 0)
        return None
    time.sleep(0.6)
    t0 = time.monotonic()
    os.kill(pid, sig)
    gone = None
    while gone is None and time.monotonic() - t0 < 20:
        try:
            if open("/proc/%d/stat" % pid).read().rsplit(") ", 1)[1][0] == "Z":
                gone = time.monotonic()
        except (OSError, IndexError):
            gone = time.monotonic()
        time.sleep(0.0005)
    hung, status = False, None
    for _ in range(4000):                       # the started process gets 20 s to end
        got, status = os.waitpid(p.pid, os.WNOHANG)
        if got:
            break
        time.sleep(0.005)
    else:
        hung = True
        p.kill()
        _, status = os.waitpid(p.pid, 0)
    return ((gone or time.monotonic()) - t0) * 1e3, status, hung or gone is None, pid


def table_ok(path):
    lines = open(path).read().splitlines()
    return bool(lines) and all(len(l.split("\t")) == 25 for l in lines)


arms = [("core0a", "the toy alone, SIGTERM (no core dump)", None, signal.SIGTERM),
        ("core0b", "the toy alone, SIGSEGV", None, signal.SIGSEGV),
        ("core1", "SIGSEGV, tool without samples (-n 0)", ["-n", "0"], signal.SIGSEGV),
        ("core2", "SIGSEGV, tool with a sample of all threads every 2 ms", sampling, signal.SIGSEGV),
        ("core3", "SIGSEGV, tool with -r and a sample every 2 ms", ["-r"] + sampling, signal.SIGSEGV),
        ("core4", "SIGABRT, tool with -r and a sample every 2 ms", ["-r"] + sampling, signal.SIGABRT)]
for name, what, pre, sig in arms:
    times, bad, last = [], [], ""
    for rep in range(reps):
        r = run(name, pre, sig)
        if r is None:
            bad.append("the toy did not start")
            continue
        ms, status, hung, pid = r
        times.append("%.0f" % ms)
        if hung:
            bad.append("run %d did not end in 20 s" % rep)
        if pre is None:
            if not (os.WIFSIGNALED(status) and os.WTERMSIG(status) == sig):
                bad.append("run %d: wait status 0x%x" % (rep, status))
            last = "core flag of the exit status: %d" % int(os.WCOREDUMP(status))
        else:
            err = open("%s/%s.err" % (O, name)).read()
            code = os.WEXITSTATUS(status) if os.WIFEXITED(status) else -1
            if code != 128 + sig:
                bad.append("run %d: the tool returned %d, expected %d" % (rep, code, 128 + sig))
            if "the program ended with signal %d" % sig not in err:
                bad.append("run %d: no message 'the program ended with signal %d'" % (rep, sig))
            if not table_ok("%s/%s.tsv" % (O, name)):
                bad.append("run %d: the table is broken" % rep)
            if os.path.exists("/proc/%d" % pid):
                bad.append("run %d: the toy process %d is still there" % (rep, pid))
            notes = [l for l in err.splitlines() if " samples" in l]
            last = "the tool returned %d = 128 + %d; last run: %s" % (code, sig, notes[-1][len("spsample: "):].split("; per reading")[0] if notes else "no message")
    print("%s|%d|%s (65 threads, %d run%s): the toy process was gone %s ms after the signal; %s%s" % (
        name, 0 if bad else 1, what, reps, "" if reps == 1 else "s", ", ".join(times), last, ("; FAILED: " + "; ".join(bad)) if bad else ""))
EOF
    echo "INFO core: core pattern of this machine: $(cut -c1-34 /proc/sys/kernel/core_pattern)...; core size limit: $(ulimit -c)"
    while IFS='|' read -r id ok text; do
        if [ "$ok" = 1 ]; then pass "$id" "$text"; else fail "$id" "$text"; fi
    done < "$O/core.result"
    [ -s "$O/core.result" ] || fail core "the helper of the test wrote no result"
}

# big: 1,105 threads (4 spin, 1,000 sleep in epoll_wait, 100 wait on a futex, the first thread). The lists of the
# normal build start with room for 1,024 threads, so they must grow while threads are held at their first stop.
test_big() {
    local rc1 rc2 text1 text2 t0 ms1
    t0=$(now_ns)
    "$SP" -o "$O/big1.tsv" -d 1.5 -i 200 -n 8 -m -- "$TOY" -t 4 -s 4 -b 1000 -F 100 -e 17 > "$O/big1.out" 2> "$O/big1.err"; rc1=$?
    ms1=$(( ($(now_ns) - t0) / 1000000 ))
    "$SP" -r -o "$O/big2.tsv" -d 1.5 -i 200 -n 8 -m -- "$TOY" -t 4 -s 4 -b 1000 -F 100 -e 17 > "$O/big2.out" 2> "$O/big2.err"; rc2=$?
    [ $rc1 = 17 ] && [ $rc2 = 17 ] || { fail big "the tool returned $rc1 and $rc2 (expected 17 and 17): $(last_note "$O/big1.err") $(last_note "$O/big2.err")"; return; }
    text1=$($CHK counts "$O/big1.out" "$O/big1.tsv" "$TOY" 8 1105 1105 futex_eintr=0 2>&1) || { fail big "default: $text1; $(readings "$O/big1.err")"; return; }
    text2=$($CHK counts "$O/big2.out" "$O/big2.tsv" "$TOY" 8 4 5 epoll_eintr=0 futex_eintr=0 2>&1)
    result big $? "1,105 threads, normal build. Default: $text1; $(readings "$O/big1.err"); the run took $ms1 ms for a toy of 4 s; $($CHK times "$O/big1.tsv" | head -1 | sed 's/^[^:]*: //'). With -r: $text2; $($CHK times "$O/big2.tsv" | head -1 | sed 's/^[^:]*: //')"
}

# stopr: SIGSTOP and SIGCONT from outside 50 times at random moments while the tool samples with -r every 2 ms.
test_stopr() {
    local tool toy rc i
    "$SP" -r -o "$O/stopr.tsv" -d 0.1 -i 2 -n 100000 -- "$TOY" -t 2 -s 3 -b 3 -e 9 > "$O/stopr.out" 2> "$O/stopr.err" &
    tool=$!
    wait_lines "$O/stopr.out" '^thread' 2 10 || { kill -9 $tool; fail stopr "the toy did not start"; return; }
    toy=$(toy_pids "$O/stopr.out")
    for ((i = 0; i < 50; i++)); do
        kill -STOP "$toy" 2> /dev/null; sleep 0.00$((RANDOM % 9 + 1)); kill -CONT "$toy" 2> /dev/null; sleep 0.00$((RANDOM % 9 + 1))
    done
    { wait $tool; rc=$?; } 2> /dev/null
    if [ $rc = 9 ] && grep -q '^result' "$O/stopr.out" && table_ok "$O/stopr.tsv"; then
        pass stopr "50 times SIGSTOP and SIGCONT to the toy at random moments, tool with -r, a sample every 2 ms: the toy ran to its end (exit code $rc); $(readings "$O/stopr.err")"
    else
        fail stopr "the tool returned $rc (expected 9): $(last_note "$O/stopr.err")"; kill -9 "$toy" 2> /dev/null
    fi
}

# share: one spinning thread. Arm "apart": the tool on one CPU, the toy on another. Arm "same": both on one CPU, so
# the tool can run only when the thread does not. 500 samples, 5 ms apart. No check of a limit: the test measures.
test_share() {
    local cpus a b rc1 rc2 g1 g2
    cpus=($(python3 -c 'import os; print(*sorted(os.sched_getaffinity(0)))'))
    [ ${#cpus[@]} -ge 2 ] || { fail share "fewer than 2 CPUs for this shell"; return; }
    a=${cpus[-1]}; b=${cpus[-2]}
    taskset -c "$a" "$SP" -r -o "$O/share1.tsv" -d 0.2 -i 5 -n 500 -- taskset -c "$b" "$TOY" -t 1 -s 3 -e 3 > "$O/share1.out" 2> "$O/share1.err"; rc1=$?
    taskset -c "$a" "$SP" -r -o "$O/share2.tsv" -d 0.2 -i 5 -n 500 -- "$TOY" -t 1 -s 3 -e 3 > "$O/share2.out" 2> "$O/share2.err"; rc2=$?
    g1=$(grep '^gaps' "$O/share1.out" | sed 's/^gaps pid=[0-9]* threads=1 //'); g2=$(grep '^gaps' "$O/share2.out" | sed 's/^gaps pid=[0-9]* threads=1 //')
    if [ $rc1 = 3 ] && [ $rc2 = 3 ] && table_ok "$O/share1.tsv" && table_ok "$O/share2.tsv"; then
        pass share "tool on CPU $a, spinning thread on CPU $b: $($CHK times "$O/share1.tsv" | head -1 | sed 's/^[^:]*: //'); pauses that the thread saw (count/sum in us, by length): $g1. Tool and thread both on CPU $a: $($CHK times "$O/share2.tsv" | head -1 | sed 's/^[^:]*: //'); pauses: $g2"
    else
        fail share "the tool returned $rc1 and $rc2 (expected 3 and 3): $(last_note "$O/share1.err") $(last_note "$O/share2.err")"
    fi
}

# tmo: "timeout" ends a run after 1 s. The toy counts SIGTERM in a handler and runs on to its end at 2.5 s.
# Without --foreground timeout sends the signal to the tool and to the whole process group, and the tool passes its
# copy on. With --foreground only the tool receives it.
test_tmo() {
    local i rc n all1="" all2="" bad=0
    for i in 1 2 3 4 5; do
        { timeout -k 5 1 "$SP" -o "$O/tmo1.tsv" -d 0.2 -i 100 -n 5 -- "$TOY" -t 1 -s 1.6 -q 2 -e 5 > "$O/tmo1.out" 2> "$O/tmo1.err"; rc=$?; } 2> /dev/null
        n=$(field "$O/tmo1.out" sigterm_count); all1="$all1 ${n:-none}"
        [ $rc = 124 ] && [ "${n:-0}" -ge 1 ] && [ "${n:-0}" -le 3 ] || bad=$((bad + 1))
        { timeout --foreground -k 5 1 "$SP" -o "$O/tmo2.tsv" -d 0.2 -i 100 -n 5 -- "$TOY" -t 1 -s 1.6 -q 2 -e 5 > "$O/tmo2.out" 2> "$O/tmo2.err"; rc=$?; } 2> /dev/null
        n=$(field "$O/tmo2.out" sigterm_count); all2="$all2 ${n:-none}"
        [ $rc = 124 ] && [ "$n" = 1 ] || bad=$((bad + 1))
    done
    if [ $bad = 0 ]; then
        pass tmo "a toy that handles SIGTERM and runs on, ended by timeout after 1 s, 5 runs each. 'timeout -k 5 1': the handler ran$all1 times (the signal of timeout to the group and the copy of the tool can arrive as one or as two). 'timeout --foreground -k 5 1': the handler ran$all2 times. timeout returned 124 every time"
    else
        fail tmo "$bad of 10 runs gave another exit code than 124 or a wrong count; handler counts without --foreground:$all1 (expected 1 to 3 each); with it:$all2 (expected 1 each)"
    fi
}

test_t() {
    local left
    sleep 0.5
    left=$(pgrep -f "^$B/(spsample|toy)" | tr '\n' ' ')
    if [ -z "$left" ]; then pass t "no spsample process and no toy process is left"; else fail t "left processes: $left"; fi
}

[ -x "$SP" ] && [ -x "$TOY" ] || { echo "FAIL build: $SP or $TOY is missing (run run-tests.sh first)"; exit 1; }
[ -n "$HERE" ] && [ -f "$HERE/spsample.c" ] || { echo "FAIL build: the sources are not beside this script"; exit 1; }
mkdir -p "$O" || exit 1
rm -f "${O:?}"/*
for t in ${*:-core big stopr share tmo t}; do
    if declare -F "test_$t" > /dev/null; then "test_$t"; else fail "$t" "no such test"; fi
done
if [ $FAILED = 0 ]; then echo "RESULT: all $COUNT checks passed"; else echo "RESULT: at least one of $COUNT checks FAILED"; fi
exit $FAILED

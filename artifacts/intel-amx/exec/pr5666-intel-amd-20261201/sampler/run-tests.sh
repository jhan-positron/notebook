#!/bin/bash
# run-tests.sh: build spsample and the toy, run the tests, print PASS or FAIL per test.
#
# Words: spsample = the tool under test. It starts a program and reads the registers rip, rsp and fs_base of its
# threads by ptrace (the kernel interface of debuggers). toy = the test program toy.c. It prints the stack pointer
# of every thread, so a test can compare. Reading = the registers of one thread at one sample.
#
# Usage:  run-tests.sh [TEST ...]     no argument: all tests. a to i are the tests of the task, j to z were added by
#         the author of the tool, and the tests with longer names by the tester.
# Output: one line "PASS <test>: <what was observed>" or "FAIL <test>: <reason>" per check.
#         Exit code 1 when a check fails.
# Files:  programs in build/ beside this script, outputs of the tests in build/out/ (emptied at every start).
# Load:   at most 5 busy threads at a time (4 threads of the toy and the tool). Duration: about 3 minutes.

set -u
HERE=$(dirname "$(readlink -f "$0")")
B=$HERE/build
O=$B/out
SP=$B/spsample
TOY=$B/toy
CHK="python3 $HERE/test-check.py"
WORK=300000000           # loop passes per thread for the tests with fixed work (about 2 s per thread)
FAILED=0
COUNT=0

pass() { echo "PASS $1: $2"; COUNT=$((COUNT + 1)); }
fail() { echo "FAIL $1: $2"; COUNT=$((COUNT + 1)); FAILED=1; }
result() { if [ "$2" = 0 ]; then pass "$1" "$3"; else fail "$1" "$3"; fi; }      # test, exit code of the check, text
now_ns() { date +%s%N; }
toy_pids() { sed -n 's/^toy pid=\([0-9]*\) .*/\1/p' "$1" | sort -u; }
state() { sed 's/.*) //' "/proc/$1/stat" 2>/dev/null | cut -c1; }               # state letter of a process or thread

# A process is gone when /proc has no entry for it, or when it is a zombie (it has ended, and its parent has
# not collected the exit status yet).
gone() { local s; s=$(state "$1"); [ -z "$s" ] || [ "$s" = Z ]; }
wait_gone() {            # process id, seconds
    local i
    for ((i = 0; i < $2 * 20; i++)); do gone "$1" && return 0; sleep 0.05; done
    return 1
}
wait_lines() {           # file, pattern, number of lines, seconds
    local i
    for ((i = 0; i < $4 * 20; i++)); do
        [ "$(grep -c "$2" "$1" 2>/dev/null)" -ge "$3" ] 2>/dev/null && return 0
        sleep 0.05
    done
    return 1
}
last_note() { grep '^spsample:' "$1" | tail -1; }
field() { sed -n "s/^result .* $2=\\([0-9]*\\).*/\\1/p" "$1" | head -1; }       # file, key: a value of the toy's result line
left_out() { sed -n 's/^spsample:.* \([0-9]*\) left out.*/\1/p' "$1" | tail -1; }  # readings that the tool left out
table_ok() { [ -s "$1" ] && [ "$(awk -F'\t' 'NF != 25' "$1" | wc -l)" = 0 ]; }     # every line has the 25 columns
readings() { grep '^spsample:.*samples' "$1" | tail -1 | sed 's/^spsample: //'; }
median3() { printf '%s\n' "$@" | sort -n | sed -n 2p; }

build() {                # name, compiler command
    local name=$1 log=$O/build-$1.log
    shift
    if ! "$@" > "$log" 2>&1 || [ -s "$log" ]; then
        echo "FAIL build: $name does not compile without a warning: $(head -3 "$log")"
        exit 1
    fi
}

# a: 4 threads, 6 s. Every sampled rsp and fs_base equals the value that the toy printed, in every sample.
test_a() {
    "$SP" -o "$O/a.tsv" -d 1 -i 100 -n 40 -m -- "$TOY" -t 4 -s 6 > "$O/a.out" 2> "$O/a.err"
    local rc=$? text
    [ $rc = 0 ] || { fail a "the tool returned $rc: $(last_note "$O/a.err")"; return; }
    text=$($CHK match "$O/a.out" "$O/a.tsv" "$O/a.maps.0" "$TOY" 40 "$O/a.json" 2>&1)
    result a $? "$text"
}

# b: the same with 512 more spare bytes in the thread-local storage block of glibc. The frames move by 512 bytes.
test_b() {
    [ -s "$O/a.json" ] || test_a
    GLIBC_TUNABLES=glibc.rtld.optional_static_tls=1024 "$SP" -o "$O/b.tsv" -d 1 -i 100 -n 40 -m -- "$TOY" -t 4 -s 6 \
        > "$O/b.out" 2> "$O/b.err"
    local rc=$? text
    [ $rc = 0 ] || { fail b "the tool returned $rc: $(last_note "$O/b.err")"; return; }
    text=$($CHK match "$O/b.out" "$O/b.tsv" "$O/b.maps.0" "$TOY" 40 "$O/b.json" 2>&1) || { fail b "$text"; return; }
    text=$($CHK shift "$O/a.json" "$O/b.json" 512 2>&1)
    result b $? "$text"
}

# c: half of the threads start 2.5 s late. They are in the later samples only.
test_c() {
    "$SP" -o "$O/c.tsv" -d 0.5 -i 100 -n 40 -- "$TOY" -t 4 -s 5 -l 2.5 > "$O/c.out" 2> "$O/c.err"
    local rc=$? text
    [ $rc = 0 ] || { fail c "the tool returned $rc: $(last_note "$O/c.err")"; return; }
    text=$($CHK late "$O/c.out" "$O/c.tsv" "$TOY" 2.5 2>&1)
    result c $? "$text"
}

# d: the exit code of the program comes through: exit code 3, death by a signal, and a program that does not exist.
test_d() {
    local rc1 rc2 rc3
    "$SP" -o "$O/d.tsv" -d 0.3 -i 100 -n 5 -- "$TOY" -t 2 -s 1 -e 3 > "$O/d.out" 2> "$O/d.err"; rc1=$?
    "$SP" -o "$O/d2.tsv" -n 0 -- sh -c 'kill -USR1 $$' > /dev/null 2> "$O/d2.err"; rc2=$?
    "$SP" -o "$O/d3.tsv" -n 0 -- "$B/no-such-program" > /dev/null 2> "$O/d3.err"; rc3=$?
    if [ $rc1 = 3 ] && [ $rc2 = 138 ] && [ $rc3 = 127 ]; then
        pass d "toy with exit code 3: the tool returned $rc1; program ended by SIGUSR1 (signal 10): $rc2 = 128 + 10; program file missing: $rc3"
    else
        fail d "the tool returned $rc1 (expected 3), $rc2 (expected 138) and $rc3 (expected 127)"
    fi
}

# e: SIGTERM to the tool ends the toy. The tool returns 143 = 128 + 15, and the toy process is gone.
test_e() {
    "$SP" -o "$O/e.tsv" -d 0.5 -i 100 -n 1000 -- "$TOY" -t 2 -s 60 > "$O/e.out" 2> "$O/e.err" &
    local tool=$! t0 rc toy ms
    t0=$(now_ns)
    wait_lines "$O/e.out" '^thread' 2 10 || { kill -9 $tool; fail e "the toy did not start"; return; }
    toy=$(toy_pids "$O/e.out")
    sleep 1
    kill -TERM $tool
    { wait $tool; rc=$?; } 2> /dev/null
    ms=$(( ($(now_ns) - t0) / 1000000 ))
    if [ $rc = 143 ] && wait_gone "$toy" 2; then
        pass e "SIGTERM to the tool after 1 s of a 60 s toy: the tool returned $rc after $ms ms, and the toy process $toy is gone; $(grep -c . "$O/e.tsv") lines were written before"
    else
        fail e "the tool returned $rc (expected 143); state of the toy process $toy: '$(state "$toy")'"
        kill -9 "$toy" 2> /dev/null
    fi
}

# f: 1,000 signals per second go through the tool (each one stops the thread that receives it).
test_f() {
    local t0 t1 rc text
    "$TOY" -t 2 -s 3 -a > "$O/f0.out" 2> "$O/f0.err"
    t0=$(now_ns)
    "$SP" -o "$O/f.tsv" -d 0.5 -i 100 -n 20 -- "$TOY" -t 2 -s 3 -a > "$O/f.out" 2> "$O/f.err"; rc=$?
    t1=$(now_ns)
    [ $rc = 0 ] || { fail f "the tool returned $rc: $(last_note "$O/f.err")"; return; }
    text=$($CHK timer "$O/f0.out" "$O/f.out" 3 "$(awk "BEGIN{printf \"%.3f\", ($t1 - $t0) / 1e9}")" 2>&1)
    result f $? "$text"
}

# g: the toy forks, and the tool follows forks (-f). Both processes are sampled, and no process is left.
test_g() {
    "$SP" -f -o "$O/g.tsv" -d 0.5 -i 100 -n 20 -m -- "$TOY" -t 2 -s 3 -f > "$O/g.out" 2> "$O/g.err"
    local rc=$? text p left=""
    [ $rc = 0 ] || { fail g "the tool returned $rc: $(last_note "$O/g.err")"; return; }
    text=$($CHK fork "$O/g.out" "$O/g.tsv" "$O/g.maps.0" "$TOY" 20 2>&1) || { fail g "$text"; return; }
    for p in $(toy_pids "$O/g.out"); do wait_gone "$p" 2 || left="$left $p"; done
    if [ -z "$left" ]; then pass g "$text; both processes are gone after the tool returned"; else fail g "left processes:$left"; fi
}

# h: kill -9 of the tool. The kernel kills the toy (PTRACE_O_EXITKILL).
test_h() {
    "$SP" -o "$O/h.tsv" -d 0.5 -i 100 -n 1000 -- "$TOY" -t 2 -s 60 > "$O/h.out" 2> "$O/h.err" &
    local tool=$! rc toy
    wait_lines "$O/h.out" '^thread' 2 10 || { kill -9 $tool; fail h "the toy did not start"; return; }
    toy=$(toy_pids "$O/h.out")
    sleep 1
    kill -9 $tool
    { wait $tool; rc=$?; } 2> /dev/null
    if [ $rc = 137 ] && wait_gone "$toy" 2; then
        pass h "kill -9 of the tool (it ended with 137 = 128 + 9): the toy process $toy of a 60 s run is gone within 2 s"
    else
        fail h "the tool ended with $rc; state of the toy process $toy: '$(state "$toy")'"
        kill -9 "$toy" 2> /dev/null
    fi
}

# i: the cost. The same fixed work with and without the tool, 5 runs each in turn. A traced run takes a sample
# every 5 ms (40 times the default rate of one per 200 ms), so that the cost shows above the noise of the machine.
test_i() {
    local n t0 t1 text
    : > "$O/i.times"
    for n in 1 2 3 4 5; do
        t0=$(now_ns); "$TOY" -t 4 -w $WORK > "$O/i.plain.$n.out" 2> /dev/null; t1=$(now_ns)
        echo "plain $((t1 - t0)) $(sed -n 's/.* work_ns=\([0-9]*\).*/\1/p' "$O/i.plain.$n.out")" >> "$O/i.times"
        t0=$(now_ns); "$SP" -o "$O/i.$n.tsv" -d 0.1 -i 5 -n 350 -- "$TOY" -t 4 -w $WORK > "$O/i.traced.$n.out" 2> "$O/i.traced.$n.err"; t1=$(now_ns)
        echo "traced $((t1 - t0)) $(sed -n 's/.* work_ns=\([0-9]*\).*/\1/p' "$O/i.traced.$n.out")" >> "$O/i.times"
    done
    text=$($CHK overhead "$O/i.times" "$O/i" "$TOY" 2>&1)
    result i $? "$text"
}

# j: threads that end during a sample. One thread of the toy starts and joins short threads all the time.
test_j() {
    "$SP" -o "$O/j.tsv" -d 0.2 -i 5 -n 400 -- "$TOY" -t 2 -s 2.5 -c -e 5 > "$O/j.out" 2> "$O/j.err"
    local rc=$? text
    [ $rc = 5 ] || { fail j "the tool returned $rc (expected 5): $(last_note "$O/j.err")"; return; }
    text=$($CHK workers "$O/j.out" "$O/j.tsv" "$TOY" 400 churn_threads 1000 2>&1)
    result j $? "$text; exit code 5 came through"
}

# k: the first thread of the process ends at once. The kernel reports its exit only at the end of the process,
# and a stop request to it is never answered. The tool must not wait for it.
test_k() {
    local t0 t1 rc text
    t0=$(now_ns)
    "$SP" -o "$O/k.tsv" -d 0.3 -i 50 -n 40 -- "$TOY" -t 2 -s 2.5 -z -e 4 > "$O/k.out" 2> "$O/k.err"; rc=$?
    t1=$(( ($(now_ns) - t0) / 1000000 ))
    [ $rc = 4 ] || { fail k "the tool returned $rc (expected 4): $(last_note "$O/k.err")"; return; }
    [ $t1 -lt 4000 ] || { fail k "the run took $t1 ms for a toy of 2.5 s"; return; }
    text=$($CHK workers "$O/k.out" "$O/k.tsv" "$TOY" 40 2>&1)
    result k $? "$text; exit code 4 came through after $t1 ms"
}

# l: a thread that is not the first one replaces the process with a new program (exec).
test_l() {
    "$SP" -o "$O/l.tsv" -d 0.3 -i 50 -n 50 -- "$TOY" -t 2 -s 2 -x -e 6 > "$O/l.out" 2> "$O/l.err"
    local rc=$? text
    [ $rc = 6 ] || { fail l "the tool returned $rc (expected 6): $(last_note "$O/l.err")"; return; }
    text=$($CHK exec "$O/l.out" "$O/l.tsv" "$TOY" 2>&1)
    result l $? "$text; exit code 6 came through"
}

# m: job control. SIGSTOP stops the toy as it does without the tool, the samples go on, and SIGCONT resumes it.
test_m() {
    "$SP" -o "$O/m.tsv" -d 0.3 -i 50 -n 60 -- "$TOY" -t 2 -w $WORK -e 7 > "$O/m.out" 2> "$O/m.err" &
    local tool=$! toy c1 c2 c3 states rc text t
    wait_lines "$O/m.out" '^thread' 2 10 || { kill -9 $tool; fail m "the toy did not start"; return; }
    toy=$(toy_pids "$O/m.out")
    cpu() { awk '{print $14 + $15}' "/proc/$toy/stat"; }       # CPU time of the process in clock ticks
    sleep 0.3
    kill -STOP "$toy"
    sleep 0.3
    c1=$(cpu)
    states=$(for t in /proc/"$toy"/task/*; do state "$toy/task/${t##*/}"; done | sort | uniq -c | tr -s ' \n' ' ')
    sleep 1
    c2=$(cpu)
    kill -CONT "$toy"
    sleep 0.3
    c3=$(cpu)
    { wait $tool; rc=$?; } 2> /dev/null
    [ $rc = 7 ] || { fail m "the tool returned $rc (expected 7): $(last_note "$O/m.err")"; return; }
    [ $((c2 - c1)) -le 2 ] || { fail m "the stopped toy used $((c2 - c1)) clock ticks of CPU time in 1 s"; return; }
    [ $((c3 - c2)) -ge 20 ] || { fail m "after SIGCONT the toy used only $((c3 - c2)) clock ticks in 0.3 s"; return; }
    text=$($CHK workers "$O/m.out" "$O/m.tsv" "$TOY" 40 2>&1)
    result m $? "stopped for 1.3 s: CPU time of the toy $c1 -> $c2 clock ticks in 1 s (thread states:$states), then $((c3 - c2)) ticks in 0.3 s after SIGCONT; $text; exit code 7 came through"
}

# n: sleeping threads. By default a sample interrupts their system call. With -r they are left alone.
test_n() {
    local rc1 rc2 text
    "$SP" -o "$O/n1.tsv" -d 0.5 -i 100 -n 20 -- "$TOY" -t 2 -s 3 -b 6 > "$O/n1.out" 2> "$O/n1.err"; rc1=$?
    "$SP" -r -o "$O/n2.tsv" -d 0.5 -i 100 -n 20 -- "$TOY" -t 2 -s 3 -b 6 > "$O/n2.out" 2> "$O/n2.err"; rc2=$?
    [ $rc1 = 0 ] && [ $rc2 = 0 ] || { fail n "the tool returned $rc1 and $rc2"; return; }
    text=$($CHK sleepers "$O/n1.out" "$O/n1.tsv" "$O/n2.out" "$O/n2.tsv" "$TOY" 20 6 2>&1)
    result n $? "$text"
}

# o: SIGINT reaches the toy once, from a terminal (Ctrl-C) and from kill.
test_o() {
    local text
    text=$($CHK sigint "$SP" "$TOY" "$O" 2>&1)
    result o $? "$text"
}

# p: the tool cannot attach, because another tracer holds the new process. The program must not start.
test_p() {
    command -v strace > /dev/null || { fail p "not run: strace is not installed"; return; }
    strace -f -o /dev/null "$SP" -o "$O/p.tsv" -n 0 -- "$TOY" -t 1 -s 1 > "$O/p.out" 2> "$O/p.err"
    local rc=$?
    if [ $rc = 125 ] && grep -q "cannot trace the new process" "$O/p.err" && [ ! -s "$O/p.out" ]; then
        pass p "under strace -f the attach fails: the tool returned $rc, the toy wrote nothing, and the tool said: $(last_note "$O/p.err")"
    else
        fail p "the tool returned $rc (expected 125); toy output: $(head -1 "$O/p.out"); $(last_note "$O/p.err")"
    fi
}

# q: calls of the tool fail in the middle of a run (made by test-fault.so). The rule: the program is killed only
# when a thread would stay stopped otherwise. (1) The third register read fails: the tool stops sampling, the toy
# runs to its end, and the tool returns 125. (2) The second stop request fails: that thread is left out of that
# sample, nothing else changes. (3) A resume call fails, so a thread cannot run again: the tool kills the toy.
test_q() {
    local t0 rc toy ms text
    LD_PRELOAD="$B/test-fault.so" SPSAMPLE_TEST_FAIL_GETREGS=3 "$SP" -o "$O/q.tsv" -d 0.3 -i 100 -n 20 -- "$TOY" -t 2 -s 1.5 -e 3 \
        > "$O/q.out" 2> "$O/q.err"
    rc=$?
    if [ $rc = 125 ] && grep -q "cannot read the registers.*no more samples are taken, and the program runs on" "$O/q.err" \
        && grep -q "the program ended with exit code 3" "$O/q.err" && grep -q '^result' "$O/q.out" && table_ok "$O/q.tsv" && [ "$(grep -c . "$O/q.tsv")" = 3 ]; then
        pass q "the third register read fails: the toy ran to its end (exit code 3), the table holds the 2 readings taken before, the tool returned $rc and said: $(grep -h 'cannot read\|not complete' "$O/q.err" | sed 's/^spsample: //' | tr '\n' ';')"
    else
        fail q "the tool returned $rc (expected 125 after the end of the toy); lines in the table: $(grep -c . "$O/q.tsv") (expected 3); $(tail -3 "$O/q.err" | tr '\n' ' ')"
    fi
    LD_PRELOAD="$B/test-fault.so" SPSAMPLE_TEST_FAIL_INTERRUPT=2 "$SP" -o "$O/q2.tsv" -d 0.3 -i 100 -n 10 -- "$TOY" -t 2 -s 1.5 -e 3 \
        > "$O/q2.out" 2> "$O/q2.err"
    rc=$?
    if [ $rc = 3 ] && table_ok "$O/q2.tsv" && [ "$(grep -c . "$O/q2.tsv")" = 30 ]; then
        pass q2 "the second stop request fails with EIO (the error that the kernel gives for a thread that it removes in that moment): the thread is left out of that sample only; the table holds 29 readings of 10 samples x 3 threads, and the exit code $rc of the toy came through"
    else
        fail q2 "the tool returned $rc (expected 3); lines in the table: $(grep -c . "$O/q2.tsv") (expected 30); $(tail -2 "$O/q2.err" | tr '\n' ' ')"
    fi
    t0=$(now_ns)
    LD_PRELOAD="$B/test-fault.so" SPSAMPLE_TEST_FAIL_CONT=6 "$SP" -o "$O/q3.tsv" -d 0.3 -i 100 -n 20 -- "$TOY" -t 2 -s 60 \
        > "$O/q3.out" 2> "$O/q3.err"
    rc=$?
    ms=$(( ($(now_ns) - t0) / 1000000 ))
    toy=$(toy_pids "$O/q3.out")
    if [ $rc = 125 ] && grep -q "cannot resume thread.*the traced processes are killed" "$O/q3.err" && [ -n "$toy" ] && wait_gone "$toy" 2; then
        pass q3 "a resume call fails, so a thread would stay stopped: the tool returned $rc after $ms ms, the toy process $toy of a 60 s run is gone, and the tool said: $(last_note "$O/q3.err")"
    else
        fail q3 "the tool returned $rc after $ms ms (expected 125); state of the toy process $toy: '$(state "$toy")'; $(last_note "$O/q3.err")"
        kill -9 "$toy" 2> /dev/null
    fi
}

# r: the output file cannot grow (file size limit of 1,024 bytes). The write fails, and the toy still runs to its end.
test_r() {
    ( ulimit -f 1; "$SP" -o "$O/r.tsv" -d 0.2 -i 50 -n 20 -- "$TOY" -t 2 -s 2 -e 3 > /dev/null 2> "$O/r.err" )
    local rc=$?
    if [ $rc = 125 ] && grep -q "write to .* failed" "$O/r.err" && grep -q "the program ended with exit code 3" "$O/r.err"; then
        pass r "output limited to 1,024 bytes: the toy ran to its end (exit code 3), the tool returned $rc and said: $(grep -h 'failed\|not complete' "$O/r.err" | sed 's/^spsample: //' | tr '\n' ';')"
    else
        fail r "the tool returned $rc (expected 125): $(cat "$O/r.err")"
    fi
    "$SP" -o /dev/full -n 0 -- "$TOY" -t 1 -s 1 > "$O/r2.out" 2> "$O/r2.err"
    rc=$?
    if [ $rc = 125 ] && [ ! -s "$O/r2.out" ]; then
        pass r2 "output file that cannot be written at the start: the tool returned $rc and did not start the toy: $(cat "$O/r2.err")"
    else
        fail r2 "the tool returned $rc (expected 125); toy output: $(head -1 "$O/r2.out")"
    fi
}

# s: 80 threads as in an engine: 4 run, 76 sleep in a system call (more than 6 busy threads are not allowed here).
test_s() {
    "$SP" -o "$O/s.tsv" -d 0.5 -i 100 -n 20 -m -- "$TOY" -t 4 -s 3 -b 76 > "$O/s.out" 2> "$O/s.err"
    local rc=$? text
    [ $rc = 0 ] || { fail s "the tool returned $rc: $(last_note "$O/s.err")"; return; }
    text=$($CHK workers "$O/s.out" "$O/s.tsv" "$TOY" 20 2>&1)
    result s $? "$text; $(readings "$O/s.err")"
}

# u: system calls run at full speed between the samples (the tool never asks for a stop at system calls).
test_u() {
    local n t0 t1 t2 plain=() traced=() p q
    for n in 1 2 3; do
        t0=$(now_ns); dd if=/dev/zero of=/dev/null bs=1 count=2000000 2> /dev/null
        t1=$(now_ns); "$SP" -o "$O/u.tsv" -n 0 -- dd if=/dev/zero of=/dev/null bs=1 count=2000000 2> /dev/null
        t2=$(now_ns)
        plain+=($(( (t1 - t0) / 1000000 ))); traced+=($(( (t2 - t1) / 1000000 )))
    done
    p=$(median3 "${plain[@]}"); q=$(median3 "${traced[@]}")
    if [ "$q" -le $(( p * 12 / 10 + 20 )) ]; then
        pass u "dd with 4 million system calls (2 million reads and 2 million writes of 1 byte): median of 3 runs $p ms without the tool and $q ms with it"
    else
        fail u "dd with 4 million system calls: median of 3 runs $p ms without the tool and $q ms with it"
    fi
}

# v: with -f a shell script with child processes, a pipeline and a background job gives the same output and exit code.
test_v() {
    local script rc0 rc pids
    script='for i in 1 2 3; do /bin/true; done; seq 1 20000 | sort -rn | tail -1; (sleep 0.3; exit 3) & wait $!; echo "bg=$?"; exit 6'
    sh -c "$script" > "$O/v0.out" 2> /dev/null; rc0=$?
    "$SP" -f -o "$O/v.tsv" -d 0.05 -i 10 -n 50 -- sh -c "$script" > "$O/v.out" 2> "$O/v.err"; rc=$?
    pids=$(awk -F'\t' 'NR > 1 {print $3}' "$O/v.tsv" | sort -u | wc -l)
    if [ $rc = 6 ] && [ $rc0 = 6 ] && cmp -s "$O/v0.out" "$O/v.out" && [ "$pids" -ge 2 ]; then
        pass v "a shell script (3 commands, a pipeline of 3 programs, a background job): the same output with and without the tool ($(tr '\n' ' ' < "$O/v.out")), exit code $rc; $pids processes were read; $(readings "$O/v.err")"
    else
        fail v "exit code $rc with the tool and $rc0 without (expected 6); output with the tool: $(tr '\n' ' ' < "$O/v.out"); processes read: $pids"
    fi
}

# w: with -f: the program ends and leaves a child process behind. The tool kills it, says so, and returns the exit code.
test_w() {
    local t0 rc ms p
    t0=$(now_ns)
    "$SP" -f -o "$O/w.tsv" -n 0 -- sh -c 'sleep 30 & echo $!; exit 5' > "$O/w.out" 2> "$O/w.err"; rc=$?
    ms=$(( ($(now_ns) - t0) / 1000000 ))
    p=$(cat "$O/w.out")
    if [ $rc = 5 ] && [ $ms -lt 3000 ] && grep -q "they are killed" "$O/w.err" && wait_gone "$p" 2; then
        pass w "the program left a child behind (sleep 30, process $p): the tool returned $rc after $ms ms, the child is gone, and the tool said: $(grep 'they are killed' "$O/w.err")"
    else
        fail w "the tool returned $rc after $ms ms (expected 5); state of the child $p: '$(state "$p")'"
        kill -9 "$p" 2> /dev/null
    fi
}

# x: kill -9 of the program while samples run. The tool returns 137 = 128 + 9 and does not wait for anything.
test_x() {
    "$SP" -o "$O/x.tsv" -d 0.1 -i 2 -n 20000 -- "$TOY" -t 2 -s 60 -b 10 > "$O/x.out" 2> "$O/x.err" &
    local tool=$! toy rc t0 ms
    wait_lines "$O/x.out" '^thread' 2 10 || { kill -9 $tool; fail x "the toy did not start"; return; }
    toy=$(toy_pids "$O/x.out")
    sleep 0.7
    t0=$(now_ns)
    kill -9 "$toy"
    { wait $tool; rc=$?; } 2> /dev/null
    ms=$(( ($(now_ns) - t0) / 1000000 ))
    if [ $rc = 137 ] && [ $ms -lt 2000 ] && grep -q "the program ended with signal 9" "$O/x.err"; then
        pass x "kill -9 of the toy while a sample is taken every 2 ms: the tool returned $rc within $ms ms; $(readings "$O/x.err")"
    else
        fail x "the tool returned $rc after $ms ms (expected 137): $(last_note "$O/x.err")"
    fi
}

# y: the output is on disk right after the last sample, while the program still runs. A child process of the tool
# writes it, so a slow file system cannot delay the handling of the events.
test_y() {
    "$SP" -o "$O/y.tsv" -d 0.3 -i 100 -n 5 -m -- "$TOY" -t 2 -s 4 > "$O/y.out" 2> "$O/y.err" &
    local tool=$! lines nmaps toy alive=no rc
    sleep 1.5            # the last sample is taken 0.7 s after the start, and the toy runs for 4 s
    lines=$(grep -c . "$O/y.tsv")
    nmaps=$(ls "$O"/y.maps.* 2> /dev/null | wc -l)
    toy=$(toy_pids "$O/y.out")
    gone "$toy" || alive=yes
    { wait $tool; rc=$?; } 2> /dev/null
    if [ "$lines" = 16 ] && [ "$nmaps" = 2 ] && [ $alive = yes ] && [ $rc = 0 ] && [ "$(grep -c . "$O/y.tsv")" = 16 ]; then
        pass y "1.5 s after the start, with the toy still running: the table holds $lines lines (header and 5 samples x 3 threads) and $nmaps maps files exist; at the end the table is unchanged and the tool returned $rc"
    else
        fail y "after 1.5 s: $lines lines (expected 16), $nmaps maps files (expected 2), toy running: $alive; the tool returned $rc; lines at the end: $(grep -c . "$O/y.tsv")"
    fi
}

# z: without -f a forked process is not traced (so a set-user-ID helper of the program keeps its privilege).
# /proc/<pid>/status names the tracer of a process in the line TracerPid (0 = none).
test_z() {
    local arm tool pids p tr text="" ok=1
    for arm in default -f; do
        "$SP" $([ $arm = -f ] && echo -f) -o "$O/z$arm.tsv" -d 0.3 -i 100 -n 10 -- "$TOY" -t 1 -s 2.5 -f > "$O/z$arm.out" 2> "$O/z$arm.err" &
        tool=$!
        wait_lines "$O/z$arm.out" '^thread' 2 10 || { kill -9 $tool; fail z "the toy did not start ($arm)"; return; }
        pids=($(sed -n 's/^toy pid=\([0-9]*\) .*/\1/p' "$O/z$arm.out"))      # the first process, then its child
        tr=""
        for p in "${pids[@]}"; do tr="$tr $(awk '/^TracerPid:/ {print $2}' "/proc/$p/status")"; done
        { wait $tool; } 2> /dev/null
        set -- $tr
        if [ $arm = default ]; then
            [ "$1" = "$tool" ] && [ "$2" = 0 ] || ok=0
            [ "$(awk -F'\t' 'NR > 1 {print $3}' "$O/z$arm.tsv" | sort -u | tr '\n' ' ')" = "${pids[0]} " ] || ok=0
            text="default: the first process is traced by the tool, its child has TracerPid $2 and is not in the table"
        else
            [ "$1" = "$tool" ] && [ "$2" = "$tool" ] || ok=0
            [ "$(awk -F'\t' 'NR > 1 {print $3}' "$O/z$arm.tsv" | sort -u | wc -l)" = 2 ] || ok=0
            text="$text; with -f: both are traced by the tool, and both are in the table"
        fi
    done
    if [ $ok = 1 ]; then pass z "$text"; else fail z "tracer of the processes: $tr ($arm); $text"; fi
}


# s64: 65 threads as in an engine: 4 spin, 30 sleep in nanosleep, 30 wait on a futex (the kernel object under a
# mutex), and the first thread. By default every thread is read, and no sleeping call is disturbed: the kernel
# restarts these calls. With -r only the running threads are read.
test_s64() {
    local rc1 rc2 text1 text2
    "$SP" -o "$O/s64a.tsv" -d 0.3 -i 50 -n 40 -m -- "$TOY" -t 4 -s 3 -N 30 -F 30 -e 11 > "$O/s64a.out" 2> "$O/s64a.err"; rc1=$?
    "$SP" -r -o "$O/s64b.tsv" -d 0.3 -i 50 -n 40 -m -- "$TOY" -t 4 -s 3 -N 30 -F 30 -e 11 > "$O/s64b.out" 2> "$O/s64b.err"; rc2=$?
    [ $rc1 = 11 ] && [ $rc2 = 11 ] || { fail s64 "the tool returned $rc1 and $rc2 (expected 11 and 11)"; return; }
    text1=$($CHK counts "$O/s64a.out" "$O/s64a.tsv" "$TOY" 40 65 65 nanosleep_early=0 futex_eintr=0 2>&1) || { fail s64 "default: $text1"; return; }
    text2=$($CHK counts "$O/s64b.out" "$O/s64b.tsv" "$TOY" 40 4 5 nanosleep_early=0 futex_eintr=0 2>&1)
    result s64 $? "65 threads (4 spin, 30 in nanosleep, 30 on a futex, the first thread). Default: $text1; $(readings "$O/s64a.err"). With -r: $text2"
}

# pipe: one thread waits in read() on a pipe for the whole run. Every sample interrupts the call, the kernel restarts
# it, and the byte still arrives at the end.
test_pipe() {
    "$SP" -o "$O/pipe.tsv" -d 0.3 -i 50 -n 40 -- "$TOY" -t 2 -s 3 -p -e 12 > "$O/pipe.out" 2> "$O/pipe.err"
    local rc=$? text
    [ $rc = 12 ] || { fail pipe "the tool returned $rc (expected 12): $(last_note "$O/pipe.err")"; return; }
    text=$($CHK counts "$O/pipe.out" "$O/pipe.tsv" "$TOY" 40 4 4 pipe_bytes=1 pipe_errors=0 2>&1)
    result pipe $? "a thread in read() on a pipe: $text; exit code 12 came through"
}

# dstate: a thread waits in vfork for 1.2 s. No stop request reaches it there (state D in /proc). The tool must
# leave it out, count it, go on, and resume the thread when its late stop arrives. With -r the thread is not asked.
test_dstate() {
    local t0 ms rc1 rc2 n1 n2 text
    t0=$(now_ns)
    "$SP" -o "$O/dstate1.tsv" -d 0.1 -i 100 -n 25 -- "$TOY" -t 2 -s 3 -u -e 13 > "$O/dstate1.out" 2> "$O/dstate1.err"; rc1=$?
    ms=$(( ($(now_ns) - t0) / 1000000 ))
    "$SP" -r -o "$O/dstate2.tsv" -d 0.1 -i 100 -n 25 -- "$TOY" -t 2 -s 3 -u -e 13 > "$O/dstate2.out" 2> "$O/dstate2.err"; rc2=$?
    n1=$(left_out "$O/dstate1.err"); n2=$(left_out "$O/dstate2.err")
    [ $rc1 = 13 ] && [ $rc2 = 13 ] || { fail dstate "the tool returned $rc1 and $rc2 (expected 13 and 13)"; return; }
    [ "${n1:-0}" -ge 8 ] && [ "${n1:-0}" -le 14 ] && [ "$n2" = 0 ] || { fail dstate "$n1 readings left out by default (expected 8 to 14: 1.2 s at 10 samples per second) and $n2 with -r (expected 0)"; return; }
    [ $ms -lt 4000 ] || { fail dstate "the run took $ms ms for a toy of 3 s"; return; }
    text=$($CHK counts "$O/dstate1.out" "$O/dstate1.tsv" "$TOY" 25 3 4 vfork_done=1 2>&1)
    result dstate $? "a thread waits in vfork for 1.2 s (state D): by default $n1 readings of it are left out and counted, and the run took $ms ms for a toy of 3 s; $text; with -r: $n2 left out; exit code 13 came through in both runs"
}

# exec2: more cases of exec. (1) The first thread calls exec while other threads run. (2) The first thread has
# ended, and another thread calls exec: the kernel then reports the new program under the id of the ended thread.
# (3) A chain of exec calls in front of the program (sh, env), as taskset or numactl make it.
test_exec2() {
    local rc text
    "$SP" -o "$O/exec2a.tsv" -d 0.3 -i 50 -n 50 -- "$TOY" -t 2 -s 2 -X -b 3 -e 13 > "$O/exec2a.out" 2> "$O/exec2a.err"; rc=$?
    [ $rc = 13 ] || { fail exec2 "first thread calls exec: the tool returned $rc (expected 13): $(last_note "$O/exec2a.err")"; return; }
    text=$($CHK exec "$O/exec2a.out" "$O/exec2a.tsv" "$TOY" 2>&1)
    result exec2a $? "the first thread calls exec while 5 other threads live: $text; exit code 13 came through"
    "$SP" -o "$O/exec2b.tsv" -d 0.3 -i 50 -n 50 -- "$TOY" -t 2 -s 2 -z -x -e 14 > "$O/exec2b.out" 2> "$O/exec2b.err"; rc=$?
    [ $rc = 14 ] || { fail exec2b "ended first thread, another thread calls exec: the tool returned $rc (expected 14): $(last_note "$O/exec2b.err")"; return; }
    text=$($CHK exec "$O/exec2b.out" "$O/exec2b.tsv" "$TOY" 2>&1)
    result exec2b $? "the first thread has ended, and another thread calls exec: $text; exit code 14 came through"
    "$SP" -o "$O/exec2c.tsv" -d 0.5 -i 50 -n 20 -- sh -c "exec env SPSAMPLE_TEST=1 '$TOY' -t 2 -s 2 -e 15" > "$O/exec2c.out" 2> "$O/exec2c.err"; rc=$?
    [ $rc = 15 ] || { fail exec2c "exec chain: the tool returned $rc (expected 15): $(last_note "$O/exec2c.err")"; return; }
    text=$($CHK counts "$O/exec2c.out" "$O/exec2c.tsv" "$TOY" 20 3 3 2>&1)
    result exec2c $? "the program is reached through sh and env (two exec calls): $text; exit code 15 came through"
}

# term: a program that does not end after SIGTERM, and the ways to end a run.
test_term() {
    local tool toy rc t0 ms n
    # 1. The toy counts SIGTERM in a handler and runs on. One SIGTERM to the tool must arrive exactly once.
    "$SP" -o "$O/term1.tsv" -d 0.2 -i 100 -n 5 -- "$TOY" -t 1 -s 2 -q 2 -e 5 > "$O/term1.out" 2> "$O/term1.err" &
    tool=$!
    wait_lines "$O/term1.out" '^thread' 1 10 || { kill -9 $tool; fail term1 "the toy did not start"; return; }
    sleep 0.5
    kill -TERM $tool
    { wait $tool; rc=$?; } 2> /dev/null
    n=$(field "$O/term1.out" sigterm_count)
    if [ $rc = 5 ] && [ "$n" = 1 ]; then
        pass term1 "a toy that handles SIGTERM and runs on: one SIGTERM to the tool reached its handler $n time, and the toy ran to its end (exit code $rc)"
    else
        fail term1 "the tool returned $rc (expected 5), and the handler of the toy ran '$n' times (expected 1)"
    fi
    # 2. The toy ignores SIGTERM. With -k 1 the tool kills it 1 s after the signal, and still writes the table.
    "$SP" -k 1 -o "$O/term2.tsv" -d 0.2 -i 100 -n 1000 -- "$TOY" -t 1 -s 60 -q 1 > "$O/term2.out" 2> "$O/term2.err" &
    tool=$!
    wait_lines "$O/term2.out" '^thread' 1 10 || { kill -9 $tool; fail term2 "the toy did not start"; return; }
    toy=$(toy_pids "$O/term2.out")
    sleep 0.6
    t0=$(now_ns)
    kill -TERM $tool
    { wait $tool; rc=$?; } 2> /dev/null
    ms=$(( ($(now_ns) - t0) / 1000000 ))
    if [ $rc = 137 ] && [ $ms -ge 950 ] && [ $ms -le 2000 ] && grep -q "still runs .* it is killed" "$O/term2.err" && wait_gone "$toy" 2 \
        && table_ok "$O/term2.tsv" && [ "$(grep -c . "$O/term2.tsv")" -ge 5 ]; then
        pass term2 "a toy that ignores SIGTERM, tool with -k 1: the tool killed it $ms ms after the signal and returned $rc = 128 + 9; the table holds the $(( $(grep -c . "$O/term2.tsv") - 1 )) readings taken before; the tool said: $(grep 'still runs' "$O/term2.err")"
    else
        fail term2 "the tool returned $rc after $ms ms (expected 137 after about 1,000 ms); state of the toy $toy: '$(state "$toy")'; $(tail -3 "$O/term2.err" | tr '\n' ' ')"
        kill -9 "$toy" 2> /dev/null
    fi
    # 3. The same toy under "timeout -k" (the way of the run scripts): SIGTERM after 1 s, SIGKILL 1 s later.
    t0=$(now_ns)
    { timeout -k 1 1 "$SP" -o "$O/term3.tsv" -d 0.2 -i 100 -n 5 -- "$TOY" -t 1 -s 60 -q 1 > "$O/term3.out" 2> "$O/term3.err"; rc=$?; } 2> /dev/null
    ms=$(( ($(now_ns) - t0) / 1000000 ))
    toy=$(toy_pids "$O/term3.out")
    if [ $rc = 137 ] && [ $ms -lt 3500 ] && [ -n "$toy" ] && wait_gone "$toy" 2 && table_ok "$O/term3.tsv" && [ "$(grep -c . "$O/term3.tsv")" = 11 ]; then
        pass term3 "the same toy under 'timeout -k 1 1': SIGTERM after 1 s was passed on and ignored, SIGKILL 1 s later ended the tool and the toy (timeout returned $rc after $ms ms, toy process $toy is gone); the table of the 5 samples was on disk before"
    else
        fail term3 "timeout returned $rc after $ms ms (expected 137); state of the toy $toy: '$(state "$toy")'; lines in the table: $(grep -c . "$O/term3.tsv")"
        kill -9 "$toy" 2> /dev/null
    fi
    # 4. SIGTERM straight to the program (the way of a stop script that holds the process id of the engine).
    "$SP" -o "$O/term4.tsv" -d 0.2 -i 100 -n 1000 -- "$TOY" -t 1 -s 60 > "$O/term4.out" 2> "$O/term4.err" &
    tool=$!
    wait_lines "$O/term4.out" '^thread' 1 10 || { kill -9 $tool; fail term4 "the toy did not start"; return; }
    toy=$(toy_pids "$O/term4.out")
    sleep 0.5
    t0=$(now_ns)
    kill -TERM "$toy"
    { wait $tool; rc=$?; } 2> /dev/null
    ms=$(( ($(now_ns) - t0) / 1000000 ))
    if [ $rc = 143 ] && [ $ms -lt 1000 ] && table_ok "$O/term4.tsv"; then
        pass term4 "SIGTERM straight to the toy: the tool returned $rc = 128 + 15 after $ms ms and wrote the table ($(( $(grep -c . "$O/term4.tsv") - 1 )) readings)"
    else
        fail term4 "the tool returned $rc after $ms ms (expected 143): $(last_note "$O/term4.err")"
        kill -9 "$toy" 2> /dev/null
    fi
}

# fds: the tool with closed standard streams. A closed stream must not give its number to the table (the messages
# of the tool would land in it), and the program must see the streams as the caller left them.
test_fds() {
    local rc1 rc2 rc3 rc4 f ok=1
    "$SP" -o "$O/fds1.tsv" -d 0.2 -i 100 -n 5 -- "$TOY" -t 2 -s 1 -e 3 > "$O/fds1.out" 2>&-; rc1=$?
    "$SP" -o "$O/fds2.tsv" -d 0.2 -i 100 -n 5 -- "$TOY" -t 2 -s 1 -e 3 >&- 2> "$O/fds2.err"; rc2=$?
    "$SP" -o "$O/fds3.tsv" -d 0.2 -i 100 -n 5 -- "$TOY" -t 2 -s 1 -e 3 <&- >&- 2>&-; rc3=$?
    # the program asks whether its stream 2 is open (41 = closed, 40 = open)
    "$SP" -o "$O/fds4.tsv" -n 0 -- sh -c 'if [ -e /proc/$$/fd/2 ]; then exit 40; else exit 41; fi' 2>&-; rc4=$?
    for f in fds1 fds2 fds3; do table_ok "$O/$f.tsv" && [ "$(grep -c . "$O/$f.tsv")" = 16 ] || ok=0; done
    if [ $rc1 = 3 ] && [ $rc2 = 3 ] && [ $rc3 = 3 ] && [ $rc4 = 41 ] && [ $ok = 1 ]; then
        pass fds "stderr closed, stdout closed, all three closed: the tool returned $rc1, $rc2 and $rc3 (the exit code of the toy), and each table holds its 16 lines of 25 columns; a program under a tool with closed stderr sees its stderr closed (exit code $rc4)"
    else
        fail fds "exit codes $rc1 $rc2 $rc3 (expected 3 3 3) and $rc4 (expected 41); lines with 25 columns in the three tables: $(for f in fds1 fds2 fds3; do awk -F'\t' 'NF == 25' "$O/$f.tsv" | wc -l; done | tr '\n' ' ') of $(cat "$O"/fds[123].tsv | wc -l) (expected 16 each)"
    fi
}

# n0: with -n 0 the tool takes no sample. It only starts the program, passes events on and returns the exit code.
test_n0() {
    local rc0 rc p0 p1
    "$TOY" -t 2 -w $((WORK / 3)) -e 21 > "$O/n0.plain.out" 2> /dev/null; rc0=$?
    "$SP" -n 0 -o "$O/n0.tsv" -- "$TOY" -t 2 -w $((WORK / 3)) -e 21 > "$O/n0.out" 2> "$O/n0.err"; rc=$?
    p0=$(sed -n 's/^result .* passes=\([0-9]*\).*/\1/p' "$O/n0.plain.out"); p1=$(sed -n 's/^result .* passes=\([0-9]*\).*/\1/p' "$O/n0.out")
    if [ $rc = 21 ] && [ $rc0 = 21 ] && [ -n "$p1" ] && [ "$p0" = "$p1" ] && [ "$(grep -c . "$O/n0.tsv")" = 1 ] && grep -q "0 of 0 samples, no reading" "$O/n0.err"; then
        pass n0 "-n 0: the toy did the same work ($p1 loop passes) and returned the same exit code ($rc) as without the tool; the table holds its header line only; the tool said: $(readings "$O/n0.err")"
    else
        fail n0 "exit code $rc with the tool and $rc0 without (expected 21); loop passes '$p1' and '$p0'; lines in the table: $(grep -c . "$O/n0.tsv"); $(last_note "$O/n0.err")"
    fi
}

# short: a program that ends before the first sample, and programs that end while samples are taken from the start
# (the first samples then fall into the start of the program and into its end).
test_short() {
    local t0 ms rc i bad=0
    t0=$(now_ns)
    "$SP" -o "$O/short1.tsv" -d 5 -i 100 -n 10 -- sh -c 'exit 3' 2> "$O/short1.err"; rc=$?
    ms=$(( ($(now_ns) - t0) / 1000000 ))
    [ $rc = 3 ] && [ $ms -lt 1000 ] && [ "$(grep -c . "$O/short1.tsv")" = 1 ] || { fail short "a program that ends before the first sample (-d 5): the tool returned $rc after $ms ms, table lines: $(grep -c . "$O/short1.tsv")"; return; }
    for ((i = 0; i < 40; i++)); do
        "$SP" -f -o "$O/short2.tsv" -d 0 -i 0.01 -n 1000000 -- sh -c '/bin/true; exit 3' 2> "$O/short2.err"
        [ $? = 3 ] && table_ok "$O/short2.tsv" || bad=$((bad + 1))
    done
    if [ $bad = 0 ]; then
        pass short "a program that ends before the first sample: the tool returned its exit code $rc after $ms ms (first sample set to 5 s) with an empty table; 40 runs of a shell with a child process (tool with -f) under samples every 10 us from the start: exit code 3 and a whole table every time"
    else
        fail short "$bad of 40 short runs gave a wrong exit code or a broken table: $(last_note "$O/short2.err")"
    fi
}

# out: two threads of the toy run outside the program file (one in the vdso, one in the C library). The read-out
# must count their readings as "outside every range" and must not fail. A second count checks all its numbers.
test_out() {
    "$SP" -o "$O/out.tsv" -d 0.3 -i 50 -n 30 -m -- "$TOY" -t 2 -s 2.5 -v > "$O/out.out" 2> "$O/out.err"
    local rc=$? text
    [ $rc = 0 ] || { fail out "the tool returned $rc: $(last_note "$O/out.err")"; return; }
    text=$($CHK recount "$O/out.out" "$O/out.tsv" "$O/out.maps.0" "$TOY" "$O/out.json" 2>&1)
    result out $? "$text"
}

# nopie: a program that is not position-independent. Its file addresses are the addresses of the running process.
test_nopie() {
    "$SP" -o "$O/nopie.tsv" -d 0.3 -i 100 -n 10 -m -- "$B/toy-nopie" -t 2 -s 2 > "$O/nopie.out" 2> "$O/nopie.err"
    local rc=$? text
    [ $rc = 0 ] || { fail nopie "the tool returned $rc: $(last_note "$O/nopie.err")"; return; }
    text=$($CHK nopie "$O/nopie.out" "$O/nopie.tsv" "$O/nopie.maps.0" "$B/toy-nopie" 10 "$O/nopie.json" 2>&1)
    result nopie $? "$text"
}

# census: every ptrace request of the tool, taken from an strace log of the tool itself. No request may ask for
# stops at system calls or for single steps. With -n 0 the tool may only attach and resume.
test_census() {
    command -v strace > /dev/null || { fail census "not run: strace is not installed"; return; }
    local rc1 rc2 text1 text2
    strace -o "$O/census1.strace" -e trace=ptrace "$SP" -o "$O/census1.tsv" -d 0.2 -i 50 -n 20 -- "$TOY" -t 2 -s 1.5 -b 2 > "$O/census1.out" 2> "$O/census1.err"; rc1=$?
    strace -o "$O/census2.strace" -e trace=ptrace "$SP" -n 0 -o "$O/census2.tsv" -- "$TOY" -t 2 -s 1 -b 2 > "$O/census2.out" 2> "$O/census2.err"; rc2=$?
    [ $rc1 = 0 ] && [ $rc2 = 0 ] || { fail census "the tool returned $rc1 and $rc2 under strace"; return; }
    text1=$($CHK census "$O/census1.strace" sampling 2>&1) || { fail census "20 samples: $text1"; return; }
    text2=$($CHK census "$O/census2.strace" none 2>&1)
    result census $? "all ptrace requests of the tool (strace log of the tool). Run with 20 samples of 5 threads: $text1. Run with -n 0: $text2. The attach options are PTRACE_O_TRACECLONE, PTRACE_O_TRACEEXEC and PTRACE_O_EXITKILL; no request for stops at system calls or for single steps; every resume carried signal 0"
}

# stop2: more job control. (1) SIGSTOP and SIGCONT from outside 100 times at random moments while a sample is taken
# every 2 ms. (2) kill -9 of the tool while the toy is stopped: no stopped process may stay behind. (3) SIGSTOP and
# SIGCONT to the tool itself: the toy runs on and ends with its exit code.
test_stop2() {
    local tool toy rc i states
    "$SP" -o "$O/stop2a.tsv" -d 0.1 -i 2 -n 100000 -- "$TOY" -t 2 -s 3 -b 3 -e 9 > "$O/stop2a.out" 2> "$O/stop2a.err" &
    tool=$!
    wait_lines "$O/stop2a.out" '^thread' 2 10 || { kill -9 $tool; fail stop2a "the toy did not start"; return; }
    toy=$(toy_pids "$O/stop2a.out")
    for ((i = 0; i < 100; i++)); do
        kill -STOP "$toy" 2> /dev/null; sleep 0.00$((RANDOM % 9 + 1)); kill -CONT "$toy" 2> /dev/null; sleep 0.00$((RANDOM % 9 + 1))
    done
    { wait $tool; rc=$?; } 2> /dev/null
    if [ $rc = 9 ] && grep -q '^result' "$O/stop2a.out" && table_ok "$O/stop2a.tsv"; then
        pass stop2a "100 times SIGSTOP and SIGCONT to the toy at random moments, a sample every 2 ms: the toy ran to its end (exit code $rc); $(readings "$O/stop2a.err")"
    else
        fail stop2a "the tool returned $rc (expected 9): $(last_note "$O/stop2a.err")"; kill -9 "$toy" 2> /dev/null
    fi
    "$SP" -o "$O/stop2b.tsv" -d 0.1 -i 20 -n 100000 -- "$TOY" -t 2 -s 60 > "$O/stop2b.out" 2> "$O/stop2b.err" &
    tool=$!
    wait_lines "$O/stop2b.out" '^thread' 2 10 || { kill -9 $tool; fail stop2b "the toy did not start"; return; }
    toy=$(toy_pids "$O/stop2b.out")
    kill -STOP "$toy"
    sleep 0.3
    states=$(for i in /proc/"$toy"/task/*; do state "$toy/task/${i##*/}"; done | sort | uniq -c | tr -s ' \n' ' ')
    kill -9 $tool
    { wait $tool; rc=$?; } 2> /dev/null
    if [ "$states" = " 3 t " ] && wait_gone "$toy" 2; then
        pass stop2b "kill -9 of the tool while SIGSTOP holds the toy (thread states:$states): the toy process $toy is gone within 2 s, no stopped process is left"
    else
        fail stop2b "thread states of the stopped toy:$states (expected 3 t); state of the toy after kill -9 of the tool: '$(state "$toy")'"; kill -9 "$toy" 2> /dev/null
    fi
    "$SP" -o "$O/stop2c.tsv" -d 0.2 -i 50 -n 30 -- "$TOY" -t 2 -s 3 -e 8 > "$O/stop2c.out" 2> "$O/stop2c.err" &
    tool=$!
    sleep 0.7; kill -STOP $tool; sleep 0.5; kill -CONT $tool
    { wait $tool; rc=$?; } 2> /dev/null
    if [ $rc = 8 ] && table_ok "$O/stop2c.tsv" && grep -q "30 of 30 samples" "$O/stop2c.err"; then
        pass stop2c "SIGSTOP to the tool for 0.5 s, then SIGCONT: the toy ran to its end (exit code $rc), and the tool took all 30 samples"
    else
        fail stop2c "the tool returned $rc (expected 8): $(last_note "$O/stop2c.err")"
    fi
}

# rt: signals pass through the tool one by one. (1) 2,000 queued signals with the values 1 to 2,000 while a sample
# is taken every 1 ms: the handler must see each one once. (2) SIGUSR1 to the tool is passed on to the program.
test_rt() {
    local rc tool sent got sum
    "$SP" -o "$O/rt1.tsv" -d 0.1 -i 1 -n 100000 -- "$TOY" -t 2 -s 2 -Q 2000 -e 16 > "$O/rt1.out" 2> "$O/rt1.err"; rc=$?
    sent=$(field "$O/rt1.out" rt_sent); got=$(field "$O/rt1.out" rt_count); sum=$(field "$O/rt1.out" rt_sum)
    if [ $rc = 16 ] && [ "$sent" = 2000 ] && [ "$got" = 2000 ] && [ "$sum" = 2001000 ]; then
        pass rt1 "2,000 queued signals with the values 1 to 2,000, a sample every 1 ms: the handler ran $got times, and the sum of the values is $sum = 2,000 x 2,001 / 2 (none lost, none twice); $(readings "$O/rt1.err")"
    else
        fail rt1 "the tool returned $rc (expected 16); signals sent $sent, handled $got, sum of the values $sum (expected 2000, 2000, 2001000)"
    fi
    "$SP" -o "$O/rt2.tsv" -n 0 -- "$TOY" -t 1 -s 60 > "$O/rt2.out" 2> "$O/rt2.err" &
    tool=$!
    wait_lines "$O/rt2.out" '^thread' 1 10 || { kill -9 $tool; fail rt2 "the toy did not start"; return; }
    kill -USR1 $tool
    { wait $tool; rc=$?; } 2> /dev/null
    if [ $rc = 138 ] && grep -q "signal 10 is passed on" "$O/rt2.err" && grep -q "the program ended with signal 10" "$O/rt2.err"; then
        pass rt2 "SIGUSR1 to the tool: the tool passed it on and lived on; the toy (no handler) ended by it, and the tool returned $rc = 128 + 10"
    else
        fail rt2 "the tool returned $rc (expected 138): $(tail -2 "$O/rt2.err" | tr '\n' ' ')"
        kill -9 "$(toy_pids "$O/rt2.out")" 2> /dev/null
    fi
}

# mem: the tables of the tool. spsample-small is the tool built with first table sizes of 4 threads and 16 readings,
# so the tables grow many times in a run of 40 threads. Then test-fault.so makes realloc fail from a given call on.
# With 40 threads the calls 1 to 4 enlarge the list of threads, 5 to 8 the list of one sample, 9 the readings.
test_mem() {
    local rc text n what toy_ok
    "$B/spsample-small" -o "$O/mem1.tsv" -d 0.2 -i 20 -n 50 -m -- "$TOY" -t 2 -s 2 -b 20 -F 17 -e 3 > "$O/mem1.out" 2> "$O/mem1.err"; rc=$?
    [ $rc = 3 ] || { fail mem1 "the tool returned $rc (expected 3): $(last_note "$O/mem1.err")"; return; }
    text=$($CHK counts "$O/mem1.out" "$O/mem1.tsv" "$TOY" 50 40 40 2>&1)
    result mem1 $? "tables that start with room for 4 threads and 16 readings: $text; $(readings "$O/mem1.err")"
    text=""
    for n in 4 6 9; do
        case $n in 4) what="the list of threads:";; 6) what="the list of threads of one sample:";; 9) what="the table of readings:";; esac
        LD_PRELOAD="$B/test-fault.so" SPSAMPLE_TEST_FAIL_REALLOC=$n "$B/spsample-small" -o "$O/mem2.$n.tsv" -d 0.2 -i 20 -n 50 -- "$TOY" -t 2 -s 1 -b 20 -F 17 -e 3 \
            > "$O/mem2.$n.out" 2> "$O/mem2.$n.err"; rc=$?
        toy_ok=$(grep -c '^result' "$O/mem2.$n.out")
        if [ $rc != 125 ] || [ "$toy_ok" != 1 ] || ! grep -q "no memory for $what no more samples are taken, and the program runs on" "$O/mem2.$n.err" \
            || ! grep -q "the program ended with exit code 3" "$O/mem2.$n.err" || ! table_ok "$O/mem2.$n.tsv"; then
            fail mem2 "realloc fails from call $n on: the tool returned $rc (expected 125 after the end of the toy), result lines of the toy: $toy_ok; $(head -2 "$O/mem2.$n.err" | tr '\n' ' ')"
            return
        fi
        text="$text; from call $n on: '$(sed -n 's/^spsample: \(no memory for [^:]*\):.*/\1/p' "$O/mem2.$n.err")', $(( $(grep -c . "$O/mem2.$n.tsv") - 1 )) readings in the table"
    done
    pass mem2 "no memory for a table (realloc fails): the tool stops sampling, the toy runs to its end (exit code 3), and the tool then returns 125$text"
}

# hang: the output file does not take the table (a named pipe that nobody reads). The program ends, and the tool
# waits for the child process that writes the table. A SIGTERM for the tool must end this wait.
test_hang() {
    local reader tool rc t0 ms alive=no
    rm -f "$O/hang.fifo"
    mkfifo "$O/hang.fifo" || { fail hang "cannot make a named pipe in $O"; return; }
    sleep 30 < "$O/hang.fifo" &
    reader=$!
    "$SP" -o "$O/hang.fifo" -d 0.1 -i 5 -n 200 -- "$TOY" -t 2 -s 1.5 -b 2 -e 3 > "$O/hang.out" 2> "$O/hang.err" &
    tool=$!
    sleep 2.5            # the toy ends after 1.5 s; the table of 1,000 readings is larger than the 64 KiB of a pipe
    kill -0 $tool 2> /dev/null && alive=yes
    t0=$(now_ns)
    kill -TERM $tool
    wait_gone $tool 3 || kill -9 $tool      # a tool that does not end is killed, and the check below fails
    { wait $tool; rc=$?; } 2> /dev/null
    ms=$(( ($(now_ns) - t0) / 1000000 ))
    kill $reader 2> /dev/null; wait $reader 2> /dev/null
    if [ $alive = yes ] && [ $rc = 125 ] && [ $ms -lt 1000 ] && grep -q "does not wait for its output files" "$O/hang.err" && grep -q "the program ended with exit code 3" "$O/hang.err"; then
        pass hang "an output file that does not take the table (a pipe that nobody reads): 1 s after the end of the toy the tool still waited for its writer process; SIGTERM ended the wait after $ms ms, and the tool returned $rc and said: $(grep -h 'does not wait\|not complete' "$O/hang.err" | sed 's/^spsample: //' | tr '\n' ';')"
    else
        fail hang "tool still running 1 s after the end of the toy: $alive (expected yes); it returned $rc after $ms ms (expected 125): $(tail -3 "$O/hang.err" | tr '\n' ' ')"
        kill -9 $tool 2> /dev/null
    fi
}

# limits: three effects of the tool on a program that the tool cannot avoid. The README lists them as limits, and
# this test keeps their numbers true. The kernel reports every signal of a traced program to its tracer first.
# (1) SIGCONT to a running program: each thread stops once, and each sleeping epoll_wait returns EINTR.
# (2) A signal that the program ignores (SIGWINCH), sent to a sleeping thread: its epoll_wait returns EINTR.
# (3) -r reads a thread only in state R. A thread that runs for a moment every ms can still be asked to stop just
#     when it goes to sleep: its epoll_wait then returns EINTR. The count must stay far below the count without -r.
test_limits() {
    local arm toy tool n0 n1 w0 w1 r0 r1
    for arm in tool plain; do
        if [ $arm = tool ]; then "$SP" -n 0 -o "$O/limits1.tsv" -- "$TOY" -t 1 -s 2 -b 4 > "$O/limits1.$arm.out" 2> "$O/limits1.err" &
        else "$TOY" -t 1 -s 2 -b 4 > "$O/limits1.$arm.out" 2> /dev/null & fi
        tool=$!
        wait_lines "$O/limits1.$arm.out" '^thread' 1 10 || { kill -9 $tool; fail limits1 "the toy did not start ($arm)"; return; }
        toy=$(toy_pids "$O/limits1.$arm.out")
        sleep 0.3
        for n0 in 1 2 3 4 5 6 7 8 9 10; do kill -CONT "$toy"; sleep 0.02; done
        { wait $tool; } 2> /dev/null
    done
    n1=$(field "$O/limits1.tool.out" epoll_eintr); n0=$(field "$O/limits1.plain.out" epoll_eintr)
    if [ "$n1" = 40 ] && [ "$n0" = 0 ]; then
        pass limits1 "10 times SIGCONT to a running toy with 4 threads in epoll_wait: under the tool epoll_wait returned EINTR $n1 times (10 signals x 4 threads), without the tool $n0 times"
    else
        fail limits1 "epoll_wait returned EINTR $n1 times under the tool (expected 40) and $n0 times without it (expected 0)"
    fi
    for arm in tool plain; do
        if [ $arm = tool ]; then "$SP" -n 0 -o "$O/limits2.tsv" -- "$TOY" -t 0 -s 2 -b 4 > "$O/limits2.$arm.out" 2> "$O/limits2.err" &
        else "$TOY" -t 0 -s 2 -b 4 > "$O/limits2.$arm.out" 2> /dev/null & fi
        tool=$!
        wait_lines "$O/limits2.$arm.out" '^toy' 1 10 || { kill -9 $tool; fail limits2 "the toy did not start ($arm)"; return; }
        toy=$(toy_pids "$O/limits2.$arm.out")
        sleep 0.5
        $CHK tgkill "$toy" 28 5 > /dev/null          # 28 = SIGWINCH: the default action is to ignore it
        { wait $tool; } 2> /dev/null
    done
    n1=$(field "$O/limits2.tool.out" epoll_eintr); n0=$(field "$O/limits2.plain.out" epoll_eintr)
    if [ "$n1" = 20 ] && [ "$n0" = 0 ]; then
        pass limits2 "5 times SIGWINCH (ignored by the toy) to each of 4 threads in epoll_wait: under the tool epoll_wait returned EINTR $n1 times (5 x 4), without the tool $n0 times"
    else
        fail limits2 "epoll_wait returned EINTR $n1 times under the tool (expected 20) and $n0 times without it (expected 0)"
    fi
    "$SP" -r -o "$O/limits3r.tsv" -d 0.1 -i 1 -n 100000 -- "$TOY" -t 2 -s 3 -T 4 > "$O/limits3r.out" 2> "$O/limits3r.err"
    "$SP" -o "$O/limits3.tsv" -d 0.1 -i 1 -n 100000 -- "$TOY" -t 2 -s 3 -T 4 > "$O/limits3.out" 2> "$O/limits3.err"
    r1=$(field "$O/limits3r.out" tick_eintr); w1=$(field "$O/limits3r.out" tick_wakes)
    r0=$(field "$O/limits3.out" tick_eintr); w0=$(field "$O/limits3.out" tick_wakes)
    n1=$(awk -F'\t' 'NR > 1 {s[$1] = 1} END {n = 0; for (k in s) n++; print n}' "$O/limits3r.tsv")
    n0=$(awk -F'\t' 'NR > 1 {s[$1] = 1} END {n = 0; for (k in s) n++; print n}' "$O/limits3.tsv")
    if [ -n "$r1" ] && [ -n "$r0" ] && [ "$n1" -ge 2000 ] && [ "$r1" -le $((n1 * 4 / 20)) ] && [ "$r0" -ge $((n0 * 4 * 9 / 10)) ]; then
        pass limits3 "4 threads that run for a moment every ms (epoll_wait with a limit of 1 ms), a sample every 1 ms for 3 s: with -r epoll_wait returned EINTR $r1 times in $n1 samples x 4 threads ($w1 calls); without -r $r0 times in $n0 samples x 4 threads ($w0 calls)"
    else
        fail limits3 "with -r: EINTR $r1 times in $n1 samples (expected at most 5 % of samples x 4 threads); without -r: $r0 times in $n0 samples (expected at least 90 %)"
    fi
}

# rand: the tool is ended at random moments, also during its start. (1) kill -9 of the tool, 25 times: the kernel
# must kill every traced process, also a forked one (tool with -f). (2) SIGTERM to the tool, 25 times: the tool
# must pass it on and return 143 = 128 + 15, also when the signal comes before the program has started.
test_rand() {
    local i tool p rc bad=0 codes=""
    for ((i = 0; i < 25; i++)); do
        : > "$O/rand1.out"
        "$SP" -f -o "$O/rand1.tsv" -d 0 -i 1 -n 100000 -- "$TOY" -t 1 -s 30 -b 3 -f > "$O/rand1.out" 2> "$O/rand1.err" &
        tool=$!
        sleep 0.$(printf '%03d' $((RANDOM % 150)))
        kill -9 $tool
        { wait $tool; } 2> /dev/null
        sleep 0.1
        for p in $(toy_pids "$O/rand1.out"); do gone "$p" || { bad=$((bad + 1)); kill -9 "$p"; }; done
    done
    if [ $bad = 0 ]; then
        pass rand1 "kill -9 of the tool at 25 random moments of the first 150 ms (toy with a forked process, tool with -f, a sample every 1 ms): no toy process was left in any run"
    else
        fail rand1 "$bad toy processes were still there 0.1 s after kill -9 of the tool"
    fi
    bad=0
    for ((i = 0; i < 25; i++)); do
        : > "$O/rand2.out"
        "$SP" -o "$O/rand2.tsv" -d 0 -i 1 -n 100000 -- "$TOY" -t 1 -s 30 -b 3 > "$O/rand2.out" 2> "$O/rand2.err" &
        tool=$!
        sleep 0.0$(printf '%02d' $((RANDOM % 60)))
        kill -TERM $tool
        wait_gone $tool 5 || kill -9 $tool
        { wait $tool; rc=$?; } 2> /dev/null
        [ $rc = 143 ] || { bad=$((bad + 1)); codes="$codes $rc"; }
        for p in $(toy_pids "$O/rand2.out"); do gone "$p" || { bad=$((bad + 1)); kill -9 "$p"; }; done
    done
    if [ $bad = 0 ]; then
        pass rand2 "SIGTERM to the tool at 25 random moments of the first 60 ms (before and after the start of the toy): the tool returned 143 every time, and no toy process was left"
    else
        fail rand2 "$bad runs gave another exit code than 143 or left a toy process; other exit codes:$codes"
    fi
}

# t: nothing is left behind by all the tests above (the tool, its test build, the toy and its second build).
test_t() {
    local left
    sleep 0.5
    left=$(pgrep -f "^$B/(spsample|toy)" | tr '\n' ' ')
    if [ -z "$left" ]; then pass t "no spsample process and no toy process is left"; else fail t "left processes: $left"; fi
}

[ -n "$HERE" ] && [ -f "$HERE/spsample.c" ] || { echo "FAIL build: the sources are not beside this script"; exit 1; }
mkdir -p "$O" || exit 1
rm -f "$HERE"/build/out/*
build spsample gcc -O2 -Wall -Wextra -o "$SP" "$HERE/spsample.c"
build toy gcc -O2 -Wall -Wextra -pthread -fPIE -pie -o "$TOY" "$HERE/toy.c"
build test-fault gcc -O2 -Wall -Wextra -shared -fPIC -o "$B/test-fault.so" "$HERE/test-fault.c"
build spsample-small gcc -O2 -Wall -Wextra -DFIRST_THREADS=4 -DFIRST_READINGS=16 -o "$B/spsample-small" "$HERE/spsample.c"
build toy-nopie gcc -O2 -Wall -Wextra -pthread -fno-pie -no-pie -o "$B/toy-nopie" "$HERE/toy.c"
pass build "spsample, toy and test-fault.so compile with gcc -O2 -Wall -Wextra without a warning, and so do the two test builds (spsample-small with small first tables, toy-nopie without a load base)"

for t in ${*:-a b c d e f g h i j k l m n o p q r s u v w x y z s64 pipe dstate exec2 term fds n0 short out nopie census stop2 rt mem hang limits rand t}; do
    if declare -F "test_$t" > /dev/null; then "test_$t"; else fail "$t" "no such test"; fi
done
if [ $FAILED = 0 ]; then echo "RESULT: all $COUNT checks passed"; else echo "RESULT: at least one of $COUNT checks FAILED"; fi
exit $FAILED

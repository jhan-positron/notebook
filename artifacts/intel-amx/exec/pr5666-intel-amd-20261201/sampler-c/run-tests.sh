#!/bin/bash
# run-tests.sh: build spsample and the toy, run the tests, print PASS or FAIL per test.
#
# Words: spsample = the tool under test. It starts a program and reads the registers rip, rsp and fs_base of its
# threads by ptrace (the kernel interface of debuggers). toy = the test program toy.c. It prints the stack pointer
# of every thread, so a test can compare. Reading = the registers of one thread at one sample.
#
# Usage:  run-tests.sh [TEST ...]     no argument: all tests. a to i are the tests of the task, j to z are added.
# Output: one line "PASS <test>: <what was observed>" or "FAIL <test>: <reason>" per test.
#         Exit code 1 when a test fails.
# Files:  programs in build/ beside this script, outputs of the tests in build/out/ (emptied at every start).
# Load:   at most 5 busy threads at a time (4 threads of the toy and the tool). Duration: about 2 minutes.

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

# q: the tool fails in the middle of a run (the third register read fails, made by test-fault.so). It kills the toy.
test_q() {
    local t0 rc toy ms
    t0=$(now_ns)
    LD_PRELOAD="$B/test-fault.so" SPSAMPLE_TEST_FAIL_GETREGS=3 "$SP" -o "$O/q.tsv" -d 0.3 -i 100 -n 20 -- "$TOY" -t 2 -s 60 \
        > "$O/q.out" 2> "$O/q.err"
    rc=$?
    ms=$(( ($(now_ns) - t0) / 1000000 ))
    toy=$(toy_pids "$O/q.out")
    if [ $rc = 125 ] && grep -q "cannot read the registers.*the traced processes are killed" "$O/q.err" && wait_gone "$toy" 2; then
        pass q "a failing register read: the tool returned $rc after $ms ms, the toy process $toy of a 60 s run is gone, and the tool said: $(last_note "$O/q.err")"
    else
        fail q "the tool returned $rc (expected 125); state of the toy process $toy: '$(state "$toy")'; $(last_note "$O/q.err")"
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

# t: nothing is left behind by all the tests above.
test_t() {
    local left
    sleep 0.5
    left=$(pgrep -f "^($SP|$TOY)( |\$)" | tr '\n' ' ')
    if [ -z "$left" ]; then pass t "no spsample process and no toy process is left"; else fail t "left processes: $left"; fi
}

mkdir -p "$O" || exit 1
rm -f "$O"/*
build spsample gcc -O2 -Wall -Wextra -o "$SP" "$HERE/spsample.c"
build toy gcc -O2 -Wall -Wextra -pthread -fPIE -pie -o "$TOY" "$HERE/toy.c"
build test-fault gcc -O2 -Wall -Wextra -shared -fPIC -o "$B/test-fault.so" "$HERE/test-fault.c"
pass build "spsample, toy and test-fault.so compile with gcc -O2 -Wall -Wextra without a warning"

for t in ${*:-a b c d e f g h i j k l m n o p q r s u v w x y z t}; do
    if declare -F "test_$t" > /dev/null; then "test_$t"; else fail "$t" "no such test"; fi
done
if [ $FAILED = 0 ]; then echo "RESULT: all $COUNT checks passed"; else echo "RESULT: at least one of $COUNT checks FAILED"; fi
exit $FAILED

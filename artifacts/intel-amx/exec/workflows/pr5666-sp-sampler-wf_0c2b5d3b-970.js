export const meta = {
  name: 'pr5666-sp-sampler',
  description: 'Build and adversarially test a ptrace tool that reads rip, rsp and fs_base of all threads of a child program',
  phases: [
    { title: 'Build', detail: 'write the sampler, the read-out and a toy test program' },
    { title: 'Break', detail: 'independent tester tries to break it and fixes defects' },
    { title: 'Sign-off', detail: 'fresh reviewer re-runs the tests and reads the code' },
  ],
}

const OUT = '/home/jhan/workspace/intel-AMX/exec/pr5666-intel-amd-20261201/sampler'
const X = '/home/jhan/workspace/intel-AMX/exec'

const CTX = `
CONTEXT. tron is an inference program. Its engine program (runtron or rinzler) starts about 60 to 80 worker threads that spin and run an attention kernel (the compiled function apply_page_range). On AMD machines an earlier work measured where the stack frame of that kernel lies inside a 4096-byte memory page, with perf record --user-regs=sp. On the Intel test machine (delphi-3b35: Ubuntu 22.04, kernel 6.8, glibc 2.35, x86-64) perf is closed for our account (kernel.perf_event_paranoid = 4, no root). kernel.yama.ptrace_scope is 1 there, so a process may trace its own children. Present there: gcc, clang-19, python3 (standard library only), lldb-19, strace, readelf, nm. Not present: gdb.

GOAL. A tool that starts a program as its child and, at chosen times, reads the registers rip, rsp and fs_base of every thread by ptrace, with the smallest possible effect on the program. From the samples whose rip lies inside the kernel, the coordinator computes the stack pointer modulo 4096 and the offsets of two stack arrays. The traced engine drives FPGA cards on a shared machine. So the tool must never hang it, never leave a stopped process, and never leave an orphan.

FILES go to ${OUT} only (it exists). Never use cd in a shell command (a hook prints a file list): use absolute paths. Shell commands are pinned to 6 CPUs: keep at most 6 busy threads in any test, and keep tests short. Do not log in to any machine (no ssh). Do not post anywhere. ptrace works in this container (checked: PTRACE_TRACEME, a stop and PTRACE_CONT work; ptrace_scope is 1 here too).
`

const COORD_NOTE = `
CHANGES BY THE COORDINATOR AFTER THE BUILDER'S REPORT (they are in the files now; the builder's report does not know them):
- spsample.c: the tool no longer follows fork and vfork by default. Reason: the engine (runtron) starts the helper fusermount3 for its statistics mount. That helper is a setuid program, and the kernel gives a traced process no extra privilege at exec, so a traced helper would fail to mount and the engine would not start. Default options: PTRACE_O_TRACECLONE, PTRACE_O_TRACEEXEC, PTRACE_O_EXITKILL. The new option -f adds PTRACE_O_TRACEFORK and PTRACE_O_TRACEVFORK (the old behaviour). A process that the program forks without -f is not traced, is not sampled, and is not killed when the tool dies.
- spsample.c: every output line now also holds the general registers of the thread (rax, rbx, rcx, rdx, rsi, rdi, rbp, r8 to r15) after the column stop_ns. Reason: inside the dot-product loop of the kernel the registers rdx, r12 and r13 hold the addresses of the two arrays.
- The engine will be run with -r (read only threads in state R), so that sleeping threads keep their system calls.
Check these changes like the rest: read the changed code, run the tests, and add tests for them (a forked child is not traced without -f and is traced with -f; a thread created by clone is still followed without -f; the register columns of a toy thread equal values that the toy sets and prints, for example a callee-saved register loaded with a known constant inside the spin loop; the read-out spsample-summary.py still reads the wider table). This container runs as root, so the setuid case itself cannot be shown here; say so.
`

const BUILD_SCHEMA = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    files: { type: 'array', items: { type: 'string' } },
    design: { type: 'string', description: 'Attach method, event loop, sampling, signal handling, exit handling, in at most 15 sentences.' },
    tests: { type: 'array', items: { type: 'object', properties: { name: { type: 'string' }, command: { type: 'string' }, expected: { type: 'string' }, observed: { type: 'string' }, pass: { type: 'boolean' } }, required: ['name', 'expected', 'observed', 'pass'] } },
    limits: { type: 'array', items: { type: 'string' } },
    kernel_range_howto: { type: 'string', description: 'How to get the address range of the attention kernel and the frame bytes of s_pages and dot_q for a staged program file, from the existing tools.' },
  },
  required: ['summary', 'files', 'design', 'tests', 'limits', 'kernel_range_howto'],
}

const BREAK_SCHEMA = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    defects: { type: 'array', items: { type: 'object', properties: { title: { type: 'string' }, severity: { type: 'string', enum: ['could_hang_or_kill_engine', 'could_leave_process', 'wrong_data', 'perturbation', 'minor'] }, how_found: { type: 'string' }, fixed: { type: 'boolean' }, fix: { type: 'string' } }, required: ['title', 'severity', 'how_found', 'fixed'] } },
    tests: { type: 'array', items: { type: 'object', properties: { name: { type: 'string' }, expected: { type: 'string' }, observed: { type: 'string' }, pass: { type: 'boolean' } }, required: ['name', 'expected', 'observed', 'pass'] } },
    open_risks: { type: 'array', items: { type: 'string' } },
    ready_for_engine: { type: 'boolean' },
  },
  required: ['summary', 'defects', 'tests', 'open_risks', 'ready_for_engine'],
}

phase('Build')
const built = await agent(`${CTX}
YOUR TASK: write the tool, a read-out script, a toy program and a test script, and test them here.

1. ${OUT}/spsample.c (C, no library beyond libc; must compile with gcc -O2 -Wall -Wextra on Ubuntu 22.04). Usage: spsample -o OUT.tsv [-d FIRST_DELAY_S] [-i INTERVAL_MS] [-n COUNT] [-m] -- PROGRAM ARGS...
   - It forks. The child becomes the program (execvp) with the environment, stdin, stdout and stderr unchanged. The tool traces the child and every thread and process the child creates (PTRACE_O_TRACECLONE, TRACEFORK, TRACEVFORK, TRACEEXEC) and sets PTRACE_O_EXITKILL, so that no traced process survives the tool. Choose PTRACE_SEIZE with PTRACE_INTERRUPT, or PTRACE_TRACEME, and say why. No syscall tracing (never PTRACE_SYSCALL): between samples the program must run at full speed.
   - Event loop with waitpid(-1, &status, __WALL). It keeps the set of live thread ids. It passes every signal on to the tracee unchanged (signal-delivery stops), handles group stops, new threads, exec, and thread exits. EINTR is handled everywhere.
   - Sampling: after FIRST_DELAY_S seconds (default 20) it takes COUNT samples (default 50), INTERVAL_MS apart (default 200). One sample: stop every live thread, read rip, rsp and fs_base of each (PTRACE_GETREGS), write one line per thread, resume every thread. Write also how long the threads were stopped for the sample (ns, CLOCK_MONOTONIC). A thread that exits during a sample must not break the sample.
   - Output OUT.tsv: a header line, then lines with sample index, time since the start of the tool in ns, pid, tid, the thread name (from /proc/<pid>/task/<tid>/comm), rip, rsp, fs_base (hex). With -m it writes a copy of /proc/<pid>/maps to OUT.maps.<sample index> at the first and at the last sample (for every traced process that has threads in the sample).
   - After the last sample the tool keeps tracing without samples until the program ends (a detach of 80 threads in the middle of a run is one more risk). The tool returns the exit code of the program, or 128 + signal number when a signal ended it. SIGINT, SIGTERM and SIGHUP sent to the tool are forwarded to the program. When the tool itself fails, it kills the traced processes and says why on stderr.
2. ${OUT}/toy.c: a test program built as PIE with -O2 -pthread. T threads (argument). Each thread calls a noinline function kernel_fn with a local array aligned to 64 bytes, and spins there for S seconds (argument) in a loop that does not change rsp. Before the loop it prints one line to stdout with its thread id (gettid), the real rsp inside kernel_fn (read with inline assembly), the address of the local array and the thread pointer (fs_base, read with rdfsbase if the CPU allows it or with arch_prctl(ARCH_GET_FS)). It also prints the start and end address of kernel_fn (use a label or a second function placed right after it; or let the test take the range from nm -S). Options: exit with a given code; start half of the threads late (after L seconds); a 1 kHz SIGALRM timer with a handler; fork a child process that also runs threads.
3. ${OUT}/spsample-summary.py (python3, standard library only). Inputs: the TSV, the maps file, the path of the program file as it appears in the maps file, one or more address ranges --func LABEL=START:END in file addresses (the virtual addresses that nm and objdump print for a PIE file), and array frame bytes --array NAME=BYTES. It finds the load base of the program in the maps file, selects the samples whose rip lies in a range, and prints per label: the number of samples and of threads, the distinct values of rsp modulo 4096 with counts, for each array the distinct values of (rsp + BYTES) modulo 4096 with counts, and the distinct values of fs_base modulo 4096 over all threads. A --json FILE option writes the same as JSON. It must fail loudly when the program file is not in the maps file or when no sample lies in a range.
4. ${OUT}/run-tests.sh: builds everything into ${OUT}/build and runs the tests below; prints PASS or FAIL per test and exits non-zero on any FAIL. Tests: (a) 4 threads, 6 s: every thread's sampled rsp inside kernel_fn equals the rsp the toy printed, in every sample, and the sampled fs_base equals the printed thread pointer; (b) the same with GLIBC_TUNABLES=glibc.rtld.optional_static_tls=1024: the rsp values move by exactly 512 bytes against (a) modulo 4096 (say which direction); (c) late threads are seen in later samples; (d) exit code 3 comes through; (e) SIGTERM to the tool ends the toy and the tool returns 143, and no toy process is left (check by pid); (f) the toy with the 1 kHz timer still ends in time and its handler count is plausible; (g) a toy that forks: both processes sampled, no process left; (h) kill -9 of the tool: the toy dies too (EXITKILL), check by pid; (i) overhead: wall time of a fixed amount of work in the toy with and without the tool, 5 runs each, report the medians.
5. Read the earlier tools to learn how the kernel range and the frame bytes were obtained on AMD: ${X}/amd-fix-20261128/kernel-listing.py, sp-check.py, tls-test-summary.py, array-address-check.py, symbolize-by-bytes.py, and the listing output ${X}/results/amd-fix-20261128/kernel-listing.txt. Staged program files are under /home/jhan/workspace/ai-runs/amd-fix-20261128-stage/unpacked/ (ls it; do not change it). Find out whether the staged runtron files have symbols (nm), whether they are PIE (readelf -h), and give the exact commands that print START:END of the Muse Glimmer attention kernel and of the llama-3.1-8b attention kernel for swdbuild.m-d78690db and swdbuild.e-311138e0, and the frame bytes of s_pages and dot_q. Run them and report the values. Do not start any staged program.
6. ${OUT}/README.md: usage, design, each test with its observed output, the measured stop time per sample, limits.

Return the structured result. A test that you could not run is pass=false with the reason.`,
  { label: 'build:sampler', phase: 'Build', schema: BUILD_SCHEMA })

phase('Break')
const broken = await agent(`${CTX}
YOUR TASK: you are an independent tester. Another agent wrote the tool in ${OUT} (spsample.c, spsample-summary.py, toy.c, run-tests.sh, README.md). Its report:
${JSON.stringify(built)}

${COORD_NOTE}
Try to break the tool, and fix what you find, directly in the files.
1. Read spsample.c line by line. Look for: a path that leaves a thread stopped (a stop that is never resumed, a thread that appears while a sample is in progress, a group stop taken for a sample stop, PTRACE_EVENT_STOP handling under PTRACE_SEIZE, a signal swallowed or delivered twice, SIGSTOP or SIGCONT sent to the program by somebody else), a path that kills the program without need, a wait that can block for ever (a thread in an uninterruptible state, a zombie thread group leader whose other threads live on, exec in a non-leader thread), wrong register reads (a thread that exited between the stop and the read), EINTR, the fixed size of any table (the engine has up to 200 threads; make it grow or fail loudly before the program starts), time arithmetic, the exit code path, and what happens when the output file cannot be written (the program must still run to its end or be ended cleanly, by a rule that the README states).
2. Check the effect on the program between samples: no syscall stops, no single stepping, no option that stops threads beyond clone, fork and exec events and signals.
3. Run ${OUT}/run-tests.sh. Then add tests to it and run them: 64 threads (keep the busy part short: at most 6 threads spin, the others sleep in nanosleep or wait on a futex, which is also what many engine threads do); a thread blocked in a long read() on a pipe; threads that exit while samples run; a program that calls exec; a program that ignores SIGTERM (the tool then needs a documented way to end it: a second SIGTERM or SIGKILL after a grace time); stdout of the tool closed; -n 0 (no samples: pure pass-through); a very short program that ends before the first sample; rip inside the vdso or a shared library (the read-out must count it as "outside every range" and not fail).
4. Check spsample-summary.py against hand-computed values from one TSV, including the load base of the PIE file and a range given in file addresses.
5. Leave the folder in a state where run-tests.sh passes, README.md is true, and a file ${OUT}/test-log.txt holds the full output of the final run-tests.sh run with the date from date -u.
Report every defect with its severity, whether it is fixed, and the tests. ready_for_engine is true only when no defect of the first two severities is open.`,
  { label: 'break:sampler', phase: 'Break', schema: BREAK_SCHEMA })

phase('Sign-off')
const signoff = await agent(`${CTX}
YOUR TASK: final independent review before the tool is used on a shared machine with FPGA cards. The tool is in ${OUT}. Builder report: ${JSON.stringify(built).slice(0, 6000)}
Tester report: ${JSON.stringify(broken)}

${COORD_NOTE}
1. Read spsample.c completely and state, for each of these, the exact code path and whether it is safe: (a) the tool gets SIGTERM while a sample is in progress; (b) a traced thread exits while stopped for a sample; (c) the traced program gets SIGSTOP and later SIGCONT from outside; (d) the program ends by a signal with a core dump; (e) the tool cannot open the output file; (f) a new thread is created between the listing of the threads and the stop requests; (g) more than 200 threads; (h) the program forks a helper process that outlives its parent, without -f and with -f; (i) a thread sleeps in a system call (futex, read, epoll_wait, nanosleep) when a sample runs, without -r and with -r: what does the system call return to the program?
2. Run ${OUT}/run-tests.sh once more and compare with ${OUT}/test-log.txt. Run one extra test of your own design that the two earlier agents did not run.
3. Fix only a defect that could hang, kill or orphan the program, and re-run the tests after a fix. List everything else as open risks.
4. Give the exact command line that the coordinator should use for a runtron run of about 100 seconds with 60 to 80 threads (first delay, interval, count), and the expected stop time per sample from your measurements.
ready_for_engine is true only when you would run it on the shared machine yourself.`,
  { label: 'signoff:sampler', phase: 'Sign-off', schema: BREAK_SCHEMA })

return { built, broken, signoff }

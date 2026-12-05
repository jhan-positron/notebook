# spsample: read the stack pointer of every thread of a program by ptrace

## Short version

`spsample` starts a program as its child and, at chosen times, reads the registers of every thread through ptrace (the kernel interface of debuggers). `spsample-summary.py` then tells where the stack pointer lies inside a given function, modulo 4,096 bytes. All 59 checks of `run-tests.sh` pass on the agent machine (run of 2026-12-01 22:46 UTC), and a running thread stands still for est. 22 us per sample (measured by the thread itself).

## Words used here

- **tron**: the inference program under test. **runtron**: its command-line tool. **rinzler**: its production server. **Engine**: one runtron or rinzler process with its FPGA cards.
- **Attention kernel**: the compiled function `apply_page_range` of one model shape.
- **`s_pages`**, **`dot_q`**: two arrays on the stack of the attention kernel (the scores of one block of 64 stored tokens, and the copy of the query vectors).
- **rip**, **rsp**, **fs_base**: CPU registers of a thread. rip holds the address of the current instruction. rsp is the stack pointer (the address of the current stack frame). fs_base is the thread pointer (the address of the per-thread data block).
- **Frame byte of an array**: its address minus rsp inside the function.
- **File address**: the address of a function as `nm` and `objdump` print it for the program file. **Load base**: the address in the running process minus the file address. **PIE**: a position-independent program. The kernel loads it at a random load base.
- **ptrace**: the kernel interface with which one process (the tracer) stops another one and reads its registers. Its requests used here: **PTRACE_SEIZE** attaches to a process without stopping it. **PTRACE_INTERRUPT** asks one thread to stop. **PTRACE_GETREGS** reads the registers of a stopped thread. **PTRACE_CONT** lets it run again. **PTRACE_LISTEN** lets a stopped thread wait for SIGCONT. **PTRACE_O_EXITKILL** is the option by which the kernel kills the traced processes when the tracer ends.
- **Job control**: stopping a program with SIGSTOP and continuing it with SIGCONT.
- **State of a thread** (the letter in `/proc/<pid>/task/<tid>/stat`): `R` = it runs or waits for a CPU. `S` = it sleeps in a system call that a signal can interrupt. `D` = it waits in the kernel, and no signal reaches it. `t` = a tracer has stopped it. `Z` = it has ended.
- **EINTR**: the error code of a system call that was interrupted. **epoll_wait**: the system call with which an event loop waits for input.
- **vdso**: a small library that the kernel maps into every process (it holds `clock_gettime`).
- **Set-user-ID helper**: a program file that runs with the rights of its owner (root), not of its caller. **`fusermount3`** is one: the engines call it to mount their statistics folder through FUSE (the kernel interface for file systems in user space).
- **glibc**: the C library of the test machines. **glibc setting**: `GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes>` (512 by default). More bytes move the stack frames of all threads down.
- **Sanitizers**: compiler options that check the memory use of a program while it runs.
- **Reading**: the registers of one thread at one sample. **Sample**: one pass over all threads.
- **wait time**, **held time**: the two times of the tool per reading (columns `wait_ns` and `held_ns`, see "Columns of the table").
- **Toy**: the test program `toy.c`. It prints the stack pointer of its threads, so a test can compare.
- **Coordinator**: the session that runs the measurements of the parent folder and that ordered this tool. **Author**: the session that wrote the tool. **Tester**: the session that tried to break it afterwards and changed it (see "What the tester found and changed").
- **us**: microsecond.

## Files

| File | What it is |
|---|---|
| `spsample.c` | The tool. C, only the C library. `gcc -O2 -Wall -Wextra -o spsample spsample.c` |
| `spsample-summary.py` | The read-out: stack pointer and array offsets modulo 4,096 inside a function. |
| `kernel-range.py` | Prints the arguments of the read-out for the attention kernel of a tron program file. |
| `toy.c` | The test program. |
| `run-tests.sh` | Builds everything into `build/` and runs the tests. Outputs go to `build/out/`. |
| `test-check.py` | The checks of the tests, and two helpers (`times`, `tgkill`). |
| `test-fault.c` | A test library that makes one call of the tool fail (tests q and mem). |
| `test-suid.c` | A probe for the manual test of the set-user-ID rule: it prints its real and its effective user id. |
| `test-log.txt` | The full output of the tester's last run of `run-tests.sh` (2026-12-01 22:46 UTC), with its date. |
| `review-tests.sh` | The extra tests of the final review: a core dump under samples, 1,105 threads, SIGSTOP with `-r`, a shared CPU, `timeout`. Outputs go to `build/review-out/`. |
| `test-log-review.txt` | The full output of `run-tests.sh` in the final review (2026-12-01 23:16 UTC). |
| `test-log-review-extra.txt` | The full output of `review-tests.sh` (2026-12-01 23:34 UTC). |

`run-tests.sh` also builds two test programs: `build/spsample-small` (the tool with first table sizes of 4 threads and 16 readings) and `build/toy-nopie` (the toy without a load base).

`run-tests.sh` empties `build/out/` at every start. The final review ran it again, so `build/out/` holds the outputs of that run. The outputs of the tester's run (the run of `test-log.txt`) are kept in `build/out-20261201T2246Z/`.

## Usage

```
spsample -o OUT.tsv [-d FIRST_DELAY_S] [-i INTERVAL_MS] [-n COUNT] [-m] [-r] [-f] [-k GRACE_S] -- PROGRAM ARGS...
```

- `-o OUT.tsv`: the table. The tool opens it before the program starts and writes it after the last sample.
- `-d S`: seconds from the start of the tool to the first sample (default 20).
- `-i MS`: milliseconds between two samples (default 200).
- `-n COUNT`: number of samples (default 50). 0 means: trace only.
- `-m`: keep a copy of `/proc/<pid>/maps` of every traced process at the first and at the last sample. They are written to `OUT.maps.<sample>` (`.tsv` is removed from the name), each copy after a line `# pid <pid>`.
- `-r`: read only the threads that run (state `R`). A thread that sleeps in a system call is not stopped.
- `-f`: also follow the processes that the program forks. By default the tool follows the threads of the program only.
- `-k S`: the grace time. When the tool has taken SIGINT, SIGTERM, SIGHUP or SIGQUIT and the program still runs S seconds later, the tool kills the program with SIGKILL. Without `-k` the tool waits without limit.

The program keeps the environment, stdin, stdout, stderr, the signal mask and the CPU set of the tool. The tool writes its own messages to stderr, each with the prefix `spsample:`.

**Exit code.** The exit code of the program, or 128 + signal number when a signal ended it. 125 when the tool failed or when its output is not complete (the message says why). 126 or 127 when the program could not be started.

**Columns of the table** (tab-separated, one line per reading):

| Column | Meaning |
|---|---|
| `sample` | Number of the sample, from 0. |
| `t_ns` | Time of the reading in ns since the start of the tool (clock CLOCK_MONOTONIC). |
| `pid`, `tid` | Process and thread. |
| `comm` | Thread name from `/proc/<pid>/task/<tid>/comm`. |
| `rip`, `rsp`, `fs_base` | The three registers, hex. |
| `wait_ns` | From the stop request to the moment when the tool saw the stop. |
| `held_ns` | From then until the resume call returned. |
| `rax` ... `r15` | The 15 general registers `rax rbx rcx rdx rsi rdi rbp r8 r9 r10 r11 r12 r13 r14 r15`, hex. |

A thread stood still for at least `held_ns` and for at most `wait_ns + held_ns`.

### An engine under the tool

```
spsample -r -m -o RUN.tsv -d 8 -i 250 -n 160 -- /var/tmp/jhan/swd-amxfix-m/gen/runtron <arguments>
```

- Use `-r`. An engine imports `epoll_wait` [Ref6]. Without `-r` every sample makes each sleeping `epoll_wait` return EINTR (test n).
- `-r` lowers that number, and it cannot make it zero (limit 4). The HTTP library of rinzler takes EINTR from `epoll_wait` without an error [Ref11].
- Do not use `-f` for an engine. The engines start the set-user-ID helper `fusermount3` [Ref4][Ref6]. The kernel gives a traced process no extra privilege at exec, so a traced helper would fail to mount. A manual test shows both cases (see "Tests", "As a normal user").
- The program after `--` must be the engine itself, or reach it by exec (`numactl`, `taskset`, `env`). Without `-f` the tool does not follow a script that forks the engine.
- Build the tool on the machine, or copy `build/spsample` again: the source changed on 2026-12-01 (see "What the tester found and changed").
- The first run on a new machine gives the stop times of that machine. Read them from the last message of the tool, or with `python3 test-check.py times RUN.tsv`.

### Ending a run

- **SIGTERM to the tool.** The tool passes it on, and the engine can shut down in its own way (test e).
- **SIGTERM or SIGKILL straight to the program** (a stop script that holds the process id of the engine). The kernel reports the SIGTERM to the tool first, and the tool lets it through to the program. The tool returns when the program has ended: 143 or 137 when the signal ended the program (tests term4 and x), else the exit code of the program.
- **A program that does not end after SIGTERM.** Three ways end it:
  1. `-k S`: the tool sends SIGKILL to the program S seconds after the signal. It returns 137 and still writes the table (test term2).
  2. SIGKILL to the program. The tool returns 137 and writes the table (test x).
  3. SIGKILL to the tool. The kernel kills the program at once (tests h, rand1 and stop2b). The table is lost when the last sample was not taken yet. `timeout -k` ends a run in this way (test term3).
- After SIGKILL, clean up as after any other SIGKILL of an engine (huge page files, the FUSE mount).
- `timeout` sends its signal to the tool and to the whole process group. So the program receives SIGTERM from `timeout` and again from the tool (limit 19). rinzler stores the signal number in its handler, so a second SIGTERM changes nothing there [Ref10].

### Read-out

```
spsample-summary.py --tsv RUN.tsv --maps RUN.maps.0 --program PATH_AS_IN_THE_MAPS_FILE \
    --func LABEL=START:END [--func ...] [--array NAME=BYTES ...] [--elf LOCAL_COPY] [--json FILE]
```

- `--func`: file addresses in hex. END is START + size (the first address after the function). The earlier tools `sp-check.py` and `p-positions.py` take START:SIZE. The script refuses an END that is not above START.
- `--array`: the frame byte of an array.
- `--elf`: a readable copy of the program file, when the path of the test machine does not exist here.
- The script counts the readings that lie outside every range (code of a library, of the vdso, or other code of the program), and names the mapped files in which they lie. Such readings are no error.
- The script fails with exit code 2 when the program file is not in the maps file. It fails with exit code 1 when a label has no reading. The JSON file is written in both cases with `"ok": false`.

Example, the toy of test a:

```
kernel_fn (file addresses 0x2ea0 to 0x3037): 160 readings inside, in 40 samples, from 4 threads
   wait for the stop: median 7.4 us, 95th percentile 8.0 us, max 10.8 us; held: median 7.1 us, ...
   rsp modulo 4096: 3264 (160 readings, 4 threads)
   work = rsp + 256, modulo 4096: 3520 (160 readings)
   fs_base modulo 4096 of these threads: 1600 (4 threads)

outside every range: 40 of 200 readings (code of a library, of the vdso, or other code of the program)
   by mapped file: libc.so.6 40
```

### Address range of the attention kernel, and the frame bytes

`kernel-range.py PROGRAM_FILE [G] [L]` prints them (G = Muse Glimmer on 4 cards, L = llama-3.1-8b on 2 cards). It only reads the file (`nm`, `readelf`, `objdump`). It uses the functions of `../../amd-fix-20261128/kernel-pair.py`, so it finds the kernel by the rule of the AMD work [Ref3]:

- The kernel is the one symbol whose name holds `16apply_page_rangeI` and the marks of the cell (`Muse_Glimmer` and `tp4_min512_tensor`, or `3llmI` and `tp2_min1k_tensor`).
- The frame size and its alignment come from the `and rsp` and `sub rsp` instructions at the start of the listing.
- The frame bytes come from the dot-product block of the listing: the score stores give `s_pages`, and the query loads give `dot_q`.

Run it on the exact file that ran. The addresses differ from file to file.

Values, read on 2026-12-01. The tester ran `kernel-range.py` again on the five files on the same day, and it printed the same ranges, frames and frame bytes. All files are PIE (`readelf -h`: type `DYN`) and have their symbol table (`nm`: 137,384 and 137,388 defined symbols in the two rinzler files, 82,666 to 82,670 in the runtron files).

| File | Kernel | `--func` | Frame | `s_pages` | `dot_q` |
|---|---|---|---|---|---|
| rinzler `swdbuild.m-d78690db` | Muse Glimmer | `G=0x193eac0:0x1941e3d` | 13,824 bytes, aligned to 64 | 1472 | 9664 |
| rinzler `swdbuild.m-d78690db` | llama-3.1-8b | `L=0x1d20c80:0x1d23f22` | 10,752 bytes, aligned to 64 | 2496 | in CPU registers |
| rinzler `swdbuild.e-311138e0` | Muse Glimmer | `G=0x193f190:0x19426e1` | 24,576 bytes, aligned to 4,096 | 4096 + S | 12288 + Q |
| rinzler `swdbuild.e-311138e0` | llama-3.1-8b | `L=0x1d21790:0x1d24c1e` | 16,384 bytes, aligned to 4,096 | 4096 + S | in CPU registers |
| runtron `swd-m` (sha256 `d96519d5d6d6a06e`) | Muse Glimmer | `G=0x12d6210:0x12d958d` | 13,824 bytes, aligned to 64 | 1472 | 9664 |
| runtron `swd-e` (sha256 `8260683625b7a22f`) | Muse Glimmer | `G=0x12d69b0:0x12d9f01` | 24,576 bytes, aligned to 4,096 | 4096 + S | 12288 + Q |
| runtron `swd-s` (sha256 `8b35b32370bae2f6`) | Muse Glimmer | `G=0x12d6630:0x12d9bb7` | 24,576 bytes, aligned to 4,096 | 6400 | 14592 |

- The rinzler files are under `/home/jhan/workspace/ai-runs/amd-fix-20261128-stage/unpacked/<name>/opt/positron/bin/rinzler`. That folder holds no runtron file. The runtron files are under `/home/jhan/workspace/ai-runs/amd-fix-20261128-build/swd-<m|e|s>/gen/runtron`.
- S and Q are the values of `TRON_PROBE_S_OFFSET` and `TRON_PROBE_Q_OFFSET` (2,048 each when the variable is not set). Build e reads them at start. `kernel-range.py` prints "through a pointer" for such an array. The author read the constants 4096 and 12288 from the listing: `lea rax,[rsp+r15*1+0x1000]` with r15 loaded from `tron::attn_probe::offsets`, and `lea rax,[rsp+0x3000]` as the base to which the fill function adds the second offset. The tester found both `lea` lines in the listings of the two files of build e.
- For build s the tool prints `dot_q` only. The author read the value 6400 for `s_pages` from `lea rdx,[rsp+0x1900]` in front of the dot-product loop. The tester found this line in the listing.
- In builds e and s the frame is aligned to 4,096 bytes. So rsp modulo 4,096 is 0 inside the kernel, and the offset of an array is its frame byte modulo 4,096.

## Design

**Attach: PTRACE_SEIZE, with PTRACE_INTERRUPT for the stops.** Reasons, against PTRACE_TRACEME with SIGSTOP:

- PTRACE_INTERRUPT sends no signal. So the tool never has to distinguish its own stop signal from a stop signal of another sender.
- A seized thread reports its first stop and a job-control stop as event stops. No stop can be mistaken for a signal.
- PTRACE_LISTEN exists for seized threads only. With it a program that SIGSTOP has stopped stays stopped as without the tool, and SIGCONT still resumes it (tests m and stop2a).

The options are PTRACE_O_TRACECLONE, PTRACE_O_TRACEEXEC and PTRACE_O_EXITKILL, and with `-f` also PTRACE_O_TRACEFORK and PTRACE_O_TRACEVFORK. The tool never asks for stops at system calls or for single steps. Test census reads every ptrace request of the tool from an strace log: it finds PTRACE_SEIZE, PTRACE_INTERRUPT, PTRACE_GETREGS and PTRACE_CONT only, and with `-n 0` only PTRACE_SEIZE and PTRACE_CONT.

**Start.** Before the program starts, the tool checks what it needs: `/proc`, the memory for the first sizes of its tables, and the output path. It also fills every closed standard stream (0, 1, 2) with `/dev/null` for itself, so that the table never gets the number of stderr (test fds). These files close at exec, so the program sees its streams as the caller left them. Then the tool forks. The child waits on a pipe until the tool has attached, and then calls exec. When the attach fails, or when the tool dies first, the pipe closes and the child exits without starting the program (test p).

**Event loop.** SIGCHLD and the signals that the tool passes on are blocked. The tool takes them with `sigtimedwait`. The kernel sends SIGCHLD to the tool for every event of a traced thread. After each SIGCHLD the tool takes all waiting events with `waitpid(-1, &status, __WALL | WNOHANG)`. This form has three properties that a blocking `waitpid` lacks:

- No wake-up is lost between the check and the sleep.
- The sleep has a time limit, which the samples need.
- The tool calls `waitpid` only after a notice. A stopping thread is visible to `waitpid` a moment before it sends SIGCHLD, and it can lose its CPU in that moment. The register read would then sleep for whole clock ticks of 1 ms [Ref8]. The notice of another thread can still make the tool see such a stop early, so the rule lowers the chance and does not remove it.

Without any notice the tool still looks for events once per second. So a notice that got lost could hold a thread for 1 s at most. Every call handles EINTR.

| Event | What the tool does |
|---|---|
| A signal is about to be delivered | Resume with the same signal. The kernel keeps its details (test rt1: 2,000 queued signals with their values). |
| Job-control stop (SIGSTOP, SIGTSTP, SIGTTIN, SIGTTOU) | PTRACE_LISTEN. |
| Answer to a stop request, or the first stop of a new thread | Read the registers if the sample asked for them. Resume. |
| A stop of a thread that the tool does not know | Add the thread. The kernel attached it. |
| clone, fork, vfork | Resume. |
| exec | Drop all other threads of that process from the list. Resume. |
| Exit of a thread | Drop it from the list. |
| Exit of the program | Drop all its threads from the list. |

**One sample.** The tool visits the threads one after the other:

```
tool    stop request   sees the stop   reads    resume returns   stores the reading
             |               |            |           |                 |
thread  runs ......| stopped .........................| runs ............
             <--- wait_ns --><------- held_ns ------->
```

- So one thread at a time stands still, and all others run. The task text asked to stop all threads first. That would hold every thread for the whole sample (2.1 ms for 81 threads in test s) in place of est. 22 us.
- While a thread is held, the tool makes two system calls and nothing else: the register read into its own stack memory, and the resume. It stores the reading in its table after the resume. Growing the table, or the first write to a new memory page of it, then costs the tool time and not the thread.
- After the request the tool waits for the notice of the stop. For the first 20 us it waits without sleeping, because the notice of a running thread comes within about 10 us (test a). Then it sleeps. 100 us after the request it continues with the next thread.
- A thread that stops later is still read, up to the time limit of the sample (half of the interval, at most 100 ms). After that it is left out and counted in the last message of the tool (test dstate).
- A thread that appears during a sample is resumed at once and is read from the next sample on (tests c and j).
- A thread that ends during a sample is dropped when its exit arrives (test j).
- The first thread of a process can end before the others. The kernel then reports its exit only at the end of the process, and a stop request to it is never answered. The tool reads its state from `/proc` after the first miss and leaves it out from then on (test k).

**Tables.** The list of threads and the table of readings grow by doubling (first sizes: 1,024 threads and 4,096 readings). Test mem1 runs the tool with first sizes of 4 threads and 16 readings on 40 threads.

**Output.** The readings stay in memory (200 bytes each). After the last sample a child process of the tool writes the table and the maps files, and the tool continues to trace (test y). So the tool writes no file while it has events to handle, and a slow file system cannot delay the program. When the program ends before the last sample, a child process writes the files at the end. The tool waits for this child. A signal for the tool ends the wait when the file system does not answer (test hang).

**Signals to the tool.** SIGINT, SIGTERM, SIGHUP, SIGQUIT, SIGUSR1 and SIGUSR2 are passed on to the program (tests e, o, term1 and rt2). Two cases are not passed on. A signal from the terminal (Ctrl-C, Ctrl-\, hang-up) reaches the whole process group, so the program has it already (test o). A signal that was ignored when the tool started stays ignored. Every other signal acts on the tool as on any program.

**End.** The tool continues to trace after the last sample until the program ends. It does not detach. When the program has ended and other traced processes still run (only with `-f`), the tool kills them and says so (test w).

**Failure.** The rule: the tool kills the program only when a thread would stay stopped otherwise.

| What fails | What the tool does |
|---|---|
| The attach, `/proc`, the memory for the first tables, or the output path | It returns 125, and the program does not start (tests p and r2 for the attach and the path; the other two cases are not tested). |
| The stop request of one thread | The thread is left out of that sample (test q2). |
| A register read, or the memory for a table | The tool takes no more samples and goes on tracing. The program runs to its end. Then the tool returns 125 (tests q and mem2). |
| A write of the output | The program runs to its end. Then the tool returns 125 (test r). |
| The resume of a stopped thread, or a call of the event loop | The tool sends SIGKILL to every traced process, says why, writes the readings that it has, and returns 125 (test q3). |
| The tool dies in any other way | PTRACE_O_EXITKILL makes the kernel kill every traced process (tests h, rand1 and stop2b). |

### Where the tool differs from the task text

- **Forks are followed only with `-f`.** The task text asked for it always. The coordinator's file `../sampler-patch.py` asks for this default, because of `fusermount3` [Ref4]. Both changes of that file are built in here. The patch file is not needed now, and it does not apply to this source.
- **The table also holds the general registers** (the second change of that file).
- **One thread at a time**, not all threads together (see "One sample").
- **Two times per reading** (`wait_ns`, `held_ns`), not one time per sample.
- **`waitpid` with WNOHANG after a notice from `sigtimedwait`**, not a blocking `waitpid`.
- **The table is written after the last sample**, not after each sample.
- **A failed write of the output does not kill the program.** The program runs to its end, and the tool then returns 125 (test r). A path that cannot be written at the start stops the tool before the program starts.
- **A failed register read does not kill the program** (see "Failure").
- **A terminal signal is not sent a second time.**
- **`-r`**, **`-k`** and the passing on of SIGQUIT, SIGUSR1 and SIGUSR2 are new.
- **At most 1,000,000 readings.** At that number the tool stops sampling and says so.

## Tests

`bash run-tests.sh` prints one line per check and returns 1 when a check fails. Tests a to i are the tests of the task text. The author added j to z. The tester added the tests with longer names, and changed test q.

The run below: 2026-12-01 22:46:42 UTC on the agent machine (container on an AMD Ryzen 9 9950X, Linux 6.8.0-151, Ubuntu 22.04.5, glibc 2.35-0ubuntu3.14, gcc 11.4.0, 6 CPUs that other sessions share, user root). Load average of 1 minute before the run: 0.87. Result: all 59 checks passed in 171 s [Ref2]. The tested program file is the build of the final source (sha256 of `spsample.c` `98d92d43e33d581b`, of `build/spsample` `6c9feae0d18f2549`).

| Test | What it checks | Observed |
|---|---|---|
| build | The C files compile with `gcc -O2 -Wall -Wextra`. | No warning: the tool, the toy, `test-fault.so` and the two test builds. |
| a | 4 threads, 6 s, 40 samples. Every sampled rsp, fs_base and r15 equals the value that the toy printed. The read-out agrees. | 160 readings inside `kernel_fn` (4 threads x 40 samples), all equal. Read-out: rsp modulo 4096 = 3264, array offset 3520, fs_base modulo 4096 = 1600. |
| b | The same with `GLIBC_TUNABLES=glibc.rtld.optional_static_tls=1024`. | rsp modulo 4096: 3264 by default, 2752 with the setting. The frames lie 512 bytes lower (toward smaller addresses). fs_base modulo 4096 stays 1600. |
| c | Half of the threads start 2.5 s late. | 2 threads of the start are in all 40 samples. 2 late threads are in none of the 19 samples before their start and in all 17 samples after it. |
| d | Exit codes. | Toy with exit code 3: 3. Program ended by SIGUSR1 (signal 10): 138. Program file missing: 127. |
| e | SIGTERM to the tool. | The tool returned 143 after 1,059 ms of a 60 s toy. The toy process is gone (checked by process id). |
| f | Toy with a 1 kHz SIGALRM timer, 3 s. | The handler ran 3,000 times with the tool and 3,000 times without it. The traced run took 3.026 s. |
| g | The toy forks, tool with `-f`. | 2 processes, 40 readings inside `kernel_fn` each. The maps file holds both. Both are gone after the tool returned. |
| h | `kill -9` of the tool. | The tool ended with 137. The toy process of a 60 s run is gone within 2 s. |
| i | The same fixed work with and without the tool, 5 runs each, alternating. A traced run takes a sample every 5 ms (40 times the default rate). | Median wall time 2,104.8 ms without the tool (2,102.8 to 2,108.0) and 2,116.0 ms with it (2,113.1 to 2,137.5): +11.2 ms (+0.53 %). Work time that the toy measures itself: 2,080.3 ms and 2,089.8 ms: +9.5 ms (+0.46 %). 350 samples per run. |
| j | Threads that end during a sample: one thread starts and joins short threads all the time. A sample every 5 ms. | 23,865 short threads in 2.5 s. The 2 workers are in all 400 samples. Exit code 5 came through. |
| k | The first thread of the process ends immediately. | The 2 workers are in all 40 samples. Exit code 4 came through after 2,526 ms (toy of 2.5 s). |
| l | A thread that is not the first one calls exec. | Old program: 2 threads in the samples 0 to 14. New program (same process id, new load base): 2 threads in the samples 15 to 49. Exit code 6 came through. |
| m | SIGSTOP and SIGCONT to the toy. | Stopped for 1.3 s: CPU time of the toy 68 -> 68 clock ticks in 1 s. Then 60 ticks in 0.3 s after SIGCONT. The workers are in all 60 samples. Exit code 7 came through. |
| n | 6 threads sleep in `epoll_wait`. | Default: 9 threads read per sample, and `epoll_wait` returned EINTR 120 times (20 samples x 6 threads). `-r`: 2 threads read per sample, EINTR 0 times. |
| o | SIGINT from a terminal (Ctrl-C) and from `kill`. | The toy counted 1 SIGINT in both cases. |
| p | The tool under `strace -f` (another tracer holds the child). | The tool returned 125 and said "cannot trace the new process (PTRACE_SEIZE): Operation not permitted; the program was not started". The toy wrote nothing. |
| q | The third register read fails (made by `test-fault.so`). | The toy ran to its end (exit code 3). The table holds the 2 readings taken before. The tool returned 125 and said "cannot read the registers of thread ...: Input/output error: no more samples are taken, and the program runs on". |
| q2 | The second stop request fails with the error EIO. | The thread is left out of that sample only: 29 readings of 10 samples x 3 threads. The exit code 3 of the toy came through. |
| q3 | A resume call fails, so a thread would stay stopped. | The tool returned 125 after 304 ms and said "cannot resume thread ...: Input/output error; the traced processes are killed". The toy process of a 60 s run is gone. |
| r | The table cannot grow (file size limit of 1,024 bytes). | The toy ran to its end (exit code 3). The tool returned 125 and said "write to ... failed: File too large" and "the output ... is not complete". |
| r2 | The table cannot be written at the start (`/dev/full`). | The tool returned 125 and did not start the toy. |
| s | 81 threads: 4 run, 77 sleep. | 81 threads read in every one of the 20 samples, none left out. |
| u | `dd` with 4 million system calls. | Median of 3 runs: 275 ms without the tool, 275 ms with it. |
| v | A shell script with 3 commands, a pipeline and a background job, tool with `-f`. | The same output and exit code 6 with and without the tool. 3 processes were read. |
| w | The program ends and leaves a child behind, tool with `-f`. | The tool returned 5 after 5 ms, killed the child (`sleep 30`) and said so. |
| x | `kill -9` of the toy while a sample is taken every 2 ms. | The tool returned 137 within 8 ms. |
| y | The table is on disk after the last sample, while the toy still runs. | 1.5 s after the start: 16 lines (header and 5 samples x 3 threads) and 2 maps files. The toy ran for 4 s. |
| z | Without `-f` a forked process is not traced. | Default: `TracerPid` of the child is 0, and the child is not in the table. With `-f`: both processes are traced and in the table. |
| s64 | 65 threads: 4 spin, 30 sleep in `nanosleep`, 30 wait on a futex (the kernel object under a mutex), and the first thread. | Default: 65 threads read in every one of the 40 samples. No `nanosleep` returned early, and no futex wait returned EINTR. `-r`: 4 threads read per sample. |
| pipe | One thread waits in `read()` on a pipe for the whole run. | 4 threads read in every one of the 40 samples. The read got its byte at the end and returned no error. Exit code 12 came through. |
| dstate | One thread waits in `vfork` for 1.2 s (state `D`). | Default: 11 readings of that thread are left out and counted. The run took 3,028 ms for a toy of 3 s. The workers are in all 25 samples. `-r`: none left out. |
| exec2a | The first thread calls exec while 5 other threads live. | Old program in the samples 0 to 14, new program in the samples 15 to 49. Exit code 13 came through. |
| exec2b | The first thread has ended, and another thread calls exec. | Old program in the samples 0 to 14, new program in the samples 15 to 49. Exit code 14 came through. |
| exec2c | The program is reached through `sh` and `env` (two exec calls). | The 2 workers are in all 20 samples. Exit code 15 came through. |
| term1 | The toy handles SIGTERM and runs on. One SIGTERM goes to the tool. | The handler ran 1 time. The toy ran to its end (exit code 5). |
| term2 | The toy ignores SIGTERM. Tool with `-k 1`, SIGTERM to the tool. | The tool killed the toy 1,004 ms after the signal and returned 137. The table holds the 30 readings taken before. |
| term3 | The same toy under `timeout -k 1 1`. | `timeout` returned 137 after 2,003 ms. The toy process is gone. The table of the 5 samples was on disk before. |
| term4 | SIGTERM straight to the toy. | The tool returned 143 after 2 ms and wrote the table (8 readings). |
| fds | The tool with stderr closed, with stdout closed, and with all three streams closed. | The tool returned the exit code 3 of the toy three times. Each table holds its 16 lines of 25 columns. A program under a tool with closed stderr sees its stderr closed. |
| n0 | `-n 0`. | The toy did the same work (200,000,000 loop passes) and returned the same exit code 21 as without the tool. The table holds its header line only. |
| short | A program that ends before the first sample. 40 runs of a shell with a child process under samples every 10 us from the start (tool with `-f`). | The tool returned exit code 3 after 4 ms (first sample set to 5 s) with an empty table. Exit code 3 and a whole table in all 40 runs. |
| out | Two threads run outside the program file (vdso, C library). A second count checks all numbers of the read-out. | 150 readings: 60 inside `kernel_fn` and 90 outside every range (`libc.so.6` 60, `[vdso]` 30). The read-out and the second count agree on all numbers and on the load base. |
| nopie | A toy that is not position-independent. | Load base 0x0. 20 readings inside (2 threads x 10 samples). rsp modulo 4096 = 3264 as the toy printed. |
| census | Every ptrace request of the tool, from an strace log of the tool. | 20 samples of 5 threads: PTRACE_SEIZE 1, PTRACE_INTERRUPT 100, PTRACE_GETREGS 100, PTRACE_CONT 109. With `-n 0`: PTRACE_SEIZE 1, PTRACE_CONT 9. No other request. Every resume carried signal 0. |
| stop2a | 100 times SIGSTOP and SIGCONT to the toy at random moments, a sample every 2 ms. | The toy ran to its end (exit code 9). 1,464 samples, 8,777 readings, 1 left out. |
| stop2b | `kill -9` of the tool while SIGSTOP holds the toy. | All 3 threads of the toy were in state `t`. The toy process is gone within 2 s. |
| stop2c | SIGSTOP to the tool for 0.5 s, then SIGCONT. | The toy ran to its end (exit code 8), and the tool took all 30 samples. |
| rt1 | 2,000 queued signals with the values 1 to 2,000, a sample every 1 ms. | The handler ran 2,000 times, and the sum of the values is 2,001,000. So no signal was lost, and none came twice. |
| rt2 | SIGUSR1 to the tool. | The tool passed it on and lived on. The toy (no handler) ended by it, and the tool returned 138. |
| mem1 | The tool with first table sizes of 4 threads and 16 readings, 40 threads. | 40 threads read in every one of the 50 samples: 2,000 readings. |
| mem2 | `realloc` fails from a given call on (made by `test-fault.so`), for each of the three tables. | The tool said "no memory for ...: no more samples are taken, and the program runs on" each time. The toy ran to its end (exit code 3), and the tool then returned 125. |
| hang | The output file is a pipe that nobody reads. SIGTERM to the tool after the end of the toy. | 1 s after the end of the toy the tool still waited for its writer process. SIGTERM ended the wait after 2 ms. The tool returned 125. |
| limits1 | 10 times SIGCONT to a running toy with 4 threads in `epoll_wait` (limit 5). | `epoll_wait` returned EINTR 40 times under the tool and 0 times without it. |
| limits2 | 5 times SIGWINCH, which the toy ignores, to each of 4 threads in `epoll_wait` (limit 5). | `epoll_wait` returned EINTR 20 times under the tool and 0 times without it. |
| limits3 | 4 threads that run for a moment every ms, a sample every 1 ms for 3 s (limit 4). | With `-r`: EINTR 25 times in 2,925 samples x 4 threads (0.2 %). Without `-r`: 11,698 times. |
| rand1 | `kill -9` of the tool at 25 random moments of the first 150 ms (toy with a forked process, tool with `-f`). | No toy process was left in any run. |
| rand2 | SIGTERM to the tool at 25 random moments of the first 60 ms. | The tool returned 143 every time, and no toy process was left. |
| t | Nothing is left behind. | No spsample process and no toy process after all tests. |

More runs of the final source by the tester, not part of `run-tests.sh` (2026-12-01):

- **Sanitizers.** The tool built with `-fsanitize=address,undefined` and with first table sizes of 4 threads and 16 readings ran six cases: three cases like the tests j, l and s, and three load runs of 2 s with a sample every 0.5 ms (short threads, 1 kHz signals, sleeping threads, a forked process, exec, `vfork`, queued signals; one of them with `-r`). The sanitizers reported nothing, and every exit code came through.
- **Limit of readings.** The tool built with `-DMAX_READINGS=500ul` stopped sampling at 501 readings, said so, wrote the table, and returned the exit code 4 of the toy.
- **Read-out by hand.** For the table of test a of the run above, a shell loop with integer arithmetic gave: load base 0x5644b61e2000 (the lowest mapping of file offset 0; the executable mapping at 0x5644b61e4000 with file offset 0x2000 gives the same), `kernel_fn` at 0x5644b61e4ea0 to 0x5644b61e5037 in the process, 200 readings, 160 inside, 40 outside, 4 threads, 40 samples, rsp modulo 4096 = 3264 for all 160, (rsp + 256) modulo 4096 = 3520, fs_base modulo 4096 = 1600 for the 4 threads. The read-out prints the same numbers, and the toy printed the same load base.
- **As a normal user.** `run-tests.sh` ran as root. So the tester ran the tool as the user `nobody` (`setpriv --reuid=65534 --regid=65534 --clear-groups`), with the kernel setting `kernel.yama.ptrace_scope` = 1 as on delphi-3b35. Four runs gave the same results as for root: 10 samples with `-m` (6 threads read per sample, exit code 3, both maps files written), 10 samples with `-r` (2 threads read per sample, no EINTR), `kill -9` of the tool (the toy was gone 0.3 s later), and SIGTERM to the tool (143).
- **The set-user-ID rule**, also as the user `nobody`, with `test-suid.c` as a set-user-ID file of root. Without the tool the probe had the effective user id 0. As PROGRAM of the tool it had 65534: a traced program gets no extra rights. As a child of PROGRAM (a shell), and when a thread of PROGRAM started it with `posix_spawn`, it had 0 without `-f` and 65534 with `-f`. The case with `posix_spawn` and without `-f` also gave 0 while the tool took a sample every 1 ms with `-r`. So a helper like `fusermount3` keeps its rights under the tool without `-f`, and loses them with `-f`.
- **The tests against the first form of the tool.** The tester ran the final `run-tests.sh` on the tool source and the read-out as the author left them. 49 checks passed, and 8 failed: q, q2, term2, fds, out, rt2, mem2 and hang. The checks term3 and term4 did not run there, because the test stops after a failed term2. So the new checks can fail, and the first form passes the other new ones (s64, pipe, dstate, exec2, term1, n0, short, nopie, census, stop2, rt1, mem1, limits, rand).

## Measured stop time per sample

All values are from the run above on the agent machine [Ref2], if no other run is named. `python3 test-check.py times build/out-20261201T2246Z/<test>.tsv` prints them. Insufficient data for delphi-3b35: the first run there gives the values of that machine, in the last message of the tool and in the read-out.

| What | Value | Source |
|---|---|---|
| A running thread: from the stop request to the stop that the tool saw (`wait_ns`) | median 7.4 us, 95th percentile 8.0 us, max 10.8 us | test a, 160 readings inside `kernel_fn` |
| A running thread: held by the tool (`held_ns`) | median 7.1 us, 95th percentile 8.7 us, max 9.8 us | test a |
| A running thread: pause that the thread itself measured | est. 22.0 us per reading | test i: the pauses of the 4 threads grew from 115 ms to 146 ms per run, over 1,400 readings |
| One sample of 5 threads (4 run, 1 sleeps) | median 119 us, max 142 us | test a, first stop request to last resume |
| One sample of 81 threads (4 run, 77 sleep) | median 2,064 us, max 2,555 us | test s |
| One sample of 65 threads (4 run, 61 sleep) | median 2,602 us, max 3,065 us | test s64, default |
| One sample of 4 threads with `-r` (of 65 threads) | median 95 us, max 127 us | test s64, `-r` |
| One sample of 2 threads with `-r` | median 40 us, max 67 us | test n |
| Largest `held_ns` in the tables of the run (65,827 readings, without the two runs under strace) | 49.1 us, a worker of test j. No reading is above 50 us. | `build/out-20261201T2246Z/*.tsv` |

- The value of 22.0 us is an estimate. The threads of the toy see pauses of 115 ms per run without the tool (other work of the machine), and the stops add 31 ms.
- Not measured: an engine with 55 running threads. The tests may keep at most 6 threads busy. Est. from test a: 55 x 15 us = 0.8 ms for one sample with `-r`. During that time one thread at a time stands still.
- **One long hold, found by the tester, and its fix.** In the test run of 22:39 UTC one worker reading of test b was held for 2,696 us (1 of 65,852 readings; its wait time was 8.6 us). At that time the tool stored a reading in its table while the thread was held. The record of this reading was the first write to a new memory page of the table. A measurement with that form (12,000 readings, a sample every 5 ms): the 586 readings whose record reached a new page were held for median 8.1 us, the other 11,414 for median 6.8 us. The tool now stores the reading after the resume. Two measurements with the new form: 6.7 us against 6.8 us, and 6.8 us against 6.8 us. Hypothesis for the 2.7 ms: the kernel had to free memory for that page. What would confirm it: a trace of the page faults of the tool, which this account cannot take. What stays open: the tool can also lose its CPU while it holds a thread (limit 23).
- **Rare long holds when threads compete for CPUs** (measured by the author on 2026-12-01 with earlier forms of the tool, not repeated by the tester). In one test run one worker reading of test j was held for 1.04 ms (1 of 17,858 readings). Earlier forms of the tool showed values up to 3.1 ms. Hypothesis: the stopping thread lost its CPU to another runnable thread before it slept, and the kernel then makes the register read of the tool sleep for clock ticks of 1 ms [Ref8]. What supports it: the values are near 1 ms and its multiples, and they came in the tests where more threads than CPUs want to run. What would confirm it: a scheduler trace, which this account cannot take. The tool lowers the chance by reading a thread only after its stop notice. In a comparison under load (4 working threads, short threads and the tool on the 6 CPUs, a sample every 2 ms, 8 runs each) the form without this rule had 1 of 52,017 readings above 300 us (1,256 us), and the form with it had 0 of 52,641 (largest 96 us).
- In the three load runs with the sanitizer build (up to about 45 threads in 2 processes on the 6 CPUs, a sample every 0.5 ms) the tool left out 7 to 800 readings per run, and the largest wait time was 2.2 ms.

Other costs, measured:

- Every signal that the program receives costs one stop and one resume. All 3,000 signals of 3 s arrived (test f).
- A thread start with its end costs est. 31 us more: a short thread took 75 us without the tool and 106 us with it (median of 3 manual runs of 2 s each, by the author).
- System calls cost nothing that the test can see (test u: 275 ms and 275 ms).
- The tool wakes once per second while the program runs and nothing happens.

## Limits

1. **x86-64 Linux only.** PTRACE_SEIZE needs Linux 3.4, PTRACE_O_EXITKILL needs Linux 3.8.
2. **Without `-r` a sample interrupts sleeping system calls.** Most of them restart unseen: `nanosleep`, a futex wait and `read()` on a pipe do (tests s64 and pipe). `epoll_wait` and the other calls that signal(7) lists return EINTR to the program [Ref5]. Test n shows it. Use `-r` for an engine.
3. **With `-r` a thread that sleeps is never read.** A thread inside the attention kernel runs, so the read-out loses nothing.
4. **`-r` cannot protect every sleeping call.** The tool reads the state of a thread and then asks it to stop. A thread can go to sleep between the two. Test limits3: 4 threads that run for a moment every ms got EINTR from `epoll_wait` 25 times in 2,925 samples (0.2 % of samples x threads). Six runs of this kind on 2026-12-01 gave 4 to 66 times. A thread that runs all the time is not affected.
5. **Under the tool a signal wakes a thread even when the program ignores the signal.** The kernel reports every signal of a traced program to the tool first. An ignored signal (SIGCHLD of a child process, SIGWINCH) then costs one stop of one thread, and a sleeping `epoll_wait` of that thread returns EINTR (test limits2). SIGCONT to a running program stops every thread once and interrupts every sleeping `epoll_wait` (test limits1). `timeout` sends SIGCONT after its SIGTERM. The tool cannot avoid this.
6. **A stop request acts on a thread like a pending signal.** A system call that looks for pending signals can return early. Seen here: `epoll_wait`. Insufficient data for other calls of an engine (a long write to a socket, a driver call): a run of the engine with `strace -c` would list its calls. With `-r` only a thread in state `R` gets a request.
7. **Without `-f` the child processes of the program are not traced.** The tool does not read them, does not kill them when it fails, and the kernel does not kill them when the tool dies.
8. **With `-f` a traced child process gets no extra privilege at exec** [Ref7]. A set-user-ID helper, or one with file capabilities, fails. The same holds for PROGRAM itself with and without `-f`: check it with `ls -l` and `getcap`. A manual test as a normal user shows the rule for a set-user-ID file (see "Tests"). File capabilities are not tested.
9. **SIGKILL of the tool is SIGKILL of the program.** SIGKILL of the tool, or a crash of it, ends the program immediately without its own shutdown.
10. **A stopped tool holds the program at its next event.** After SIGSTOP to the tool alone, a thread of the program waits at its next signal or thread start until the tool continues, and so does a thread that calls exec. Threads that only compute continue (test stop2c). Ctrl-Z on a terminal stops the tool in this way, and it does not stop the program.
11. **Events cost time**: every signal, every thread start and every thread end of the program (values above).
12. **No second tracer.** gdb, strace or a crash handler that attaches cannot attach to the program while the tool runs.
13. **A thread in kernel code that cannot be interrupted is read late or left out** (a long driver call, a page fault that waits for the disk, `vfork`). The sample then lasts up to its time limit. The last message of the tool counts the readings that were left out (test dstate).
14. **A reading at the first or last instructions of a function shows an rsp that is not the frame value.** The read-out prints every value with its count, so such a reading is visible as a rare value.
15. **The read-out needs one load base per process.** A program that calls exec between the two maps files has two, and the script then fails. Give it one maps file.
16. **A maps copy is not atomic.** The kernel writes it line by line while the program runs. The copy takes the lock of the memory map of the program for reading, at the first and at the last sample.
17. **Exit code 125 is not unique.** A program can return 125 itself. The messages of the tool show which case it is.
18. **A signal that the shell set to "ignore" is not passed on.** A script that starts the tool with `&` gets SIGINT and SIGQUIT ignored by bash. Use SIGTERM there.
19. **`kill` to the whole process group reaches the program twice**: once from the sender and once from the tool. `timeout` sends its signal in this way.
20. **The program inherits the CPU set of the tool.** To give them different CPUs, put `taskset` or `numactl` for the program after `--`.
21. **A program can start a process that the tool does not trace even with `-f`**, with the clone flag CLONE_UNTRACED. Insufficient data on whether a tron program uses the flag: a search of the tron source for `CLONE_UNTRACED` would tell. The other way round: a process that the program makes with `clone` and an exit signal other than SIGCHLD is followed also without `-f` (read from the kernel source from memory, not tested).
22. **The toy needs gcc**: it reserves the register r15 with a global register variable.
23. **A reading can hold a thread for 1 ms or more.** Seen here: 2.7 ms for 1 of 65,852 readings of one test run (its cause is fixed, as far as the measurement shows), and none above 50 us in the final run without its two runs under strace (see "Measured stop time per sample"). Hypothesis for what stays: the tool loses its CPU while it holds a thread, when more threads than CPUs want to run. Let the tool have a CPU that the program does not use.
24. **A stderr that does not take the messages of the tool blocks the tool** (a full pipe). The tool writes a few lines per run. The program writes to the same stderr.
25. **The table is written after the last sample.** When the tool is killed with SIGKILL before that, the readings are lost. At most 1,000,000 readings are kept (200 bytes each).
26. **`run-tests.sh` ran as root in a container.** As a normal user the tester ran six cases by hand, not the whole script (see "Tests", "As a normal user").
27. **The stop times for delphi-3b35 are not measured**: Insufficient data until the first run there. Hypothesis: the pause of a thread is longer there than here, because the CPU of a stopped thread has no work for a moment and can enter a sleep state. Test i on that machine would measure the pause that a thread sees. The final review added the times of an earlier build of the tool on that machine (see "What the final review found").
28. **A sample can cut a core dump short** (found by the final review, test core of `review-tests.sh`). A core dump is the copy of the memory of a program that the kernel writes when a signal like SIGSEGV or SIGABRT ends the program. A tron engine ends in this way after a fault: its SIGSEGV handler prints the call stack and calls `abort` [Ref12]. On the agent machine the kernel sends the dump to a helper program through a pipe (the file `/proc/sys/kernel/core_pattern` names `apport`, the crash reporter of Ubuntu). Measured there with a toy of 65 threads, from the signal to the end of the toy process: 56 to 58 ms alone and under the tool without samples, 11 to 12 ms under samples of all threads (3 of 3 runs), and 56 to 61 ms under samples with `-r` (6 of 6 runs). So samples of all threads end the dump early. Hypothesis for the cause: a stop request acts on the thread that writes the dump like a pending signal, and the kernel then gives up its write to the pipe (Linux 6.8 source, `fs/pipe.c` and `fs/coredump.c`, quoted from memory). With `-r` that thread got no request in the test, because it slept. Hypothesis: a large dump of an engine keeps that thread running for longer, so `-r` does not protect it. Insufficient data on delphi-3b35: `cat /proc/sys/kernel/core_pattern` there tells whether a pipe is used. The program ends with the right signal in every case, and the lines that the engine wrote to its log before `abort` are not affected.

## What the tester found and changed (2026-12-01)

Severity words: "kills" = a path that ends the program without need. "wrong data" = the table or the read-out can be wrong. "perturbation" = the program is slowed or disturbed. "minor" = the rest.

| What was found | Severity | Status |
|---|---|---|
| A failed register read, a failed stop request, or a lack of memory for a table killed the program. | kills | Fixed: the tool stops sampling, and the program runs on (tests q, q2, mem2). |
| Hypothesis from the kernel source [Ref9], not seen in a run: a stop request to the first thread of a process fails with EIO at the moment when another thread calls exec. The tool killed the program on this error. | kills | Fixed: the thread is left out (test q2, made with `test-fault.so`). |
| SIGQUIT, SIGUSR1 or SIGUSR2 for the tool ended the tool, and the kernel then killed the program. rinzler has a handler for SIGUSR1 [Ref10]. | kills | Fixed: the tool passes them on (test rt2). |
| Not seen in a run: the tool could send SIGKILL to a process id that it did not trace any more (an entry of the list that is out of date, after an exec that failed half-way). | kills (another process) | Fixed: the tool asks the kernel first whether it traces the thread, and it drops the threads of the program at its exit. |
| With stderr closed, the messages of the tool landed in the table. | wrong data | Fixed (test fds). |
| The tool stored the reading in its table while the thread was held. | perturbation | Fixed (see "One long hold"). |
| No way to end a program that ignores SIGTERM, other than SIGKILL from outside. | minor | Added: `-k` (test term2). The other ways are in "Ending a run". |
| After the end of the program the tool waited for its output without end and took no signal. | minor | Fixed (test hang). |
| The read-out did not count the readings outside every range. | minor | Added (test out). |
| `/proc` was not checked. Without it `-r` reads no thread and says nothing. | minor | Fixed: checked before the start. |
| A maps copy that cannot be read was left out without a message. | minor | Fixed: a message. |
| The set-user-ID rule and a run as a normal user were not tested. | minor (test) | Tested by hand (see "Tests"). `test-suid.c` is the probe. |
| The check of the exec tests (tests l and exec2) failed when a sample fell between the starts of two new threads (seen once, for exec2a in the run of 22:31 UTC). | minor (test) | Fixed in `test-check.py`. |
| `-r` cannot protect every sleeping call, and a signal that the program ignores wakes a thread. | perturbation | Open. The tool cannot avoid it. Limits 4 and 5, with their tests. |

## What the final review found (2026-12-01)

A third session (the final reviewer) read `spsample.c` again, ran `run-tests.sh` once more, and ran the new tests of `review-tests.sh`. It found no path that hangs the program, leaves it stopped, or leaves it without the tool. It did not change the tool: `spsample.c` still has sha256 `98d92d43e33d581b`, and the new build is the same file as before (`build/spsample`, sha256 `6c9feae0d18f2549`).

**`run-tests.sh` again** (2026-12-01 23:16:36 UTC, load average of 1 minute before the run 0.15): all 59 checks passed in 172 s. They are the same 59 checks as in `test-log.txt`, and every one has the same result (PASS) [Ref13]. Test a: wait time median 8.0 us, held time median 6.6 us. Test i: est. 22.6 us pause per reading, measured by the thread. The largest held time in the tables of this run is 87.1 us (1 of 65,625 readings, test rt1), against 49.1 us in the tester's run.

**`review-tests.sh`** (2026-12-01 23:34:21 UTC, load average 0.11): all 11 checks passed in 47 s [Ref14].

| Test | What it checks | Observed |
|---|---|---|
| core | SIGSEGV or SIGABRT goes to a toy of 65 threads, 3 runs per case. During the dump the kernel parks every other thread, and no stop request is answered. | The tool returned 139 (SIGSEGV) or 134 (SIGABRT) every time and left no process. Time from the signal to the end of the toy: 56 to 58 ms alone, 56 to 58 ms under the tool without samples, 11 to 12 ms under samples of all threads every 2 ms, 56 to 61 ms under samples with `-r`. See limit 28. |
| big | 1,105 threads (4 run, 1,101 sleep) with the normal build. Its lists start with room for 1,024 threads. | Every thread was read in all 8 samples (8,840 readings, none left out). One sample took median 41 ms. With `-r`: 4 threads per sample, no EINTR. |
| stopr | 50 times SIGSTOP and SIGCONT to the toy while the tool samples with `-r` every 2 ms. | The toy ran to its end (exit code 9). 1,462 samples, none left out. |
| share | The tool and one spinning thread on two CPUs, and on the same CPU. 500 samples each. | Two CPUs: held time median 7.5 us, max 13.2 us. Same CPU: wait time median 31.9 us, and 8 readings show a held time of up to 2.9 ms. The thread itself saw no pause of 1 ms or more: 499 pauses of 50 to 100 us and 4 pauses of 100 to 1,000 us. So on a shared CPU the column `held_ns` can show time in which the thread already ran (the resume call wakes the thread, and the thread takes the CPU from the tool before the tool reads the clock). |
| tmo | `timeout` ends a run of a toy that counts SIGTERM, 5 runs with and 5 without `--foreground`. | The handler ran 1 time in all 10 runs. So the two copies of the signal (limit 19) arrived as one here. |

By hand, not part of a script:

- An output path that cannot be opened (a folder that does not exist, and a folder without write permission as the user `nobody`) gave exit code 125 and the message "cannot write ...", and the toy did not start.
- Without `-f`, a child process that the program left behind (`sleep 4`) ran on untraced after the tool had returned the exit code 5 of the program.
- SIGKILL to the tool 3, 6 and 9 ms after SIGSEGV to the toy (during the core dump, tool with `-r`): the toy process was gone within 6 ms in all 3 runs.
- The tool built with `-fsanitize=address,undefined` ran four cases: 1,105 threads without `-r`, 1,105 threads with `-r` and short threads under a sample every 1 ms, and a core dump (SIGABRT) with and without `-r`. The sanitizers reported nothing, and the exit codes 17, 17, 134 and 134 came through.

**Times of an engine on delphi-3b35, from the stored tables of an earlier build.** The coordinator ran 6 runtron runs under the build of 21:08 UTC (`../sampler-c/spsample.c`, sha256 `53dabe3fc8d923c6`, with `-r`) [Ref15]. That build uses the same three ptrace requests per reading. It differs in two points: it looked for the stop with `waitpid` in a loop, and it stored the reading while the thread was held. `python3 test-check.py times` on its 6 tables (29,729 readings, 72 to 79 samples per run, 50 to 65 threads read per sample):

- One sample lasted median 0.93 to 1.16 ms (by run). One thread at a time stood still.
- Wait time: median 4.9 to 6.1 us (by run). Held time over all 6 tables: median 2.6 us, 95th percentile 6.6 us, 99th percentile 13.1 us, max 220.8 us.
- The longest held time of every run (171 to 221 us) is the reading with the index 1,024. At that reading the earlier build enlarged its table while the thread was held. The final build stores a reading after the resume, so this cause is removed. Insufficient data on the final build on that machine: its first run gives the values.
- Once or twice per run the first thread (name `96/1-Main`) needed 40 to 97 ms to stop. The tool printed its state as `R` when it left it out. Hypothesis: it was inside a long kernel call. No thread is held during that wait.
- In the run `P__m__amxoff__default` the first reading inside the attention kernel came 11.75 s after the start of the tool. `spsample-summary.py` reads this table like the coordinator's `p-positions.py`: 383 readings of 49 threads inside the kernel, rsp modulo 4,096 = 512, both arrays at offset 1,984.

**Command line for a runtron run of about 100 s** (the wrap field of a spec line, as in `../specs/P.spec`): `spsample -r -m -o <table> -d 12 -i 500 -n 176 --`. The first sample comes 12 s after the start, the last one at 99.5 s. Expected from the times above: est. 0.9 to 1.5 ms per sample for 60 to 80 running threads (median 14.5 to 18.1 us per thread and sample in the 6 tables, with a median of 64 threads read per sample).

**Open after the final review:**

- Limit 28 (a sample can cut a core dump short).
- The final build has not run on an engine yet. The 13 engine runs of 2026-12-01 used the earlier build.
- The child process that writes the table does not ask the file system to store the data (`fsync`). Hypothesis: on a network file system a write error at that moment is not reported, and the table is cut without a message. Check after a run: the table has one line more than the number of readings in the last message of the tool.
- A signal for the tool in the moment after the end of the program ends the write of the table (exit code 125). This is the rule of test hang.

## References

- [Ref1] ptrace(2), Linux manual page: PTRACE_SEIZE, PTRACE_INTERRUPT, PTRACE_LISTEN, PTRACE_O_EXITKILL, the section on execve under ptrace. https://man7.org/linux/man-pages/man2/ptrace.2.html
- [Ref2] `test-log.txt`: the output of `bash run-tests.sh` of 2026-12-01 22:46:42 UTC. The outputs of the single tests are in `build/out-20261201T2246Z/`.
- [Ref3] `../../amd-fix-20261128/kernel-pair.py`: functions `kernel_symbol`, `listing`, `frame`, `dot_loop`, `array_access`.
- [Ref4] `../sampler-patch.py`: the coordinator's two changes (forks only with `-f`, general registers in the table), with the reason for the first one.
- [Ref5] signal(7), Linux manual page, section "Interruption of system calls and library functions by stop signals". https://man7.org/linux/man-pages/man7/signal.7.html
- [Ref6] `nm -D --undefined-only` of the rinzler file of `swdbuild.m-d78690db` (run by the author): it imports `epoll_wait`, `fork`, `posix_spawnp`, `popen` and `fuse_mount`. Its FUSE library `libfuse3.so.3.17.4` holds the strings `fusermount_posix_spawn` and `/usr/local/bin/fusermount3`.
- [Ref7] execve(2), Linux manual page: the set-user-ID and set-group-ID bits and the file capabilities are ignored when the calling process is being ptraced. https://man7.org/linux/man-pages/man2/execve.2.html
- [Ref8] Linux 6.8 source, `kernel/signal.c`, function `ptrace_stop`: the comment on the tracer that sleeps "for a delay of one HZ tick" when the stopping thread is preempted before it sleeps. `kernel/sched/core.c`, function `wait_task_inactive`: the sleep itself. Quoted from memory of the source, not read on this machine.
- [Ref9] Linux 6.8 source, `kernel/signal.c`: function `sig_ignored` (a traced thread also gets the signals that it ignores), function `prepare_signal` (SIGCONT makes every seized thread report a stop), and `kernel/ptrace.c`, request PTRACE_INTERRUPT (it returns EIO when the thread is being removed). Quoted from memory of the source. The tests limits1 and limits2 show the first two effects on this machine.
- [Ref10] The tron source in `/home/jhan/workspace/tron` (commit `e6c53ba70a`, which can be older than the tested builds): `src/rinzler.cpp` lines 4108 and 4798 (the handler of SIGINT and SIGTERM stores the signal number, and a timer of 100 ms acts on it), `src/pos/perf.cpp` line 243 (a handler for SIGUSR1).
- [Ref11] The same source tree, `gen_sst_round3/_deps/trantor-src/trantor/net/inner/poller/EpollPoller.cc` line 102: the event loop of the HTTP library logs every error of `epoll_wait` except EINTR, and goes on.
- [Ref12] The same source tree, `src/common/backtrace.cpp` lines 38 to 53: the handler of SIGSEGV logs the call stack and calls `abort`.
- [Ref13] `test-log-review.txt`: the output of `bash run-tests.sh` of 2026-12-01 23:16:36 UTC. The outputs of the single tests are in `build/out/`.
- [Ref14] `test-log-review-extra.txt`: the output of `CORE_REPEATS=3 bash review-tests.sh` of 2026-12-01 23:34:21 UTC. The outputs of the single tests are in `build/review-out/`.
- [Ref15] `../../results/pr5666-intel-amd-20261201/delphi-3b35/sp/P__*.tsv` (the tables) and `../../results/pr5666-intel-amd-20261201/delphi-3b35/rt/P__*.log` (the run logs with the messages of the tool). The coordinator's README (`../README.md`, rows of 2026-12-01 21:15 and 22:07 UTC) names the build.

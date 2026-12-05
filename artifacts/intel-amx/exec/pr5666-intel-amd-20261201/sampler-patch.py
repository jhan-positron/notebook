#!/usr/bin/env python3
"""pr5666-intel-amd-20261201: two changes of the coordinator to sampler/spsample.c after the builder's work.

1. Forks are not followed by default. The engines of tron (runtron and rinzler) start the helper fusermount3 for
   their statistics mount. That helper is a setuid program, and the kernel gives a traced process no extra
   privilege at exec. A traced helper would fail to mount. Default options: PTRACE_O_TRACECLONE (threads),
   PTRACE_O_TRACEEXEC, PTRACE_O_EXITKILL. The new option -f adds PTRACE_O_TRACEFORK and PTRACE_O_TRACEVFORK.
2. Every output line also holds the general registers (rax, rbx, rcx, rdx, rsi, rdi, rbp, r8 to r15), after the
   column stop_ns. Inside the dot-product loop of the attention kernel the registers hold the addresses of the two
   work arrays.
The script changes the file in place and fails when a text that it replaces is not there exactly once.
Usage: sampler-patch.py <path of spsample.c>
"""
import sys

p = sys.argv[1]
s = open(p).read()


def rep(a, b, count=1):
    global s
    if s.count(a) != count:
        raise SystemExit("expected %d x %r, found %d" % (count, a[:70], s.count(a)))
    s = s.replace(a, b)


rep('''#define TRACE_OPTIONS (PTRACE_O_TRACECLONE | PTRACE_O_TRACEFORK | PTRACE_O_TRACEVFORK | PTRACE_O_TRACEEXEC | \\
		       PTRACE_O_EXITKILL)
''', '''/*
 * Threads (clone) are always followed. Processes that the program forks are followed only with -f: a traced
 * process gets no extra privilege at exec, so a setuid helper of the program (fusermount3 of the tron engines)
 * would fail under the tool.
 */
#define TRACE_OPTIONS_BASE (PTRACE_O_TRACECLONE | PTRACE_O_TRACEEXEC | PTRACE_O_EXITKILL)
#define TRACE_OPTIONS_FORK (PTRACE_O_TRACEFORK | PTRACE_O_TRACEVFORK)
static long trace_options = TRACE_OPTIONS_BASE;

/* The general registers that every output line holds after stop_ns, in this order. */
#define NGPR 15
static const char *const gpr_name[NGPR] = { "rax", "rbx", "rcx", "rdx", "rsi", "rdi", "rbp", "r8", "r9", "r10",
					    "r11", "r12", "r13", "r14", "r15" };
''')
rep('''	uint64_t t_ns, rip, rsp, fs_base, t_req, stop_ns;
};''', '''	uint64_t t_ns, rip, rsp, fs_base, t_req, stop_ns;
	uint64_t gpr[NGPR];
};''')
rep('''	r->fs_base = regs.fs_base;
''', '''	r->fs_base = regs.fs_base;
	r->gpr[0] = regs.rax; r->gpr[1] = regs.rbx; r->gpr[2] = regs.rcx; r->gpr[3] = regs.rdx;
	r->gpr[4] = regs.rsi; r->gpr[5] = regs.rdi; r->gpr[6] = regs.rbp; r->gpr[7] = regs.r8;
	r->gpr[8] = regs.r9; r->gpr[9] = regs.r10; r->gpr[10] = regs.r11; r->gpr[11] = regs.r12;
	r->gpr[12] = regs.r13; r->gpr[13] = regs.r14; r->gpr[14] = regs.r15;
''')
rep('''		if (fprintf(out, "%d\\t%" PRIu64 "\\t%d\\t%d\\t%s\\t0x%" PRIx64 "\\t0x%" PRIx64 "\\t0x%" PRIx64 "\\t%" PRIu64 "\\n",
			    sample, r->t_ns, (int)r->pid, (int)r->tid, r->comm, r->rip, r->rsp, r->fs_base,
			    r->stop_ns) < 0)
			out_error("write to");
''', '''		size_t g;

		if (fprintf(out, "%d\\t%" PRIu64 "\\t%d\\t%d\\t%s\\t0x%" PRIx64 "\\t0x%" PRIx64 "\\t0x%" PRIx64 "\\t%" PRIu64,
			    sample, r->t_ns, (int)r->pid, (int)r->tid, r->comm, r->rip, r->rsp, r->fs_base,
			    r->stop_ns) < 0)
			out_error("write to");
		for (g = 0; g < NGPR; g++)
			if (fprintf(out, "\\t0x%" PRIx64, r->gpr[g]) < 0)
				out_error("write to");
		if (fputc('\\n', out) == EOF)
			out_error("write to");
''')
rep('''	if (!out || fputs("sample\\tt_ns\\tpid\\ttid\\tcomm\\trip\\trsp\\tfs_base\\tstop_ns\\n", out) < 0 || fflush(out) != 0) {''',
    '''	if (out && fputs("sample\\tt_ns\\tpid\\ttid\\tcomm\\trip\\trsp\\tfs_base\\tstop_ns", out) >= 0) {
		size_t g;

		for (g = 0; g < NGPR; g++)
			fprintf(out, "\\t%s", gpr_name[g]);
		fputc('\\n', out);
	}
	if (!out || ferror(out) || fflush(out) != 0) {''')
rep('''if (ptrace(PTRACE_SEIZE, child_pid, 0, (void *)(long)TRACE_OPTIONS) < 0) {''',
    '''if (ptrace(PTRACE_SEIZE, child_pid, 0, (void *)trace_options) < 0) {''')
rep('''"+o:d:i:n:mr"''', '''"+o:d:i:n:mrf"''')
rep('''		case 'r': opt_running = 1; break;
''', '''		case 'r': opt_running = 1; break;
		case 'f': trace_options |= TRACE_OPTIONS_FORK; break;
''')
rep('''[-m] [-r] -- PROGRAM ARGS...\\n"''', '''[-m] [-r] [-f] -- PROGRAM ARGS...\\n"''')
rep('''		      "exit code: the exit code of PROGRAM''', '''		      "  -f          also follow the processes that the program forks (default: threads only; a traced\\n"
		      "              process cannot run a setuid helper with its privilege)\\n"
		      "exit code: the exit code of PROGRAM''')
rep(''' * Usage: spsample -o OUT.tsv [-d FIRST_DELAY_S] [-i INTERVAL_MS] [-n COUNT] [-m] [-r] -- PROGRAM ARGS...''',
    ''' * Usage: spsample -o OUT.tsv [-d FIRST_DELAY_S] [-i INTERVAL_MS] [-n COUNT] [-m] [-r] [-f] -- PROGRAM ARGS...''')
open(p, "w").write(s)
print("patched", p)

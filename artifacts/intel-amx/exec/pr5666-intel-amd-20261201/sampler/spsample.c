/*
 * spsample: start a program and read the registers rip, rsp and fs_base of its threads at chosen times.
 *
 * Usage: spsample -o OUT.tsv [-d FIRST_DELAY_S] [-i INTERVAL_MS] [-n COUNT] [-m] [-r] [-f] [-k GRACE_S]
 *                 -- PROGRAM ARGS...
 *
 * The tool starts PROGRAM as its child and traces it with ptrace (the kernel interface of debuggers). After
 * FIRST_DELAY_S seconds it takes COUNT samples, INTERVAL_MS apart. One sample visits every thread once: it stops
 * the thread, reads its registers, and lets the thread run again. Between samples the program runs at full
 * speed. The tool then keeps tracing until the program ends, and returns the exit code of the program.
 *
 * Design, tests and limits: README.md in this folder.
 *
 * Build: gcc -O2 -Wall -Wextra -o spsample spsample.c
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <signal.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <sys/ptrace.h>
#include <sys/syscall.h>
#include <sys/types.h>
#include <sys/user.h>
#include <sys/wait.h>

/* Exit code of the tool when the tool itself fails (the same value as timeout(1) and env(1) use). */
#define EXIT_TOOL 125

/*
 * After a stop request the tool waits for the notice of the stop (SIGCHLD). For SPIN_NS it waits without sleeping
 * (the notice of a running thread comes within about 10 us), then it sleeps. THREAD_WAIT_NS after the request it
 * goes on to the next thread. A thread that stops later is still read, up to the time limit of the sample.
 */
#ifndef SPIN_NS
#define SPIN_NS 20000ull
#endif
#define THREAD_WAIT_NS 100000ull

/* A thread that has not stopped this long after the start of its sample is left out of the sample. */
#define SAMPLE_LIMIT_MAX_NS 100000000ull

/* Without any notice the tool still looks for events this often, so a lost notice cannot hold a thread for long. */
#define IDLE_LOOK_NS 1000000000ull

/* The readings stay in memory until the last sample (200 bytes each). At this number the tool stops sampling. */
#ifndef MAX_READINGS
#define MAX_READINGS 1000000ul
#endif

/*
 * The tables grow by doubling. Their first sizes are allocated before the program starts, so a machine without
 * memory stops the tool there. When a table cannot grow later, the tool stops sampling and goes on tracing: a
 * lack of memory must not end the program.
 */
#ifndef FIRST_THREADS
#define FIRST_THREADS 1024
#endif
#ifndef FIRST_READINGS
#define FIRST_READINGS 4096
#endif

/*
 * Threads (clone) are always followed. Processes that the program forks are followed only with -f: the kernel
 * gives a traced process no extra privilege at exec, so a set-user-ID helper of the program (fusermount3 of the
 * tron engines) would fail under the tool.
 */
#define TRACE_OPTIONS_BASE (PTRACE_O_TRACECLONE | PTRACE_O_TRACEEXEC | PTRACE_O_EXITKILL)
#define TRACE_OPTIONS_FORK (PTRACE_O_TRACEFORK | PTRACE_O_TRACEVFORK)

/* The general registers that every line of the table holds after the two times, in this order. */
#define NGPR 15
static const char *const gpr_name[NGPR] = { "rax", "rbx", "rcx", "rdx", "rsi", "rdi", "rbp", "r8", "r9", "r10",
					    "r11", "r12", "r13", "r14", "r15" };

struct thr {
	pid_t tid;
	pid_t tgid;		/* the process of the thread */
	int want;		/* a stop request of the open sample waits for the stop of this thread */
	int ended;		/* the thread has ended, and the kernel reports its exit later (see close_sample) */
	uint64_t t_req;		/* time of the stop request */
};

struct rec {
	int sample;
	pid_t pid, tid;
	char comm[20];
	uint64_t t_ns, rip, rsp, fs_base;
	uint64_t wait_ns;	/* from the stop request until the tool saw the stop */
	uint64_t held_ns;	/* from then until the resume call returned */
	uint64_t gpr[NGPR];
};

struct maps_copy {
	int sample;
	pid_t pid;
	char *text;
	size_t len;
};

static struct thr *thr;		/* the threads that the tool traces and that have not reported their exit */
static size_t nthr, thr_cap;
static size_t nwant;		/* threads with want != 0 */
static pid_t *tids;		/* the thread ids of the list at the start of a sample */
static size_t tids_cap;

static struct rec *rec;		/* all readings */
static size_t nrec, rec_cap;
static struct maps_copy *maps;
static size_t nmaps;

static pid_t child_pid;		/* the program */
static int child_done, child_status;
static sigset_t wait_set;	/* the signals that the tool waits for: SIGCHLD and the forwarded ones */

static FILE *out;
static const char *out_path;
static pid_t writer_pid;	/* the child process that writes the output files while the tool goes on tracing */
static int output_state;	/* 0 = not written, 1 = written, -1 = the write failed */
static int more_events;		/* drain stopped at its limit: events wait although their notice is taken */
static int sampling_failed;	/* a table could not grow, or a register read failed: no more samples are taken */
static int end_signal;		/* a signal that asks the tool to end arrived after the program had ended */
static int opt_maps, opt_running;
static long trace_options = TRACE_OPTIONS_BASE;
static uint64_t t_start, n_missed, n_request_errors;
static uint64_t grace_ns;	/* -k: the time that the program gets after a signal that asks it to end */
static uint64_t kill_at;	/* the tool kills the program at this time (0 = no such time is set) */

static uint64_t now_ns(void)
{
	struct timespec ts;

	clock_gettime(CLOCK_MONOTONIC, &ts);
	return (uint64_t)ts.tv_sec * 1000000000ull + (uint64_t)ts.tv_nsec;
}

static void note(const char *fmt, ...)
{
	va_list ap;

	fputs("spsample: ", stderr);
	va_start(ap, fmt);
	vfprintf(stderr, fmt, ap);
	va_end(ap);
	fputc('\n', stderr);
}

/*
 * Write the table and the copies of /proc/<pid>/maps. Returns 0 when every write succeeded.
 *
 * A file write can block for a long time (a network file system). The tool must handle the events of the traced
 * threads without delay, so it writes no file while the program runs: after the last sample a child process
 * writes the files (start_writer). The tool itself writes them only when the program has ended before that.
 */
static int write_output(void)
{
	size_t i, j, len = strlen(out_path);
	char path[4096];
	int bad = 0;
	FILE *f;

	for (i = 0; i < nrec; i++) {
		const struct rec *r = &rec[i];

		fprintf(out, "%d\t%" PRIu64 "\t%d\t%d\t%s\t0x%" PRIx64 "\t0x%" PRIx64 "\t0x%" PRIx64 "\t%" PRIu64
			"\t%" PRIu64, r->sample, r->t_ns, (int)r->pid, (int)r->tid, r->comm, r->rip, r->rsp,
			r->fs_base, r->wait_ns, r->held_ns);
		for (j = 0; j < NGPR; j++)
			fprintf(out, "\t0x%" PRIx64, r->gpr[j]);
		fputc('\n', out);
	}
	if (fflush(out) != 0 || ferror(out)) {
		note("write to %s failed: %s", out_path, strerror(errno));
		bad = 1;
	}
	if (len > 4 && strcmp(out_path + len - 4, ".tsv") == 0)
		len -= 4;
	for (i = 0; i < nmaps; i = j) {		/* one file per sample, with one part per process */
		snprintf(path, sizeof path, "%.*s.maps.%d", (int)len, out_path, maps[i].sample);
		f = fopen(path, "we");
		for (j = i; j < nmaps && maps[j].sample == maps[i].sample; j++) {
			if (!f)
				continue;
			fprintf(f, "# pid %d\n", (int)maps[j].pid);
			fwrite(maps[j].text, 1, maps[j].len, f);
		}
		if (!f || (ferror(f) | fclose(f))) {
			note("write to %s failed: %s", path, strerror(errno));
			bad = 1;
		}
	}
	return bad;
}

/*
 * SIGKILL to every traced process. A thread id of the list could be out of date, and the kernel could have given
 * the number to a process of somebody else. So the tool first asks the kernel whether it traces the thread now:
 * PTRACE_INTERRUPT succeeds only for a thread that this process traces. SIGKILL to one thread ends its process.
 * The program itself is the child of the tool: its number stays reserved until the tool has taken its exit status.
 */
static void kill_traced(void)
{
	size_t i;

	for (i = 0; i < nthr; i++)
		if (thr[i].tid > 1 && ptrace(PTRACE_INTERRUPT, thr[i].tid, 0, 0) == 0)
			syscall(SYS_tkill, thr[i].tid, SIGKILL);
	if (child_pid > 1 && !child_done)
		kill(child_pid, SIGKILL);
}

/*
 * The tool cannot go on. It must not leave a traced process behind, so it kills them all. The kernel does the
 * same for every traced process when the tool ends (PTRACE_O_EXITKILL).
 */
static void die(const char *fmt, ...)
{
	va_list ap;

	fputs("spsample: ", stderr);
	va_start(ap, fmt);
	vfprintf(stderr, fmt, ap);
	va_end(ap);
	fputs("; the traced processes are killed\n", stderr);
	kill_traced();
	if (out && !writer_pid && output_state == 0)
		write_output();		/* keep the readings that were taken */
	exit(EXIT_TOOL);
}

/* Double a table (or give it its first size). Returns NULL when no memory is left: the old table then stays. */
static void *grow(void *p, size_t *cap, size_t size, size_t first)
{
	size_t n = *cap ? 2 * *cap : first;

	p = realloc(p, n * size);
	if (p)
		*cap = n;
	return p;
}

/*
 * The tool cannot take more samples: a table cannot grow, or a register read failed. It goes on tracing, so the
 * program is not disturbed and runs to its end. The tool then returns EXIT_TOOL, because samples are missing.
 */
static void stop_sampling(const char *fmt, ...)
{
	va_list ap;

	if (!sampling_failed) {
		fputs("spsample: ", stderr);
		va_start(ap, fmt);
		vfprintf(stderr, fmt, ap);
		va_end(ap);
		fputs(": no more samples are taken, and the program runs on\n", stderr);
	}
	sampling_failed = 1;
}

static struct thr *thr_find(pid_t tid)
{
	size_t i;

	for (i = 0; i < nthr; i++)
		if (thr[i].tid == tid)
			return &thr[i];
	return NULL;
}

static void thr_del(struct thr *t)
{
	if (t->want)
		nwant--;
	*t = thr[--nthr];
}

/* Returns NULL when the list cannot grow. The caller then resumes the thread, and the tool never reads it. */
static struct thr *thr_add(pid_t tid, pid_t tgid)
{
	struct thr *p;

	if (nthr == thr_cap) {
		p = grow(thr, &thr_cap, sizeof *thr, FIRST_THREADS);
		if (!p) {
			stop_sampling("no memory for the list of threads");
			return NULL;
		}
		thr = p;
	}
	memset(&thr[nthr], 0, sizeof *thr);
	thr[nthr].tid = tid;
	thr[nthr].tgid = tgid;
	return &thr[nthr++];
}

/* Read a small file of /proc into buf (with a 0 at the end). Returns the number of bytes, or -1. */
static ssize_t read_proc(const char *path, char *buf, size_t size)
{
	ssize_t n;
	int fd;

	fd = open(path, O_RDONLY | O_CLOEXEC);
	if (fd < 0)
		return -1;
	do
		n = read(fd, buf, size - 1);
	while (n < 0 && errno == EINTR);
	close(fd);
	if (n < 0)
		return -1;
	buf[n] = 0;
	return n;
}

/* The process of a thread, from /proc/<tid>/status. The thread id itself when the file cannot be read. */
static pid_t read_tgid(pid_t tid)
{
	char path[64], buf[2048], *p;
	int tgid;

	snprintf(path, sizeof path, "/proc/%d/status", (int)tid);
	if (read_proc(path, buf, sizeof buf) > 0) {
		p = strstr(buf, "\nTgid:");
		if (p && sscanf(p, "\nTgid: %d", &tgid) == 1 && tgid > 1)
			return tgid;
	}
	return tid;
}

/* The state letter of a thread from /proc (R = runs or waits for a CPU, S = sleeps, Z = ended), or 0. */
static char task_state(const struct thr *t)
{
	char path[64], buf[512], *p;

	snprintf(path, sizeof path, "/proc/%d/task/%d/stat", (int)t->tgid, (int)t->tid);
	if (read_proc(path, buf, sizeof buf) <= 0)
		return 0;
	p = strrchr(buf, ')');		/* the thread name can hold any character, so search from the end */
	return (p && p[1] == ' ') ? p[2] : 0;
}

static void read_comm(struct rec *r)
{
	char path[64];
	size_t i;

	snprintf(path, sizeof path, "/proc/%d/task/%d/comm", (int)r->pid, (int)r->tid);
	if (read_proc(path, r->comm, sizeof r->comm) <= 0) {
		strcpy(r->comm, "?");	/* the thread has ended meanwhile */
		return;
	}
	r->comm[strcspn(r->comm, "\n")] = 0;
	for (i = 0; r->comm[i]; i++)	/* keep the table readable: no tab and no control character in a field */
		if ((unsigned char)r->comm[i] < 0x20 || r->comm[i] == 0x7f)
			r->comm[i] = '?';
}

/* Keep a copy of /proc/<pid>/maps of every traced process in memory. write_output writes the copies. */
static void copy_maps(int sample)
{
	struct maps_copy *list;
	size_t i, j, cap, len;
	char path[64];
	char *text, *more;
	ssize_t n;
	int fd;

	for (i = 0; i < nthr; i++) {
		for (j = 0; j < i; j++)
			if (thr[j].tgid == thr[i].tgid)
				break;
		if (j < i)
			continue;	/* this process is copied already */
		snprintf(path, sizeof path, "/proc/%d/maps", (int)thr[i].tgid);
		fd = open(path, O_RDONLY | O_CLOEXEC);
		if (fd < 0) {
			if (errno != ENOENT && errno != ESRCH)	/* these two mean: the process has ended */
				note("sample %d: cannot open %s: %s; the read-out needs this copy", sample, path,
				     strerror(errno));
			continue;
		}
		cap = 1 << 16;
		len = 0;
		n = 0;
		text = malloc(cap);
		list = realloc(maps, (nmaps + 1) * sizeof *maps);
		if (list)
			maps = list;
		while (text && list) {
			if (len == cap) {
				more = realloc(text, 2 * cap);
				if (!more) {
					free(text);
					text = NULL;
					break;
				}
				text = more;
				cap *= 2;
			}
			n = read(fd, text + len, cap - len);
			if (n > 0)
				len += (size_t)n;
			else if (n == 0 || errno != EINTR)
				break;
		}
		if (n < 0 && errno != ESRCH)
			note("sample %d: cannot read %s: %s; the copy is not complete", sample, path, strerror(errno));
		close(fd);
		if (!text || !list) {	/* the copy is left out: a lack of memory must not end the program */
			free(text);
			note("sample %d: no memory for the copy of %s", sample, path);
			continue;
		}
		maps[nmaps].sample = sample;
		maps[nmaps].pid = thr[i].tgid;
		maps[nmaps].len = len;
		maps[nmaps++].text = text;
	}
}

/* Let a stopped thread run again. ESRCH means that the thread was killed meanwhile: its exit is reported later. */
static void resume(pid_t tid, enum __ptrace_request req, int sig)
{
	if (ptrace(req, tid, 0, (void *)(long)sig) < 0 && errno != ESRCH)
		die("cannot resume thread %d (request %d, signal %d): %s", (int)tid, (int)req, sig, strerror(errno));
}

/*
 * Read the registers of a stopped thread into *regs. Returns 1, or 0 when there is no reading: the thread was
 * killed (ESRCH), or the read failed for a reason that the tool does not know. The caller resumes the thread in
 * every case. A failed read is no reason to end the program.
 */
static int read_registers(struct thr *t, struct user_regs_struct *regs)
{
	t->want = 0;
	nwant--;
	if (ptrace(PTRACE_GETREGS, t->tid, 0, regs) < 0) {
		if (errno != ESRCH)
			stop_sampling("cannot read the registers of thread %d: %s", (int)t->tid, strerror(errno));
		return 0;
	}
	return 1;
}

/*
 * Put a reading into the table. The caller has resumed the thread before: growing the table, and the first write
 * to a new memory page of it, take time that must not be added to the stop of a thread.
 */
static void add_reading(int sample, pid_t tgid, pid_t tid, const struct user_regs_struct *regs, uint64_t t_req,
			uint64_t t_seen, uint64_t t_resumed)
{
	struct rec *r;

	if (nrec == rec_cap) {
		r = grow(rec, &rec_cap, sizeof *rec, FIRST_READINGS);
		if (!r) {
			stop_sampling("no memory for the table of readings");
			return;
		}
		rec = r;
	}
	r = &rec[nrec++];
	r->sample = sample;
	r->pid = tgid;
	r->tid = tid;
	r->t_ns = t_seen - t_start;
	r->rip = regs->rip;
	r->rsp = regs->rsp;
	r->fs_base = regs->fs_base;
	r->wait_ns = t_seen - t_req;
	r->held_ns = t_resumed - t_seen;
	r->gpr[0] = regs->rax;
	r->gpr[1] = regs->rbx;
	r->gpr[2] = regs->rcx;
	r->gpr[3] = regs->rdx;
	r->gpr[4] = regs->rsi;
	r->gpr[5] = regs->rdi;
	r->gpr[6] = regs->rbp;
	r->gpr[7] = regs->r8;
	r->gpr[8] = regs->r9;
	r->gpr[9] = regs->r10;
	r->gpr[10] = regs->r11;
	r->gpr[11] = regs->r12;
	r->gpr[12] = regs->r13;
	r->gpr[13] = regs->r14;
	r->gpr[14] = regs->r15;
	read_comm(r);
}

/*
 * One event of one traced thread, as waitpid reports it. sample is the number of the open sample.
 *
 * The tool attaches with PTRACE_SEIZE. So the kinds of stop are told apart by the status alone:
 *   - event stop PTRACE_EVENT_STOP with a stop signal: the process is stopped by job control (group stop)
 *   - event stop PTRACE_EVENT_STOP with SIGTRAP: the answer to PTRACE_INTERRUPT, or the first stop of a new thread
 *   - event stop of clone, fork, vfork or exec
 *   - every other stop: a signal is about to be delivered. The tool passes it on unchanged.
 */
static void handle_event(pid_t tid, int status, int sample)
{
	struct thr *t = thr_find(tid);
	uint64_t t_seen = now_ns(), t_req = 0;
	struct user_regs_struct regs;
	int sig, event, have_regs = 0;
	pid_t tgid = 0;
	size_t i;

	if (WIFEXITED(status) || WIFSIGNALED(status)) {
		if (t)
			thr_del(t);
		if (tid == child_pid) {
			child_done = 1;
			child_status = status;
			/*
			 * The process is gone, so all its threads are gone. An entry of it that is still in the
			 * list is out of date (a thread whose exec failed half-way leaves one). Drop it, so that
			 * the tool never sends a signal to a number that the kernel may give to another process.
			 */
			for (i = nthr; i-- > 0;)
				if (thr[i].tgid == child_pid)
					thr_del(&thr[i]);
		} else if (tid == writer_pid) {
			writer_pid = 0;
			output_state = (WIFEXITED(status) && WEXITSTATUS(status) == 0) ? 1 : -1;
		}
		return;
	}
	if (!WIFSTOPPED(status))
		return;
	if (!t)		/* the first stop of a new thread or process: the kernel attached it for us */
		t = thr_add(tid, read_tgid(tid));
	if (t)		/* NULL: no memory for the list. The thread is resumed below and is never read. */
		t->ended = 0;
	sig = WSTOPSIG(status);
	event = status >> 16;

	if (event == PTRACE_EVENT_EXEC) {
		/*
		 * exec ends all other threads of the process, and the calling thread takes the id of the process.
		 * The kernel reports no exit for the old id of the calling thread, so drop every other entry here.
		 */
		tgid = t ? t->tgid : read_tgid(tid);
		for (i = nthr; i-- > 0;)
			if (thr[i].tgid == tgid && thr[i].tid != tid)
				thr_del(&thr[i]);
		t = thr_find(tid);	/* thr_del moves entries */
	}
	if (t && t->want) {
		tgid = t->tgid;
		t_req = t->t_req;
		have_regs = read_registers(t, &regs);
	}

	if (event == PTRACE_EVENT_STOP && (sig == SIGSTOP || sig == SIGTSTP || sig == SIGTTIN || sig == SIGTTOU))
		resume(tid, PTRACE_LISTEN, 0);	/* stays stopped like an untraced process, and SIGCONT still works */
	else if (event != 0)
		resume(tid, PTRACE_CONT, 0);
	else
		resume(tid, PTRACE_CONT, sig);

	if (have_regs)		/* the thread runs again: now the tool may take its time */
		add_reading(sample, tgid, tid, &regs, t_req, t_seen, now_ns());
}

/*
 * Handle the events that wait, at most 256 in one call, so that the caller can look at the clock in between.
 * Returns -1 when the tool has no child process left, else 0.
 */
static int drain(int sample)
{
	int i, status;
	pid_t tid;

	for (i = 0; i < 256; i++) {
		tid = waitpid(-1, &status, __WALL | WNOHANG);
		if (tid > 0)
			handle_event(tid, status, sample);
		else if (tid == 0)
			return 0;
		else if (errno == ECHILD)
			return -1;
		else if (errno != EINTR)
			die("waitpid: %s", strerror(errno));
	}
	more_events = 1;
	return 0;
}

/*
 * Take one signal: SIGCHLD (the notice of an event of a traced thread), or a signal for the program, which is
 * passed on. The call sleeps until limit_ns at most. With a limit that has passed it does not sleep. The signals
 * are blocked and are taken here only, so no notice is lost between a check and the sleep. Returns 1 when
 * SIGCHLD was taken: events wait for waitpid.
 *
 * The tool calls waitpid after this notice. A stopping thread is visible to waitpid a moment before it sends
 * the notice, and it can lose its CPU in that moment. The register read of the tool would then sleep for whole
 * clock ticks (the comment in ptrace_stop of the kernel source describes it). After the notice the kernel keeps
 * the thread on its CPU until it sleeps.
 */
static int wait_signal(uint64_t limit_ns)
{
	struct timespec ts = { 0, 0 };
	uint64_t now = now_ns();
	siginfo_t si;
	int sig;

	if (more_events) {
		more_events = 0;
		return 1;
	}
	if (now < limit_ns) {
		ts.tv_sec = (time_t)((limit_ns - now) / 1000000000ull);
		ts.tv_nsec = (long)((limit_ns - now) % 1000000000ull);
	}
	sig = sigtimedwait(&wait_set, &si, &ts);
	if (sig < 0) {
		if (errno == EAGAIN || errno == EINTR)
			return 0;
		die("sigtimedwait: %s", strerror(errno));
	}
	if (sig == SIGCHLD)
		return 1;
	if (child_done) {
		/* The program has ended, and the tool waits for its output files. The signal ends this wait. */
		if (sig != SIGUSR1 && sig != SIGUSR2)
			end_signal = sig;
		return 0;
	}
	/*
	 * A signal for the tool (SIGINT, SIGTERM, SIGHUP, SIGQUIT, SIGUSR1 or SIGUSR2): pass it on to the program.
	 * A signal from the terminal (Ctrl-C, Ctrl-\, hang-up) comes from the kernel (si_code > 0), and the kernel
	 * has sent it to the whole process group. The program is in that group unless it left it. Then it has the
	 * signal already.
	 */
	if (si.si_code > 0 && getpgid(child_pid) == getpgrp()) {
		note("signal %d came from the terminal: the program has received it too, so it is not sent again", sig);
	} else {
		note("signal %d is passed on to the program (process %d)", sig, (int)child_pid);
		kill(child_pid, sig);
	}
	/* -k: a program that does not end after a signal that asks it to end is killed after the grace time. */
	if (grace_ns && !kill_at && sig != SIGUSR1 && sig != SIGUSR2) {
		kill_at = now_ns() + grace_ns;
		note("the program has %.1f s to end (-k), then it is killed", (double)grace_ns / 1e9);
	}
	return 0;
}

/* End the open sample: count the threads that did not stop in time. */
static void close_sample(int sample)
{
	size_t i;
	char st;

	for (i = 0; i < nthr; i++) {
		if (!thr[i].want)
			continue;
		thr[i].want = 0;
		st = task_state(&thr[i]);
		if (st == 0 || st == 'Z' || st == 'X') {
			/*
			 * The thread has ended. The kernel holds back the exit report of the first thread of a
			 * process until all its threads have ended. A stop request to such a thread succeeds and
			 * is never answered, so the next samples leave it out.
			 */
			thr[i].ended = 1;
			continue;
		}
		n_missed++;
		if (n_missed <= 5)
			note("sample %d: thread %d (state %c) did not stop in time and is left out%s", sample,
			     (int)thr[i].tid, st, n_missed == 5 ? " (later cases are counted only)" : "");
	}
	nwant = 0;
}

/*
 * One sample. The tool visits the threads one after the other: stop request (PTRACE_INTERRUPT), wait for the
 * stop, read the registers, resume. So a thread stands still only while its own registers are read, and the
 * other threads run. A thread that does not stop within THREAD_WAIT_NS (it sleeps in the kernel, or it waits
 * for a CPU) is read when its stop arrives, up to the time limit of the sample.
 */
static void take_sample(int sample, uint64_t limit_ns)
{
	size_t i, n = nthr;
	uint64_t now, t_req;
	struct thr *t;
	pid_t *p;

	while (n > tids_cap) {
		p = grow(tids, &tids_cap, sizeof *tids, FIRST_THREADS);
		if (!p) {
			stop_sampling("no memory for the list of threads of one sample");
			return;
		}
		tids = p;
	}
	for (i = 0; i < n; i++)		/* handle_event changes the list, so walk a copy of the ids */
		tids[i] = thr[i].tid;

	for (i = 0; i < n && !sampling_failed; i++) {
		t = thr_find(tids[i]);
		if (!t || t->ended)
			continue;
		if (opt_running && task_state(t) != 'R')
			continue;	/* it sleeps in a system call: leave it alone */
		t_req = t->t_req = now_ns();
		if (ptrace(PTRACE_INTERRUPT, t->tid, 0, 0) < 0) {
			/*
			 * ESRCH: the thread has ended, and its exit report comes later. EIO: the kernel removes the
			 * thread in this moment (the first thread of a process, when another thread calls exec).
			 * With any other error the thread is also left as it is: it is not read in this sample.
			 */
			if (errno != ESRCH && errno != EIO && n_request_errors++ == 0)
				note("sample %d: cannot ask thread %d to stop: %s; it is left out (later cases are not "
				     "reported)", sample, (int)t->tid, strerror(errno));
			continue;
		}
		t->want = 1;
		nwant++;
		while ((now = now_ns()) < t_req + THREAD_WAIT_NS) {
			/* A limit of "now" makes wait_signal look without sleeping. */
			if (!wait_signal(now < t_req + SPIN_NS ? now : t_req + THREAD_WAIT_NS))
				continue;
			if (drain(sample) < 0)	/* every event that waits, not only this thread's */
				break;
			t = thr_find(tids[i]);
			if (!t || !t->want)
				break;
		}
	}
	while (nwant > 0 && now_ns() < limit_ns)
		if (wait_signal(limit_ns) && drain(sample) < 0)
			break;
	close_sample(sample);
}

/* After the last sample: a child process writes the output files. The tool does not wait for it here. */
static void start_writer(void)
{
	writer_pid = fork();
	if (writer_pid == 0)
		_exit(write_output());
	if (writer_pid < 0) {
		note("fork for the output failed (%s): the output is written when the program has ended", strerror(errno));
		writer_pid = 0;
	}
}

static void usage(void)
{
	fputs("usage: spsample -o OUT.tsv [-d FIRST_DELAY_S] [-i INTERVAL_MS] [-n COUNT] [-m] [-r] [-f] [-k GRACE_S]\n"
	      "                -- PROGRAM ARGS...\n"
	      "  -o OUT.tsv  output table: one line per thread and sample, written after the last sample\n"
	      "  -d S        seconds before the first sample (default 20)\n"
	      "  -i MS       milliseconds between two samples (default 200)\n"
	      "  -n COUNT    number of samples (default 50; 0 = trace only)\n"
	      "  -m          copy /proc/<pid>/maps to OUT.maps.<sample> at the first and at the last sample\n"
	      "  -r          read only the threads that run (state R); a thread that sleeps in a system call\n"
	      "              is not stopped, so its system call is not interrupted\n"
	      "  -f          also follow the processes that the program forks (default: its threads only; a traced\n"
	      "              process cannot run a set-user-ID helper with its privilege)\n"
	      "  -k S        when the tool has taken SIGINT, SIGTERM, SIGHUP or SIGQUIT and the program still runs\n"
	      "              S seconds later, the tool kills the program with SIGKILL (default: it waits without limit)\n"
	      "signals: SIGINT, SIGTERM, SIGHUP, SIGQUIT, SIGUSR1 and SIGUSR2 for the tool are passed on to PROGRAM;\n"
	      "         SIGKILL of the tool kills PROGRAM at once\n"
	      "exit code: the exit code of PROGRAM, or 128 + signal number; 125 when the tool failed\n", stderr);
	exit(EXIT_TOOL);
}

static double number(const char *s, const char *what, double min)
{
	char *end;
	double v;

	errno = 0;
	v = strtod(s, &end);
	if (errno || end == s || *end || !(v >= min) || v > 1e9) {
		fprintf(stderr, "spsample: bad value for %s: %s\n", what, s);
		usage();
	}
	return v;
}

int main(int argc, char **argv)
{
	static const int forwarded[] = { SIGINT, SIGTERM, SIGHUP, SIGQUIT, SIGUSR1, SIGUSR2 };
	uint64_t interval_ns, limit_ns, next, now, looked = 0, wait_sum = 0, wait_max = 0, held_sum = 0, held_max = 0;
	double first_delay_s = 20.0, interval_ms = 200.0;
	int count = 50, taken = 0, sampling, events, c, sync_fd[2];
	struct sigaction sa, old_chld;
	struct thr self;
	sigset_t old_mask;
	size_t i;

	/*
	 * A closed standard stream (0, 1 or 2) would give its number to the next file that the tool opens. With
	 * stderr closed, the table would get the number 2, and the messages of the tool would land in the table.
	 * So every free number below 3 gets /dev/null. These files close at exec: the program sees the three
	 * streams as the caller left them.
	 */
	do
		c = open("/dev/null", O_RDWR | O_CLOEXEC);
	while (c >= 0 && c <= 2);
	if (c < 0 && (fcntl(0, F_GETFD) < 0 || fcntl(1, F_GETFD) < 0 || fcntl(2, F_GETFD) < 0))
		return EXIT_TOOL;	/* a standard stream is closed, and /dev/null cannot be opened */
	if (c > 2)
		close(c);

	while ((c = getopt(argc, argv, "+o:d:i:n:mrfk:")) != -1) {
		switch (c) {
		case 'o': out_path = optarg; break;
		case 'd': first_delay_s = number(optarg, "-d", 0.0); break;
		case 'i': interval_ms = number(optarg, "-i", 0.001); break;
		case 'n': count = (int)number(optarg, "-n", 0.0); break;
		case 'm': opt_maps = 1; break;
		case 'r': opt_running = 1; break;
		case 'f': trace_options |= TRACE_OPTIONS_FORK; break;
		case 'k': grace_ns = (uint64_t)(number(optarg, "-k", 0.001) * 1e9); break;
		default: usage();
		}
	}
	if (!out_path || optind >= argc)
		usage();
	t_start = now_ns();
	interval_ns = (uint64_t)(interval_ms * 1e6);
	limit_ns = interval_ns / 2 < SAMPLE_LIMIT_MAX_NS ? interval_ns / 2 : SAMPLE_LIMIT_MAX_NS;
	if (limit_ns < 1000000ull)
		limit_ns = 1000000ull;

	/*
	 * Everything that the tool needs is checked before the program starts: /proc (the state and the process
	 * of a thread are read there), the first sizes of the tables, and the output path.
	 */
	memset(&self, 0, sizeof self);
	self.tid = self.tgid = getpid();
	if (task_state(&self) != 'R') {		/* the tool itself runs now */
		fprintf(stderr, "spsample: cannot read the state of a thread from /proc/%d/task/%d/stat: the tool needs "
			"/proc; the program was not started\n", (int)self.tgid, (int)self.tid);
		return EXIT_TOOL;
	}
	thr = grow(NULL, &thr_cap, sizeof *thr, FIRST_THREADS);
	tids = grow(NULL, &tids_cap, sizeof *tids, FIRST_THREADS);
	rec = grow(NULL, &rec_cap, sizeof *rec, FIRST_READINGS);
	if (!thr || !tids || !rec) {
		fprintf(stderr, "spsample: no memory for the tables; the program was not started\n");
		return EXIT_TOOL;
	}
	/* Write to the two lists once, so that their memory pages exist before a stopped thread waits for them. */
	memset(thr, 0, thr_cap * sizeof *thr);
	memset(tids, 0, tids_cap * sizeof *tids);

	/* Open the table before the program starts: a path that cannot be written must not cost a run. */
	out = fopen(out_path, "we");	/* "e": the program does not inherit the file */
	if (out) {
		fputs("sample\tt_ns\tpid\ttid\tcomm\trip\trsp\tfs_base\twait_ns\theld_ns", out);
		for (i = 0; i < NGPR; i++)
			fprintf(out, "\t%s", gpr_name[i]);
		fputc('\n', out);
	}
	if (!out || fflush(out) != 0 || ferror(out)) {
		fprintf(stderr, "spsample: cannot write %s: %s\n", out_path, strerror(errno));
		return EXIT_TOOL;
	}

	/*
	 * The tool takes SIGCHLD and the forwarded signals with sigtimedwait, so they are blocked from here on.
	 * A signal that was ignored at the start stays ignored (the rule of nohup). The program gets back the
	 * signal mask and the SIGCHLD setting of the start.
	 */
	sigemptyset(&wait_set);
	sigaddset(&wait_set, SIGCHLD);
	for (i = 0; i < sizeof forwarded / sizeof forwarded[0]; i++) {
		sigaction(forwarded[i], NULL, &sa);
		if (sa.sa_handler != SIG_IGN)
			sigaddset(&wait_set, forwarded[i]);
	}
	sigprocmask(SIG_BLOCK, &wait_set, &old_mask);
	memset(&sa, 0, sizeof sa);
	sa.sa_handler = SIG_DFL;
	sigaction(SIGCHLD, &sa, &old_chld);	/* with SIGCHLD ignored the kernel would drop the exit status */

	if (pipe2(sync_fd, O_CLOEXEC) < 0) {
		fprintf(stderr, "spsample: pipe: %s\n", strerror(errno));
		return EXIT_TOOL;
	}
	child_pid = fork();
	if (child_pid < 0) {
		fprintf(stderr, "spsample: fork: %s\n", strerror(errno));
		return EXIT_TOOL;
	}
	if (child_pid == 0) {
		char byte;
		ssize_t r;

		/* Wait until the tool has attached. When the tool fails or dies first, the pipe closes: do not start. */
		close(sync_fd[1]);
		do
			r = read(sync_fd[0], &byte, 1);
		while (r < 0 && errno == EINTR);
		if (r != 1)
			_exit(EXIT_TOOL);
		sigaction(SIGCHLD, &old_chld, NULL);
		sigprocmask(SIG_SETMASK, &old_mask, NULL);
		execvp(argv[optind], argv + optind);
		c = errno;
		fprintf(stderr, "spsample: cannot run %s: %s\n", argv[optind], strerror(c));
		_exit(c == ENOENT ? 127 : 126);
	}
	close(sync_fd[0]);
	/*
	 * A closed stderr or a file size limit must not end the tool, because the end of the tool kills the
	 * program. With the signals ignored the write fails with an error code, and the tool goes on.
	 */
	signal(SIGPIPE, SIG_IGN);
	signal(SIGXFSZ, SIG_IGN);

	/*
	 * PTRACE_SEIZE and not PTRACE_TRACEME: only a seized thread can be stopped with PTRACE_INTERRUPT, which
	 * sends no signal. A seized thread also reports a group stop and its own first stop as event stops, so
	 * no stop is mistaken for a signal, and PTRACE_LISTEN keeps job control working.
	 */
	if (ptrace(PTRACE_SEIZE, child_pid, 0, (void *)trace_options) < 0) {
		c = errno;
		close(sync_fd[1]);	/* the child sees the end of the pipe and exits without starting the program */
		kill(child_pid, SIGKILL);
		while (waitpid(child_pid, NULL, 0) < 0 && errno == EINTR)
			;
		fprintf(stderr, "spsample: cannot trace the new process (PTRACE_SEIZE): %s; the program was not started\n",
			strerror(c));
		return EXIT_TOOL;
	}
	thr_add(child_pid, child_pid);
	while (write(sync_fd[1], "x", 1) < 0)
		if (errno != EINTR)
			die("cannot start the program: write to the pipe: %s", strerror(errno));
	close(sync_fd[1]);

	next = t_start + (uint64_t)(first_delay_s * 1e9);
	sampling = count > 0;
	events = 1;	/* look once before the first sleep */
	for (;;) {
		if (events) {
			looked = now_ns();
			if (drain(taken) < 0 && !child_done)
				die("the kernel reports no child process, and the exit of the program was not seen");
		}
		if (child_done)
			break;
		events = 0;
		now = now_ns();
		if (kill_at && now >= kill_at) {
			note("the program still runs %.1f s after the signal (-k): it is killed", (double)grace_ns / 1e9);
			kill_traced();
			kill_at = 0;
			grace_ns = 0;	/* SIGKILL cannot fail to end the program, so this is done once */
		}
		if (sampling && now >= next) {
			take_sample(taken, now + limit_ns);
			if (opt_maps && !sampling_failed && (taken == 0 || taken == count - 1))
				copy_maps(taken);
			taken++;
			next += interval_ns;
			if (next < now)
				next = now;
			if (nrec >= MAX_READINGS && taken < count)
				note("the limit of %lu readings is reached: no more samples are taken", MAX_READINGS);
			if (taken == count || nrec >= MAX_READINGS || sampling_failed) {
				sampling = 0;
				start_writer();
			}
			continue;
		}
		now = looked + IDLE_LOOK_NS;	/* sleep until the next sample, the look without a notice, or the kill time */
		if (sampling && next < now)
			now = next;
		if (kill_at && kill_at < now)
			now = kill_at;
		events = wait_signal(now) || now_ns() >= looked + IDLE_LOOK_NS;
	}

	if (nthr > 0) {
		/* Traced processes that the program left behind (-f). The tool leaves no traced process behind. */
		note("the program has ended, and other traced processes still run (threads: %zu): they are killed", nthr);
		kill_traced();
		now = now_ns();
		while (nthr > 0 && now_ns() - now < 5000000000ull) {
			wait_signal(now_ns() + 100000000ull);
			if (drain(taken) < 0)
				break;
		}
	}

	/*
	 * The program has ended. Now the tool may wait for the output files. A child process writes them in this
	 * case too, so a signal for the tool can end the wait when the file system does not answer.
	 */
	if (!writer_pid && output_state == 0)
		start_writer();
	if (!writer_pid && output_state == 0)
		output_state = write_output() ? -1 : 1;	/* no child process could be made */
	while (writer_pid && !end_signal) {
		wait_signal(now_ns() + IDLE_LOOK_NS);
		if (drain(taken) < 0)	/* look after every notice, and once per second without one */
			break;
	}
	if (writer_pid) {
		if (end_signal)
			note("signal %d: the tool does not wait for its output files any more", end_signal);
		kill(writer_pid, SIGKILL);	/* the child of the tool: its number is reserved until the tool ends */
		output_state = -1;
	}

	for (i = 0; i < nrec; i++) {
		wait_sum += rec[i].wait_ns;
		held_sum += rec[i].held_ns;
		if (rec[i].wait_ns > wait_max)
			wait_max = rec[i].wait_ns;
		if (rec[i].held_ns > held_max)
			held_max = rec[i].held_ns;
	}
	if (nrec)
		note("%d of %d samples, %zu readings, %" PRIu64 " left out; per reading: the stop came after mean %.1f us "
		     "(max %.1f us), and the thread was held for mean %.1f us (max %.1f us)", taken, count, nrec, n_missed,
		     (double)wait_sum / (double)nrec / 1e3, (double)wait_max / 1e3,
		     (double)held_sum / (double)nrec / 1e3, (double)held_max / 1e3);
	else
		note("%d of %d samples, no reading", taken, count);
	note("the program ended with %s %d", WIFEXITED(child_status) ? "exit code" : "signal",
	     WIFEXITED(child_status) ? WEXITSTATUS(child_status) : WTERMSIG(child_status));
	if (output_state < 0 || fclose(out) != 0 || sampling_failed) {
		note("the output %s is not complete", out_path);
		return EXIT_TOOL;
	}
	return WIFEXITED(child_status) ? WEXITSTATUS(child_status) : 128 + WTERMSIG(child_status);
}

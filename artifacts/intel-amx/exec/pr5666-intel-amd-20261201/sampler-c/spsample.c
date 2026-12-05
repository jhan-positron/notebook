/*
 * spsample: start a program and read the registers rip, rsp and fs_base of its threads at chosen times.
 *
 * Usage: spsample -o OUT.tsv [-d FIRST_DELAY_S] [-i INTERVAL_MS] [-n COUNT] [-m] [-r] [-f] -- PROGRAM ARGS...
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
#include <sys/types.h>
#include <sys/user.h>
#include <sys/wait.h>

/* Exit code of the tool when the tool itself fails (the same value as timeout(1) and env(1) use). */
#define EXIT_TOOL 125

/*
 * After a stop request the tool looks for the stop of that thread without sleeping for SPIN_NS (a running thread
 * stops within about 5 us). Then it sleeps until an event arrives. THREAD_WAIT_NS after the request it goes on to
 * the next thread; a thread that stops later is still read, up to the time limit of the sample.
 */
#ifndef SPIN_NS
#define SPIN_NS 20000ull
#endif
#define THREAD_WAIT_NS 100000ull

/* A thread that has not stopped this long after the start of its sample is left out of the sample. */
#define SAMPLE_LIMIT_MAX_NS 100000000ull

/* The readings stay in memory until the last sample (200 bytes each). At this number the tool stops sampling. */
#ifndef MAX_READINGS
#define MAX_READINGS 1000000ul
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
static int opt_maps, opt_running;
static long trace_options = TRACE_OPTIONS_BASE;
static uint64_t t_start, n_missed;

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

/* SIGKILL to every traced process. The check "> 1" keeps kill away from the ids that mean a group of processes. */
static void kill_traced(void)
{
	size_t i;

	for (i = 0; i < nthr; i++)
		if (thr[i].tgid > 1)
			kill(thr[i].tgid, SIGKILL);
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

static void *grow(void *p, size_t *cap, size_t size)
{
	*cap = *cap ? 2 * *cap : 256;
	p = realloc(p, *cap * size);
	if (!p)
		die("out of memory");
	return p;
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

static struct thr *thr_add(pid_t tid, pid_t tgid)
{
	if (nthr == thr_cap)
		thr = grow(thr, &thr_cap, sizeof *thr);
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
	size_t i, j, cap;
	char path[64];
	char *text;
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
		if (fd < 0)
			continue;	/* the process has ended */
		cap = 1 << 16;
		text = malloc(cap);
		maps = realloc(maps, (nmaps + 1) * sizeof *maps);
		if (!text || !maps)
			die("out of memory");
		maps[nmaps].sample = sample;
		maps[nmaps].pid = thr[i].tgid;
		maps[nmaps].len = 0;
		for (;;) {
			if (maps[nmaps].len == cap) {
				cap *= 2;
				text = realloc(text, cap);
				if (!text)
					die("out of memory");
			}
			n = read(fd, text + maps[nmaps].len, cap - maps[nmaps].len);
			if (n > 0)
				maps[nmaps].len += (size_t)n;
			else if (n == 0 || errno != EINTR)
				break;
		}
		close(fd);
		maps[nmaps++].text = text;
	}
}

/* Let a stopped thread run again. ESRCH means that the thread was killed meanwhile: its exit is reported later. */
static void resume(pid_t tid, enum __ptrace_request req, int sig)
{
	if (ptrace(req, tid, 0, (void *)(long)sig) < 0 && errno != ESRCH)
		die("cannot resume thread %d (request %d, signal %d): %s", (int)tid, (int)req, sig, strerror(errno));
}

/* Read the registers of a stopped thread. Returns the new reading, or NULL when the thread was killed. */
static struct rec *read_registers(struct thr *t, int sample, uint64_t t_seen)
{
	struct user_regs_struct regs;
	struct rec *r;

	t->want = 0;
	nwant--;
	if (ptrace(PTRACE_GETREGS, t->tid, 0, &regs) < 0) {
		if (errno == ESRCH)
			return NULL;
		die("cannot read the registers of thread %d: %s", (int)t->tid, strerror(errno));
	}
	if (nrec == rec_cap)
		rec = grow(rec, &rec_cap, sizeof *rec);
	r = &rec[nrec++];
	r->sample = sample;
	r->pid = t->tgid;
	r->tid = t->tid;
	r->t_ns = t_seen - t_start;
	r->rip = regs.rip;
	r->rsp = regs.rsp;
	r->fs_base = regs.fs_base;
	r->wait_ns = t_seen - t->t_req;
	r->gpr[0] = regs.rax;
	r->gpr[1] = regs.rbx;
	r->gpr[2] = regs.rcx;
	r->gpr[3] = regs.rdx;
	r->gpr[4] = regs.rsi;
	r->gpr[5] = regs.rdi;
	r->gpr[6] = regs.rbp;
	r->gpr[7] = regs.r8;
	r->gpr[8] = regs.r9;
	r->gpr[9] = regs.r10;
	r->gpr[10] = regs.r11;
	r->gpr[11] = regs.r12;
	r->gpr[12] = regs.r13;
	r->gpr[13] = regs.r14;
	r->gpr[14] = regs.r15;
	return r;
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
	uint64_t t_seen = now_ns();
	struct rec *r = NULL;
	int sig, event;
	pid_t tgid;
	size_t i;

	if (WIFEXITED(status) || WIFSIGNALED(status)) {
		if (t)
			thr_del(t);
		if (tid == child_pid) {
			child_done = 1;
			child_status = status;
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
	t->ended = 0;
	sig = WSTOPSIG(status);
	event = status >> 16;

	if (event == PTRACE_EVENT_EXEC) {
		/*
		 * exec ends all other threads of the process, and the calling thread takes the id of the process.
		 * The kernel reports no exit for the old id of the calling thread, so drop every other entry here.
		 */
		tgid = t->tgid;
		for (i = nthr; i-- > 0;)
			if (thr[i].tgid == tgid && thr[i].tid != tid)
				thr_del(&thr[i]);
		t = thr_find(tid);	/* thr_del moves entries */
	}
	if (t->want)
		r = read_registers(t, sample, t_seen);

	if (event == PTRACE_EVENT_STOP && (sig == SIGSTOP || sig == SIGTSTP || sig == SIGTTIN || sig == SIGTTOU))
		resume(tid, PTRACE_LISTEN, 0);	/* stays stopped like an untraced process, and SIGCONT still works */
	else if (event != 0)
		resume(tid, PTRACE_CONT, 0);
	else
		resume(tid, PTRACE_CONT, sig);

	if (r) {
		r->held_ns = now_ns() - t_seen;
		read_comm(r);
	}
}

/*
 * Handle the events that wait. Returns 0 when nothing waits, 1 when more events may wait (the caller looks at
 * the clock first), and -1 when the tool has no child process left.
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
	return 1;
}

/*
 * Sleep until an event of a traced thread arrives (SIGCHLD), until a signal for the program arrives, or until the
 * time limit. limit_ns = 0 means no limit. The signals are blocked and are taken here only, so no event is lost
 * between the check and the sleep.
 */
static void wait_signal(uint64_t limit_ns)
{
	struct timespec ts;
	siginfo_t si;
	uint64_t now;
	int sig;

	if (limit_ns) {
		now = now_ns();
		if (now >= limit_ns)
			return;
		ts.tv_sec = (time_t)((limit_ns - now) / 1000000000ull);
		ts.tv_nsec = (long)((limit_ns - now) % 1000000000ull);
		sig = sigtimedwait(&wait_set, &si, &ts);
	} else {
		sig = sigwaitinfo(&wait_set, &si);
	}
	if (sig < 0) {
		if (errno == EAGAIN || errno == EINTR)
			return;
		die("sigtimedwait: %s", strerror(errno));
	}
	if (sig == SIGCHLD || child_done)
		return;
	/*
	 * SIGINT, SIGTERM or SIGHUP for the tool: pass it on to the program. A signal from the terminal (Ctrl-C,
	 * hang-up) comes from the kernel (si_code > 0), and the kernel has sent it to the whole process group.
	 * The program is in that group unless it left it. Then it has the signal already.
	 */
	if (si.si_code > 0 && getpgid(child_pid) == getpgrp()) {
		note("signal %d came from the terminal: the program has received it too, so it is not sent again", sig);
		return;
	}
	note("signal %d is passed on to the program (process %d)", sig, (int)child_pid);
	kill(child_pid, sig);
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
	static pid_t *tids;
	static size_t tids_cap;
	size_t i, n = nthr;
	uint64_t now;
	struct thr *t;
	int status, d;
	pid_t r;

	while (n > tids_cap)
		tids = grow(tids, &tids_cap, sizeof *tids);
	for (i = 0; i < n; i++)		/* handle_event changes the list, so walk a copy of the ids */
		tids[i] = thr[i].tid;

	for (i = 0; i < n; i++) {
		t = thr_find(tids[i]);
		if (!t || t->ended)
			continue;
		if (opt_running && task_state(t) != 'R')
			continue;	/* it sleeps in a system call: leave it alone */
		t->t_req = now_ns();
		if (ptrace(PTRACE_INTERRUPT, t->tid, 0, 0) < 0) {
			if (errno == ESRCH)	/* it has ended, the exit report comes later */
				continue;
			die("cannot stop thread %d: %s", (int)t->tid, strerror(errno));
		}
		t->want = 1;
		nwant++;
		for (;;) {
			r = waitpid(-1, &status, __WALL | WNOHANG);
			if (r > 0) {
				handle_event(r, status, sample);	/* every event, not only this thread's */
				t = thr_find(tids[i]);
				if (!t || !t->want)
					break;
				continue;
			}
			if (r < 0 && errno != EINTR) {
				if (errno != ECHILD)
					die("waitpid: %s", strerror(errno));
				break;
			}
			now = now_ns();
			if (now >= t->t_req + THREAD_WAIT_NS)
				break;
			if (now >= t->t_req + SPIN_NS)
				wait_signal(t->t_req + THREAD_WAIT_NS);
		}
	}
	while (nwant > 0) {
		d = drain(sample);
		if (d < 0 || nwant == 0 || now_ns() >= limit_ns)
			break;
		if (d == 0)
			wait_signal(limit_ns);
	}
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
	fputs("usage: spsample -o OUT.tsv [-d FIRST_DELAY_S] [-i INTERVAL_MS] [-n COUNT] [-m] [-r] [-f] -- PROGRAM ARGS...\n"
	      "  -o OUT.tsv  output table: one line per thread and sample, written after the last sample\n"
	      "  -d S        seconds before the first sample (default 20)\n"
	      "  -i MS       milliseconds between two samples (default 200)\n"
	      "  -n COUNT    number of samples (default 50; 0 = trace only)\n"
	      "  -m          copy /proc/<pid>/maps to OUT.maps.<sample> at the first and at the last sample\n"
	      "  -r          read only the threads that run (state R); a thread that sleeps in a system call\n"
	      "              is not stopped, so its system call is not interrupted\n"
	      "  -f          also follow the processes that the program forks (default: its threads only; a traced\n"
	      "              process cannot run a set-user-ID helper with its privilege)\n"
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
	static const int forwarded[] = { SIGINT, SIGTERM, SIGHUP };
	uint64_t interval_ns, limit_ns, next, now, wait_sum = 0, wait_max = 0, held_sum = 0, held_max = 0;
	double first_delay_s = 20.0, interval_ms = 200.0;
	int count = 50, taken = 0, sampling, c, d, sync_fd[2], status;
	struct sigaction sa, old_chld;
	sigset_t old_mask;
	size_t i;

	while ((c = getopt(argc, argv, "+o:d:i:n:mrf")) != -1) {
		switch (c) {
		case 'o': out_path = optarg; break;
		case 'd': first_delay_s = number(optarg, "-d", 0.0); break;
		case 'i': interval_ms = number(optarg, "-i", 0.001); break;
		case 'n': count = (int)number(optarg, "-n", 0.0); break;
		case 'm': opt_maps = 1; break;
		case 'r': opt_running = 1; break;
		case 'f': trace_options |= TRACE_OPTIONS_FORK; break;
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
	for (;;) {
		d = drain(taken);
		if (child_done)
			break;
		if (d < 0)
			die("the kernel reports no child process, and the exit of the program was not seen");
		if (sampling) {
			now = now_ns();
			if (now >= next) {
				take_sample(taken, now + limit_ns);
				if (opt_maps && (taken == 0 || taken == count - 1))
					copy_maps(taken);
				taken++;
				next += interval_ns;
				if (next < now)
					next = now;
				if (nrec >= MAX_READINGS && taken < count)
					note("the limit of %lu readings is reached: no more samples are taken", MAX_READINGS);
				if (taken == count || nrec >= MAX_READINGS) {
					sampling = 0;
					start_writer();
				}
				continue;
			}
		}
		if (d == 0)
			wait_signal(sampling ? next : 0);
	}

	if (nthr > 0) {
		/* Traced processes that the program left behind (-f). The tool leaves no traced process behind. */
		note("the program has ended, and other traced processes still run (threads: %zu): they are killed", nthr);
		kill_traced();
		now = now_ns();
		while (nthr > 0 && drain(taken) >= 0 && now_ns() - now < 5000000000ull)
			wait_signal(now_ns() + 100000000ull);
	}

	/* The program has ended. Now the tool may wait for the output. */
	if (writer_pid) {
		while (waitpid(writer_pid, &status, 0) < 0 && errno == EINTR)
			;
		output_state = (WIFEXITED(status) && WEXITSTATUS(status) == 0) ? 1 : -1;
	} else if (output_state == 0) {
		output_state = write_output() ? -1 : 1;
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
	if (output_state < 0 || fclose(out) != 0) {
		note("the output %s is not complete", out_path);
		return EXIT_TOOL;
	}
	return WIFEXITED(child_status) ? WEXITSTATUS(child_status) : 128 + WTERMSIG(child_status);
}

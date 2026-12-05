/*
 * toy: a test program for spsample. It says where its stack frames are, so a test can compare the sampled values.
 *
 * Usage: toy [-t THREADS] [-s SECONDS] [-e EXIT_CODE] [-l LATE_S] [-a] [-f] [-w ITERATIONS]
 *            [-c] [-z] [-x] [-b SLEEPERS] [-g]
 *   -t N   N threads run kernel_fn (default 4)
 *   -s S   they run for S seconds (default 5)
 *   -e N   exit code (default 0)
 *   -l L   the second half of the threads starts L seconds late
 *   -a     a timer sends SIGALRM 1,000 times per second, and a handler counts the signals
 *   -f     fork a child process that runs the same threads, and wait for it
 *   -w N   fixed work: every thread runs N loop passes and ends (replaces -s)
 *   -c     one more thread starts and joins short threads all the time (threads that end during a sample)
 *   -z     the first thread of the process ends at once (pthread_exit), and another thread ends the process
 *   -x     after half of the time a thread that is not the first one replaces the process (exec) with a new copy
 *   -b N   N more threads sleep in epoll_wait, and count how often it returns EINTR
 *   -g     count SIGINT; the first SIGINT ends the run 300 ms later
 *
 * Output on stdout, one line each:
 *   toy pid=P kernel_fn=0xADDRESS base=0xLOAD_BASE
 *   thread pid=P tid=T late=0|1 rsp=0x... array=0x... fs_base=0x... mark=0x...
 *        (written inside kernel_fn before the loop; mark is the value that the thread keeps in the register r15)
 *   result pid=P passes=N work_ns=N alarm_count=N epoll_eintr=N churn_threads=N sigint_count=N
 *   gaps pid=P threads=N us_2_5=COUNT/SUM_US us_5_10=... us_1000_up=COUNT/SUM_US
 *        (the pauses that the threads saw in their own loop, by length in microseconds: how many, and their sum)
 *
 * Build: gcc -O2 -pthread -fPIE -pie -o toy toy.c      (the address range of kernel_fn: nm -S toy)
 *        gcc only: the file reserves the register r15 with a global register variable.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <pthread.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <x86intrin.h>
#include <asm/prctl.h>
#include <sys/epoll.h>
#include <sys/eventfd.h>
#include <sys/syscall.h>
#include <sys/time.h>
#include <sys/wait.h>

#define MAX_THREADS 1024
#define ARRAY_FLOATS 1024
#define SCALE_FLOATS 64
#define GAP_BUCKETS 7

struct targ {
	int late;
	uint64_t seed, limit, passes;
	uint64_t gap_count[GAP_BUCKETS], gap_ticks[GAP_BUCKETS];
	float sink;
};

/* A pause is a loop pass that took 2 us or longer. The buckets start at these lengths, in microseconds. */
static const unsigned gap_us[GAP_BUCKETS] = { 2, 5, 10, 20, 50, 100, 1000 };
static uint64_t gap_min_ticks[GAP_BUCKETS];	/* the same in ticks of the CPU time stamp counter */
static double ticks_per_us;

extern char __executable_start[];	/* set by the linker: the load base of a position-independent program */

/*
 * gcc keeps this variable in the register r15 in all code of this file. Every working thread stores a known
 * value there, so a test can check the register columns that the tool writes.
 */
register uint64_t thread_mark __asm__("r15");

static volatile int stop_flag;
static unsigned long alarm_count, sigint_count, epoll_eintr, churn_threads;
static int opt_threads = 4, opt_exit, opt_alarm, opt_fork, opt_churn, opt_zombie, opt_exec, opt_sleepers, opt_sigint;
static double opt_seconds = 5.0, opt_late;
static uint64_t opt_work;
static char **self_argv;
static uint64_t t0;
static pid_t fork_child;
static int epoll_fd, event_fd;

static uint64_t now_ns(void)
{
	struct timespec ts;

	clock_gettime(CLOCK_MONOTONIC, &ts);
	return (uint64_t)ts.tv_sec * 1000000000ull + (uint64_t)ts.tv_nsec;
}

static void sleep_ms(long ms)
{
	struct timespec ts = { ms / 1000, (ms % 1000) * 1000000L };

	nanosleep(&ts, NULL);	/* a signal may end it early; every caller checks the clock */
}

static void sleep_until(uint64_t t)
{
	while (now_ns() < t && !(opt_sigint && sigint_count))
		sleep_ms(5);
}

__attribute__((noinline)) static void report(const struct targ *a, uintptr_t sp, const float *array)
{
	unsigned long fs_base = 0;

	syscall(SYS_arch_prctl, ARCH_GET_FS, &fs_base);
	printf("thread pid=%d tid=%d late=%d rsp=0x%lx array=0x%lx fs_base=0x%lx mark=0x%lx\n", (int)getpid(),
	       (int)gettid(), a->late, (unsigned long)sp, (unsigned long)array, fs_base, (unsigned long)thread_mark);
}

/*
 * The stand-in for the attention kernel: two local arrays in a frame aligned to 64 bytes, and a loop that calls
 * nothing. So the stack pointer keeps the reported value as long as the thread is in the loop. The reported
 * array is the second one, so it does not start at the stack pointer itself.
 */
__attribute__((noinline, noclone)) uint64_t kernel_fn(struct targ *a)
{
	struct {
		float scale[SCALE_FLOATS];
		float work[ARRAY_FLOATS];
	} f __attribute__((aligned(64)));
	uint64_t x = a->seed, n = 0, limit = a->limit, last, tsc, d;
	uintptr_t sp;
	int i;

	for (i = 0; i < SCALE_FLOATS; i++)
		f.scale[i] = 1.0f;
	for (i = 0; i < ARRAY_FLOATS; i++)
		f.work[i] = 0.0f;
	__asm__ volatile("mov %%rsp, %0" : "=r"(sp));
	report(a, sp, f.work);
	last = __rdtsc();
	while (n < limit && !stop_flag) {
		x = x * 6364136223846793005ull + 1442695040888963407ull;
		f.work[(x >> 40) % ARRAY_FLOATS] += f.scale[x % SCALE_FLOATS];
		n++;
		/* The thread measures its own pauses: a stop by the tool shows as one long loop pass. */
		tsc = __rdtsc();
		d = tsc - last;
		last = tsc;
		if (d >= gap_min_ticks[0]) {
			for (i = 1; i < GAP_BUCKETS && d >= gap_min_ticks[i]; i++)
				;
			a->gap_count[i - 1]++;
			a->gap_ticks[i - 1] += d;
		}
	}
	a->sink = f.work[0] + f.work[ARRAY_FLOATS - 1];
	return n;
}

static void *worker(void *p)
{
	struct targ *a = p;
	uint64_t saved = thread_mark;	/* the caller in the C library expects its own value back */

	thread_mark = 0x5a5a000000000000ull | (uint64_t)gettid();
	a->passes = kernel_fn(a);
	thread_mark = saved;
	return NULL;
}

static void *sleeper(void *p)
{
	struct epoll_event ev;

	(void)p;
	for (;;) {
		int r = epoll_wait(epoll_fd, &ev, 1, -1);

		if (r > 0)
			return NULL;
		if (r < 0 && errno == EINTR)
			__atomic_fetch_add(&epoll_eintr, 1, __ATOMIC_RELAXED);
	}
}

static void *short_thread(void *p)
{
	volatile uint64_t n;

	(void)p;
	for (n = 0; n < 200000; n++)
		;
	return NULL;
}

static void *churn(void *p)
{
	pthread_t th;

	(void)p;
	while (!stop_flag) {
		if (pthread_create(&th, NULL, short_thread, NULL) != 0)
			break;
		pthread_join(th, NULL);
		churn_threads++;
	}
	return NULL;
}

static void *exec_thread(void *p)
{
	char *args[64];
	int i, n = 0;

	(void)p;
	sleep_until(t0 + (uint64_t)(opt_seconds * 0.5e9));
	for (i = 0; self_argv[i] && n < 63; i++)
		if (strcmp(self_argv[i], "-x") != 0)
			args[n++] = self_argv[i];
	args[n] = NULL;
	printf("exec pid=%d tid=%d\n", (int)getpid(), (int)gettid());
	execv("/proc/self/exe", args);
	perror("toy: execv");
	_exit(99);
}

static void on_alarm(int sig)
{
	(void)sig;
	__atomic_fetch_add(&alarm_count, 1, __ATOMIC_RELAXED);
}

static void on_sigint(int sig)
{
	(void)sig;
	__atomic_fetch_add(&sigint_count, 1, __ATOMIC_RELAXED);
}

static pthread_t threads[MAX_THREADS];
static struct targ targs[MAX_THREADS];

static void start_workers(int from, int to, int late)
{
	int i;

	for (i = from; i < to; i++) {
		targs[i].late = late;
		targs[i].seed = 12345u + (unsigned)i;
		targs[i].limit = opt_work ? opt_work : UINT64_MAX;
		if (pthread_create(&threads[i], NULL, worker, &targs[i]) != 0) {
			perror("toy: pthread_create");
			exit(98);
		}
	}
}

/* The rest of the run after the first threads are started. It runs in the first thread, or with -z in another. */
static void *finish(void *p)
{
	pthread_t sleepers[MAX_THREADS], churn_th;
	int i, b, first = opt_late > 0 ? opt_threads / 2 : opt_threads, status;
	uint64_t passes = 0, one = 1, work_ns, gap_count[GAP_BUCKETS] = { 0 }, gap_ticks[GAP_BUCKETS] = { 0 };

	(void)p;
	for (i = 0; i < opt_sleepers; i++)
		pthread_create(&sleepers[i], NULL, sleeper, NULL);
	if (opt_churn)
		pthread_create(&churn_th, NULL, churn, NULL);
	if (opt_late > 0) {
		sleep_until(t0 + (uint64_t)(opt_late * 1e9));
		start_workers(first, opt_threads, 1);
	}
	if (!opt_work) {
		sleep_until(t0 + (uint64_t)(opt_seconds * 1e9));
		if (opt_sigint && sigint_count)
			sleep_ms(300);	/* a second SIGINT would arrive in this time */
		stop_flag = 1;
	}
	for (i = 0; i < opt_threads; i++) {
		pthread_join(threads[i], NULL);
		passes += targs[i].passes;
		for (b = 0; b < GAP_BUCKETS; b++) {
			gap_count[b] += targs[i].gap_count[b];
			gap_ticks[b] += targs[i].gap_ticks[b];
		}
	}
	work_ns = now_ns() - t0;
	stop_flag = 1;
	if (opt_sleepers && write(event_fd, &one, sizeof one) < 0)
		perror("toy: eventfd");
	for (i = 0; i < opt_sleepers; i++)
		pthread_join(sleepers[i], NULL);
	if (opt_churn)
		pthread_join(churn_th, NULL);
	if (fork_child > 0)
		while (waitpid(fork_child, &status, 0) < 0 && errno == EINTR)
			;
	printf("result pid=%d passes=%lu work_ns=%lu alarm_count=%lu epoll_eintr=%lu churn_threads=%lu sigint_count=%lu\n",
	       (int)getpid(), (unsigned long)passes, (unsigned long)work_ns, alarm_count, epoll_eintr, churn_threads,
	       sigint_count);
	printf("gaps pid=%d threads=%d", (int)getpid(), opt_threads);
	for (b = 0; b < GAP_BUCKETS; b++) {
		if (b + 1 < GAP_BUCKETS)
			printf(" us_%u_%u=", gap_us[b], gap_us[b + 1]);
		else
			printf(" us_%u_up=", gap_us[b]);
		printf("%lu/%.0f", (unsigned long)gap_count[b], (double)gap_ticks[b] / ticks_per_us);
	}
	printf("\n");
	exit(opt_exit);
}

int main(int argc, char **argv)
{
	struct itimerval it = { { 0, 1000 }, { 0, 1000 } };
	struct epoll_event ev = { .events = EPOLLIN };
	struct sigaction sa;
	uint64_t ns0, tsc0;
	pthread_t th;
	int c;

	self_argv = argv;
	while ((c = getopt(argc, argv, "t:s:e:l:afw:czxb:g")) != -1) {
		switch (c) {
		case 't': opt_threads = atoi(optarg); break;
		case 's': opt_seconds = atof(optarg); break;
		case 'e': opt_exit = atoi(optarg); break;
		case 'l': opt_late = atof(optarg); break;
		case 'a': opt_alarm = 1; break;
		case 'f': opt_fork = 1; break;
		case 'w': opt_work = strtoull(optarg, NULL, 10); break;
		case 'c': opt_churn = 1; break;
		case 'z': opt_zombie = 1; break;
		case 'x': opt_exec = 1; break;
		case 'b': opt_sleepers = atoi(optarg); break;
		case 'g': opt_sigint = 1; break;
		default:
			fprintf(stderr, "toy: unknown option (see the head of toy.c)\n");
			return 97;
		}
	}
	if (opt_threads < 0 || opt_threads > MAX_THREADS || opt_sleepers < 0 || opt_sleepers > MAX_THREADS) {
		fprintf(stderr, "toy: at most %d threads\n", MAX_THREADS);
		return 97;
	}
	setvbuf(stdout, NULL, _IOLBF, 0);	/* a test reads the lines while the toy runs */
	ns0 = now_ns();				/* the rate of the time stamp counter, measured over 20 ms */
	tsc0 = __rdtsc();
	while (now_ns() - ns0 < 20000000ull)
		;
	ticks_per_us = (double)(__rdtsc() - tsc0) / ((double)(now_ns() - ns0) / 1e3);
	for (c = 0; c < GAP_BUCKETS; c++)
		gap_min_ticks[c] = (uint64_t)(gap_us[c] * ticks_per_us);
	printf("toy pid=%d kernel_fn=0x%lx base=0x%lx\n", (int)getpid(), (unsigned long)kernel_fn,
	       (unsigned long)__executable_start);
	if (opt_fork) {
		fork_child = fork();
		if (fork_child == 0)
			printf("toy pid=%d kernel_fn=0x%lx base=0x%lx\n", (int)getpid(), (unsigned long)kernel_fn,
			       (unsigned long)__executable_start);
	}
	t0 = now_ns();
	memset(&sa, 0, sizeof sa);
	if (opt_sigint) {
		sa.sa_handler = on_sigint;
		sigaction(SIGINT, &sa, NULL);
	}
	if (opt_alarm) {
		sa.sa_handler = on_alarm;
		sigaction(SIGALRM, &sa, NULL);
		setitimer(ITIMER_REAL, &it, NULL);
	}
	if (opt_sleepers) {
		epoll_fd = epoll_create1(0);
		event_fd = eventfd(0, 0);
		epoll_ctl(epoll_fd, EPOLL_CTL_ADD, event_fd, &ev);
	}
	start_workers(0, opt_late > 0 ? opt_threads / 2 : opt_threads, 0);
	if (opt_exec)
		pthread_create(&th, NULL, exec_thread, NULL);
	if (opt_zombie) {
		pthread_create(&th, NULL, finish, NULL);
		pthread_exit(NULL);
	}
	finish(NULL);
	return 0;
}

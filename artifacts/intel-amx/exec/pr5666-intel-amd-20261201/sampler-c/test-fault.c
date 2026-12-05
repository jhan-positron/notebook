/*
 * test-fault: a test library for run-tests.sh. Loaded into spsample with LD_PRELOAD, it makes one register read
 * (PTRACE_GETREGS) fail with the error EIO: the read number SPSAMPLE_TEST_FAIL_GETREGS. The test then checks that
 * the tool kills the traced processes and says why. The tool itself has no test code.
 *
 * Build: gcc -O2 -Wall -Wextra -shared -fPIC -o test-fault.so test-fault.c
 */
#define _GNU_SOURCE
#include <errno.h>
#include <stdarg.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/ptrace.h>
#include <sys/syscall.h>

long ptrace(enum __ptrace_request request, ...)
{
	static int reads;
	const char *nth = getenv("SPSAMPLE_TEST_FAIL_GETREGS");
	va_list ap;
	pid_t pid;
	void *addr, *data;

	va_start(ap, request);
	pid = va_arg(ap, pid_t);
	addr = va_arg(ap, void *);
	data = va_arg(ap, void *);
	va_end(ap);
	if (request == PTRACE_GETREGS && nth && ++reads == atoi(nth)) {
		errno = EIO;
		return -1;
	}
	return syscall(SYS_ptrace, request, pid, addr, data);
}

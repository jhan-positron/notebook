/*
 * test-fault: a test library for run-tests.sh. Loaded into spsample with LD_PRELOAD, it makes one call of the tool
 * fail. The tests then check what the tool does. The tool itself has no test code.
 *
 *   SPSAMPLE_TEST_FAIL_GETREGS=N     the register read (PTRACE_GETREGS) number N fails with the error EIO
 *   SPSAMPLE_TEST_FAIL_INTERRUPT=N   the stop request (PTRACE_INTERRUPT) number N fails with the error EIO
 *   SPSAMPLE_TEST_FAIL_CONT=N        the resume call (PTRACE_CONT) number N fails with the error EIO
 *   SPSAMPLE_TEST_FAIL_REALLOC=N     every call of realloc from number N on fails (no memory)
 *
 * The program under the tool inherits the two variables. So the library acts only in a process whose name starts
 * with "spsample" (the tool and its test builds).
 *
 * Build: gcc -O2 -Wall -Wextra -shared -fPIC -o test-fault.so test-fault.c
 */
#define _GNU_SOURCE
#include <errno.h>
#include <stdarg.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/ptrace.h>
#include <sys/syscall.h>

extern void *__libc_realloc(void *p, size_t size);	/* realloc of the C library under its second name */

static int in_tool(void)
{
	const char *name = program_invocation_short_name;

	return name && strncmp(name, "spsample", 8) == 0;
}

/* Is this the call number that the variable names? Every variable has its own count. */
static int fails_now(const char *variable, int *count)
{
	const char *nth = getenv(variable);

	return nth && in_tool() && ++*count == atoi(nth);
}

long ptrace(enum __ptrace_request request, ...)
{
	static int reads, requests, resumes;
	va_list ap;
	pid_t pid;
	void *addr, *data;

	va_start(ap, request);
	pid = va_arg(ap, pid_t);
	addr = va_arg(ap, void *);
	data = va_arg(ap, void *);
	va_end(ap);
	if ((request == PTRACE_GETREGS && fails_now("SPSAMPLE_TEST_FAIL_GETREGS", &reads)) ||
	    (request == PTRACE_INTERRUPT && fails_now("SPSAMPLE_TEST_FAIL_INTERRUPT", &requests)) ||
	    (request == PTRACE_CONT && fails_now("SPSAMPLE_TEST_FAIL_CONT", &resumes))) {
		errno = EIO;
		return -1;
	}
	return syscall(SYS_ptrace, request, pid, addr, data);
}

void *realloc(void *p, size_t size)
{
	static int calls;
	const char *nth = getenv("SPSAMPLE_TEST_FAIL_REALLOC");

	if (nth && in_tool() && ++calls >= atoi(nth)) {
		errno = ENOMEM;
		return NULL;
	}
	return __libc_realloc(p, size);
}

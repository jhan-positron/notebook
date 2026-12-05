/*
 * test-suid: a probe for the manual test of the set-user-ID rule (see README.md, "Tests"). It prints its real and
 * its effective user id. As a set-user-ID file of root it shows whether the kernel gave it the rights of root.
 * The kernel gives a traced process no extra rights at exec.
 *
 * Build and prepare (as root): gcc -O2 -Wall -Wextra -o test-suid test-suid.c; chown root test-suid; chmod 4755 test-suid
 */
#include <stdio.h>
#include <unistd.h>

int main(void)
{
	printf("real user id %d, effective user id %d\n", (int)getuid(), (int)geteuid());
	return geteuid() == 0 ? 40 : 41;	/* 40: the rights of root, 41: the rights of the caller */
}

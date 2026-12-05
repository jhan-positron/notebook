#!/usr/bin/env python3
"""Proof of one way to own every process of a queue: a root process that is a "child subreaper".
Linux gives an orphaned process to the nearest living ancestor that asked for it with prctl(PR_SET_CHILD_SUBREAPER).
So every process that the command starts stays a descendant of this root: also a child that moved to a session of
its own, a child whose parent ended, and a child with an empty environment.
Usage: window_exec.py <root file> <command> [<argument> ...]
It writes "<pid> <start time in clock ticks>" to the root file, runs the command, and ends when no child is left."""
import ctypes, os, sys

PR_SET_CHILD_SUBREAPER = 36
root_file, cmd = sys.argv[1], sys.argv[2:]
if ctypes.CDLL(None, use_errno=True).prctl(PR_SET_CHILD_SUBREAPER, 1, 0, 0, 0) != 0:
    sys.exit("prctl failed: errno %d" % ctypes.get_errno())
start = open("/proc/self/stat").read().rsplit(") ", 1)[1].split()[19]   # field 22: start time of the process
with open(root_file, "w") as f:
    f.write("%d %s\n" % (os.getpid(), start))
pid = os.fork()
if pid == 0:
    os.execvp(cmd[0], cmd)
status = 0
while True:
    try:
        done, st = os.wait()        # also reaps the descendants that this root got as orphans
    except ChildProcessError:
        break                       # no child is left
    if done == pid:
        status = os.waitstatus_to_exitcode(st)
sys.exit(status if status >= 0 else 128 - status)

#!/usr/bin/env python3
"""List the processes that belong to a root of window_exec.py: its descendants by the parent links of /proc.
The root is accepted only when its pid is alive and has the recorded start time. So a new process that got the same
pid later is not taken for the root. Usage: owned.py <root file>   (one line per process: pid, session, command)"""
import os, sys

def stat(pid):
    try:
        s = open("/proc/%s/stat" % pid).read()
    except OSError:
        return None
    name = s[s.index("(") + 1:s.rindex(")")]
    rest = s.rsplit(") ", 1)[1].split()
    return {"ppid": int(rest[1]), "sid": int(rest[3]), "start": rest[19], "name": name}

root_pid, root_start = open(sys.argv[1]).read().split()
r = stat(root_pid)
if r is None or r["start"] != root_start:
    print("ROOT-GONE")
    sys.exit(3)
procs = {int(p): stat(p) for p in os.listdir("/proc") if p.isdigit()}
procs = {p: s for p, s in procs.items() if s}
kids = {}
for p, s in procs.items():
    kids.setdefault(s["ppid"], []).append(p)
todo, out = [int(root_pid)], []
while todo:
    for c in kids.get(todo.pop(), []):
        out.append(c)
        todo.append(c)
for p in sorted(out):
    try:
        cmd = open("/proc/%d/cmdline" % p).read().replace("\0", " ").strip()[:70]
    except OSError:
        cmd = "?"
    print(p, procs[p]["sid"], cmd)

#!/usr/bin/env python3
"""kprefetch-pr-20261204: add one row to the State table of README.md. The time of the row is the clock time of
this call (UTC). Usage: add-row.py "<step>" "<result>"   (a '|' inside a text is written as '/')"""
import os, sys, time
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "README.md")
step, result = (a.replace("|", "/").replace("\n", " ") for a in sys.argv[1:3])
s = open(p).read()
anchor = "\n## References"
assert s.count(anchor) == 1
row = "| %s | %s | %s |\n" % (time.strftime("%Y-%m-%d %H:%M", time.gmtime()), step, result)
head = s.split(anchor)[0]
if not head.endswith("\n"):
    head += "\n"
open(p, "w").write(head.rstrip("\n") + "\n" + row + anchor + s.split(anchor)[1])
print(row.strip()[:160])

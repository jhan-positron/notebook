#!/usr/bin/env python3
"""add-row.py WHAT DETAIL: append one row to the State table of README.md. The time comes from the clock (UTC)."""
import os, sys, time
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "README.md")
what, detail = sys.argv[1], sys.argv[2]
t = open(p).read()
if not t.endswith("\n"):
    t += "\n"
row = "| %s | %s | %s |\n" % (time.strftime("%Y-%m-%d %H:%M", time.gmtime()), what.replace("|", "/"), detail.replace("|", "/").replace("\n", " "))
open(p, "w").write(t + row)
print(row.strip()[:160])

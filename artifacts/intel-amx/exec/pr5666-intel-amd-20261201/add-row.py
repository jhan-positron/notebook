#!/usr/bin/env python3
"""pr5666-intel-amd-20261201: add one row to the table "State" of README.md, with the UTC time of the clock.
Usage: add-row.py "<step>" "<result>"   (or the result on stdin when the second argument is "-")"""
import sys, time
p = __file__.rsplit("/", 1)[0] + "/README.md"
step, result = sys.argv[1], sys.argv[2]
if result == "-":
    result = sys.stdin.read()
result = " ".join(result.split())
assert "|" not in step and "\n" not in step
result = result.replace("|", "\\|")
s = open(p).read()
marker = "\n\n## Files\n"
assert s.count(marker) == 1
row = "\n| %s | %s | %s |" % (time.strftime("%Y-%m-%d %H:%M", time.gmtime()), step, result)
open(p, "w").write(s.replace(marker, row + marker))
print(row.strip()[:160])

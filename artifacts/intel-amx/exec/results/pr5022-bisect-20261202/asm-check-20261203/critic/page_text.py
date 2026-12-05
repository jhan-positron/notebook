#!/usr/bin/env python3
"""Strip the tags of the generated page and keep the HTML line number of each text line.
Usage: page_text.py <page.html> <out.txt>"""
import html, re, sys
src, dst = sys.argv[1], sys.argv[2]
out = []
in_style = in_script = False
for i, line in enumerate(open(src, encoding="utf-8"), 1):
    if "<style" in line: in_style = True
    if "<script" in line: in_script = True
    skip = in_style or in_script
    if "</style>" in line: in_style = False
    if "</script>" in line: in_script = False
    if skip:
        continue
    # keep a mark where a note of a code line starts, and where svg text ends
    t = re.sub(r"<(td|th)[^>]*>", " | ", line)
    t = re.sub(r"</text>", " ¦ ", t)
    t = re.sub(r"<[^>]+>", "", t)
    t = html.unescape(t).rstrip()
    t = re.sub(r"[ \t]+", " ", t)
    if t.strip():
        out.append("%5d: %s" % (i, t))
open(dst, "w", encoding="utf-8").write("\n".join(out) + "\n")
print(len(out), "text lines written to", dst)

#!/usr/bin/env python3
"""TEST ONLY: print the plain text of a generated page around given phrases. Usage: ptext.py PAGE WIDTH PHRASE [PHRASE ...]"""
import html, re, sys
t = open(sys.argv[1]).read()
t = re.sub(r"(?s)<(script|style|svg)\b.*?</\1>", " ", t)
t = re.sub(r"<(/p|/li|/h\d|/tr|br|/blockquote|/div|/summary)\b[^>]*>", "\n", t)
t = html.unescape(re.sub(r"<[^>]+>", "", t))
t = re.sub(r"[ \t]+", " ", t)
lines = [l.strip() for l in t.split("\n") if l.strip()]
w = int(sys.argv[2])
for ph in sys.argv[3:]:
    hits = [i for i, l in enumerate(lines) if ph in l]
    print("=== %r: %d lines" % (ph, len(hits)))
    for i in hits[:6]:
        print("  [%d] %s" % (i, lines[i][:w]))

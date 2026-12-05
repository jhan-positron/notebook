#!/usr/bin/env python3
"""Dump the visible text of an HTML page, one block element per line (tags removed), for a text diff.
Usage: textdump.py page.html out.txt
SVG text pieces are kept, each on its own line, marked with 'svg:'. style and script are left out."""
import sys, re
from html.parser import HTMLParser

BLOCK = {"p","li","h1","h2","h3","h4","tr","div","figcaption","summary","dt","dd","pre","table","ul","ol","details","section","figure","svg","text","br","thead","tbody","dl","header","footer","nav","title","td","th","tspan"}
class P(HTMLParser):
    def __init__(s):
        super().__init__(convert_charrefs=True)
        s.out=[]; s.cur=[]; s.skip=0; s.svg=0
    def flush(s):
        t=re.sub(r"\s+"," ","".join(s.cur)).strip()
        if t: s.out.append(("svg: " if s.svg else "")+t)
        s.cur=[]
    def handle_starttag(s,tag,attrs):
        if tag in ("style","script"): s.skip+=1
        if tag in BLOCK and tag not in ("td","th","tspan"): s.flush()
        if tag in ("td","th"): s.cur.append(" | ")
        if tag=="svg": s.svg+=1
    def handle_endtag(s,tag):
        if tag in ("style","script"): s.skip-=1
        if tag in BLOCK and tag not in ("td","th","tspan"): s.flush()
        if tag=="svg": s.svg-=1
    def handle_data(s,d):
        if not s.skip: s.cur.append(d)
p=P(); p.feed(open(sys.argv[1],encoding="utf-8").read()); p.flush()
open(sys.argv[2],"w",encoding="utf-8").write("\n".join(p.out)+"\n")
print(sys.argv[2], len(p.out), "lines")

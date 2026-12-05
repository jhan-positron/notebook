#!/usr/bin/env python3
"""Turn an HTML page into text lines: one line per block element, tags removed, style and script kept out, svg text kept."""
import sys, re
from html.parser import HTMLParser
BLOCK={"p","li","tr","h1","h2","h3","h4","h5","div","table","ul","ol","summary","details","figure","figcaption","pre","section","hr","svg","br","title","thead","tbody","caption","blockquote"}
class P(HTMLParser):
    def __init__(s):
        super().__init__(convert_charrefs=True); s.out=[]; s.cur=[]; s.skip=0
    def flush(s):
        t=re.sub(r"\s+"," ","".join(s.cur)).strip()
        if t: s.out.append(t)
        s.cur=[]
    def handle_starttag(s,tag,attrs):
        if tag in("style","script"): s.skip+=1
        if tag in BLOCK: s.flush()
        if tag in("td","th"): s.cur.append(" | ")
        if tag=="text": s.cur.append(" ~ ")
    def handle_endtag(s,tag):
        if tag in("style","script"): s.skip-=1
        if tag in BLOCK: s.flush()
    def handle_data(s,d):
        if not s.skip: s.cur.append(d)
p=P(); p.feed(open(sys.argv[1]).read()); p.flush()
open(sys.argv[2],"w").write("\n".join(p.out)+"\n")
print(sys.argv[2],len(p.out),"text lines")

#!/usr/bin/env python3
"""Turn an HTML page into text lines, one line per block element, for a text diff.

Usage: textdump.py page.html > page.txt
Tags are removed. <style> and <script> bodies are dropped. A new line starts at
every block-level tag (p, li, tr, h1..h6, div, figcaption, summary, table, text of SVG, ...).
Table cells of one row are joined with " | ".
"""
import sys, html, re
from html.parser import HTMLParser

BLOCK = {"p","li","tr","h1","h2","h3","h4","h5","h6","div","figcaption","summary","details",
         "table","thead","tbody","ul","ol","figure","section","pre","text","br","dt","dd","caption","title","svg","g","tspan_block"}
CELL = {"td","th"}
SKIP = {"style","script"}

class P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lines=[]; self.cur=[]; self.skip=0
    def flush(self):
        t=" ".join("".join(self.cur).split())
        if t: self.lines.append(t)
        self.cur=[]
    def handle_starttag(self,tag,attrs):
        if tag in SKIP: self.skip+=1; return
        if tag in BLOCK: self.flush()
        if tag in CELL: self.cur.append(" | ")
    def handle_endtag(self,tag):
        if tag in SKIP: self.skip-=1; return
        if tag in BLOCK: self.flush()
    def handle_data(self,data):
        if self.skip: return
        self.cur.append(data)

p=P(); p.feed(open(sys.argv[1],encoding="utf-8").read()); p.flush()
sys.stdout.write("\n".join(p.lines)+"\n")

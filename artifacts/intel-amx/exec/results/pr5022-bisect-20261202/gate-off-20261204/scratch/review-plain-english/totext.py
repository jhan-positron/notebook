#!/usr/bin/env python3
"""Turn the page into text lines: one line per block element (p, li, td, th, h*, caption, figcaption, summary, pre line, svg text)."""
import sys, re, html
from html.parser import HTMLParser

BLOCK = {'p','li','td','th','h1','h2','h3','h4','h5','caption','figcaption','summary','div','tr','table','ul','ol','section','details','pre','text','title','br','dt','dd','figure','svg','tspan'}
SKIP = {'style','script'}
class P(HTMLParser):
    def __init__(s):
        super().__init__(convert_charrefs=True)
        s.out=[]; s.buf=[]; s.skip=0; s.stack=[]
    def flush(s, tag=''):
        t=''.join(s.buf)
        t=re.sub(r'\s+',' ',t).strip()
        if t: s.out.append(t)
        s.buf=[]
    def handle_starttag(s,tag,attrs):
        if tag in SKIP: s.skip+=1
        if tag in BLOCK: s.flush()
        if tag in ('td','th'): s.buf.append('')
    def handle_endtag(s,tag):
        if tag in SKIP: s.skip-=1
        if tag in BLOCK: s.flush()
    def handle_data(s,d):
        if not s.skip: s.buf.append(d)
p=P(); p.feed(open(sys.argv[1],encoding='utf-8').read()); p.flush()
open(sys.argv[2],'w',encoding='utf-8').write('\n'.join(p.out)+'\n')
print(len(p.out),'lines')

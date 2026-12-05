import sys, re, html
from html.parser import HTMLParser
class P(HTMLParser):
    BLOCK = {'p','li','tr','h1','h2','h3','h4','h5','div','table','ul','ol','summary','details','figcaption','figure','pre','br','section','caption','thead','tbody','svg','text','title','dt','dd'}
    def __init__(s):
        super().__init__(convert_charrefs=True); s.out=[]; s.skip=0
    def handle_starttag(s,t,a):
        if t in ('style','script'): s.skip+=1
        if t in ('td','th'): s.out.append(' | ')
        if t in s.BLOCK: s.out.append('\n')
    def handle_endtag(s,t):
        if t in ('style','script'): s.skip-=1
        if t in s.BLOCK: s.out.append('\n')
    def handle_data(s,d):
        if not s.skip: s.out.append(d)
p=P(); p.feed(open(sys.argv[1],encoding='utf-8').read())
t=''.join(p.out)
lines=[re.sub(r'\s+',' ',l).strip() for l in t.split('\n')]
lines=[l for l in lines if l]
open(sys.argv[2],'w',encoding='utf-8').write('\n'.join(lines)+'\n')
print(len(lines))

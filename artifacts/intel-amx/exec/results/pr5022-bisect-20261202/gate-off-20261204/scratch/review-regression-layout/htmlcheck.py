#!/usr/bin/env python3
"""Checks of one HTML page: balanced tags, [RefN] against the reference list, #links against ids, background colours."""
import sys, re, collections
from html.parser import HTMLParser
VOID = {"meta","link","br","hr","img","input","col","area","base","source","wbr","path","line","rect","circle","ellipse","polygon","polyline","use","stop"}
class P(HTMLParser):
    def __init__(s):
        super().__init__(convert_charrefs=True); s.stack=[]; s.err=[]; s.ids=collections.Counter(); s.hrefs=[]; s.tags=collections.Counter(); s.selfclosed=collections.Counter()
    def handle_starttag(s,tag,attrs):
        s.tags[tag]+=1
        a=dict(attrs)
        if "id" in a: s.ids[a["id"]]+=1
        if tag=="a" and a.get("href","").startswith("#"): s.hrefs.append((a["href"][1:],s.getpos()))
        raw=s.get_starttag_text() or ""
        if raw.rstrip().endswith("/>"): s.selfclosed[tag]+=1; return
        if tag in ("meta","link","br","hr","img","input","col","wbr"): return
        s.stack.append((tag,s.getpos()))
    def handle_startendtag(s,tag,attrs):
        s.tags[tag]+=1; s.selfclosed[tag]+=1
        a=dict(attrs)
        if "id" in a: s.ids[a["id"]]+=1
    def handle_endtag(s,tag):
        if not s.stack: s.err.append("end tag </%s> at %s with an empty stack"%(tag,s.getpos())); return
        if s.stack[-1][0]==tag: s.stack.pop(); return
        s.err.append("end tag </%s> at line %d does not close <%s> opened at line %d"%(tag,s.getpos()[0],s.stack[-1][0],s.stack[-1][1][0]))
        for k in range(len(s.stack)-1,-1,-1):
            if s.stack[k][0]==tag: del s.stack[k:]; break
path=sys.argv[1]; t=open(path,encoding="utf-8").read()
p=P(); p.feed(t); p.close()
print(path)
print("  tags:",sum(p.tags.values()),"start tags;", "mismatch errors:",len(p.err),"; left open at the end:",[x[0] for x in p.stack])
for e in p.err[:10]: print("   ",e)
dup=[k for k,v in p.ids.items() if v>1]; print("  ids:",len(p.ids),"duplicate ids:",dup)
miss=sorted(set(h for h,_ in p.hrefs if h not in p.ids)); print("  links #x:",len(p.hrefs),"distinct targets:",len(set(h for h,_ in p.hrefs)),"without a target:",miss)
sec=[i for i in p.ids if i.startswith("sec-")]; print("  ids sec-*:",sorted(sec)); print("  sec-* ids without a link:",sorted(set(sec)-set(h for h,_ in p.hrefs)))
# references
body=t[t.index("<body"):]
i=body.rfind("References</h2>")
refsec=body[i:]; main=body[:i]
defs=re.findall(r"<li>\[Ref(\d+)\]",refsec); used=re.findall(r"\[Ref(\d+)\]",main)
print("  reference list entries:",defs)
print("  refs used in the body:",dict(sorted(collections.Counter(int(u) for u in used).items())))
print("  used without an entry:",sorted(set(used)-set(defs),key=int),"; entries never used:",sorted(set(defs)-set(used),key=int),"; duplicate entries:",[k for k,v in collections.Counter(defs).items() if v>1])
print("  [Ref with another form:",sorted(set(re.findall(r"\[Ref[^\]\d][^\]]*\]|\[Ref\d+[^\]\d][^\]]*\]",body)))[:5])
# background
css="\n".join(re.findall(r"<style>(.*?)</style>",t,re.S))
print("  prefers-color-scheme:",len(re.findall(r"prefers-color-scheme",t)),"; color-scheme:",re.findall(r"color-scheme[^;}]*",t)[:3], "; data-theme:",len(re.findall(r"data-theme",t)))
def lum(h):
    h=h.lstrip("#"); 
    if len(h)==3: h="".join(c*2 for c in h)
    r,g,b=[int(h[i:i+2],16)/255 for i in (0,2,4)]; return 0.2126*r+0.7152*g+0.0722*b
bgs=re.findall(r"background(?:-color)?\s*:\s*([^;}]+)",css)+re.findall(r'style="[^"]*background(?:-color)?\s*:\s*([^;"]+)',t)
cols=collections.Counter()
for b in bgs:
    for h in re.findall(r"#[0-9a-fA-F]{3,8}\b",b): cols[h.lower()]+=1
dark=[(c,round(lum(c[:7]),2),n) for c,n in cols.items() if len(c) in (4,7) and lum(c)<0.5]
print("  background colours:",len(cols),"distinct; darker than 50 % luminance:",dark)
m=re.search(r"body\s*\{[^}]*\}",css); print("  body rule:",m.group(0)[:200] if m else None)
m=re.search(r":root\s*\{[^}]*\}",css); print("  :root rule:",m.group(0)[:400] if m else None)
fills=collections.Counter(re.findall(r'fill="(#[0-9a-fA-F]{3,6})"',t)); print("  svg fill attributes:",dict(fills))
print("  script tags:",p.tags.get("script",0),"; svg:",p.tags.get("svg",0),"; table:",p.tags.get("table",0),"; details:",p.tags.get("details",0))

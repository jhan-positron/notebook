#!/usr/bin/env python3
"""HTML checks of the page: balanced tags, references, inner links, light background.
Usage: htmlcheck.py page.html"""
import sys, re, collections
from html.parser import HTMLParser
VOID={"area","base","br","col","embed","hr","img","input","link","meta","source","track","wbr"}
src=open(sys.argv[1],encoding="utf-8").read()
class P(HTMLParser):
    def __init__(s):
        super().__init__(convert_charrefs=True)
        s.stack=[]; s.errors=[]; s.ids=collections.Counter(); s.hrefs=[]; s.count=collections.Counter(); s.selfclosed=collections.Counter()
        s.text=[]; s.skip=0; s.in_refs=False
    def attrs(s,tag,attrs):
        d=dict(attrs)
        if "id" in d: s.ids[d["id"]]+=1
        if tag=="a" and "href" in d: s.hrefs.append(d["href"])
    def handle_starttag(s,tag,attrs):
        s.count[tag]+=1; s.attrs(tag,attrs)
        if tag in ("style","script"): s.skip+=1
        if tag not in VOID: s.stack.append((tag,s.getpos()))
    def handle_startendtag(s,tag,attrs):
        s.count[tag]+=1; s.selfclosed[tag]+=1; s.attrs(tag,attrs)
    def handle_endtag(s,tag):
        if tag in ("style","script"): s.skip-=1
        if tag in VOID:
            s.errors.append("end tag of a void element </%s> at %s"%(tag,s.getpos())); return
        if not s.stack:
            s.errors.append("end tag </%s> at %s with no open tag"%(tag,s.getpos())); return
        top,pos=s.stack[-1]
        if top==tag: s.stack.pop()
        else:
            s.errors.append("end tag </%s> at %s, but the open tag is <%s> of %s"%(tag,s.getpos(),top,pos))
            # recover: pop to the matching tag when there is one
            names=[t for t,_ in s.stack]
            if tag in names:
                while s.stack and s.stack[-1][0]!=tag: s.stack.pop()
                s.stack.pop()
    def handle_data(s,d):
        if not s.skip: s.text.append(d)
p=P(); p.feed(src); p.close()
print("tags opened:",sum(p.count.values()),"kinds:",len(p.count),"self-closed (svg style):",dict(p.selfclosed))
print("tag errors:",len(p.errors)); [print("  ",e) for e in p.errors[:20]]
print("tags left open at the end:",[(t,pos) for t,pos in p.stack])
dups={k:v for k,v in p.ids.items() if v>1}
print("ids:",len(p.ids),"ids used twice or more:",dups)
inner=[h for h in p.hrefs if h.startswith("#")]
missing=sorted(set(h for h in inner if h[1:] not in p.ids))
print("links:",len(p.hrefs),"inner links:",len(inner),"distinct inner targets:",len(set(inner)),"inner links without target:",missing)
print("outer links:",sorted(set(h for h in p.hrefs if not h.startswith("#"))))
sec=sorted(set(h for h in inner if h.startswith("#sec-")))
print("links #sec-x:",sec)
print("ids sec-*:",sorted(k for k in p.ids if k.startswith("sec-")))
# references
body=src[src.index("<body"):]
i=body.rfind("References</h2>")
if i<0: i=body.rfind(">References<")
main,refs=body[:i],body[i:]
used=collections.Counter(int(k) for k in re.findall(r"\[Ref(\d+)\]",re.sub(r"<[^>]+>","",main)))
listed=[int(k) for k in re.findall(r"<li>\[Ref(\d+)\]",refs)]
print("references used in the body:",dict(sorted(used.items())))
print("reference list entries:",listed)
print("used without entry:",sorted(set(used)-set(listed)),"entries never used:",sorted(set(listed)-set(used)),"entries twice:",[k for k in set(listed) if listed.count(k)>1])
# light background
css="\n".join(re.findall(r"<style>(.*?)</style>",src,flags=re.S))
print("style blocks:",len(re.findall(r"<style>",src)),"css chars:",len(css))
print("prefers-color-scheme:",len(re.findall(r"prefers-color-scheme",src)),"color-scheme declarations:",re.findall(r"color-scheme:[^;}]+",src))
print("meta color-scheme:",re.findall(r'<meta name="color-scheme"[^>]*>',src), "data-theme/class dark:",len(re.findall(r'data-theme|class="[^"]*dark',src)))
def lum(hexc):
    h=hexc.lstrip("#")
    if len(h)==3: h="".join(c*2 for c in h)
    r,g,b=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return 0.2126*r+0.7152*g+0.0722*b
vars_={k:v for k,v in re.findall(r"--([\w-]+):(#[0-9a-fA-F]{3,6})",css)}
bgs=re.findall(r"([^{}]+)\{[^{}]*?background(?:-color)?:([^;}]+)",css)
dark=[]
for sel,val in bgs:
    val=val.strip(); m=re.match(r"var\(--([\w-]+)\)",val)
    col=vars_.get(m.group(1)) if m else (val if re.match(r"#[0-9a-fA-F]{3,6}$",val) else None)
    if col and lum(col)<0.5: dark.append((sel.strip()[-60:],val,col,round(lum(col),2)))
print("background declarations:",len(bgs),"with a dark colour (luminance < 0.5):",dark)
for name in ("ground","surface","band","tint"):
    print("  --%s %s luminance %.2f"%(name,vars_[name],lum(vars_[name])))

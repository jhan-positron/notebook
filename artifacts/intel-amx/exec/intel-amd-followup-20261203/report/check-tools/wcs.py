import sys, re, html
h = open(sys.argv[1]).read()
a = h.find('<div class="part1">'); b = h.find('End of part 1')
p1 = h[a:b]
p1 = re.sub(r"<details>.*?</details>", " ", p1, flags=re.S)
p1 = re.sub(r"<svg.*?</svg>", " ", p1, flags=re.S)
txt = lambda s: html.unescape(re.sub(r"<[^>]+>", " ", s))
wc = lambda s: len(re.findall(r"\S+", txt(s)))
tot = 0
for sec in re.split(r"(?=<section)", p1):
    if not sec.startswith("<section"):
        print("%4d  [before the first section: title, prompt]" % wc(sec)); continue
    n = wc(sec); tot += n
    h2 = re.search(r"<h2>(.*?)</h2>", sec, re.S)
    print("%4d  SECTION %s" % (n, txt(h2.group(1))[:60] if h2 else "?"))
    for tag, name in (("blockquote", "subtitle"), ("h2", "heading"), ("figcaption", "caption"), ("li", "bullet"), ("tr", "row"), ("p", "para")):
        for m in re.finditer(r"<%s[ >].*?</%s>" % (tag, tag), sec, re.S):
            if tag == "p" and "<li" in m.group(0): continue
            print("      %4d %-8s %s" % (wc(m.group(0)), name, " ".join(txt(m.group(0)).split())[:70]))
print("total of the sections:", tot)

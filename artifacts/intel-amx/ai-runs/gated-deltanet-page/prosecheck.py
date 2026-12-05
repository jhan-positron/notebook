"""Plain-English self-check of the added prose of the page (not of the article text).

Usage: python3 prosecheck.py <page.html> [--dump]
Reports semicolons, long sentences, words that suggest two claims in one sentence, and a list of
idioms and uncommon words. With --dump it prints all added sentences.
"""
import html
import re
import sys

doc = open(sys.argv[1], encoding="ascii").read()
dump = "--dump" in sys.argv
doc = re.sub(r"<(script|style)\b.*?</\1>", " ", doc, flags=re.S)
doc = re.sub(r"<svg\b.*?</svg>", " ", doc, flags=re.S)
doc = re.sub(r'<div class="orig">.*?</div>(?=\s*(<figure class="listing"|<section|<details|</details>))', " ", doc, flags=re.S)
doc = re.sub(r"<pre\b.*?</pre>", " CODE. ", doc, flags=re.S)
doc = re.sub(r'<div class="formula">.*?</div>', " FORMULA. ", doc, flags=re.S)
doc = re.sub(r'<span class="chk">.*?</span>', " ", doc, flags=re.S)
doc = re.sub(r'<a class="ref"[^>]*>.*?</a>', " ", doc, flags=re.S)
doc = re.sub(r"<code>(.*?)</code>", lambda m: "`" + re.sub(r"\s+", "_", m.group(1)) + "`", doc, flags=re.S)
doc = re.sub(r"</(li|p|h1|h2|h3|h4|td|th|summary|figcaption|tr|div)>", " \n", doc)
doc = re.sub(r"<[^>]+>", " ", doc)
doc = html.unescape(doc)
sent = []
for block in doc.split("\n"):
    block = " ".join(block.split())
    if not block:
        continue
    for s in re.split(r"(?<=[.?!])\s+(?=[A-Z`“(αβ])", block):
        s = s.strip()
        if s:
            sent.append(s)
print("sentences and fragments:", len(sent))
if dump:
    for s in sent:
        print("  |", s)
    sys.exit(0)


def words(s):
    return [w for w in re.findall(r"[A-Za-z0-9_`'’().\[\]:,=+\-−×/]+", s) if re.search(r"[A-Za-z0-9]", w)]


print("== semicolons")
for s in sent:
    if ";" in s:
        print("  ", s)
print("== sentences longer than 30 words")
for s in sent:
    if len(words(s)) > 30:
        print("  %d: %s" % (len(words(s)), s))
print("== split-test words (because, since, which means, so that, while, although, whereas)")
for s in sent:
    if re.search(r"\b(because|since|which means|so that|although|whereas|while)\b", s, flags=re.I):
        print("  ", s)
IDIOMS = ["under the hood", "low-hanging", "moving parts", "a wash", "noise floor", "boils down", "in a nutshell",
          "at a glance", "on the fly", "out of the box", "rule of thumb", "bottom line", "big picture", "ballpark",
          "sanity", "trade-off", "tradeoff", "kick", "leverage", "deep dive", "dive", "takeaway", "key insight",
          "crucial", "straightforward", "essentially", "basically", "simply", "just ", "merely", "obviously",
          "of course", "note that", "in other words", "aka", "i.e.", "e.g.", "via ", "vs", "etc", "in turn",
          "on top of", "hand in hand", "by hand", "hands ", "walk through", "walks ", "recap", "tweak", "glue",
          "boilerplate", "gotcha", "caveat", "nuance", "pinpoint", "spot ", "handy", "tricky", "heavy lifting",
          "squash", "squeeze ", "squeezes", "blend", "wipe", "fade", "nudge", "toy", "knob", "dial", "valve",
          "bucket", "slot", "pipeline", "plumbing", "wire", "flows", "bottleneck", "footprint", "landscape",
          "holistic", "robust", "seamless", "delve", "utilize", "facilitate", "paradigm", "myriad", "plethora",
          "albeit", "henceforth", "thus", "hence", "whilst", "thereby", "wherein", "aforementioned"]
print("== idioms and uncommon words")
low = [(s, s.lower()) for s in sent]
for w in IDIOMS:
    for s, l in low:
        if w in l:
            print("  [%s] %s" % (w.strip(), s))

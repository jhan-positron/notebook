"""Build ~/tmp/GatedDeltaNet.html from the article page and the check results.

Inputs:
  ~/tmp/beyond-standard-llms-2-5-and-2-6.html      the article sections (text and images)
  code/gated_attention.py, code/gated_deltanet.py  the two listings as text
  out/results.json                                 written by check.py (run it first)

Usage:  python3 gen_page.py [output path]

The page is plain ASCII: every other character is written as a numeric character reference.
"""
import json
import os
import re
import sys

import text_25
import text_26
import text_fwd
from pagelib import Ctx

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.expanduser("~/tmp/beyond-standard-llms-2-5-and-2-6.html")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/tmp/GatedDeltaNet.html")

R = json.load(open(os.path.join(HERE, "out", "results.json")))
assert all(c["ok"] for c in R["checks"])
C = Ctx(R, HERE)
n_checks = len(R["checks"])

# ------------------------------------------------------------------ the article, cut into its parts
src = open(SRC, encoding="utf-8").read()
body = src[src.index("<main>") + 6:src.index("</main>")]
parts = re.split(r'(<figure class="code-image".*?</figure>)', body, flags=re.S)
assert len(parts) == 5, len(parts)
pre1, codefig1, mid, codefig2, post = parts
i26 = mid.index("<h2><strong>2.6 Gated DeltaNet</strong></h2>")
after1, sec26 = mid[:i26], mid[i26:]
icode = sec26.index("<p><span>In code, a simplified version")
sec26a, sec26b = sec26[:icode], sec26[icode:]
assert sec26b.count("</p>") == 1 and sec26b.endswith("</p>"), sec26b[-80:]
article_chars = sum(len(p) for p in (pre1, after1, sec26a, sec26b, post))


def orig_img(fig):
    m = re.search(r'<img class="original"[^>]*>', fig)
    assert m
    return m.group(0).replace('class="original" ', "").replace(
        'alt=""', 'alt="The code listing as an image, as the article shows it"')


def set_id(fragment, old, new):
    assert fragment.count(old) == 1, old
    return fragment.replace(old, new)


pre1 = set_id(pre1, "<h2><strong>2.5 Gated Attention</strong></h2>",
              '<h2 id="s25"><strong>2.5 Gated Attention</strong></h2>')
sec26a = set_id(sec26a, "<h2><strong>2.6 Gated DeltaNet</strong></h2>",
                '<h2 id="s26"><strong>2.6 Gated DeltaNet</strong></h2>')
sec26a = set_id(sec26a, '<figure class="diagram" style="max-width:527px">',
                '<figure class="diagram" id="fig8" style="max-width:527px">')
post = set_id(post, '<figure class="diagram" style="max-width:728px">',
              '<figure class="diagram" id="fig9" style="max-width:728px">')
for frag in (pre1, after1, sec26a, sec26b, post):
    assert "print-strips" not in frag and "code-image" not in frag


def orig(fragment):
    return '<div class="orig">%s</div>' % fragment


# ------------------------------------------------------------------ page parts
CSS = open(os.path.join(HERE, "page.css"), encoding="utf-8").read()
JS = open(os.path.join(HERE, "page.js"), encoding="utf-8").read()
assert all(ord(c) < 128 for c in CSS + JS)

head = C.t("""<h1>Gated attention and Gated DeltaNet, with the code explained</h1>
<p class="meta">Sections 2.5 and 2.6 of the article “Beyond Standard LLMs” by Sebastian Raschka {{ref:article}},
with explanations added on 2026-12-01.</p>
<div class="short"><h2>Short version</h2>
<p>This page keeps sections 2.5 and 2.6 of the article unchanged, and it adds explanations of the Python code and
new diagrams. Gated attention is ordinary attention (each piece of text, named a token, collects information from
the tokens before it) with one more step: each number of the result is multiplied by a factor between 0 and 1.
Gated DeltaNet has no attention step: each token reduces the numbers of a small table, corrects the table with two
vectors of its own (its key and its value), and reads its output from the table.</p></div>
<!--WORDS-->
<div class="howto"><h2>How to read this page</h2>
<ul>
<li><span class="serif">Text in this serif font is the article. It is unchanged.</span></li>
<li>Text with a blue line on the left is added. It explains the code and the figures. The added figures have letters
(Figure A to Figure I). The figures of the article keep their numbers (Figure 8 and Figure 9).</li>
<li>The article shows its two code listings as images. This page shows them as text with the same line numbers.
The images are folded under each listing.</li>
<li>Listing 1 is the code of gated attention. Listing 2 is the code of Gated DeltaNet. A line number always belongs
to the listing that the section explains.</li>
<li>All shape examples use one set of sizes:
  <ul>
  <li>`b` = 2 sequences,</li>
  <li>`num_tokens` = 6 tokens,</li>
  <li>`d_in` = 10 numbers in each input vector,</li>
  <li>`d_out` = 12 numbers in each output vector,</li>
  <li>`num_heads` = 3 heads,</li>
  <li>`head_dim` = 4 numbers for each head.</li>
  </ul>
The six sizes differ on purpose. Each number in a shape then tells which dimension it is.</li>
<li>A script ran both listings with PyTorch {{torch}} and checked the statements of this page. {{ref:checks}}
A label such as [Ref2: D22] names one check. <a href="#checks">The list of all {{n}} checks</a> is at the end.</li>
<li>Listing 2 has one defect, at line 67. <a href="#line67">The note under Listing 2</a> explains it.</li>
</ul></div>
""", torch=R["torch"].split("+")[0], n=n_checks)

toc = C.t("""<nav class="toc"><h2>Contents</h2>
<ol>
<li><a href="#linear">What `Linear` is</a> <span class="tag">added</span></li>
<li><a href="#s25">2.5 Gated Attention</a> (the article, with <a href="#listing1">Listing 1</a>)
  <ul><li><a href="#s25x">The code of Listing 1 explained: x, gate and sigmoid</a> <span class="tag">added</span></li></ul></li>
<li><a href="#s26">2.6 Gated DeltaNet</a> (the article, with <a href="#listing2">Listing 2</a>)
  <ul>
  <li><a href="#picture">A more intuitive picture of Gated DeltaNet</a> <span class="tag">added</span></li>
  <li><a href="#line67">Line 67 of Listing 2 is a defect</a> <span class="tag">added</span></li>
  <li><a href="#fwd">The code of Listing 2 explained: forward() line by line</a> <span class="tag">added</span>
    <ul>
    <li><a href="#idx">What `keys[:, :, t]` means</a></li>
    <li><a href="#unsq">What `unsqueeze(-1)` means</a></li>
    <li><a href="#lines">The lines of `forward()` in order</a></li>
    </ul></li>
  </ul></li>
<li><a href="#checks">How the statements of this page were checked</a> <span class="tag">added</span></li>
<li><a href="#refs">References</a></li>
</ol></nav>
""")

listing1 = C.listing(1, "gated_attention.py",
                     "The gated attention code of the article, as text. The line numbers are those of the article.",
                     orig_img(codefig1), "#s25x", "The explanation of x, gate and sigmoid")
listing2 = C.listing(2, "gated_deltanet.py",
                     "The Gated DeltaNet code of the article, as text. The line numbers are those of the article. "
                     "Line 67 has a mark: it is a defect, and the note under the listing explains it.",
                     orig_img(codefig2), "#fwd", "The line-by-line explanation of forward()", bad=(67,))

page_body = "".join([
    head.replace("<!--WORDS-->", C.words()), toc,
    text_25.linear_section(C),
    orig(pre1), listing1, orig(after1),
    text_25.explained_25(C),
    orig(sec26a),
    text_26.picture_section(C),
    orig(sec26b),
    listing2,
    text_26.line67_note(C),
    orig(post),
    text_fwd.forward_section(C),
    C.checks_section(),
    C.references(),
])

doc = ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
       '<meta name="viewport" content="width=device-width,initial-scale=1">'
       '<meta name="color-scheme" content="light">'
       '<meta name="author" content="Sebastian Raschka (article sections 2.5 and 2.6), with explanations added">'
       "<title>Gated DeltaNet</title>\n<style>\n%s</style></head>\n<body><main>\n%s\n</main>\n<script>\n%s</script>\n"
       "</body></html>\n") % (CSS, page_body, JS)


def to_ascii(s):
    return "".join(c if ord(c) < 128 else "&#%d;" % ord(c) for c in s)


doc = to_ascii(doc)
assert all(ord(c) < 128 for c in doc)
C.final_checks(doc)
# every character of the article fragments is in the page, in order
pos = 0
for frag in (pre1, after1, sec26a, sec26b, post):
    found = doc.find(to_ascii(frag), pos)
    assert found >= 0, "article fragment missing"
    pos = found + 1
with open(OUT, "w", encoding="ascii") as fh:
    fh.write(doc)
print("wrote %s: %d bytes, %d svg figures, %d checks, article text %d characters kept" % (
    OUT, len(doc), doc.count("<svg"), n_checks, article_chars))

"""ownh.py <html> <regex> [heading regex] [ctx]: hits of the regex in the page's own text, counted for each heading.
With a heading regex: the contexts of the hits under the headings that match it."""
import sys, re, html
t = open(sys.argv[1]).read()
pat = sys.argv[2]
hrx = sys.argv[3] if len(sys.argv) > 3 else None
ctx = int(sys.argv[4]) if len(sys.argv) > 4 else 80
t = re.sub(r"<style>.*?</style>|<script>.*?</script>", " ", t, flags=re.S)
QUOTE = r"<q>.*?</q>|<pre.*?</pre>|<blockquote.*?</blockquote>|<code>.*?</code>"
def plain(x):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x)))
own = re.sub(QUOTE, " ‹quote› ", t, flags=re.S)
pieces = re.split(r"(<h[23][^>]*>.*?</h[23]>)", own, flags=re.S)
head, counts, order = "(top)", {}, []
for p in pieces:
    if re.match(r"<h[23]", p):
        head = plain(p).strip()[:70]
    txt = plain(p)
    for m in re.finditer(pat, txt):
        if head not in counts:
            counts[head] = 0; order.append(head)
        counts[head] += 1
        if hrx and re.search(hrx, head):
            print("  [%s] ...%s..." % (head[:28], txt[max(0, m.start() - ctx):m.end() + ctx]))
if not hrx:
    for h in order:
        print("%4d  %s" % (counts[h], h))
print("total", sum(counts.values()))

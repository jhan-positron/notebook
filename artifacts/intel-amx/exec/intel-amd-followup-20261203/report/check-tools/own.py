"""own.py <html> [--ctx N] <regex...>: each phrase in the page's own text and in quoted text (q, pre, blockquote, the prompt),
with the heading above each hit in the own text."""
import sys, re, html
args = sys.argv[1:]
ctx = 90
if "--ctx" in args:
    i = args.index("--ctx"); ctx = int(args[i + 1]); del args[i:i + 2]
t = open(args[0]).read()
t = re.sub(r"<style>.*?</style>|<script>.*?</script>", " ", t, flags=re.S)
k = t.index("Part 2: the investigation record")
QUOTE = r"<q>.*?</q>|<pre.*?</pre>|<blockquote.*?</blockquote>|<code>.*?</code>"
def plain(x):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x)))
def split(seg):
    quoted = " ".join(plain(m.group(0)) for m in re.finditer(QUOTE, seg, flags=re.S))
    own = re.sub(QUOTE, " ‹quote› ", seg, flags=re.S)
    return own, quoted
for pat in args[1:]:
    print("== %s" % pat)
    for name, seg in (("part 1", t[:k]), ("part 2", t[k:])):
        own, quoted = split(seg)
        nq = len(re.findall(pat, quoted))
        # the own text with its headings
        pieces = re.split(r"(<h[23][^>]*>.*?</h[23]>)", own, flags=re.S)
        head, hits = "(top)", []
        for p in pieces:
            if re.match(r"<h[23]", p):
                head = plain(p).strip()[:60]
                txt = plain(p)
            else:
                txt = plain(p)
            for m in re.finditer(pat, txt):
                hits.append((head, txt[max(0, m.start() - ctx):m.end() + ctx]))
        print("   %s: own text %d, quoted text %d" % (name, len(hits), nq))
        for h, c in hits[:12]:
            print("      [%s] ...%s..." % (h, c))

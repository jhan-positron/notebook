"""cutnum.py <pdf> <html> [first page] [last page]: numbers that the print cut at a line end.
A line end counts as a cut when the two pieces stand joined in the page text and never with a space between them."""
import sys, re, html, fitz
doc = fitz.open(sys.argv[1])
t = open(sys.argv[2]).read()
t = re.sub(r"<style>.*?</style>|<script>.*?</script>", " ", t, flags=re.S)
t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))
a = int(sys.argv[3]) if len(sys.argv) > 3 else 1
b = int(sys.argv[4]) if len(sys.argv) > 4 else len(doc)
cuts, seen = [], 0
for n in range(a - 1, b):
    for blk in doc[n].get_text("dict")["blocks"]:
        lines = blk.get("lines") or []
        txt = [("".join(s["text"] for s in ln["spans"]), ln["bbox"]) for ln in lines]
        for (t1, b1), (t2, b2) in zip(txt, txt[1:]):
            if b2[1] < b1[3] - 2:
                continue
            m1, m2 = re.search(r"(\S+)\s*$", t1), re.match(r"\s*(\S+)", t2)
            if not m1 or not m2:
                continue
            x, y = m1.group(1), m2.group(1)
            if not (re.search(r"[\d,.]$", x) and re.match(r"[\d,.]", y) and re.search(r"\d", x) and re.search(r"\d", y)):
                continue
            seen += 1
            if (x + y) in t and (x + " " + y) not in t:
                cuts.append((n + 1, x, y, t1[-36:], t2[:28]))
for c in cuts[:40]:
    print("page %d: %s | %s   [...%s // %s...]" % c)
print("line ends between two number pieces: %d, of them cuts inside a number: %d" % (seen, len(cuts)))

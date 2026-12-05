"""diff9.py <base html> <new html>: the text blocks of part 1 that differ (tags kept short)."""
import re, sys, difflib
def blocks(p):
    t = open(p, encoding="utf-8").read()
    e = t.find("End of part 1")
    t = t[:e] if e > 0 else t
    t = re.sub(r"<svg.*?</svg>", lambda m: "<svg>" + " | ".join(re.findall(r"<text[^>]*>(.*?)</text>", m.group(0), flags=re.S)) + "</svg>", t, flags=re.S)
    t = re.sub(r"<style.*?</style>", "", t, flags=re.S)
    parts = re.split(r"(?=<(?:li|h2|p|td|blockquote|summary|section|figcaption)\b)", t)
    return [re.sub(r"\s+", " ", x).strip() for x in parts if x.strip()]
a, b = blocks(sys.argv[1]), blocks(sys.argv[2])
sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
for op, i1, i2, j1, j2 in sm.get_opcodes():
    if op == "equal":
        continue
    for x in a[i1:i2]:
        print("- " + x[:1500])
    for x in b[j1:j2]:
        print("+ " + x[:1500])
    print()

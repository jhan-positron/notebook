"""Text view of parts of the trial page. usage: p2look.py <html> <start regex>=<chars> ..."""
import html, re, sys
t = open(sys.argv[1]).read()
t = re.sub(r"<svg.*?</svg>", "[SVG]", t, flags=re.S)
t = re.sub(r"</t[dh]>", " | ", t)
t = re.sub(r"</(tr|p|li|h\d|pre|figcaption)>|<br\s*/?>", "\n", t)
t = html.unescape(re.sub(r"<[^>]+>", "", t))
t = re.sub(r"[ \t]+", " ", t)
for a in sys.argv[2:]:
    rx, n = a.rsplit("=", 1)
    ms = list(re.finditer(rx, t))
    print("#### %s : %d hits" % (rx, len(ms)))
    if ms and int(n) > 0:
        i = ms[-1].start() if rx.startswith("LAST:") else ms[0].start()
        print(t[i:i + int(n)])

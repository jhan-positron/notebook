"""fontmin.py <pdf> <pages>: the type sizes on the first pages, in pt, with the count of characters and an example."""
import sys, fitz, collections
doc = fitz.open(sys.argv[1])
for n in range(int(sys.argv[2])):
    by = collections.defaultdict(lambda: [0, ""])
    for blk in doc[n].get_text("dict")["blocks"]:
        for ln in blk.get("lines", []):
            for sp in ln["spans"]:
                t = sp["text"].strip()
                if not t: continue
                k = round(sp["size"], 2)
                by[k][0] += len(t)
                if len(t) > len(by[k][1]): by[k][1] = t[:60]
    print("page", n + 1)
    for k in sorted(by):
        print("  %5.2f pt = %5.2f px  %5d chars  %s" % (k, k * 96 / 72, by[k][0], by[k][1]))

import sys
from pypdf import PdfReader
r = PdfReader(sys.argv[1])
want = sys.argv[2:]
for i, pg in enumerate(r.pages):
    t = " ".join((pg.extract_text() or "").split())
    for w in want:
        if w in t:
            print(i + 1, "|", w)

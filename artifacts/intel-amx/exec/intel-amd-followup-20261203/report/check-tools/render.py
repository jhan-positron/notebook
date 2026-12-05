"""Renders pages of a PDF to PNG files: render.py <pdf> <out prefix> <page numbers from 1...> [--zoom Z]"""
import sys, fitz
args = [a for a in sys.argv[1:] if not a.startswith("--")]
zoom = 1.6
if "--zoom" in sys.argv:
    zoom = float(sys.argv[sys.argv.index("--zoom") + 1]); args = [a for a in args if a != str(zoom) and a != sys.argv[sys.argv.index("--zoom") + 1]]
pdf, pre, pages = args[0], args[1], [int(x) for x in args[2:]]
doc = fitz.open(pdf)
for n in pages:
    pix = doc[n - 1].get_pixmap(matrix=fitz.Matrix(zoom, zoom))
    pix.save("%s%d.png" % (pre, n))
    print("%s%d.png" % (pre, n), pix.width, pix.height)

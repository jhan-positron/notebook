"""clip.py <pdf> <page from 1> <x0> <y0> <x1> <y1> <out.png> [zoom]: a part of a printed page, coordinates in CSS px of the print area."""
import sys, fitz
pdf, n = sys.argv[1], int(sys.argv[2])
x0, y0, x1, y1 = [float(v) * 72.0 / 96.0 + 36.0 for v in sys.argv[3:7]]
zoom = float(sys.argv[8]) if len(sys.argv) > 8 else 3.0
pg = fitz.open(pdf)[n - 1]
pix = pg.get_pixmap(matrix=fitz.Matrix(zoom, zoom), clip=fitz.Rect(x0, y0, x1, y1))
pix.save(sys.argv[7]); print(sys.argv[7], pix.width, pix.height)

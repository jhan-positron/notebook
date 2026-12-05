#!/usr/bin/env python3
"""amd-overview-20261204: screenshot of a page file with the headless browser of Playwright, cut into tiles.

The font link of the page is replaced by a local copy of the font files (cache folder), because the headless
browser stalls on the remote font request here. Recipe: muse-glimmer/amd-fix-brief/print_check.py.
Usage: shot.py <page.html> <out folder> [width] [height]   (PNG tiles of 1,300 px height: tile-01.png, ...)"""
import glob
import hashlib
import os
import re
import subprocess
import sys
import urllib.request

page, out = os.path.abspath(sys.argv[1]), sys.argv[2]
width = int(sys.argv[3]) if len(sys.argv) > 3 else 1200
height = int(sys.argv[4]) if len(sys.argv) > 4 else 9000
CACHE = os.path.expanduser("~/.cache/amd-overview-shot")
FONTS = os.path.join(CACHE, "fonts")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
FONT_URL = r"https://fonts\.gstatic\.com/[^)]+\.woff2"
os.makedirs(out, exist_ok=True)
os.makedirs(FONTS, exist_ok=True)


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=40) as r:
        return r.read()


def ffile(url):
    return os.path.join(FONTS, hashlib.md5(url.encode()).hexdigest()[:12] + ".woff2")


text = open(page, encoding="utf-8").read()
link = re.search(r'<link rel="stylesheet" href="(https://fonts\.googleapis\.com/[^"]+)">', text)
if link:
    url = link.group(1).replace("&amp;", "&")
    cssf = os.path.join(FONTS, hashlib.md5(url.encode()).hexdigest()[:12] + ".css")
    if not os.path.exists(cssf):
        open(cssf, "wb").write(fetch(url))
    css = open(cssf, encoding="utf-8").read()
    for u in sorted(set(re.findall(FONT_URL, css))):
        if not os.path.exists(ffile(u)):
            open(ffile(u), "wb").write(fetch(u))
    css = re.sub(FONT_URL, lambda m: "file://" + ffile(m.group(0)), css)
    text = text.replace(link.group(0), "<style>" + css + "</style>")
local = os.path.join(CACHE, "page.local.html")
# The page is printed to a PDF with pages of the wanted width, and every PDF page becomes one PNG tile. One tall
# screenshot fails here: the GPU process of the headless browser ends on a large surface.
text = text.replace("</style>", "@page { size: %dpx 1500px; margin: 0; } @media print { html, body { background: #f8f9fb; -webkit-print-color-adjust: exact; print-color-adjust: exact; } }</style>" % width, 1) if not link else text.replace("</style></head>", "@page { size: %dpx 1500px; margin: 0; } @media print { html, body { background: #f8f9fb; -webkit-print-color-adjust: exact; print-color-adjust: exact; } }</style></head>" % width, 1)
open(local, "w", encoding="utf-8").write(text)
for f in glob.glob(os.path.join(out, "tile-*.png")):
    os.remove(f)
shell = sorted(glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-linux64/*-headless-shell")))[-1]
pdf = os.path.join(out, "page.pdf")
ok = False
for attempt in (1, 2, 3):
    try:
        subprocess.run([shell, "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", "--virtual-time-budget=4000",
                        "--no-pdf-header-footer", "--print-to-pdf=" + pdf, "file://" + local],
                       timeout=25, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ok = True
        break
    except subprocess.TimeoutExpired:
        print("browser call stalled, attempt", attempt, flush=True)
if not ok:
    raise SystemExit("the browser stalled in every attempt")
import fitz  # PyMuPDF  # noqa: E402

doc = fitz.open(pdf)
for n, pg in enumerate(doc, 1):
    pg.get_pixmap(matrix=fitz.Matrix(96 / 72.0, 96 / 72.0)).save(os.path.join(out, "tile-%02d.png" % n))
print("%d printed pages of %d x 1500 px -> tiles in %s" % (len(doc), width, out))

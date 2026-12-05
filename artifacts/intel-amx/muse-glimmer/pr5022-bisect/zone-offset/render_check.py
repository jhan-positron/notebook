#!/usr/bin/env python3
"""Print a page of this folder to PDF with a headless browser, count the printed pages and render them to pictures.

The browser calls, the local fonts and the measure of too wide elements come from print_check.py of the
block-search page (one folder up). Read its head for the traps of the headless browser.

Usage: python3 -B render_check.py [page.html] [--open]
  page.html  a page of this folder. Default: zone-offset.html.
  --open     opens every folded list before the print (to look at the folded tables).
Writes the PDF and one PNG for each printed page to the cache folder, and prints their paths.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import print_check as pc   # noqa: E402  (the print check of the block-search page)

NAMES = [a for a in sys.argv[1:] if not a.startswith("--")]
PAGE = os.path.join(HERE, NAMES[0] if NAMES else "zone-offset.html")


def main():
    os.makedirs(pc.CACHE, exist_ok=True)
    html = open(PAGE, encoding="utf-8").read()
    link = re.search(r'<link rel="stylesheet" href="(https://fonts\.googleapis\.com/[^"]+)">', html)
    if not link:
        raise SystemExit("the page has no font link: the page count would not hold")
    html = html.replace(link.group(0), "<style>" + pc.local_font_css(link.group(1).replace("&amp;", "&")) + "</style>")
    name = os.path.splitext(os.path.basename(PAGE))[0]
    if "--open" in sys.argv:
        html = html.replace("<details>", "<details open>")
        name += ".open"
    local = os.path.join(pc.CACHE, name + ".local.html")
    with open(local, "w", encoding="utf-8") as f:
        f.write(html)
    pdf = os.path.join(pc.CACHE, name + ".pdf")
    base = [pc.browser(), "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", "--virtual-time-budget=4000"]
    pc.run_browser(base + ["--no-pdf-header-footer", "--print-to-pdf=" + pdf, "file://" + local])

    from pypdf import PdfReader
    import fitz   # PyMuPDF
    pages = len(PdfReader(pdf).pages)
    print("printed pages:", pages, "->", pdf)
    doc = fitz.open(pdf)
    for k in range(pages):
        out = os.path.join(pc.CACHE, "%s.p%02d.png" % (name, k + 1))
        doc[k].get_pixmap(matrix=fitz.Matrix(2, 2)).save(out)
        print("page %d as picture: %s" % (k + 1, out))
    wide = pc.wide_elements(base, html)
    print("elements wider than the text column: %d as the page loads, %d with every folded list opened" % (len(wide["folded"]), len(wide["open"])))
    for state in ("folded", "open"):
        for w in wide[state]:
            print("  %s: %s is %.1f px too wide (after the heading \"%s\")" % ("as loaded" if state == "folded" else "opened", w["tag"], w["over"], w["after"]))


if __name__ == "__main__":
    main()

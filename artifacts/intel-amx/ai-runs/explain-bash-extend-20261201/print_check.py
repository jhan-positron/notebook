#!/usr/bin/env python3
"""Print the result page to PDF with a headless browser, and count its letter pages.

Usage: python3 -B print_check.py [--shot] [--keep]
  Reads explain-bash-extension.html beside this script (the output of gen_page.py).
  Prints the number of printed pages and, per page, the free height above the bottom margin in CSS px.
  --keep  writes the print to explain-bash-extension.pdf beside the page (without it the PDF goes to the cache folder).
  --shot  also writes a screenshot (PNG, 816 px wide, scale 1.5) to the cache folder.

The page is a fragment for the Artifact tool. This script wraps it in the skeleton that the publisher adds, so that
it renders in standards mode. The two web fonts are read from local files: without them the text is about 10 %
wider, and the page count is wrong. The fonts are downloaded once into the cache folder.

Traps, seen on agentsrv on 2026-11-30 with Chrome 153 of Playwright (chromium_headless_shell-1243):
- A screenshot at scale 2 or 3 stalls when the window is taller than the page. Every browser process is idle
  during the stall, and the print works. Scale 1.5 works, so the screenshot uses it.
- A browser call stalls now and then. A stalled call is stopped and started again.
Leave 45 px or more free on each page: a line that just fits can wrap in another render.
"""
import glob
import hashlib
import os
import re
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, "explain-bash-extension.html")
CACHE = os.path.expanduser("~/.cache/amd-fix-brief-print-check")
FONTS = os.path.join(CACHE, "fonts")
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
FONT_FILE_URL = r"https://fonts\.gstatic\.com/[^)]+\.woff2"
# The head and the reset style that the artifact publisher puts in front of a page.
SKELETON_HEAD = ('<!doctype html><html><head><meta charset=utf8><meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover">'
                 '<style>:root{color-scheme:light;box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}'
                 'html{scroll-padding-top:env(safe-area-inset-top,0px)}body{margin:0;padding:0;font:14px -apple-system,BlinkMacSystemFont,sans-serif;background:#fff;color:#000}'
                 'img{max-width:100%}[hidden]:not([hidden=until-found i]){display:none!important}</style></head><body>\n')
PAPER_MARGIN_PT = 36.0   # @page{margin:0.5in}
PX_PER_PT = 96.0 / 72.0


def browser():
    found = sorted(glob.glob(os.path.expanduser(
        "~/.cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell")))
    if not found:
        raise SystemExit("no headless browser of Playwright under ~/.cache/ms-playwright")
    return found[-1]


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=40) as reply:
        return reply.read()


def font_file(url):
    return os.path.join(FONTS, hashlib.md5(url.encode()).hexdigest()[:12] + ".woff2")


def local_font_css(link_url):
    """The font stylesheet of the page, with every font file read from the cache folder."""
    os.makedirs(FONTS, exist_ok=True)
    css_file = os.path.join(FONTS, hashlib.md5(link_url.encode()).hexdigest()[:12] + ".css")
    if not os.path.exists(css_file):
        with open(css_file, "wb") as f:
            f.write(fetch(link_url))
    css = open(css_file, encoding="utf-8").read()
    for url in sorted(set(re.findall(FONT_FILE_URL, css))):
        if not os.path.exists(font_file(url)):
            with open(font_file(url), "wb") as f:
                f.write(fetch(url))
    return re.sub(FONT_FILE_URL, lambda m: "file://" + font_file(m.group(0)), css)


def run_browser(args, tries=3, timeout=15):
    for attempt in range(tries):
        try:
            subprocess.run(args, check=True, timeout=timeout, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        except subprocess.TimeoutExpired:
            print("browser call stalled, try %d of %d" % (attempt + 1, tries), flush=True)
    raise SystemExit("the browser stalled in every try")


def main():
    os.makedirs(CACHE, exist_ok=True)
    fragment = open(PAGE, encoding="utf-8").read()
    link = re.search(r'<link rel="stylesheet" href="(https://fonts\.googleapis\.com/[^"]+)">', fragment)
    if not link:
        raise SystemExit("the page has no font link: the page count would not hold")
    fragment = fragment.replace(link.group(0), "<style>" + local_font_css(link.group(1).replace("&amp;", "&")) + "</style>")
    local = os.path.join(CACHE, "explain-bash-extension.local.html")
    with open(local, "w", encoding="utf-8") as f:
        f.write(SKELETON_HEAD + fragment + "\n</body></html>")
    pdf = os.path.join(HERE if "--keep" in sys.argv else CACHE, "explain-bash-extension.pdf")
    base = [browser(), "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", "--virtual-time-budget=4000"]
    run_browser(base + ["--no-pdf-header-footer", "--print-to-pdf=" + pdf, "file://" + local])

    from pypdf import PdfReader
    reader = PdfReader(pdf)
    print("printed pages:", len(reader.pages), "->", pdf)
    for number, page in enumerate(reader.pages, 1):
        text_y = []

        def visit(text, cm, tm, font_dict, font_size):
            if text.strip():
                text_y.append(tm[4] * cm[1] + tm[5] * cm[3] + cm[5])
        page.extract_text(visitor_text=visit)
        lowest = min(text_y) if text_y else float(page.mediabox.height)
        print("page %d: free above the bottom margin: %.0f px" % (number, (lowest - PAPER_MARGIN_PT) * PX_PER_PT))
    if "--shot" in sys.argv:
        png = os.path.join(CACHE, "explain-bash-extension.png")
        run_browser(base + ["--window-size=816,%d" % int(os.environ.get("SHOT_HEIGHT","2600")), "--force-device-scale-factor=1.5", "--screenshot=" + png, "file://" + local])
        print("screenshot:", png)


if __name__ == "__main__":
    main()

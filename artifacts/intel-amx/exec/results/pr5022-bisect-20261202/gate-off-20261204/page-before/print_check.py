#!/usr/bin/env python3
"""Print the report to PDF with a headless browser, and check the page rules of its two parts.

The report (pr5022-bisect.html, the output of gen_page.py) follows the skill report-investigation:
  part 1  at most two letter pages, ends with the rule "End of part 1"
  part 2  the investigation record, starts on a fresh printed page

Usage: python3 -B print_check.py [--keep] [--shot] [--png 1,2,5]
  Reads pr5022-bisect.html beside this script, or the file that BISECT_OUT names.
  Prints the number of printed pages, the page of "End of part 1", the page where part 2 starts and, for every page
  of part 1, the free height above the bottom margin in CSS px. The exit status is 1 when a page rule is broken.
  --keep       writes the print to pr5022-bisect.pdf beside the page (without it the PDF goes to the cache folder).
  --shot       also writes a screenshot of the screen layout (PNG, 816 px wide, scale 1.5) to the cache folder.
  --png LIST   also renders these printed pages to PNG files in the cache folder (PyMuPDF, 144 dots per inch).

The web fonts are read from local files: without them the text is about 10 % wider, and the page count is wrong.
The fonts are downloaded once into the cache folder.

The tool also measures, in the screen layout, every element that is wider than the text column. The browser shrinks
the whole print when one element is too wide (seen on 2026-12-03: a table 27 px too wide made every page 3.4 % smaller,
and part 1 seemed to have 49 px more free height). So a wide element breaks the page rules too.

Traps, seen on agentsrv on 2026-11-30 with Chrome 153 of Playwright (chromium_headless_shell-1243):
- A screenshot at scale 2 or 3 stalls when the window is taller than the page. Every browser process is idle
  during the stall, and the print works. Scale 1.5 works, so the screenshot uses it.
- A browser call stalls now and then. A stalled call is stopped and started again.
Leave 45 px or more free on each page of part 1: a line that just fits can wrap in another render.
"""
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request
from html import unescape

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.environ.get("BISECT_OUT", os.path.join(HERE, "pr5022-bisect.html"))   # BISECT_OUT: a layout test of gen_page.py
CACHE = os.path.expanduser("~/.cache/amd-fix-brief-print-check")
FONTS = os.path.join(CACHE, "fonts")
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
FONT_FILE_URL = r"https://fonts\.gstatic\.com/[^)]+\.woff2"
PAPER_MARGIN_PT = 36.0   # @page{margin:0.5in}
PX_PER_PT = 96.0 / 72.0
END_OF_PART_1 = "End of part 1"
START_OF_PART_2 = "Part 2: the investigation record"
MIN_FREE_PX = 45
PART_1_PAGES = 2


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


def run_browser(args, tries=3, timeout=90):
    for attempt in range(tries):
        try:
            subprocess.run(args, check=True, timeout=timeout, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        except subprocess.TimeoutExpired:
            print("browser call stalled, try %d of %d" % (attempt + 1, tries), flush=True)
    raise SystemExit("the browser stalled in every try")


MEASURE_JS = """
<script>
document.fonts.ready.then(function () {
  var sheet = document.querySelector('.sheet');
  var cs = getComputedStyle(sheet);
  var right = sheet.getBoundingClientRect().right - parseFloat(cs.paddingRight) - parseFloat(cs.borderRightWidth);
  function heading(e) {
    for (var p = e; p; p = p.parentElement) {
      for (var q = p.previousElementSibling; q; q = q.previousElementSibling) {
        if (/^H[123]$/.test(q.tagName)) return q.textContent.slice(0, 60);
      }
    }
    return '';
  }
  function wide() {
    var out = [];
    document.querySelectorAll('.scroll, table, figure, .code, svg, p, li, h1, h2, h3, dl, .chase, .fac, .short').forEach(function (e) {
      var r = e.getBoundingClientRect();
      var over = Math.max(r.right - right, e.scrollWidth - e.clientWidth);
      if (r.width > 0 && over > 0.6) {
        out.push({tag: e.tagName.toLowerCase() + (e.className ? '.' + String(e.className.baseVal || e.className).replace(/ /g, '.') : ''),
                  over: Math.round(over * 10) / 10, after: heading(e)});
      }
    });
    return out;
  }
  var result = {folded: wide()};
  document.querySelectorAll('details').forEach(function (d) { d.open = true; });
  result.open = wide();
  var pre = document.createElement('pre');
  pre.id = 'wide-elements';
  pre.textContent = JSON.stringify(result);
  document.body.appendChild(pre);
});
</script>
"""


def wide_elements(base, html):
    """Elements wider than the text column in the screen layout (window 816 px): as the page loads, and with every
    folded list opened. A folded list is not printed, so only the first list counts for the print."""
    local = os.path.join(CACHE, "pr5022-bisect.measure.html")
    with open(local, "w", encoding="utf-8") as f:
        f.write(html.replace("</body>", MEASURE_JS + "</body>"))
    for attempt in range(3):
        try:
            dom = subprocess.run(base + ["--window-size=816,2000", "--dump-dom", "file://" + local], check=True, timeout=90,
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.decode("utf-8", "replace")
        except subprocess.TimeoutExpired:
            continue
        found = re.search(r'<pre id="wide-elements">(.*?)</pre>', dom, flags=re.S)
        if found:
            return json.loads(unescape(found.group(1)))
    raise SystemExit("the browser gave no measure of the wide elements")


def page_facts(page):
    """(text of the page without white space, y of every text piece in points from the bottom, in the order of the page)."""
    pieces = []

    def visit(text, cm, tm, font_dict, font_size):
        if text.strip():
            pieces.append((tm[4] * cm[1] + tm[5] * cm[3] + cm[5], text))
    page.extract_text(visitor_text=visit)
    return re.sub(r"\s+", "", "".join(t for _, t in pieces)), [y for y, _ in pieces]


def squeeze(text):
    return re.sub(r"\s+", "", text)


def main():
    os.makedirs(CACHE, exist_ok=True)
    html = open(PAGE, encoding="utf-8").read()
    link = re.search(r'<link rel="stylesheet" href="(https://fonts\.googleapis\.com/[^"]+)">', html)
    if not link:
        raise SystemExit("the page has no font link: the page count would not hold")
    html = html.replace(link.group(0), "<style>" + local_font_css(link.group(1).replace("&amp;", "&")) + "</style>")
    local = os.path.join(CACHE, "pr5022-bisect.local.html")
    with open(local, "w", encoding="utf-8") as f:
        f.write(html)
    pdf = os.path.join(HERE if "--keep" in sys.argv else CACHE, "pr5022-bisect.pdf")
    base = [browser(), "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", "--virtual-time-budget=4000"]
    run_browser(base + ["--no-pdf-header-footer", "--print-to-pdf=" + pdf, "file://" + local])

    from pypdf import PdfReader
    reader = PdfReader(pdf)
    facts = [page_facts(page) for page in reader.pages]
    print("printed pages:", len(reader.pages), "->", pdf)
    end_pages = [k for k, (text, _) in enumerate(facts, 1) if squeeze(END_OF_PART_1) in text]
    start_pages = [k for k, (text, _) in enumerate(facts, 1) if text.startswith(squeeze(START_OF_PART_2))]
    broken = []
    if len(end_pages) != 1:
        broken.append("the rule \"%s\" stands on %d pages, not on 1" % (END_OF_PART_1, len(end_pages)))
    else:
        print("\"%s\" stands on page %d" % (END_OF_PART_1, end_pages[0]))
        if end_pages[0] > PART_1_PAGES:
            broken.append("part 1 has %d pages, the limit is %d" % (end_pages[0], PART_1_PAGES))
    if not start_pages:
        broken.append("no page starts with the heading \"%s\"" % START_OF_PART_2)
    else:
        print("part 2 starts at the top of page %d" % start_pages[0])
        if end_pages and start_pages[0] != end_pages[0] + 1:
            broken.append("part 2 does not start on the page after the end of part 1")
    last = end_pages[0] if len(end_pages) == 1 else PART_1_PAGES
    for number, (text, ys) in enumerate(facts[:last], 1):
        lowest = min(ys) if ys else float(reader.pages[number - 1].mediabox.height)
        free = (lowest - PAPER_MARGIN_PT) * PX_PER_PT
        print("page %d of part 1: free above the bottom margin: %.0f px" % (number, free))
        if free < MIN_FREE_PX:
            broken.append("page %d of part 1 has %.0f px free, the least is %d px" % (number, free, MIN_FREE_PX))
    wide = wide_elements(base, html)
    print("elements wider than the text column: %d as the page loads, %d with every folded list opened" % (len(wide["folded"]), len(wide["open"])))
    for state in ("folded", "open"):
        for w in wide[state]:
            print("  %s: %s is %.1f px too wide (after the heading \"%s\")" % ("as loaded" if state == "folded" else "opened", w["tag"], w["over"], w["after"]))
    if wide["folded"]:
        broken.append("%d elements are wider than the text column, so the browser shrinks the print" % len(wide["folded"]))
    if "--shot" in sys.argv:
        png = os.path.join(CACHE, "pr5022-bisect.png")
        run_browser(base + ["--window-size=816,2400", "--force-device-scale-factor=1.5", "--screenshot=" + png, "file://" + local])
        print("screenshot:", png)
    if "--png" in sys.argv:
        import fitz   # PyMuPDF
        wanted = [int(k) for k in sys.argv[sys.argv.index("--png") + 1].split(",")]
        doc = fitz.open(pdf)
        for k in wanted:
            out = os.path.join(CACHE, "pr5022-bisect.p%02d.png" % k)
            doc[k - 1].get_pixmap(matrix=fitz.Matrix(2, 2)).save(out)
            print("page %d as picture: %s" % (k, out))
    for line in broken:
        print("BROKEN:", line)
    if broken:
        raise SystemExit(1)
    print("page rules of the two parts: hold")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Print the page version before the test (page-before/pr5022-bisect.html) to a PDF in this scratch folder,
with the same browser flags and the same local font files as print_check.py. Reads the cache folder, writes only here."""
import os, re, subprocess, sys
sys.path.insert(0, "/home/jhan/workspace/intel-AMX/muse-glimmer/pr5022-bisect")
import print_check as pc
HERE = os.path.dirname(os.path.abspath(__file__))
OLD = "/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/gate-off-20261204/page-before/pr5022-bisect.html"
html = open(OLD, encoding="utf-8").read()
link = re.search(r'<link rel="stylesheet" href="(https://fonts\.googleapis\.com/[^"]+)">', html)
html = html.replace(link.group(0), "<style>" + pc.local_font_css(link.group(1).replace("&amp;", "&")) + "</style>")
local = os.path.join(HERE, "old.local.html")
open(local, "w", encoding="utf-8").write(html)
pdf = os.path.join(HERE, "old-print.pdf")
base = [pc.browser(), "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", "--virtual-time-budget=4000"]
pc.run_browser(base + ["--no-pdf-header-footer", "--print-to-pdf=" + pdf, "file://" + local])
import fitz
print("old page printed:", len(fitz.open(pdf)), "pages ->", pdf)

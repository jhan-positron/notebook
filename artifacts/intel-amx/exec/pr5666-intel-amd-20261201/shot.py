#!/usr/bin/env python3
"""pr5666-intel-amd-20261201: screenshots of the result page with the headless browser of Playwright.
It wraps the page fragment in the skeleton of the Artifact publisher and reads the web fonts from the cache of
muse-glimmer/amd-fix-brief/print_check.py (the same font link). Output: PNG parts in the scratch folder given.
Usage: shot.py <page.html> <output folder> [<number of parts of 1,800 px, default 3>]"""
import importlib.util, os, re, sys
from PIL import Image
spec = importlib.util.spec_from_file_location("pc", "/home/jhan/workspace/intel-AMX/muse-glimmer/amd-fix-brief/print_check.py")
pc = importlib.util.module_from_spec(spec); spec.loader.exec_module(pc)
page, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
frag = open(page, encoding="utf-8").read()
link = re.search(r'<link rel="stylesheet" href="(https://fonts\.googleapis\.com/[^"]+)">', frag)
if link:
    frag = frag.replace(link.group(0), "<style>" + pc.local_font_css(link.group(1).replace("&amp;", "&")) + "</style>")
local = os.path.join(out, "page.local.html")
open(local, "w", encoding="utf-8").write(pc.SKELETON_HEAD + frag + "\n</body></html>")
base = [pc.browser(), "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", "--virtual-time-budget=4000"]
# The browser captures the window only, and a tall window can stall. So the page is shifted up in steps of
# 1,800 px (a negative top margin in a copy of the page) and captured in a window of 1,900 px.
parts = int(sys.argv[3]) if len(sys.argv) > 3 else 3
for i in range(parts):
    shifted = os.path.join(out, "page.shift%d.html" % i)
    open(shifted, "w", encoding="utf-8").write(pc.SKELETON_HEAD + "<style>html{margin-top:-%dpx}</style>" % (1800 * i) + frag + "\n</body></html>")
    png = os.path.join(out, "part%d.png" % i)
    pc.run_browser(base + ["--window-size=900,1900", "--force-device-scale-factor=1.5", "--screenshot=" + png, "file://" + shifted], timeout=30)
    print("part%d" % i, Image.open(png).size)

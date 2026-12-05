"""Render every figure alone and save one PNG per figure (visual check).

Usage: <venv>/bin/python preview.py <dir for PNG files> [figure id ...]
"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

import figs

HERE = os.path.dirname(os.path.abspath(__file__))
EXE = os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-linux64/"
                         "chrome-headless-shell")
R = json.load(open(os.path.join(HERE, "out", "results.json")))
out = sys.argv[1]
want = sys.argv[2:]
names = ["fig_linear", "fig_x", "fig_sigmoid", "fig_three", "fig_layer", "fig_tokens", "fig_step", "fig_view", "fig_unsq"]
body = "".join('<div style="margin:10px 0">%s</div>' % getattr(figs, n)(R) for n in names)
body = "".join((c if ord(c) < 128 else "&#%d;" % ord(c)) for c in body)
page = ('<!doctype html><meta charset="utf-8"><body style="margin:0;padding:10px;background:#fff;width:920px">'
        + body + "</body>")
open(os.path.join(HERE, "out", "figs-preview.html"), "w").write(page)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=EXE, args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage",
                                                     "--disable-software-rasterizer"])
    pg = b.new_page(viewport={"width": 960, "height": 900}, device_scale_factor=1)
    pg.set_content(page)
    for el in pg.query_selector_all("svg"):
        fid = el.get_attribute("id")
        if want and fid not in want:
            continue
        el.screenshot(path=os.path.join(out, fid + ".png"))
        print(fid, el.bounding_box())
    b.close()

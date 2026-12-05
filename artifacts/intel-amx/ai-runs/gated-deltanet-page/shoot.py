"""Render the page in headless Chromium and save screenshots for a visual check.

Usage: <venv>/bin/python shoot.py <page.html> <dir for PNG files> [viewport width] [selector ...]

Every selector is saved in tiles of at most 1500 px height. Without selectors the whole page is saved.
The script also reports console errors, page errors and horizontal overflow.
"""
import os
import sys

from playwright.sync_api import sync_playwright

EXE = os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-linux64/"
                         "chrome-headless-shell")
page_path, out = sys.argv[1], sys.argv[2]
width = int(sys.argv[3]) if len(sys.argv) > 3 else 1100
selectors = sys.argv[4:] or ["main"]
TILE = 1500
os.makedirs(out, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=EXE, args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage",
                                                     "--disable-software-rasterizer"])
    pg = b.new_page(viewport={"width": width, "height": 900}, device_scale_factor=1)
    msgs = []
    pg.on("console", lambda m: msgs.append("console %s: %s" % (m.type, m.text)) if m.type in ("error", "warning") else None)
    pg.on("pageerror", lambda e: msgs.append("pageerror: %s" % e))
    pg.goto("file://" + os.path.abspath(page_path))
    pg.wait_for_load_state("load")
    dims = pg.evaluate("() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, "
                       "h: document.documentElement.scrollHeight})")
    print("page", dims, "overflow-x" if dims["sw"] > dims["cw"] else "no overflow-x")
    wide = pg.evaluate("""() => { const out = []; const cw = document.documentElement.clientWidth;
        for (const el of document.querySelectorAll('main *')) { const r = el.getBoundingClientRect();
          if (r.right > cw + 1 && !el.closest('.scroll') && !el.closest('.tablewrap') && !el.closest('pre')) {
            out.push(el.tagName + '.' + el.className + ' right=' + Math.round(r.right)); } }
        return out.slice(0, 12); }""")
    print("elements wider than the viewport:", wide)
    for sel in selectors:
        name = sel.strip("#.").replace(" ", "_").replace(">", "_").replace("[", "_").replace("]", "_").replace('"', "")
        el = pg.query_selector(sel)
        if not el:
            print("missing", sel)
            continue
        box = el.bounding_box()
        top = box["y"] + pg.evaluate("() => window.scrollY")
        n = int(box["height"] // TILE) + 1
        for i in range(n):
            y0 = top + i * TILE
            h = min(TILE, top + box["height"] - y0)
            if h <= 2:
                continue
            path = os.path.join(out, "%s-%02d.png" % (name, i))
            pg.screenshot(path=path, clip={"x": 0, "y": y0, "width": width, "height": h}, full_page=True)
            print(sel, i, int(y0), int(h), path)
    for m in msgs:
        print(m)
    print("messages:", len(msgs))
    b.close()

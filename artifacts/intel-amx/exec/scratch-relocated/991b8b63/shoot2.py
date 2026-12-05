import os, sys
from playwright.sync_api import sync_playwright
page_path, out_dir = os.path.abspath(sys.argv[1]), sys.argv[2]
CHROME = os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell")
ARGS = ["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage", "--disable-software-rasterizer"]
with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME, args=ARGS)
    pg = br.new_page(viewport={"width": 1100, "height": 900})
    pg.goto("file://" + page_path)
    pg.wait_for_load_state("load")
    pg.evaluate("() => { for (const d of document.querySelectorAll('details')) d.open = true; }")
    pg.wait_for_timeout(300)
    for sel, name in (("#s25x table.prose", "fwd1"), ("#figH", "figH"), ("#figI", "figI"), ("#checks", "checks"),
                      ("#refs", "refs"), ("#fwd details", "official"), ("#figB", "figB")):
        loc = pg.locator(sel).first
        box = loc.bounding_box()
        y, i = box["y"], 0
        sy = pg.evaluate("() => window.scrollY")
        top = box["y"] + sy
        h = box["height"]
        while i * 1500 < h:
            hh = min(1500, h - i * 1500)
            pg.screenshot(path=os.path.join(out_dir, "%s-%02d.png" % (name, i)), full_page=True,
                          clip={"x": 0, "y": top + i * 1500, "width": 1100, "height": hh})
            print(name, i, int(hh))
            i += 1
    br.close()

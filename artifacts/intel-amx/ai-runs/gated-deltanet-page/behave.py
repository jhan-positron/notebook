"""Behaviour test of the page in headless Chromium.

Usage: <venv>/bin/python behave.py <page.html> <png dir>
Checks: no page-level horizontal scroll at 3 widths, the hover and keyboard layer of the function plots,
a check link opens the folded check table, the folded lists open.
"""
import os
import sys

from playwright.sync_api import sync_playwright

page_path, out_dir = os.path.abspath(sys.argv[1]), sys.argv[2]
os.makedirs(out_dir, exist_ok=True)
CHROME = os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-linux64/"
                            "chrome-headless-shell")
ARGS = ["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage", "--disable-software-rasterizer"]
fails = []


def note(ok, text):
    print(("PASS " if ok else "FAIL ") + text)
    if not ok:
        fails.append(text)


with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME, args=ARGS)
    for width in (1100, 800, 420):
        pg = br.new_page(viewport={"width": width, "height": 900})
        msgs = []
        pg.on("console", lambda m: msgs.append(m.text) if m.type in ("error", "warning") else None)
        pg.on("pageerror", lambda e: msgs.append(str(e)))
        pg.goto("file://" + page_path)
        pg.wait_for_load_state("load")
        dims = pg.evaluate("() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
        note(dims["sw"] <= dims["cw"], "width %d: no page-level horizontal scroll (%s)" % (width, dims))
        wide = pg.evaluate("""() => {
            const out = [];
            const vw = document.documentElement.clientWidth;
            for (const el of document.querySelectorAll('main *')) {
                const r = el.getBoundingClientRect();
                if (r.width === 0) continue;
                if (r.right > vw + 1) {
                    let a = el.parentElement, inScroll = false;
                    while (a) {
                        const ox = getComputedStyle(a).overflowX;
                        if (ox === 'auto' || ox === 'scroll' || ox === 'hidden') { inScroll = true; break; }
                        a = a.parentElement;
                    }
                    if (!inScroll) out.push(el.tagName + '.' + el.className + ' ' + Math.round(r.right));
                }
            }
            return out.slice(0, 12);
        }""")
        note(not wide, "width %d: nothing sticks out of the page outside a scroll box %s" % (width, wide))
        note(not msgs, "width %d: no console message %s" % (width, msgs[:3]))
        if width == 420:
            for sel, name in ((".short", "short"), ("#figD", "figD"), ("#listing2", "listing2"), ("#line67", "line67")):
                loc = pg.locator(sel).first
                loc.scroll_into_view_if_needed()
                box = loc.bounding_box()
                clip_h = min(box["height"], 1400)
                pg.screenshot(path=os.path.join(out_dir, "n420-%s.png" % name), full_page=True,
                              clip={"x": 0, "y": box["y"] + pg.evaluate("() => window.scrollY"), "width": width, "height": clip_h})
        pg.close()

    pg = br.new_page(viewport={"width": 1100, "height": 900})
    pg.goto("file://" + page_path)
    pg.wait_for_load_state("load")

    # hover layer on Figure C
    panels = pg.locator("g.fnpanel")
    n_panels = panels.count()
    note(n_panels == 4, "4 function plots have the hover layer (found %d)" % n_panels)
    hit = pg.locator("#figC g.fnpanel .hit").first
    hit.scroll_into_view_if_needed()
    box = hit.bounding_box()
    pg.mouse.move(box["x"] + box["width"] * 0.75, box["y"] + box["height"] * 0.5)
    pg.wait_for_timeout(150)
    tip = pg.evaluate("""() => {
        const g = document.querySelector('#figC g.fnpanel');
        const t = g.querySelector('.tip');
        return t ? {vis: g.querySelector('.hov').getAttribute('visibility') === 'visible', text: t.textContent} : null;
    }""")
    print("   hover on Figure C at 75% of the width:", tip)
    note(bool(tip) and tip["vis"] and "z =" in tip["text"], "Figure C: pointer shows a value")
    pg.screenshot(path=os.path.join(out_dir, "hover-figC.png"),
                  clip={"x": 60, "y": max(0, box["y"] - 60), "width": 980, "height": box["height"] + 150})
    before = tip["text"] if tip else ""
    hit.focus()
    pg.keyboard.press("ArrowRight")
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(100)
    tip2 = pg.evaluate("() => document.querySelector('#figC g.fnpanel .tip').textContent")
    print("   after focus and two ArrowRight keys:", tip2)
    note(tip2 != before and "z =" in tip2, "Figure C: the arrow keys move the reading")
    pg.keyboard.press("Home")
    pg.wait_for_timeout(50)
    tip3 = pg.evaluate("() => document.querySelector('#figC g.fnpanel .tip').textContent")
    print("   after Home:", tip3)

    # hover on the three plots of Figure G
    hits = pg.locator("#figG g.fnpanel .hit")
    for i in range(hits.count()):
        h = hits.nth(i)
        h.scroll_into_view_if_needed()
        b = h.bounding_box()
        pg.mouse.move(b["x"] + b["width"] * 0.25, b["y"] + b["height"] * 0.5)
        pg.wait_for_timeout(120)
        t = pg.evaluate("(i) => document.querySelectorAll('#figG g.fnpanel')[i].querySelector('.tip').textContent", i)
        print("   Figure G plot %d at 25%% of the width: %s" % (i, t))
        note("z =" in t, "Figure G plot %d: pointer shows a value" % i)
        if i == 1:
            pg.screenshot(path=os.path.join(out_dir, "hover-figG.png"),
                          clip={"x": 60, "y": max(0, b["y"] - 80), "width": 980, "height": b["height"] + 170})

    # a check link opens the folded table
    is_open = pg.evaluate("() => document.querySelector('details.checks').open")
    note(not is_open, "the check table is folded at the start")
    link = pg.locator('a[href="#c-D22"]').first
    link.scroll_into_view_if_needed()
    link.click()
    pg.wait_for_timeout(300)
    st = pg.evaluate("""() => {
        const d = document.querySelector('details.checks');
        const row = document.getElementById('c-D22');
        const r = row.getBoundingClientRect();
        return {open: d.open, top: Math.round(r.top), h: Math.round(r.height), hash: location.hash};
    }""")
    print("   after a click on the D22 tag:", st)
    note(st["open"] and st["h"] > 0 and 0 <= st["top"] < 900, "a click on a check tag opens the table and shows the row")
    pg.screenshot(path=os.path.join(out_dir, "check-target.png"))

    # the word list is folded and opens
    w = pg.locator("details.words")
    note(not pg.evaluate("() => document.querySelector('details.words').open"), "the word list is folded at the start")
    w.locator("summary").click()
    pg.wait_for_timeout(100)
    w.scroll_into_view_if_needed()
    w.screenshot(path=os.path.join(out_dir, "words-open.png"))
    # the folded original image of Listing 1 opens
    d = pg.locator("details.origimg").first
    d.locator("summary").click()
    pg.wait_for_timeout(200)
    img_ok = pg.evaluate("""() => { const i = document.querySelector('details.origimg img');
                                    return i.complete && i.naturalWidth > 0 ? [i.naturalWidth, i.naturalHeight] : null; }""")
    note(bool(img_ok), "the folded image of Listing 1 loads %s" % img_ok)
    # the folded comparison with the official code opens
    n_det = pg.evaluate("() => document.querySelectorAll('details').length")
    print("   details elements:", n_det)
    # table of contents links
    bad = pg.evaluate("""() => [...document.querySelectorAll('a[href^="#"]')].filter(a => !document.getElementById(a.getAttribute('href').slice(1))).map(a => a.getAttribute('href'))""")
    note(not bad, "every link inside the page has a target %s" % bad[:5])
    br.close()

print("FAILS: %d" % len(fails))
sys.exit(1 if fails else 0)

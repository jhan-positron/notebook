---
name: headless-chromium-render-check
description: How to render and screenshot generated HTML pages from the claude-dev container (Playwright in a venv + Chromium runtime libs installed 2026-09-19)
metadata: 
  node_type: memory
  type: reference
  originSessionId: fcd18152-9ade-458a-935d-031499cd5ec4
  modified: 2026-11-23T00:15:41.715Z
---

The claude-dev container (Ubuntu 22.04, root, no node/browser preinstalled) can render HTML for visual QA:

- `python3 -m venv pwenv && pwenv/bin/pip install playwright && PLAYWRIGHT_BROWSERS_PATH=<dir> pwenv/bin/playwright install chromium` (network to pypi and the Playwright CDN works).
- The Chromium headless shell needs 13 apt libs that were missing; installed on 2026-09-19 with `apt-get install libnspr4 libnss3 libatk1.0-0 libatk-bridge2.0-0 libatspi2.0-0 libdbus-1-3 libgbm1 libasound2 libxcomposite1 libxdamage1 libxfixes3 libxkbcommon0 libxrandr2`. They persist in the container overlay; the venv lived in the session scratchpad and may be gone.
- Useful checks: `document.documentElement.scrollWidth` vs viewport at 360/420/768/1200 px to catch horizontal overflow; `page.on('pageerror')` for script errors; `element.screenshot()` per figure (full-page screenshots of 20k px tall pages are unreadable when downscaled); dispatch `input` events on range sliders to drive them.

- 2026-11-22: no Playwright module is needed. The cached binary `~/.cache/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell` takes `--headless --no-sandbox --disable-gpu --window-size=W,H --screenshot=out.png file://...` and `--dump-dom` directly. For scrollWidth, append a `<script>` to a scratch copy that writes the value into a body attribute, then grep the dumped DOM. A 1200x15300 window hung for over 120 s: screenshot one figure per small page, or shift a scratch copy with `main{margin-top:-Npx}`, and wrap each call in `timeout 60`.

**Why:** the user's house rule is HTML output with charts, and the dataviz skill requires looking at the rendered result; without this the only check was reading the code.
**How to apply:** reuse the apt libs (already present), recreate the venv if the scratchpad is gone, and screenshot per figure. Related: [[tron-concepts-page-2026-09-19]].

- 2026-11-27: the claude-dev container on sw-dev-01 (hostname `claude-sw-dev-01`) does not have the 13 libs, and its apt index is empty. Working recipe without any system change: a private apt cache in the scratchpad (`apt-get -o Dir::State::lists=$S/aptlists -o Dir::Cache=$S/aptcache -o Debug::NoLocking=1 update`, then `download` the 13 packages plus libdrm2 libwayland-server0 libxcb-randr0 libxi6 libasound2-data), `dpkg -x` each into `$S/libroot`, and run the cached chrome-headless-shell with `LD_LIBRARY_PATH=$S/libroot/usr/lib/x86_64-linux-gnu`.

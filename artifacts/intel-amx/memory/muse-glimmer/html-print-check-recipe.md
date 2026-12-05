---
name: html-print-check-recipe
description: "How to look at an HTML page and count its printed pages on agentsrv: headless Chrome of Playwright, pypdf, cached web fonts, PyMuPDF to view the printed pages; traps (no pdftoppm, font download stalls, 1x and 2x renders wrap differently, wide content shrinks the print)"
metadata:
  node_type: memory
  type: reference
  originSessionId: 7ce21dbb-d1f6-407b-9944-14ff46d4177b
  modified: 2026-12-03T01:43:04.000Z
---

On agentsrv (checked 2026-11-29) an HTML page can be rendered and printed without a display:

- Browser: `~/.cache/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell`
  (the number changes with the Playwright version). No `chromium`, `node`, `pdftoppm` or `fc-list` is on the PATH.
- Screenshot: `--no-sandbox --disable-gpu --hide-scrollbars --window-size=816,1900 --force-device-scale-factor=2
  --virtual-time-budget=4000 --screenshot=out.png file:///path/page.html`. Read the PNG with the Read tool; crop
  with PIL for detail.
- Print: `--no-pdf-header-footer --print-to-pdf=out.pdf`. The page sets the paper with `@page{size:letter;margin:0.5in}`.
  Count pages with `pypdf` (`len(PdfReader(f).pages)`). The Read tool cannot show PDF pages here (no pdftoppm).
- View a printed page (found 2026-12-03): PyMuPDF and PIL are installed. `fitz.open(pdf)[i].get_pixmap(matrix=
  fitz.Matrix(1.7, 1.7)).save(png)` gives a PNG of 1041 x 1347 px that the Read tool shows with readable text.
  Six pages at zoom 0.78 on one sheet (3 x 2, pasted with PIL) show layout faults of a long print.
- How full a page is: in pypdf's `extract_text(visitor_text=...)` the text position is
  `y = tm[4]*cm[1] + tm[5]*cm[3] + cm[5]`; the lowest y of a page gives the free space above the bottom margin.
- An artifact page is a fragment. For a local render, wrap it in the skeleton that the publisher adds (doctype,
  head with charset and viewport, the small reset style), or it renders in quirks mode.

Traps:
- The download of Google Fonts stalls now and then, and the browser then hangs until its timeout. Download the
  font stylesheet once with a Chrome User-Agent, fetch its woff2 files, and replace the `<link>` by a `<style>`
  with `file://` URLs in the local copy (add `--allow-file-access-from-files`). A render then takes 1 s.
- This machine has no system fonts except DejaVu. Without the web font the text is about 10 % wider, and a
  two-page layout becomes three pages. So a page count holds only with the web font loaded.
- A line that just fits can wrap in a 1x render and not in a 2x render. Leave room: 60 px or more free per page.
- `break-inside:avoid` on a figure moves the whole figure to the next page and leaves a gap. Plan which figure
  ends each page, and force the break (`break-before:page`) where the next page must start.

- Seen 2026-11-30 (Chrome 153 of `chromium_headless_shell-1243`): a screenshot at `--force-device-scale-factor=2`
  or 3 stalls for good when the window is taller than the page, for one version of a page and not for the version
  before it. Every browser process is idle during the stall, and `--print-to-pdf` of the same page works, so it
  is a quirk of the capture and no layout loop. Scale 1.5 works, and so does a window shorter than the page. Give
  every browser call a timeout of about 15 s and a retry. `/usr/bin/time` is not installed.

- Seen 2026-12-03 (page of the PR 5022 block search): the print wraps a text line a little earlier than the
  screenshot of the same page. A line that fits on the screen took one more line in print, and the page count went
  from 2 to 3. The screenshot cannot show this. Read the printed line breaks with pypdf `extract_text()` of the
  PDF, and count pages only from the print.

- Seen 2026-12-03 (result page of the Intel against AMD tests): a screenshot at scale 1.5 with a window height of
  3,600 px or more writes no file and still exits with code 0. An old PNG of the same name then looks like a new
  one. 2,600 px works. Remove the PNG before the call, check that it exists after it, and cut a long page into
  sections (`frag.py` of that session kept the sections whose heading holds a word).

- Seen 2026-12-03 (two-part report of the Intel against AMD tests): (1) when anything is wider than the paper,
  the browser shrinks the whole print, and the free heights are then wrong. In `@media print` set
  `.scroll{overflow:visible}` and drop every `min-width` of figures and table columns. (2) `overflow-wrap:
  anywhere` on `th` breaks a header word into pieces in a narrow column. Put it on `td` only, and give a record
  table `table-layout: fixed` with column widths. (3) A screenshot at scale 1 works with a window of 1000 x 6000
  px. Cut it into slices with PIL. (4) To cut a page by a known amount, count text lines (font size times line
  height). A paragraph whose last line holds one or two words gives a whole line for a cut of a few characters.

Ready script: `muse-glimmer/amd-fix-brief/print_check.py` (`--keep` stores the PDF beside the page, `--shot` adds a
screenshot). It wraps the fragment, downloads the fonts once into `~/.cache/amd-fix-brief-print-check`, prints,
and reports the pages and the free height per page. It reads the page beside it, so copy it for another page.
A second copy, `muse-glimmer/pr5022-bisect/print_check.py`, takes the page path from the variable `BISECT_OUT`,
so a layout test can print a scratch file. It checks the two-part page rules (part 1 on at most 2 pages, 45 px
free on each, part 2 on a fresh page), fails when an element is wider than the text column, and renders chosen
printed pages with `--png 1,2,5`. Its cache file names are fixed (`pr5022-bisect.pdf`, `pr5022-bisect.pNN.png`)
whatever `BISECT_OUT` is, and the cache folder is shared with other sessions (do not touch their `two-part.*`).
A third copy, `exec/intel-amd-diff-20261202/print_check.py`, takes the page path as its argument. For a two-part
report (the report-investigation skill) it says on which page the rule "End of part 1" lies and on which page
part 2 starts.

- Seen 2026-12-03 (PR 5022 block search page, new part 1): (1) with `break-inside:avoid` on every list item
  and figure, the free height of page 1 is whatever the last block leaves. A forced break in print before the
  section that starts page 2 (`.part1 h2.pb{break-before:page}` inside `@media print`) makes both free heights
  a plain sum, and each page can then be cut alone. (2) Test a new layout before the measured numbers exist: the
  generator `gen_page.py` reads a results folder and a README from `BISECT_RES` and `BISECT_README`, demands
  `BISECT_OUT` with them, and prints a red mark "LAYOUT TEST WITH STAND-IN NUMBERS" on the page. Never publish
  such a page. (3) A legend made of one flex item per entry flows into the free end of the line before it. Two
  legends of two lines each became one legend of three lines.

Used for [[brief-report-style]] and [[investigation-report-content-rules]].

- Seen 2026-12-04 (page of the Intel perf capture, generator `exec/intel-amd-followup-20261203/icap/gen_capture_page.py`):
  (1) the artifact server (tools `mcp__claude-artifacts__publish_files` and `publish_version`) wants a complete HTML
  document that begins with `<!DOCTYPE html>`. `print_check.py` leaves a complete document as it is and adds no
  skeleton. Then the default body margin of 8 px applies, the print column is 16 px narrower, and two lines of part 1
  wrapped (free height 50 px became 25 px). Give the page its own `body { margin: 0; padding: 0 }` and
  `html { color-scheme: light }`, and run the print check on the complete document. (2) `publish_files` attaches
  only files inside the folders that the session may read. Copy the page to the session scratchpad as `index.html`
  first. (3) `node` is not installed. The palette validator of the dataviz skill has a Python form
  (`scripts/validate_palette.py`). A gray reference series fails its chroma check by design (emphasis form: one hue
  plus gray). Say so in the record. (4) In a dumbbell chart a dot near an axis end needs its value label on the
  free side, and an axis maximum with room for the label (`capture_chart.py`, function `dumbbell`).

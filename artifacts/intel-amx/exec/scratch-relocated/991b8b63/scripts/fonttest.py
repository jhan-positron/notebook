import sys
from playwright.sync_api import sync_playwright
exe='/home/jhan/.cache/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell'
html='''<!doctype html><meta charset="utf-8"><body style="font:16px Helvetica,Arial,sans-serif;background:#fff">
<p>Sans: The quick brown fox 0123456789 &#945; &#946; &#963; &#968; &#966; &#948; &#8594; &#215; &#8722; &#8730; &#8804; &#183; &#9312;&#9313;&#9314; v&#770;</p>
<p style="font-family:Georgia,'Times New Roman',serif">Serif: The quick brown fox 0123456789</p>
<p style="font-family:Menlo,Consolas,'DejaVu Sans Mono',monospace">Mono: keys[:, :, t].unsqueeze(-1) 0123</p>
<p id="f"></p>
<script>document.getElementById('f').textContent=['Helvetica','Arial','DejaVu Sans','Liberation Sans','Georgia','DejaVu Sans Mono','Liberation Mono','Noto Sans'].map(f=>f+':'+document.fonts.check('16px "'+f+'"')).join(' | ')</script>
</body>'''
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=exe,args=['--no-sandbox','--disable-gpu','--disable-dev-shm-usage','--disable-software-rasterizer'])
    pg=b.new_page(viewport={'width':900,'height':260})
    pg.set_content(html)
    print(pg.inner_text('#f'))
    pg.screenshot(path=sys.argv[1])
    b.close()

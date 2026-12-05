import json, re, subprocess, sys, os, glob
S = sys.argv[1]
SRC = "/home/jhan/workspace/random/from-claude/gated-deltanet-animated.html"
src = open(SRC, encoding="ascii").read()          # fails if the page is not pure ASCII
chrome = glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-1243/*/chrome-headless-shell"))[0]

HEAD = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<style>body{margin:0;font:14px system-ui}img{max-width:100%}[hidden]{display:none!important}</style>
<script>
window.__errs=[];
window.onerror=function(m,s,l,c){window.__errs.push(String(m)+" @"+l+":"+c)};
window.addEventListener("unhandledrejection",function(e){window.__errs.push("rejection: "+e.reason)});
@@X@@
</script></head><body>"""
FAKE_RAF = "window.requestAnimationFrame=function(cb){return setTimeout(function(){cb(performance.now())},16)};"
TAIL = """<pre id="dump"></pre><script>
window.addEventListener("load",function(){
  var out={};
  out.scrollW=document.documentElement.scrollWidth; out.innerW=window.innerWidth; out.pageH=document.documentElement.scrollHeight;
  out.figs=[].map.call(document.querySelectorAll(".fig, .short, details.words"),function(e){var r=e.getBoundingClientRect();return [e.id||e.className,Math.round(r.left),Math.round(r.top+window.scrollY),Math.round(r.width),Math.round(r.height)]});
  out.wide=[].filter.call(document.querySelectorAll("main *"),function(e){var r=e.getBoundingClientRect();return r.right>window.innerWidth+1 && !e.closest(".scroll-x") && !e.closest(".eq") && !e.closest("pre")}).map(function(e){return e.tagName+"."+e.className}).slice(0,12);
  out.sim={}; ["add","fade","delta","gated"].forEach(function(m){out.sim[m]=GDNDemo.simulate(m, m==="fade"?0.6:1, 1)});
  out.sim.gated_b05=GDNDemo.simulate("gated",0.9,0.5);
  out.rest={status:document.getElementById("ruleStatus").textContent, ask:document.getElementById("askBody").innerText, cells:document.getElementById("memGrid").innerText.replace(/\\n+/g," | ")};
  @@X@@
  function fin(){ out.errs=window.__errs; document.getElementById("dump").textContent="DUMP"+JSON.stringify(out)+"ENDDUMP"; }
  fin(); window.__fin=fin; window.__out=out;
});
</script></body></html>"""
PLAY = """
  document.getElementById("ruleRestart").click();
  document.getElementById("rulePlay").click();
  setTimeout(function(){ out.afterPlay={status:document.getElementById("ruleStatus").textContent, ask:document.getElementById("askBody").innerText, play:document.getElementById("rulePlay").textContent, cells:document.getElementById("memGrid").innerText.replace(/\\n+/g," | "), growTok:document.getElementById("growTok").textContent};
     document.querySelector('.tab[data-mode="add"]').click();
     out.addMode={ask:document.getElementById("askBody").innerText, eq:document.getElementById("ruleEq").textContent, aDis:document.getElementById("alphaSlider").disabled, bDis:document.getElementById("betaSlider").disabled};
     document.getElementById("sweepBtn").click();
     window.__fin(); }, 60000);
  setTimeout(function(){ out.afterSweep={ctx:document.getElementById("ctxOut").textContent, line:document.getElementById("scaleLine").textContent, attn:document.getElementById("valAttn").textContent, wA:document.getElementById("barAttn").style.width, wG:document.getElementById("barGdn").style.width}; window.__fin(); }, 70000);
"""
def run(name, fake, extra, w, h, budget=None, shot=True):
    path = f"{S}/test/{name}.html"
    open(path, "w", encoding="utf-8").write(HEAD.replace("@@X@@", FAKE_RAF if fake else "") + src + TAIL.replace("@@X@@", extra))
    base = [chrome, "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage", "--disable-software-rasterizer", "--hide-scrollbars", f"--window-size={w},{h}"]
    if budget: base.append(f"--virtual-time-budget={budget}")
    dom = subprocess.run(base + ["--dump-dom", "file://" + path], capture_output=True, text=True, timeout=180).stdout
    m = re.search(r"DUMP(.*?)ENDDUMP", dom, re.S)
    out = json.loads(m.group(1).replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")) if m else None
    if shot:
        subprocess.run(base + [f"--screenshot={S}/test/{name}.png", "file://" + path], capture_output=True, text=True, timeout=180)
    return out

def port(mode, alpha_fact, beta):
    """Python port of the reference token loop (state laid out [key][value]) and of the two simpler rules."""
    toks = [(0,0,0),(1,1,0),(2,2,0),(0,3,0),(-1,-1,1),(1,0,0)]
    fade = mode in ("fade","gated"); erase = mode in ("delta","gated")
    st = [[0.0]*4 for _ in range(3)]; res = []
    for key, val, clear in toks:
        k = [1.0 if i == key else 0.0 for i in range(3)]; v = [1.0 if i == val else 0.0 for i in range(4)]
        a = (0.02 if clear else alpha_fact) if fade else 1.0
        st = [[x*a for x in row] for row in st]                                   # decay
        kv_mem = [sum(st[i][j]*k[i] for i in range(3)) for j in range(4)]         # (state * k).sum(-2)
        if erase: delta = [(v[j]-kv_mem[j])*beta for j in range(4)]
        else:     delta = v[:]
        st = [[st[i][j] + k[i]*delta[j] for j in range(4)] for i in range(3)]     # state + k (x) delta
        res.append([[st[i][j] for i in range(3)] for j in range(4)])              # transpose to [value][key]
    return res

d = run("desk", False, "", 1200, 900)
print("DESKTOP errs", d["errs"], "scrollW", d["scrollW"], "innerW", d["innerW"], "pageH", d["pageH"], "wide", d["wide"])
print("rest:", json.dumps(d["rest"])[:900])
worst = 0.0
for name, args in (("add",(1,1)),("fade",(0.6,1)),("delta",(1,1)),("gated",(1,1)),("gated_b05",(0.9,0.5))):
    ref = port(name.split("_")[0], *args)
    for i, fr in enumerate(d["sim"][name][1:]):
        for r in range(4):
            for c in range(3):
                worst = max(worst, abs(fr["S"][r][c]-ref[i][r][c]))
print("max |JS - Python port| over 5 runs x 6 tokens x 12 cells:", worst)
print("gated final S:", d["sim"]["gated"][6]["S"], "truth", d["sim"]["gated"][6]["truth"])
json.dump(d, open(f"{S}/test/desk.json","w"))
# full-page screenshots
full = run("deskfull", False, "", 1200, d["pageH"]+40)
p = run("phone", False, "", 400, 900)
print("PHONE errs", p["errs"], "scrollW", p["scrollW"], "innerW", p["innerW"], "pageH", p["pageH"], "wide", p["wide"])
pf = run("phonefull", False, "", 400, p["pageH"]+40)
json.dump({"desk": full["figs"], "phone": pf["figs"]}, open(f"{S}/test/figs.json","w"))
a = run("anim", True, PLAY, 1200, 900, budget=75000, shot=False)
print("ANIM errs", a["errs"])
for k in ("afterPlay","addMode","afterSweep"): print(k, json.dumps(a.get(k))[:700])

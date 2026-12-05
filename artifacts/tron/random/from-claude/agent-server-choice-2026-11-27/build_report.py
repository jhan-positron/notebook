#!/usr/bin/env python3
"""Build agent-server-choice-2026-11-27.html from summary.json and the pulled series.

Usage: python3 build_report.py <data dir> <output html>
Run analyze.py first; it writes summary.json.
"""
import csv, datetime, html, json, os, sys

D, OUT = sys.argv[1], sys.argv[2]
PST = datetime.timezone(datetime.timedelta(hours=-8))
UTC = datetime.timezone.utc
meta = json.load(open(os.path.join(D, "prom", "meta.json")))
START, END = meta["start"], meta["end"]
rows = {r["host"]: r for r in json.load(open(os.path.join(D, "summary.json")))}
ORDER = ["agentsrv", "alpha", "sw-dev-01", "dev-ceres", "dev-medina", "dev-pallas", "dev-eros", "dev-tycho"]
POOL = {"dev-ceres", "dev-medina", "dev-pallas", "dev-eros", "dev-tycho"}

# Facts read on the hosts on 2026-11-27 (see References in the page).
RAM = {h: 157 for h in ORDER}; RAM["sw-dev-01"] = 168
SWAP = {h: 64 for h in ORDER}; SWAP.update({"agentsrv": 142, "alpha": 144, "sw-dev-01": 16})
UP = {"agentsrv": "2026-09-08", "alpha": "2026-09-08", "sw-dev-01": "2026-09-05", "dev-ceres": "2026-10-14",
      "dev-pallas": "2026-10-14", "dev-eros": "2026-11-25", "dev-tycho": "2026-11-25", "dev-medina": "left the pool"}
ASSIGNED = {"dev-ceres": 3, "dev-eros": 3, "dev-medina": 3, "dev-pallas": 2, "dev-tycho": 2}  # devpool_users, 2026-11-20

def series(name, key="instance"):
    out = {}
    for r in json.load(open(os.path.join(D, "prom", name + ".json"))):
        h = r["metric"].get(key, r["metric"].get("name", "?")).split(".")[0]
        out[h] = [(int(t), float(v)) for t, v in r["values"]]
    return out

busy = series("pve_busy_vcpus", key="name")
sar = []
for line in open(os.path.join(D, "sar", "sw-dev-01-sar19-all.txt")):
    p = line.split(); hh, mm, ss = map(int, p[0].split(":"))
    t = int(datetime.datetime(2026, 11, 19, hh, mm, ss, tzinfo=UTC).timestamp())
    sar.append((t, 16 * (100 - float(p[-1]) - float(p[5])) / 100))
for row in csv.reader(open(os.path.join(D, "sar", "sw-dev-01-cpu.csv")), delimiter=";"):
    if row[0].startswith("#"):
        continue
    t = int(datetime.datetime.strptime(row[2], "%Y-%m-%d %H:%M:%S UTC").replace(tzinfo=UTC).timestamp())
    sar.append((t, 16 * (100 - float(row[9]) - float(row[7])) / 100))
busy["sw-dev-01"] = sorted((t, v) for t, v in sar if START <= t <= END)

e = html.escape
f1 = lambda v: f"{v:.1f}"
f2 = lambda v: f"{v:.2f}"
fm = lambda v: f2(v) if v < 1 else f1(v)

# ---------------------------------------------------------------- chart 1: meter list
def chart1():
    W, x0, sc, rowh, top = 860, 178, 14.0, 44, 62
    H = top + rowh * len(ORDER) + 34
    o = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-labelledby="c1t c1d">',
         '<title id="c1t">Busy vCPUs per dev host in work hours, 16 to 20 November 2026</title>',
         '<desc id="c1d">One row per host. The grey track is the size of the host in vCPUs. '
         'The blue bar is the mean number of busy vCPUs. The black tick is the busiest 15-minute window.</desc>']
    # axis
    for v in (0, 8, 16, 24, 32):
        x = x0 + v * sc
        o.append(f'<line x1="{x}" y1="{top-8}" x2="{x}" y2="{H-34}" class="grid"/>')
        o.append(f'<text x="{x}" y="{H-18}" class="tick" text-anchor="middle">{v}</text>')
    o.append(f'<text x="{x0+16*sc}" y="{H-3}" class="axis" text-anchor="middle">vCPUs</text>')
    # the per-user limit, drawn to scale
    o.append(f'<rect x="{x0}" y="16" width="{8*sc}" height="10" class="capband"/>')
    o.append(f'<line x1="{x0}" y1="12" x2="{x0}" y2="30" class="capedge"/><line x1="{x0+8*sc}" y1="12" x2="{x0+8*sc}" y2="30" class="capedge"/>')
    o.append(f'<text x="{x0+8*sc+8}" y="25" class="note">8 vCPUs: the most one user may use, on every host</text>')
    o.append(f'<text x="{x0-10}" y="{top-16}" class="colhead" text-anchor="end">host</text>')
    o.append(f'<text x="{x0+32*sc+14}" y="{top-16}" class="colhead">mean busy · peak · idle at peak</text>')
    for i, h in enumerate(ORDER):
        r = rows[h]; y = top + i * rowh; n = r["vcpus"]
        users = (f'{r["users_mean"]:.0f} active users' if h not in POOL else f'{ASSIGNED[h]} users assigned')
        tip = (f'{h}: mean {r["busy_mean"]:.2f} busy of {n} vCPUs, peak {r["busy_max"]:.2f}, '
               f'idle at peak {r["idle_min"]:.2f}, {users}')
        o.append(f'<g class="row" data-tip="{e(tip)}">')
        o.append(f'<rect x="0" y="{y-6}" width="{W}" height="{rowh-4}" class="hit"/>')
        o.append(f'<text x="{x0-10}" y="{y+9}" class="host" text-anchor="end">{e(h)}</text>')
        o.append(f'<text x="{x0-10}" y="{y+24}" class="sub" text-anchor="end">{e(users)}</text>')
        o.append(f'<path d="M{x0},{y} h{n*sc-4} a4,4 0 0 1 4,4 v8 a4,4 0 0 1 -4,4 h-{n*sc-4} z" class="track"/>')
        w = max(r["busy_mean"] * sc, 1.0)
        if w > 8:
            o.append(f'<path d="M{x0},{y} h{w-4:.1f} a4,4 0 0 1 4,4 v8 a4,4 0 0 1 -4,4 h-{w-4:.1f} z" class="bar"/>')
        else:
            o.append(f'<rect x="{x0}" y="{y}" width="{w:.1f}" height="16" class="bar"/>')
        xp = x0 + r["busy_max"] * sc
        o.append(f'<line x1="{xp:.1f}" y1="{y-4}" x2="{xp:.1f}" y2="{y+20}" class="peak"/>')
        o.append(f'<text x="{x0+32*sc+14}" y="{y+13}" class="val">{fm(r["busy_mean"])} · {fm(r["busy_max"])} · {f1(r["idle_min"])}</text>')
        if h == "sw-dev-01":
            o.append(f'<text x="{x0+16*sc+8}" y="{y+13}" class="note">16 vCPUs · data from Wed 16:00</text>')
        o.append('</g>')
    o.append('</svg>')
    return "\n".join(o)

# ---------------------------------------------------------------- chart 2: small multiples
def panel(h, idx):
    W, H, L, R, T, B = 430, 168, 30, 10, 30, 22
    pw, ph = W - L - R, H - T - B
    X = lambda t: L + (t - START) / (END - START) * pw
    Y = lambda v: T + ph - min(v, 32) / 32 * ph
    pts = busy[h]
    r = rows[h]
    o = [f'<svg class="chart panel" viewBox="0 0 {W} {H}" role="img" data-panel="{idx}" aria-label="{e(h)}: busy vCPUs, Monday 16 to Friday 20 November 2026">']
    o.append(f'<text x="{L}" y="13" class="host">{e(h)}</text>')
    o.append(f'<text x="{W-R}" y="13" class="sub" text-anchor="end">work-hours mean {fm(r["busy_mean"])} · peak {fm(r["busy_max"])} busy vCPUs</text>')
    for d in range(5):  # work-hours bands and day labels
        day0 = START + d * 86400
        o.append(f'<rect x="{X(day0+9*3600):.1f}" y="{T}" width="{X(day0+18*3600)-X(day0+9*3600):.1f}" height="{ph}" class="band"/>')
        o.append(f'<text x="{X(day0+43200):.1f}" y="{H-6}" class="tick" text-anchor="middle">{["Mon","Tue","Wed","Thu","Fri"][d]}</text>')
        if d:
            o.append(f'<line x1="{X(day0):.1f}" y1="{T}" x2="{X(day0):.1f}" y2="{T+ph}" class="grid"/>')
    for v in (0, 8, 16, 24, 32):
        o.append(f'<line x1="{L}" y1="{Y(v):.1f}" x2="{W-R}" y2="{Y(v):.1f}" class="grid"/>')
        o.append(f'<text x="{L-5}" y="{Y(v)+3.5:.1f}" class="tick" text-anchor="end">{v}</text>')
    if h == "sw-dev-01":
        gap_end = pts[0][0]
        o.append(f'<rect x="{L}" y="{T}" width="{X(gap_end)-L:.1f}" height="{ph}" class="gap"/>')
        o.append(f'<text x="{(L+X(gap_end))/2:.1f}" y="{T+ph*0.70:.1f}" class="note" text-anchor="middle">no CPU record</text>')
        o.append(f'<text x="{(L+X(gap_end))/2:.1f}" y="{T+ph*0.70+13:.1f}" class="note" text-anchor="middle">before Wed 16:00</text>')
        o.append(f'<line x1="{L}" y1="{Y(16):.1f}" x2="{W-R}" y2="{Y(16):.1f}" class="size"/>')
        o.append(f'<text x="{W-R-2}" y="{Y(16)-4:.1f}" class="note" text-anchor="end">whole host = 16 vCPUs</text>')
    line = " ".join(f"{X(t):.1f},{Y(v):.1f}" for t, v in pts)
    o.append(f'<polygon points="{X(pts[0][0]):.1f},{Y(0):.1f} {line} {X(pts[-1][0]):.1f},{Y(0):.1f}" class="area"/>')
    o.append(f'<polyline points="{line}" class="line"/>')
    o.append(f'<line class="cross" x1="0" x2="0" y1="{T}" y2="{T+ph}" visibility="hidden"/>')
    o.append(f'<circle class="dot" r="4" cx="0" cy="0" visibility="hidden"/>')
    o.append(f'<rect class="hover" x="{L}" y="{T}" width="{pw}" height="{ph}" data-l="{L}" data-pw="{pw}" data-t="{T}" data-ph="{ph}" data-w="{W}"/>')
    o.append('</svg>')
    return "\n".join(o)

panels = "\n".join(f'<figure class="pfig">{panel(h, i)}</figure>' for i, h in enumerate(ORDER))
pdata = [[[round((t - START) / 60), round(v, 2)] for t, v in busy[h]] for h in ORDER]

# ---------------------------------------------------------------- table
def trow(h):
    r = rows[h]
    users = f'{r["users_mean"]:.0f} active' if h not in POOL else f'{ASSIGNED[h]} assigned'
    cls = ' class="pool"' if h in POOL else ""
    return (f'<tr{cls}><th scope="row">{e(h)}</th><td>{r["vcpus"]}</td><td>{RAM[h]}</td><td class="l">{users}</td>'
            f'<td>{f2(r["busy_mean"])}</td><td>{f2(r["busy_p95"])}</td><td>{f2(r["busy_max"])}</td><td>{f1(r["idle_min"])}</td>'
            f'<td>{f2(r["load_mean"])}</td><td>{f1(r["load_max"])}</td><td>{f2(r["psi_mean"])}</td>'
            f'<td>{f1(r["mem_avail_min"])}</td><td>{f1(r["swap_free_min"])} of {SWAP[h]}</td><td class="l">{UP[h]}</td></tr>')

table = "\n".join(trow(h) for h in ORDER)
R = rows

PAGE = f"""<!doctype html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Agent server choice</title>
<style>
:root {{
  color-scheme: light;
  --surface: #ffffff; --panel: #f6f7f9; --text: #191919; --text2: #5c6370; --rule: #dfe3e8;
  --grid: #e9ecf0; --track: #e3e7ed; --blue: #257de0; --blue-wash: rgba(37,125,224,.12); --band: #f3f5f8;
  --good: #006c10; --warn-bg: #fff6e0; --warn-rule: #e0b040;
}}
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: var(--surface); color: var(--text);
  font: 16px/1.55 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }}
main {{ max-width: 940px; margin: 0 auto; padding: 28px 16px 64px; }}
h1 {{ font-size: 28px; line-height: 1.2; margin: 0 0 6px; }}
h2 {{ font-size: 20px; margin: 40px 0 10px; padding-top: 14px; border-top: 1px solid var(--rule); }}
h3 {{ font-size: 16px; margin: 22px 0 6px; }}
p, li {{ max-width: 74ch; }}
ul, ol {{ padding-left: 22px; }} li {{ margin: 5px 0; }}
.meta {{ color: var(--text2); font-size: 14px; margin: 0 0 20px; }}
.short {{ background: var(--panel); border-left: 4px solid var(--blue); padding: 12px 16px; border-radius: 4px; margin: 18px 0; }}
.short h2 {{ border: 0; margin: 0 0 6px; padding: 0; font-size: 16px; }}
.short p {{ margin: 6px 0; }}
.warn {{ background: var(--warn-bg); border-left: 4px solid var(--warn-rule); padding: 10px 16px; border-radius: 4px; margin: 16px 0; }}
.warn p {{ margin: 6px 0; }}
details {{ border: 1px solid var(--rule); border-radius: 6px; padding: 8px 14px; margin: 16px 0; }}
summary {{ cursor: pointer; font-weight: 600; }}
dl {{ margin: 10px 0 4px; }} dt {{ font-weight: 600; margin-top: 8px; }} dd {{ margin: 0 0 0 0; color: var(--text); max-width: 74ch; }}
code {{ font: 13.5px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; background: var(--panel); padding: 1px 4px; border-radius: 3px; }}
sup.ref, .ref {{ font-size: 12.5px; color: var(--text2); white-space: nowrap; }}
figure {{ margin: 18px 0; }}
figcaption {{ color: var(--text2); font-size: 14px; margin-top: 6px; max-width: 80ch; }}
.figtitle {{ font-weight: 600; margin: 0 0 2px; }}
.take {{ font-weight: 600; margin: 8px 0 0; }}
svg.chart {{ width: 100%; height: auto; display: block; font-family: inherit; }}
.scroll {{ overflow-x: auto; }}
.scroll > svg {{ min-width: 720px; }}
.grid {{ stroke: var(--grid); stroke-width: 1; }}
.tick {{ fill: var(--text2); font-size: 11px; }}
.axis, .colhead {{ fill: var(--text2); font-size: 12px; }}
.host {{ fill: var(--text); font-size: 13.5px; font-weight: 600; }}
.sub {{ fill: var(--text2); font-size: 11.5px; }}
.val {{ fill: var(--text); font-size: 13px; font-variant-numeric: tabular-nums; }}
.note {{ fill: var(--text2); font-size: 11.5px; }}
.track {{ fill: var(--track); }}
.bar {{ fill: var(--blue); }}
.peak {{ stroke: var(--text); stroke-width: 2; }}
.capband {{ fill: var(--blue-wash); }}
.capedge {{ stroke: var(--text2); stroke-width: 1; }}
.hit {{ fill: transparent; }} .row:hover .hit {{ fill: var(--panel); }}
.legend {{ display: flex; flex-wrap: wrap; gap: 6px 20px; font-size: 13px; color: var(--text2); margin: 6px 0 0; padding: 0; list-style: none; }}
.legend li {{ margin: 0; display: flex; align-items: center; gap: 7px; }}
.sw {{ display: inline-block; width: 22px; height: 10px; border-radius: 2px; }}
.sw.t {{ background: var(--track); }} .sw.b {{ background: var(--blue); }}
.sw.p {{ width: 2px; height: 16px; background: var(--text); border-radius: 0; margin: 0 10px; }}
.sw.w {{ background: var(--band); border: 1px solid var(--rule); }}
.panels {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px 22px; }}
@media (max-width: 700px) {{ .panels {{ grid-template-columns: 1fr; }} }}
.pfig {{ margin: 0; }}
.band {{ fill: var(--band); }}
.gap {{ fill: #fafafa; stroke: var(--rule); stroke-dasharray: 3 3; }}
.size {{ stroke: var(--text2); stroke-width: 1; }}
.area {{ fill: var(--blue-wash); }}
.line {{ fill: none; stroke: var(--blue); stroke-width: 1.6; stroke-linejoin: round; stroke-linecap: round; }}
.cross {{ stroke: var(--text2); stroke-width: 1; }}
.dot {{ fill: var(--blue); stroke: var(--surface); stroke-width: 2; }}
.hover {{ fill: transparent; cursor: crosshair; }}
#tip {{ position: fixed; pointer-events: none; background: #191919; color: #fff; font-size: 12.5px; line-height: 1.35;
  padding: 6px 9px; border-radius: 5px; max-width: 300px; z-index: 5; display: none; }}
.tablewrap {{ overflow-x: auto; margin: 14px 0; }}
table {{ border-collapse: collapse; font-size: 13px; font-variant-numeric: tabular-nums; min-width: 860px; }}
th, td {{ padding: 6px 7px; border-bottom: 1px solid var(--rule); text-align: right; vertical-align: top; }}
thead th {{ font-weight: 600; color: var(--text2); border-bottom: 2px solid var(--rule); vertical-align: bottom; }}
th[scope=row], td.l, thead th.l {{ text-align: left; }}
table.plain {{ min-width: 0; }} table.plain td, table.plain th {{ text-align: left; }}
ol.refs {{ font-size: 14px; }} ol.refs li {{ max-width: 90ch; overflow-wrap: anywhere; }}
.rank li {{ margin: 10px 0; }}
</style>
</head>
<body>
<main>
<h1>Which shared host should carry the AI agent container</h1>
<p class="meta">Written 2026-11-27. Load data: Monday 2026-11-16 to Friday 2026-11-20 (the week before the holiday week). Times are PST.</p>

<section class="short">
<h2>Short version</h2>
<p>Use the dev pool, a set of five identical shared hosts that you reach as <code>jhan.dev.positron.internal</code>.</p>
<p>In last week's work hours its hosts had {min(R[h]['busy_mean'] for h in POOL):.2f} to {max(R[h]['busy_mean'] for h in POOL):.2f} of their 32 vCPUs (virtual CPUs) busy on average, against {f1(R['agentsrv']['busy_mean'])} of 32 on agentsrv, {f1(R['alpha']['busy_mean'])} of 32 on alpha and {f1(R['sw-dev-01']['busy_mean'])} of 16 on sw-dev-01.</p>
<p>Every one of these hosts, sw-dev-01 included, limits each user to 8 CPUs and 64 GiB of RAM, so a move reduces interference from other users and does not raise your own limit.</p>
</section>

<details>
<summary>Words used here</summary>
<dl>
<dt>vCPU</dt><dd>A virtual CPU. Each dev host is a virtual machine on one AMD Ryzen 9 9950X blade. One vCPU is one hardware thread of that blade.</dd>
<dt>Per-user limit</dt><dd>A systemd setting on the user slice (the control group that holds all processes of one user on one host). <code>CPUQuota=800%</code> means that all processes of one user together get the run time of 8 CPUs at most.</dd>
<dt>Busy vCPUs</dt><dd>How many vCPUs were running work, averaged over one 15-minute window.</dd>
<dt>Peak</dt><dd>The busiest 15-minute window within the work hours.</dd>
<dt>p95</dt><dd>The value that 95% of the windows stay below.</dd>
<dt>Work hours</dt><dd>Monday to Friday, 09:00 to 18:00 PST. That is 180 windows of 15 minutes.</dd>
<dt>Load average</dt><dd>The kernel's 1-minute count of tasks that run or wait to run. It also counts tasks that their owner's CPU limit has paused.</dd>
<dt>CPU stall share</dt><dd>The share of time in which at least one task waited for a CPU. It comes from the kernel's pressure stall information (PSI).</dd>
<dt>Active user</dt><dd>A user whose processes used more than 0.05 CPUs in a 15-minute window.</dd>
<dt>Hypervisor</dt><dd>Proxmox, the software that runs the virtual machines. It reports the CPU use of each machine from outside.</dd>
<dt>sar</dt><dd>The sysstat tool. On sw-dev-01 it records CPU use every 10 minutes and keeps 7 days.</dd>
<dt>Prometheus</dt><dd>The lab's metrics store. It holds the load, memory and CPU series used here.</dd>
<dt>Dev pool</dt><dd>The set of shared dev hosts named <code>dev-&lt;name&gt;</code>. A pool member is one of these hosts.</dd>
<dt>LSF</dt><dd>The lab's batch scheduler (OpenLava). <code>bsub</code> sends a job to a worker host.</dd>
<dt>Rootless podman</dt><dd>A container that a normal user starts without root rights on the host. Inside the container the user is root.</dd>
<dt>Agent CPU guard</dt><dd>Your script <code>~/.config/agent-cpu-guard/guard.sh</code>. It pins the shell commands of Claude Code and Codex to 6 CPUs on agentsrv.</dd>
</dl>
</details>

<h2>1. The hosts that are open to every engineer</h2>
<p>Slack and the lab documentation name four choices for interactive work. <span class="ref">[Ref1] [Ref2] [Ref6] [Ref7]</span></p>
<div class="tablewrap">
<table class="plain">
<thead><tr><th>Host</th><th>What infra says it is for</th><th>Size</th><th>System</th></tr></thead>
<tbody>
<tr><th scope="row">agentsrv</th><td>"Submission host dedicated to running agents"</td><td>32 vCPUs, 157 GiB RAM</td><td>Ubuntu 22.04.5, podman 5.8.4</td></tr>
<tr><th scope="row">alpha</th><td>"Primary development and submission host"</td><td>32 vCPUs, 157 GiB RAM</td><td>Ubuntu 22.04.5, podman 5.8.2</td></tr>
<tr><th scope="row">sw-dev-01</th><td>"Shared software-team development and submission host, like alpha"</td><td>16 vCPUs, 168 GiB RAM</td><td>Ubuntu 24.04.4, podman 5.8.2</td></tr>
<tr><th scope="row">Dev pool:<br>dev-ceres, dev-eros, dev-pallas, dev-tycho, dev-vesta</th><td>"Identical shared hosts for interactive development": editors, tmux, agents and rootless podman containers</td><td>32 vCPUs, 157 GiB RAM each</td><td>Ubuntu 24.04.5, podman 5.8.2</td></tr>
</tbody>
</table>
</div>
<ul>
<li>The dev pool is new. It grew to five hosts on 2026-10-14. <span class="ref">[Ref8]</span></li>
<li>Infra built the pool to end the dependence on the single hosts alpha, agentsrv and sw-dev-01. <span class="ref">[Ref6]</span></li>
<li>Infra says that all pool hosts can reach the Palladium chamber, and that sw-dev-01 could not on 2026-10-29. <span class="ref">[Ref6]</span></li>
</ul>
<p>The other machines in Slack are not candidates:</p>
<ul>
<li>The LSF workers take batch jobs only. <span class="ref">[Ref2]</span></li>
<li>The FPGA servers and the vatlas virtual machines are test hardware that people reserve.</li>
<li>The Palladium workstations serve the emulator, and the GPU servers serve model work.</li>
<li>Single-owner virtual machines exist, but infra makes them on request. One of them, dev-ncutler, has 4 vCPUs, which is half of the per-user limit. <span class="ref">[Ref4]</span></li>
</ul>

<h2>2. The per-user limit is the same on all of them</h2>
<ul>
<li>All eight hosts carry the same Ansible-managed file. It sets <code>CPUQuota=800%</code> (8 CPUs), <code>MemoryMax=64G</code>, <code>MemorySwapMax=8G</code> and <code>TasksMax=8192</code>. <span class="ref">[Ref3]</span></li>
<li>sw-dev-01 has the limit too. Your slice there reads <code>cpu.max = 800000 100000</code>, which is 8 CPUs. <span class="ref">[Ref3]</span></li>
<li>sw-dev-01 has 16 vCPUs, so one user at the limit takes half of that host.</li>
<li>The figure of 6 CPUs comes from your agent CPU guard, not from the host. The guard pins agent commands to CPUs 26 to 31 on agentsrv to stay under the host's 8. <span class="ref">[Ref15]</span></li>
</ul>
<div class="warn">
<p><strong>This session does not run on agentsrv.</strong> Its container has the hostname <code>claude-sw-dev-01</code> and runs on sw-dev-01. A container named claude-dev is up on agentsrv, alpha and sw-dev-01.</p>
<p>The guard lists only agentsrv, so it does nothing here. <code>nproc</code> reports 16 in this container, and the limit is 8. <span class="ref">[Ref15]</span></p>
</div>

<h2>3. Load in last week's work hours</h2>
<figure>
<p class="figtitle">Busy vCPUs per host, work hours of 16 to 20 November 2026</p>
<div class="scroll">
{chart1()}
</div>
<ul class="legend">
<li><span class="sw t"></span>size of the host</li>
<li><span class="sw b"></span>mean busy vCPUs</li>
<li><span class="sw p"></span>peak: busiest 15-minute window</li>
</ul>
<p class="take">The pool rows are almost empty. On every host, the busiest window still left more than 8 vCPUs idle.</p>
<figcaption>Seven hosts: CPU use as the hypervisor reports it, Monday to Friday. sw-dev-01: sar on the host, Wednesday 16:00 to Friday, because nothing recorded its CPU use before that. dev-medina left the pool on 2026-11-25 and dev-vesta joined, so dev-vesta has no data for last week. <span class="ref">[Ref4] [Ref5]</span></figcaption>
</figure>

<ul>
<li>agentsrv was the busiest host. It had {f1(R['agentsrv']['busy_mean'])} busy vCPUs on average, {f1(R['agentsrv']['busy_max'])} at its peak, and {R['agentsrv']['users_mean']:.0f} active users. <span class="ref">[Ref4]</span></li>
<li>agentsrv still had {f1(R['agentsrv']['idle_min'])} vCPUs idle at that peak. So on no host did other users' CPU use reach into your 8 CPUs last week. Bursts shorter than 15 minutes do not show at this resolution. <span class="ref">[Ref4]</span></li>
<li>Memory was tighter on agentsrv. Its available RAM fell to {f1(R['agentsrv']['mem_avail_min'])} GiB, which is less than the 64 GiB that one user may take. The lowest value was {f1(R['alpha']['mem_avail_min'])} GiB on alpha, {f1(R['sw-dev-01']['mem_avail_min'])} GiB on sw-dev-01, and {min(R[h]['mem_avail_min'] for h in POOL):.0f} to {max(R[h]['mem_avail_min'] for h in POOL):.0f} GiB on the pool hosts. <span class="ref">[Ref4]</span></li>
<li>The swap of sw-dev-01 was full all week: 0.0 GiB free of 16 GiB. <span class="ref">[Ref4]</span></li>
<li>The alert channel posted 13 "Server Load High" warnings last week. All 13 named agentsrv. <span class="ref">[Ref11]</span></li>
<li>Infra traced one load average of 237 on agentsrv to one user's 16-core builds, which the CPU limit kept pausing. <span class="ref">[Ref10]</span></li>
</ul>
<p><strong>Hypothesis:</strong> most of the high load average on agentsrv comes from tasks that their owner's limit has paused, and not from a shortage of CPUs. The chart agrees with it, because agentsrv never used more than 22 of its 32 vCPUs. A per-user throttle counter in Prometheus would confirm or reject it.</p>

<figure>
<p class="figtitle">Busy vCPUs through the week, one panel per host</p>
<div class="panels">
{panels}
</div>
<ul class="legend">
<li><span class="sw b"></span>busy vCPUs, 15-minute mean (10-minute for sw-dev-01)</li>
<li><span class="sw w"></span>work hours, 09:00 to 18:00</li>
</ul>
<figcaption>All panels share one scale, 0 to 32 vCPUs. Move the pointer over a panel to read a value. The one tall burst on dev-ceres ran on Wednesday from about 15:30 to 17:45 and peaked at {f1(R['dev-ceres']['busy_max'])} vCPUs.</figcaption>
</figure>

<h3>The numbers</h3>
<div class="tablewrap">
<table>
<thead>
<tr><th class="l" rowspan="2">Host</th><th rowspan="2">vCPUs</th><th rowspan="2">RAM<br>GiB</th><th class="l" rowspan="2">Users</th>
<th colspan="3">Busy vCPUs</th><th rowspan="2">Idle vCPUs<br>at peak</th><th colspan="2">Load average</th>
<th rowspan="2">CPU stall<br>share, mean %</th><th rowspan="2">RAM available,<br>lowest GiB</th><th rowspan="2">Swap free,<br>lowest GiB</th><th class="l" rowspan="2">Running<br>since</th></tr>
<tr><th>mean</th><th>p95</th><th>peak</th><th>mean</th><th>peak</th></tr>
</thead>
<tbody>
{table}
</tbody>
</table>
</div>
<ul>
<li>All values cover the work hours of Monday to Friday. The exceptions are the user counts, which start on Thursday 11:00, and the busy vCPUs of sw-dev-01, which start on Wednesday 16:00. <span class="ref">[Ref4] [Ref5]</span></li>
<li>The load peak is the highest 1-minute load average. The other peaks are 15-minute means.</li>
<li>dev-vesta is not in the table. It joined the pool on 2026-11-26.</li>
</ul>

<h2>4. Recommendation</h2>
<ol class="rank">
<li><strong>Dev pool.</strong> It has the least load by every measure in the table. It also leaves the most CPU and RAM free behind the same per-user limit. Its documentation names agents and rootless podman containers as intended uses. <span class="ref">[Ref1]</span></li>
<li><strong>alpha.</strong> It had {f1(R['alpha']['idle_min'])} vCPUs idle at its peak and {R['alpha']['mem_avail_min']:.0f} GiB of RAM available at its lowest point. It also had {R['alpha']['users_mean']:.0f} active users, against 0 to 1 on a pool host. <strong>Not open to you:</strong> you told me on 2026-11-27 that the hardware team asked for exclusive use of alpha. I found no public Slack announcement of it, and I did not search direct messages.</li>
<li><strong>sw-dev-01.</strong> Its load is low, with {R['sw-dev-01']['users_mean']:.0f} active users. But it has half the vCPUs, its swap is full, and its local disk <code>/data</code> is 88% full with 15 GiB free.</li>
<li><strong>agentsrv.</strong> It has the most users, the least free RAM, and all of last week's load warnings.</li>
</ol>
<p>With alpha out, sw-dev-01 is the fallback behind the pool.</p>
<h3>State of the pool host after the setup on 2026-11-27</h3>
<ul>
<li>Your first login gave you dev-eros. No sign-up step was needed. <span class="ref">[Ref16]</span></li>
<li>The claude-dev container runs on dev-eros with the hostname <code>claude-dev-eros</code>. Its user service is active, and linger (the systemd setting that keeps a user's processes after the last logout) is on. <span class="ref">[Ref18]</span></li>
<li>Its image is the base image plus the packages that were installed by hand in the agentsrv container: 879 MB. The 27 GB under <code>/tmp</code> of the agentsrv container were left behind. <span class="ref">[Ref18]</span></li>
<li><code>claude-box</code> has a new <code>dev-*</code> branch, and <code>~/.config/containers/storage-devpool.conf</code> points podman at <code>/data/podman-rootless/jhan</code>. <span class="ref">[Ref17] [Ref18]</span></li>
<li>The agent CPU guard matches <code>dev-*</code> and <code>claude-dev-*</code>. An agent shell in the new container reports <code>nproc</code> = 6. <span class="ref">[Ref18]</span></li>
<li>The folders <code>/nix</code> and the tron build tree start empty there. <span class="ref">[Ref18]</span></li>
<li>Codex 0.172.0 was installed in the new container later on 2026-11-27. Its <code>codex</code> link sits inside the Codex home of that container, so the shared link <code>~/.local/bin/codex</code> still serves the agentsrv container. Codex is not logged in there yet. <span class="ref">[Ref19]</span></li>
<li>Commands that run in the Codex sandbox on dev-eros are pinned to 6 CPUs as well. That needed a hook in <code>~/claude-dev-eros-setup.sh</code>, because bash skips <code>BASH_ENV</code> inside that sandbox. <span class="ref">[Ref19]</span></li>
</ul>
<h3>Which pool host</h3>
<ul>
<li>The pool assigns the member with the fewest users at the first login. <span class="ref">[Ref1]</span></li>
<li>Before your login dev-ceres had 4 assigned users, and dev-eros, dev-pallas, dev-tycho and dev-vesta had 3 each. The pool had 16 users in total, and you are the 17th. <span class="ref">[Ref16]</span></li>
<li>dev-eros and dev-tycho showed no user activity last week. Their peaks were {f2(R['dev-eros']['busy_max'])} and {f2(R['dev-tycho']['busy_max'])} busy vCPUs. <span class="ref">[Ref4]</span></li>
<li>You can move yourself to another member on <code>https://lab-devpool.porgy-gecko.ts.net</code>. <span class="ref">[Ref1]</span></li>
</ul>

<h2>5. What the move costs and what it does not fix</h2>
<ul>
<li>The limit of 8 CPUs stays. Work that needs more CPUs has to go to LSF with <code>bsub</code>, as today. <span class="ref">[Ref2]</span></li>
<li>Your own use rarely reached the limit. From Thursday 11:00 to Friday 24:00 your processes on agentsrv used 0.81 CPUs on average. They were at 7.2 CPUs or more (90% of the limit) in 4 of 445 five-minute windows. Your peak RAM was 34.6 GiB of 64 GiB. <span class="ref">[Ref4]</span></li>
<li>The agent CPU guard needs the new host name in its list. Without it <code>nproc</code> reports 32 on a pool host, a wide job can use up the 8 CPUs, and the kernel then pauses all your processes. <span class="ref">[Ref15]</span></li>
<li>Pool hosts restart and change more often than the single hosts. agentsrv and alpha have run since 2026-09-08, and sw-dev-01 since 2026-09-05. dev-eros and dev-tycho restarted on Wednesday 2026-11-25 near 18:50, and dev-medina left the pool that week. <span class="ref">[Ref12]</span></li>
<li>A restart stops the container and every agent session in it. When infra moves you to another member, your tmux sessions and <code>/tmp</code> stay on the old one. <span class="ref">[Ref1]</span></li>
<li>The container image lives on the member's local disk. On a new member the image must be loaded again and the host-local bind mounts made again. <code>/home</code> and <code>/scratch</code> follow you, because they are NFS shares. <span class="ref">[Ref1]</span></li>
<li>The pool is quiet partly because it is new. It had 13 assigned users last week and has 16 now. Infra wrote on 2026-10-29 that it was still gathering feedback before opening the pool to everyone. <span class="ref">[Ref4] [Ref6] [Ref16]</span></li>
</ul>

<h2>6. Gaps in the data</h2>
<ul>
<li><strong>Insufficient data:</strong> CPU use of sw-dev-01 from Monday 00:00 to Wednesday 16:00. sar keeps 7 days, the Proxmox exporter does not cover that host, and the lab's own CPU metric starts on Thursday 2026-11-19 at 11:00. Its load average and its stall share cover the whole week and stayed low (mean load {f2(R['sw-dev-01']['load_mean'])}). <span class="ref">[Ref4] [Ref5]</span></li>
<li><strong>Insufficient data:</strong> active users per host before Thursday 11:00. The per-user metric did not exist before that. <span class="ref">[Ref4]</span></li>
<li><strong>Insufficient data:</strong> load of dev-vesta. A week of normal work on it would give that.</li>
<li>The hypervisor reads higher than the host's own counter. In the window where both exist, it read 7.69 against 6.36 busy vCPUs on agentsrv (21% higher) and 2.86 against 2.13 on alpha (34% higher). So the bars of the seven hypervisor hosts are somewhat high next to the bar of sw-dev-01. The order of the hosts does not change. <span class="ref">[Ref4]</span></li>
<li>On sw-dev-01 the two host-side sources agree: sar gives 1.36 busy vCPUs and the lab metric gives 1.34 for the same window. <span class="ref">[Ref4] [Ref5]</span></li>
<li>My read-only logins to the five pool members each started your <code>claude-dev.service</code>, which failed there at that time. On dev-ceres, dev-pallas, dev-tycho and dev-vesta that probably left about 140 KB of empty podman folders under <code>/var/tmp/jhan</code>. I did not re-check those four hosts.</li>
<li>Not checked: whether sw-dev-01 can reach the Palladium chamber today. The Slack statement is from 2026-10-29. <span class="ref">[Ref6]</span></li>
</ul>

<h2>References</h2>
<ol class="refs">
<li>[Ref1] Lab documentation, "Dev Pool" (user page and maintainer page): <code>https://lab-docs.porgy-gecko.ts.net/using/devpool/</code> and <code>/maintaining/devpool/</code>. Read 2026-11-27.</li>
<li>[Ref2] Lab documentation, "LSF Cluster", table of host roles: <code>https://lab-docs.porgy-gecko.ts.net/using/lsf/</code>. Read 2026-11-27.</li>
<li>[Ref3] <code>/etc/systemd/system/user-.slice.d/20-runaway-guard.conf</code>, read over ssh on agentsrv, alpha, sw-dev-01, dev-ceres, dev-eros, dev-pallas, dev-tycho and dev-vesta on 2026-11-27. Also <code>/sys/fs/cgroup/user.slice/user-644434775.slice/cpu.max</code> on sw-dev-01.</li>
<li>[Ref4] Lab Prometheus, <code>http://lab-dash.porgy-gecko.ts.net:9090</code>, window 2026-11-16 00:00 to 2026-11-21 00:00 PST, 15-minute step. Series: <code>pve_cpu_usage_ratio</code> times <code>pve_cpu_usage_limit</code>, <code>node_load1</code>, <code>node_pressure_cpu_waiting_seconds_total</code>, <code>node_memory_MemAvailable_bytes</code>, <code>node_memory_SwapFree_bytes</code>, <code>host_cpu_seconds_total</code>, <code>user_slice_cpu_seconds_total</code>, <code>user_slice_memory_bytes</code>, <code>devpool_users</code>, <code>node_boot_time_seconds</code>, <code>pve_guest_info</code>. Queries and raw results: <code>from-claude/agent-server-choice-2026-11-27/</code> (<code>pull.py</code>, <code>analyze.py</code>, <code>prom/</code>).</li>
<li>[Ref5] sar on sw-dev-01: <code>/var/log/sysstat/sar19</code>, <code>sa20</code>, <code>sa21</code>. Busy share = 100 minus %idle minus %iowait. Copy in <code>from-claude/agent-server-choice-2026-11-27/sar/</code>.</li>
<li>[Ref6] Slack #emulation, Mitchell Stokes, 2026-10-29 09:55 and 10:01 PDT: <code>https://positronai.slack.com/archives/C0AFU968CQK/p1793292916836069</code>.</li>
<li>[Ref7] Slack #software, Mitchell Stokes, 2026-10-14, "Lab guidance for coding agents on the dev hosts": <code>https://positronai.slack.com/archives/C057NJGDW4T/p1791990411721259</code>.</li>
<li>[Ref8] Slack #infrastructure, Mitchell Stokes, 2026-10-14, "dev pool: grew to five nodes": <code>https://positronai.slack.com/archives/C0B2L837CU8/p1791991338469999</code>.</li>
<li>[Ref9] Slack #infrastructure, Mitchell Stokes, 2026-10-08, "dev hosts: per-user CPU and memory caps": <code>https://positronai.slack.com/archives/C0B2L837CU8/p1791483529825739</code>.</li>
<li>[Ref10] Slack #infrastructure, Mitchell Stokes, 2026-11-18, "agentsrv: traced a load of 237 to one user's throttled 16-core Buildroot builds": <code>https://positronai.slack.com/archives/C0B2L837CU8/p1795033587208829</code>.</li>
<li>[Ref11] Slack #it-infra-alerts, search for "Server Load High" warnings from 2026-11-16 to 2026-11-21: 13 alerts, all for agentsrv (8 on 11-16, 4 on 11-17, 1 on 11-20).</li>
<li>[Ref12] Slack #it-infra-alerts, 2026-11-25 18:51 PST, "LSF Dev Node Offline" for dev-eros, dev-medina and dev-tycho: <code>https://positronai.slack.com/archives/C07MEB96SSW/p1795661483585679</code>. Start times from <code>uptime -s</code> on each host, 2026-11-27.</li>
<li>[Ref15] <code>~/.config/agent-cpu-guard/guard.sh</code>, host list <code>agentsrv|claude-agentsrv</code>. <code>hostname</code> and <code>nproc</code> in this session, 2026-11-27.</li>
<li>[Ref17] Read on dev-eros on 2026-11-27: <code>/etc/containers/storage.conf</code> (<code>rootless_storage_path</code>) and <code>/var/lib/systemd/linger/</code> (one user, not jhan). <code>getent hosts</code> for an assigned user's pool name on sw-dev-01 and in this container.</li>
<li>[Ref18] Checks on dev-eros after the setup, 2026-11-27 18:57 PST: <code>podman ps</code>, <code>systemctl --user is-active claude-dev.service</code>, <code>loginctl show-user jhan -p Linger</code>, and inside the container <code>hostname</code>, <code>nproc</code> under the guard, and <code>command -v</code> for the tools. Image inputs and its Containerfile: <code>/scratch/jhan/claude-dev-transfer-20261127/</code>.</li>
<li>[Ref16] <code>/tools/devpool/users/</code> on sw-dev-01, 2026-11-27: 16 rows before your login, none for jhan. After your login the row for jhan reads dev-eros. Members per row: dev-ceres 4, dev-eros 3, dev-pallas 3, dev-tycho 3, dev-vesta 3.</li>
<li>[Ref19] Codex install on dev-eros, 2026-11-27 22:13 PST: the install script <code>https://chatgpt.com/codex/install.sh</code> (SHA-256 starts with b698d8eb), run with <code>CODEX_INSTALL_DIR</code> set by <code>~/claude-dev-eros-setup.sh</code>. Checks in the container: <code>codex --version</code>, <code>codex doctor</code>, <code>codex update</code> with a throwaway <code>HOME</code>, and <code>codex sandbox bash -c nproc</code>, which printed 32 before the hook and 6 after it. No model call was made.</li>
</ol>
</main>
<div id="tip" role="status"></div>
<script>
const PD = {json.dumps(pdata, separators=(",", ":"))};
const START = {START};
const tip = document.getElementById('tip');
const days = ['Mon','Tue','Wed','Thu','Fri','Sat'];
function showTip(ev, text) {{
  tip.textContent = text; tip.style.display = 'block';
  const w = tip.offsetWidth, x = Math.min(ev.clientX + 14, window.innerWidth - w - 8);
  tip.style.left = Math.max(8, x) + 'px'; tip.style.top = (ev.clientY + 16) + 'px';
}}
function hideTip() {{ tip.style.display = 'none'; }}
document.querySelectorAll('.row').forEach(g => {{
  g.addEventListener('mousemove', ev => showTip(ev, g.dataset.tip));
  g.addEventListener('mouseleave', hideTip);
}});
document.querySelectorAll('svg.panel').forEach(svg => {{
  const d = PD[+svg.dataset.panel], hit = svg.querySelector('.hover');
  const cross = svg.querySelector('.cross'), dot = svg.querySelector('.dot');
  const L = +hit.dataset.l, pw = +hit.dataset.pw, T = +hit.dataset.t, ph = +hit.dataset.ph, W = +hit.dataset.w;
  hit.addEventListener('mousemove', ev => {{
    const box = svg.getBoundingClientRect();
    const sx = (ev.clientX - box.left) * W / box.width;
    const m = (sx - L) / pw * 7200;
    let best = d[0];
    for (const p of d) if (Math.abs(p[0] - m) < Math.abs(best[0] - m)) best = p;
    if (Math.abs(best[0] - m) > 30) {{ cross.setAttribute('visibility','hidden'); dot.setAttribute('visibility','hidden'); hideTip(); return; }}
    const x = L + best[0] / 7200 * pw, y = T + ph - Math.min(best[1], 32) / 32 * ph;
    cross.setAttribute('x1', x); cross.setAttribute('x2', x); cross.setAttribute('visibility','visible');
    dot.setAttribute('cx', x); dot.setAttribute('cy', y); dot.setAttribute('visibility','visible');
    const day = days[Math.floor(best[0] / 1440)], hh = String(Math.floor(best[0] % 1440 / 60)).padStart(2,'0'), mm = String(best[0] % 60).padStart(2,'0');
    showTip(ev, day + ' ' + hh + ':' + mm + ' PST: ' + best[1].toFixed(2) + ' busy vCPUs');
  }});
  hit.addEventListener('mouseleave', () => {{ cross.setAttribute('visibility','hidden'); dot.setAttribute('visibility','hidden'); hideTip(); }});
}});
</script>
</body>
</html>
"""
open(OUT, "w").write(PAGE)
print("wrote", OUT, len(PAGE), "bytes")

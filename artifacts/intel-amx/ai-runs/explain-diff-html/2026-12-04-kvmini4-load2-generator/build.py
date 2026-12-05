#!/usr/bin/env python3
"""build.py OUT - fill template.html (beside this script) and write the explanation page of kvmini4_load2.c.

Code excerpts, diffs, the output sample, the tables and the chart data come from the source and result files,
so the page cannot differ from them by a typing error. The numbers used in the prose are checked at the end.
"""
import html
import json
import os
import re
import subprocess
import sys

HELLO = '/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello'
RES = '/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello'
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(f'{HELLO}/kvmini4_load2.c').read().split('\n')


def shade(lines, in_c):
    """Escape source lines and wrap C comments in <span class="c">."""
    out = []
    for line in lines:
        res, i = ('<span class="c">' if in_c else ''), 0
        while i < len(line):
            if not in_c and line.startswith('/*', i):
                res += '<span class="c">/*'
                in_c, i = True, i + 2
            elif in_c and line.startswith('*/', i):
                res += '*/</span>'
                in_c, i = False, i + 2
            else:
                res += html.escape(line[i], quote=False)
                i += 1
        out.append(res + ('</span>' if in_c else ''))
    return out


def code(m):
    a, b, in_c = int(m.group(1)), int(m.group(2)), bool(m.group(3))
    sh = shade(src[a - 1:b], in_c)
    body = ''.join(f'<span class="l"><span class="ln">{n}</span>{t or " "}</span>' for n, t in zip(range(a, b + 1), sh))
    return f'<pre class="code"><code>{body}</code></pre>'


def hunks(old, new):
    out = subprocess.run(['diff', '-u', f'{HELLO}/{old}', f'{HELLO}/{new}'], capture_output=True, text=True).stdout
    hs, cur = [], None
    for line in out.split('\n')[2:]:
        if line.startswith('@@'):
            cur = [line]
            hs.append(cur)
        elif cur is not None and line != '':
            cur.append(line)
    return hs


DIFFS = {'1': hunks('kvmini4.c', 'kvmini4_load.c'), '2': hunks('kvmini4_load.c', 'kvmini4_load2.c')}


def diff(m):
    hs = DIFFS[m.group(1)]
    out = []
    for k in m.group(2).split(','):
        for line in hs[int(k) - 1]:
            cls = {'@': 'dh', '+': 'da', '-': 'dd'}.get(line[:1], 'dc')
            out.append(f'<span class="l {cls}">{html.escape(line, quote=False) or " "}</span>')
    return '<pre class="code diff"><code>' + ''.join(out) + '</code></pre>'


def parse_run10():
    steps, cur = [], None
    for line in open(f'{RES}/kvmini4-run10.txt'):
        line = line.rstrip('\n')
        if line.startswith('== '):
            cur = {'label': line[3:], 'T': [], 'raw': []}
            steps.append(cur)
            continue
        if cur is None or line.startswith('load average') or line.startswith('end '):
            continue
        cur['raw'].append(line)
        m = re.match(r'W at offset\s+(\d+) \((slow|fast)\?\)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)', line)
        if m:
            cur[m.group(2)] = {'off': int(m.group(1)), 'rows': float(m.group(3)), 'soft': float(m.group(4)),
                               'visit': float(m.group(5))}
        m = re.match(r'difference of the visit time: ([+-][\d.]+) ns = ([+-][\d.]+) % \(standard error ([\d.]+) %', line)
        if m:
            cur['d'], cur['pct'], cur['se'] = float(m.group(1)), float(m.group(2)), float(m.group(3))
        if line.startswith('stream threads:'):
            cur['stream'] = int(line.split()[2])
        m = re.match(r'T\s+(\d+) cpu\s+(\d+) slice\s+\d+ :\s+([\d.]+)\s+([\d.]+) :\s+([\d.]+)\s+([\d.]+) :\s+([+-]?[\d.]+) ns\s+([+-]?[\d.]+) %', line)
        if m:
            g = m.groups()
            cur['T'].append({'t': int(g[0]), 'cpu': int(g[1]), 's0': float(g[2]), 's1': float(g[3]), 'f0': float(g[4]),
                             'f1': float(g[5]), 'd': float(g[6]), 'pct': float(g[7])})
    return steps


def parse_run12():
    scan, ctl = [], None
    pat = r'\s+12 24 read\s+\S+\s+([\d.]+) ([+-][\d.]+) \(([\d.]+)\)\s+([+-][\d.]+)\.\.([+-][\d.]+)'
    for line in open(f'{RES}/kvmini4-run12.table.txt'):
        m = re.match(r'R: scan read 6 groups, W (\d+) against 1088' + pat, line)
        if m:
            g = m.groups()
            scan.append({'off': int(g[0]), 'ref': float(g[1]), 'pct': float(g[2]), 'se': float(g[3]), 'lo': float(g[4]),
                         'hi': float(g[5])})
        m = re.match(r'R: read 6 groups, control W 1088 against 1088' + pat, line)
        if m:
            g = m.groups()
            ctl = {'ref': float(g[0]), 'pct': float(g[1]), 'se': float(g[2]), 'lo': float(g[3]), 'hi': float(g[4])}
    return scan, ctl


R10 = parse_run10()
SCAN, CTL = parse_run12()
assert len(R10) == 14 and len(SCAN) == 34 and CTL, (len(R10), len(SCAN), CTL)


def n0(x):
    return f'{x:,.0f}'


def n1(x):
    return f'{x:,.1f}'


def sg(x, d=2):
    return ('+' if x >= 0 else '−') + f'{abs(x):,.{d}f}'


COND = [  # step index, condition, threads
    (3, 'No stream threads', '12 lab'),
    (7, 'Stream threads in 4 cache groups', '8 lab, 16 stream'),
    (6, 'Stream threads in 5 cache groups', '10 lab, 20 stream'),
    (1, 'Stream threads in 6 cache groups', '12 lab, 24 stream'),
    (12, 'The same, second start', '12 lab, 24 stream'),
    (5, '6 cache groups of the other CPU half', '12 lab, 24 stream'),
    (4, '6 cache groups, prefetch request 8 K rows ahead', '12 lab, 24 stream'),
    (2, 'Control: 6 cache groups, W at 1,088 in both settings', '12 lab, 24 stream'),
]


def table(m):
    kind = m.group(1)
    if kind == 'cond':
        rows = ''
        for k, name, thr in COND:
            s = R10[k]
            lo, hi = min(t['pct'] for t in s['T']), max(t['pct'] for t in s['T'])
            rows += (f'<tr><td>{name}</td><td>{thr}</td><td class="num">{n1(s["fast"]["visit"])}</td>'
                     f'<td class="num">{n1(s["slow"]["visit"])}</td><td class="num">{sg(s["d"], 1)}</td>'
                     f'<td class="num"><b>{sg(s["pct"])}</b></td><td class="num">{s["se"]:.2f}</td>'
                     f'<td class="num">{sg(lo)} to {sg(hi)}</td></tr>')
        return ('<table class="data"><thead><tr><th>Condition</th><th>Threads</th><th class="num">Visit, second setting '
                '(W at 1,088), ns</th><th class="num">Visit, first setting (W at 64), ns</th><th class="num">Difference, ns</th>'
                '<th class="num">Pair value, %</th><th class="num">Standard error, %</th>'
                '<th class="num">Single lab threads, %</th></tr></thead><tbody>' + rows + '</tbody></table>')
    if kind == 'scan':
        rows = ''.join(f'<tr><td class="num">{n0(s["off"])}</td><td class="num">{sg(s["pct"])}</td><td class="num">{s["se"]:.2f}</td>'
                       f'<td class="num">{sg(s["lo"])} to {sg(s["hi"])}</td></tr>' for s in SCAN)
        rows += (f'<tr><td class="num">1,088 (control)</td><td class="num">{sg(CTL["pct"])}</td><td class="num">{CTL["se"]:.2f}</td>'
                 f'<td class="num">{sg(CTL["lo"])} to {sg(CTL["hi"])}</td></tr>')
        return ('<table class="data"><thead><tr><th class="num">Offset of W, bytes</th><th class="num">Pair value against W at 1,088, %</th>'
                '<th class="num">Standard error, %</th><th class="num">Single lab threads, %</th></tr></thead><tbody>' + rows
                + '</tbody></table>')
    if kind == 'threads':
        first, clean = R10[9]['T'], R10[8]['T']
        inpair = {0, 1, 2, 7, 8, 9, 10, 15, 16, 17, 18}
        rows = ''.join(f'<tr><td class="num">{a["t"]}</td><td class="num">{a["cpu"]}</td><td class="num">{n1(a["f0"])}</td>'
                       f'<td class="num">{n1(b["f0"])}</td><td class="num">{sg(b["f0"] - a["f0"], 1)}</td>'
                       f'<td>{"yes" if a["t"] in inpair else "no"}</td></tr>' for a, b in zip(first, clean))
        return ('<table class="data"><thead><tr><th class="num">Thread</th><th class="num">CPU</th><th class="num">First form, ns</th>'
                '<th class="num">Clean form, ns</th><th class="num">Change, ns</th><th>In a computed pair</th></tr></thead><tbody>'
                + rows + '</tbody></table>')
    raise SystemExit(f'unknown table {kind}')


def out10(m):
    k, nt = int(m.group(1)), int(m.group(2))
    raw = R10[k]['raw']
    head = [x for x in raw if not x.startswith('T ')]
    tl = [x for x in raw if x.startswith('T ')]
    text = '\n'.join(head + tl[:nt] + [f'... ({len(tl) - nt} more T lines)'])
    return '<pre class="code out"><code>' + html.escape(text, quote=False) + '</code></pre>'


page = open(f'{HERE}/template.html').read()
page = re.sub(r'<!--CODE (\d+)-(\d+)( c)?-->', code, page)
page = re.sub(r'<!--DIFF(\d) ([\d,]+)-->', diff, page)
page = re.sub(r'<!--TABLE (\w+)-->', table, page)
page = re.sub(r'<!--OUT10 (\d+) (\d+)-->', out10, page)
data = {'run10': [{k: v for k, v in s.items() if k != 'raw'} for s in R10], 'scan': SCAN, 'ctl': CTL}
assert page.count('/*DATA*/null') == 1
page = page.replace('/*DATA*/null', json.dumps(data, separators=(',', ':')))
left = re.findall(r'<!--(?:CODE|DIFF|TABLE|OUT10)[^>]*-->', page)
assert not left, left

# ---- the numbers that the prose uses, checked against the result files ----
s = R10
checks = [
    (s[1]['slow']['visit'], 28987.0), (s[1]['fast']['visit'], 11842.1), (s[1]['slow']['rows'], 22405.0),
    (s[1]['fast']['rows'], 7116.0), (s[1]['slow']['soft'], 6582.0), (s[1]['fast']['soft'], 4726.1),
    (s[1]['d'], 17144.9), (s[1]['pct'], 144.78), (s[1]['se'], 1.07), (s[12]['pct'], 149.50),
    (s[12]['fast']['visit'], 11783.0), (s[12]['slow']['visit'], 29398.4), (s[0]['pct'], 140.86),
    (s[0]['fast']['visit'], 12273.6), (s[13]['pct'], 145.61), (s[13]['fast']['visit'], 12343.8), (s[2]['pct'], -0.08),
    (s[3]['pct'], 0.09), (s[3]['fast']['visit'], 5452.8), (s[3]['fast']['rows'], 2996.0), (s[3]['fast']['soft'], 2456.8),
    (s[4]['pct'], 37.58), (s[4]['d'], 3944.6), (s[4]['fast']['visit'], 10497.9), (s[4]['slow']['visit'], 14442.4),
    (s[5]['pct'], 136.02), (s[6]['pct'], 24.85), (s[7]['pct'], -0.34),
    (min(t['pct'] for t in s[6]['T']), 5.44), (max(t['pct'] for t in s[6]['T']), 69.80),
    (round(s[1]['slow']['rows'] - s[1]['fast']['rows'], 1), 15289.0),
    (round(s[1]['slow']['soft'] - s[1]['fast']['soft'], 1), 1855.9),
    (round(100 * (1 - s[4]['d'] / s[1]['d'])), 77),
    (round(100 * (1 - s[1]['fast']['visit'] / s[0]['fast']['visit']), 1), 3.5),
    (round(100 * (1 - s[12]['fast']['visit'] / s[13]['fast']['visit']), 1), 4.5),
    (s[8]['pct'], 6.63), (s[11]['pct'], 6.67), (s[9]['pct'], 4.54),
]
bad = [(a, b) for a, b in checks if abs(a - b) > 1e-9]
assert not bad, bad
f9, f8 = [t['f0'] for t in s[9]['T']], [t['f0'] for t in s[8]['T']]
slowA, slowB = [1, 2, 7, 8, 9, 10], [15, 16, 17, 18]
rng = lambda v: (min(v), max(v))
prose_ranges = {
    'first A slow': (rng([f9[i] for i in slowA]), (3224.1, 3382.8)),
    'first A rest': (rng([f9[i] for i in range(12) if i not in slowA]), (3060.1, 3118.3)),
    'first B slow': (rng([f9[i] for i in slowB]), (3382.9, 3442.0)),
    'first B rest': (rng([f9[i] for i in range(12, 24) if i not in slowB]), (3119.0, 3249.1)),
    'clean A': (rng(f8[:12]), (3033.1, 3078.7)),
    'clean B': (rng(f8[12:]), (3144.5, 3222.0)),
}
badr = {k: v for k, v in prose_ranges.items() if v[0] != v[1]}
assert not badr, badr
sc = {x['off']: x for x in SCAN}
assert (sc[0]['pct'], sc[64]['pct'], sc[2560]['pct'], sc[4032]['pct'], CTL['pct']) == (169.53, 153.32, 170.09, 142.46, -0.12)
assert min(x['pct'] for x in SCAN if 768 <= x['off'] <= 1280) == -0.52 and max(x['pct'] for x in SCAN if 768 <= x['off'] <= 1280) == 0.13
hi = sorted(x['off'] for x in SCAN if x['pct'] > 100)
mid = [x for x in SCAN if x['off'] in (256, 384, 512, 640, 3072, 3200, 3328, 3712, 3840, 3968)]
flat = (768, 896, 1024, 1152, 1280)
rest = [x for x in SCAN if x['pct'] <= 100 and x not in mid and x['off'] not in flat]
assert hi == [0, 64, 128, 2560, 2688, 4032], hi
assert (min(x['pct'] for x in mid), max(x['pct'] for x in mid), len(mid)) == (11.71, 92.88, 10)
assert (min(x['pct'] for x in rest), max(x['pct'] for x in rest), len(rest)) == (0.86, 5.28, 13)
assert len(src) - 1 == 489, len(src)

os.makedirs(os.path.dirname(os.path.abspath(sys.argv[1])), exist_ok=True)
open(sys.argv[1], 'w').write(page)
print(f'wrote {sys.argv[1]}: {len(page):,} bytes, {page.count(chr(10)) + 1:,} lines; {len(checks) + len(prose_ranges) + 6} number checks passed')

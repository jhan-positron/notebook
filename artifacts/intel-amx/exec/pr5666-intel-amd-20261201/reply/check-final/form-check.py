#!/usr/bin/env python3
"""Final form check of reply.md (read only): GitHub form, marks that GitHub can read as markup,
grading words, promise words, reference indexes, sentence lengths and word counts.
Usage: python3 -B form-check.py /path/to/reply.md
"""
import hashlib
import re
import sys

path = sys.argv[1]
raw = open(path, encoding='utf-8').read()
lines = raw.split('\n')
if lines and lines[-1] == '':
    lines = lines[:-1]
print(f'file: {path}')
print(f'sha256: {hashlib.sha256(raw.encode()).hexdigest()[:16]}, {len(raw)} chars, {len(lines)} lines, '
      f'{len(raw.split())} words (split on white space)')

problems = []


def kind(line):
    if line == '':
        return 'blank'
    if re.match(r'^<(/?details|summary)\b', line):
        return 'html'
    if line.startswith('|'):
        return 'table'
    if re.match(r'^#{1,6} ', line):
        return 'heading'
    if re.match(r'^(\s*)[-*+] ', line):
        return 'item'
    if re.match(r'^(\s*)\d+[.)] ', line):
        return 'numbered'
    return 'para'


kinds = [kind(l) for l in lines]

# 1. no "@"
print(f'"@" count: {raw.count("@")}')
if '@' in raw:
    problems.append('the text holds an "@"')

# 2. one line per paragraph and per list item
for i in range(1, len(lines)):
    a, b = kinds[i - 1], kinds[i]
    if b == 'para' and a in ('para', 'item', 'numbered'):
        problems.append(f'line {i + 1}: a paragraph line follows a {a} line with no blank line (wrapped text?)')
    if b == 'para' and a == 'table':
        problems.append(f'line {i + 1}: text directly under a table row')
    if b == 'table' and a not in ('table', 'blank'):
        problems.append(f'line {i + 1}: a table starts with no blank line before it')
    if b == 'heading' and a != 'blank':
        problems.append(f'line {i + 1}: heading with no blank line before it')
    if a == 'heading' and b != 'blank':
        problems.append(f'line {i + 1}: no blank line after the heading')
    if b in ('item', 'numbered') and a == 'para':
        problems.append(f'line {i + 1}: a list starts directly under a paragraph line (no blank line)')
    if re.match(r'^(=+|-+)\s*$', lines[i]) and a == 'para':
        problems.append(f'line {i + 1}: a line of = or - under text makes a heading')

# 3. tables
i = 0
ntables = 0
while i < len(lines):
    if kinds[i] == 'table':
        j = i
        while j < len(lines) and kinds[j] == 'table':
            j += 1
        block = lines[i:j]
        ntables += 1

        def cells(row):
            row = row.strip()
            assert row.startswith('|')
            if not row.endswith('|'):
                problems.append(f'table at line {i + 1}: a row does not end with "|"')
            inner = row[1:-1] if row.endswith('|') else row[1:]
            return re.split(r'(?<!\\)\|', inner)

        counts = [len(cells(r)) for r in block]
        sep_ok = len(block) > 1 and all(re.match(r'^\s*:?-{3,}:?\s*$', c) for c in cells(block[1]))
        print(f'table at line {i + 1}: {len(block)} rows (with header and separator), cells per row {counts}, '
              f'separator row ok: {sep_ok}')
        if len(set(counts)) != 1:
            problems.append(f'table at line {i + 1}: unequal cell counts {counts}')
        if not sep_ok:
            problems.append(f'table at line {i + 1}: no separator row')
        for r in block:
            for c in cells(r):
                if c.strip() == '':
                    problems.append(f'table at line {i + 1}: an empty cell')
        i = j
    else:
        i += 1
print(f'tables: {ntables}')

# 4. details blocks
opens = [i for i, l in enumerate(lines) if l.startswith('<details')]
closes = [i for i, l in enumerate(lines) if l.startswith('</details')]
sums = [i for i, l in enumerate(lines) if l.startswith('<summary')]
print(f'details: {len(opens)} open, {len(closes)} close, {len(sums)} summary lines')
if not (len(opens) == len(closes) == len(sums)):
    problems.append('details, /details and summary counts differ')
for i in opens:
    if lines[i].strip() != '<details>':
        problems.append(f'line {i + 1}: the details line holds more than the tag')
    if i + 1 >= len(lines) or not lines[i + 1].startswith('<summary>'):
        problems.append(f'line {i + 1}: no summary line directly under <details>')
    if i > 0 and kinds[i - 1] not in ('blank', 'html'):
        problems.append(f'line {i + 1}: <details> directly under text')
for i in sums:
    if not re.match(r'^<summary>[^<]+</summary>$', lines[i]):
        problems.append(f'line {i + 1}: the summary line is not "<summary>text</summary>"')
    if i + 1 >= len(lines) or lines[i + 1] != '':
        problems.append(f'line {i + 1}: no blank line after the summary line')
for i in closes:
    if lines[i].strip() != '</details>':
        problems.append(f'line {i + 1}: the /details line holds more than the tag')
    if lines[i - 1] != '':
        problems.append(f'line {i + 1}: no blank line before </details>')
    if i + 1 < len(lines) and kinds[i + 1] not in ('blank', 'html'):
        problems.append(f'line {i + 1}: text directly under </details>')
spans = list(zip(opens, closes))
for (o, c) in spans:
    if c < o:
        problems.append('a /details line stands before its details line')
for k in range(1, len(spans)):
    if spans[k][0] < spans[k - 1][1]:
        problems.append('nested details blocks')

# 5. marks outside code spans
def strip_code(line):
    return re.sub(r'`[^`]*`', lambda m: 'C' * len(m.group(0)), line)


for i, l in enumerate(lines):
    n = i + 1
    if l.count('`') % 2:
        problems.append(f'line {n}: odd number of backticks')
    s = strip_code(l)
    if kinds[i] == 'html':
        continue
    if '\t' in l:
        problems.append(f'line {n}: tab character')
    if l != l.rstrip():
        problems.append(f'line {n}: trailing white space')
    bold = re.findall(r'\*\*', s)
    if len(bold) % 2:
        problems.append(f'line {n}: odd number of "**"')
    rest = s.replace('**', '')
    body = re.sub(r'^(\s*)[-*+] ', r'\1', rest) if kinds[i] == 'item' else rest
    if '*' in body:
        problems.append(f'line {n}: single "*" outside code')
    if '_' in s:
        words_us = [w for w in s.split() if '_' in w]
        problems.append(f'line {n}: "_" outside code: {words_us}')
    if '~' in s:
        problems.append(f'line {n}: "~" outside code')
    if re.search(r'[<>]', s):
        near = re.findall('.{0,12}[<>].{0,12}', s)
        problems.append(f'line {n}: "<" or ">" outside code: {near}')
    if kinds[i] != 'table' and '|' in s:
        problems.append(f'line {n}: "|" outside a table and outside code')
    if '\\' in s:
        problems.append(f'line {n}: backslash outside code')
    if '$' in s or '^' in s:
        problems.append(f'line {n}: "$" or "^" outside code')
    if re.search(r'\]\(', s) or re.search(r'\]\[', s) or re.search(r'^\s*\[[^\]]+\]:', s):
        problems.append(f'line {n}: bracket form that GitHub reads as a link')
    if re.search(r'&[a-zA-Z#][a-zA-Z0-9]*;', s):
        problems.append(f'line {n}: HTML entity')
    for m in re.finditer(r':[a-z0-9_+-]+:', s):
        problems.append(f'line {n}: possible emoji short code {m.group(0)}')
    for m in re.finditer(r'(?<![\w/])#\d+', s):
        print(f'line {n}: issue link {m.group(0)} (GitHub links it)')
    for m in re.finditer(r'\b[0-9a-f]{7,40}\b', s):
        if re.search(r'[a-f]', m.group(0)) and re.search(r'[0-9]', m.group(0)):
            print(f'line {n}: bare hex string outside code {m.group(0)} (GitHub links a commit id)')
    for m in re.finditer(r'https?://\S+|www\.\S+', s):
        print(f'line {n}: URL {m.group(0)}')
    if re.match(r'^\s{4,}\S', l) and kinds[i] == 'para':
        problems.append(f'line {n}: 4 spaces of indent make a code block')
    if re.match(r'^\s*>', l):
        problems.append(f'line {n}: block quote mark at the line start')
    if kinds[i] == 'numbered':
        problems.append(f'line {n}: the line starts like a numbered list item')
    bad = sorted(set(ch for ch in l if ord(ch) > 126))
    if bad:
        problems.append(f'line {n}: non-ASCII characters {[hex(ord(c)) for c in bad]}')
    if re.search(r'\(c\)|\(r\)|\(tm\)', s, re.I):
        problems.append(f'line {n}: (c), (r) or (tm)')
    if re.search(r'  +', l.strip()) and kinds[i] != 'table':
        problems.append(f'line {n}: double space inside the line')

# 6. reference indexes
ref_start = [i for i, l in enumerate(lines) if l.strip() == '### References']
body_text = '\n'.join(lines[:ref_start[0]]) if ref_start else raw
ref_text = '\n'.join(lines[ref_start[0]:]) if ref_start else ''
used = sorted(set(re.findall(r'\[Ref(\d+)\]', body_text)), key=int)
defined = re.findall(r'^- \[Ref(\d+)\]', ref_text, re.M)
print(f'reference indexes used in the body: {used}; defined in the list: {defined}')
if used != sorted(set(defined), key=int) or len(defined) != len(set(defined)):
    problems.append(f'reference indexes: used {used}, defined {defined}')
for m in re.finditer(r'[^.!?:)"%`\w]\s*\[Ref\d+\]', body_text):
    print(f'note: reference index after an unusual character: {body_text[max(0, m.start() - 40):m.end()]!r}')
for i, l in enumerate(lines[:ref_start[0] if ref_start else len(lines)]):
    if re.match(r'^\s*(- )?(\[Ref\d+\]\s*)+\.?$', l):
        problems.append(f'line {i + 1}: a citation that stands alone')

# 7. grading words and promise words (outside code)
plain = '\n'.join(strip_code(l) for l in lines)
grade = r'\b(only|merely|just|small|smaller|simply|slightly|minor|a bit|little|tiny|trivial|negligible|barely|mere)\b'
promise = (r"\b(will|we'll|shall|later|soon|next|follow-up|follow up|upcoming|future|planned|plan|plans|pending|"
           r'todo|tbd|to be|yet|still|continue|continues|going to|in progress|ongoing|not done)\b')
for label, pat in (('grading word', grade), ('promise or time word', promise)):
    for m in re.finditer(pat, plain, re.I):
        ln = plain.count('\n', 0, m.start()) + 1
        ctx = plain[max(0, m.start() - 60):m.end() + 40].replace('\n', ' / ')
        print(f'{label} "{m.group(0)}" at line {ln}: ...{ctx}...')

# 8. sentences of the Short version and long sentences
def sentences(text):
    text = re.sub(r'\b(est|e\.g|i\.e|vs)\.', lambda m: m.group(0).replace('.', '<DOT>'), text)
    parts = re.split(r'(?<=[.!?])\s+(?=[A-Z"`\[(])', text)
    return [p.replace('<DOT>', '.') for p in parts if p.strip()]


sv = lines[2] if len(lines) > 2 else ''
ss = sentences(sv)
print(f'Short version: line 1 is {lines[0]!r}; {len(ss)} sentences; words per sentence {[len(x.split()) for x in ss]}')
if lines[0].strip() != '**Short version**':
    problems.append('line 1 is not the Short version label')
if len(ss) > 3:
    problems.append(f'the Short version has {len(ss)} sentences')
long_s = []
for i, l in enumerate(lines):
    if kinds[i] in ('para', 'item'):
        text = re.sub(r'^\s*- (\*\*[^*]+\*\*:?\s*)?', '', l)
        for x in sentences(text):
            w = len(x.split())
            if w >= 40:
                long_s.append((w, i + 1, x))
for w, n, x in sorted(long_s, reverse=True):
    print(f'long sentence, {w} words, line {n}: {x[:150]}...')

# 9. word counts
inside = [False] * len(lines)
for (o, c) in spans:
    for k in range(o, c + 1):
        inside[k] = True
vis = [l for k, l in enumerate(lines) if not inside[k]]
summ = [re.sub(r'</?summary>', '', lines[k]) for k in sums]
ref_i = ref_start[0] if ref_start else len(lines)
vis_before_refs = [l for k, l in enumerate(lines) if not inside[k] and k < ref_i]
vis_refs = [l for k, l in enumerate(lines) if not inside[k] and k >= ref_i]


def wc(ls):
    return len(' '.join(ls).split())


print(f'words, whole text (wc -w rule): {wc(lines)}')
print(f'words, visible part (outside the folded blocks, without the summary lines): {wc(vis)} '
      f'= {wc(vis_before_refs)} before the reference list + {wc(vis_refs)} in the reference list')
print(f'words, the {len(summ)} summary lines (visible labels of the folded blocks): {wc(summ)}')
for (o, c) in spans:
    blk = lines[o:c + 1]
    print(f'words, folded block "{re.sub(r"</?summary>", "", lines[o + 1])}" (lines {o + 1} to {c + 1}): {wc(blk)} '
          f'with its three tag lines, {wc(lines[o + 2:c])} without them')

print(f'\nPROBLEMS: {len(problems)}')
for p in problems:
    print('  ' + p)

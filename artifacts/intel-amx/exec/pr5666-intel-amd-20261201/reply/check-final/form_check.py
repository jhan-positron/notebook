# Form check of reply.md for a GitHub comment. Read only.
import re, sys, collections
p = '/home/jhan/workspace/intel-AMX/exec/pr5666-intel-amd-20261201/reply/reply.md'
raw = open(p, encoding='utf-8').read()
L = raw.split('\n')
print('bytes', len(raw.encode()), 'chars', len(raw), 'lines', len(L), '| ends with newline:', raw.endswith('\n'))
print('non-ASCII chars:', collections.Counter(c for c in raw if ord(c) > 127))
print('tabs:', raw.count('\t'), '| trailing spaces lines:', [i + 1 for i, l in enumerate(L) if l != l.rstrip()])
# tables
for i, l in enumerate(L):
    if l.startswith('|'):
        cells = [c for c in re.split(r'(?<!\\)\|', l)[1:-1]]
        codeless = re.sub(r'`[^`]*`', '', l)
        print('  table line %d: %d cells%s' % (i + 1, len(cells), '' if codeless.count('|') == l.count('|') else '  (pipe inside a code span!)'))
# details blocks
for i, l in enumerate(L):
    if re.match(r'</?details>|<summary>', l):
        print('  line %d: %s | prev blank: %s | next blank: %s' % (i + 1, l, L[i - 1] == '' if i else None, L[i + 1] == '' if i + 1 < len(L) else None))
# underscores / asterisks / angle brackets outside code spans
for i, l in enumerate(L):
    s = re.sub(r'`[^`]*`', '', l)
    if s.count('`'): print('  line %d: odd number of backticks' % (i + 1))
    if '_' in s: print('  line %d: underscore outside code: %s' % (i + 1, re.findall(r'\S*_\S*', s)[:5]))
    t = re.sub(r'</?(details|summary)>', '', s)
    if '<' in t or '>' in t: print('  line %d: angle bracket outside code: %s' % (i + 1, re.findall(r'\S*[<>]\S*', t)[:5]))
    b = re.sub(r'\*\*[^*]+\*\*', '', s)
    if '*' in b: print('  line %d: stray asterisk: %s' % (i + 1, b[:80]))
    if re.match(r'\s*\d+\.\s', l): print('  line %d: starts like an ordered list' % (i + 1))
    if re.match(r'\s*[+]\s', l): print('  line %d: starts with "+ "' % (i + 1))
# references
used = collections.Counter(re.findall(r'\[Ref(\d+)\]', '\n'.join(l for l in L if not l.startswith('- [Ref'))))
defined = [int(m.group(1)) for l in L for m in [re.match(r'- \[Ref(\d+)\]', l)] if m]
print('references used:', dict(sorted(used.items())), '| defined:', defined)
print('link reference definitions (would vanish):', [i + 1 for i, l in enumerate(L) if re.match(r'\s{0,3}\[[^\]]+\]:', l)])
print('issue autolinks:', collections.Counter(re.findall(r'#\d+', raw)))
print('double spaces:', [(i + 1, l[max(0, m.start() - 20):m.end() + 20]) for i, l in enumerate(L) for m in re.finditer(r'\S  +\S', l)][:10])
# words per section
vis = []; fold = []; inside = False
for l in L:
    if l.startswith('<details>'): inside = True
    (fold if inside else vis).append(l)
    if l.startswith('</details>'): inside = False
print('words visible:', len(' '.join(vis).split()), '| folded:', len(' '.join(fold).split()))

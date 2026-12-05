# Print the context of a plain text pattern in a file with long lines: ctx.py FILE PATTERN [WIDTH] [MAX]
import re, sys
path, pat = sys.argv[1], sys.argv[2]
w = int(sys.argv[3]) if len(sys.argv) > 3 else 250
mx = int(sys.argv[4]) if len(sys.argv) > 4 else 12
n = 0
for i, line in enumerate(open(path, errors='replace'), 1):
    for m in re.finditer(pat, line):
        n += 1
        if n > mx:
            break
        a, b = max(0, m.start() - w), min(len(line), m.end() + w)
        row = ''
        if line.startswith('| 20'):
            row = ' row ' + line[2:18]
        print('%d%s: ...%s...' % (i, row, line[a:b].replace('\n', ' ')))
        print()
print('hits shown: %d' % min(n, mx))

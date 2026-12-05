# Print state-table rows of a README whose time cell starts with one of the given prefixes. Read only.
# usage: rows.py FILE PREFIX [PREFIX ...]   (prefix such as "2026-11-28 20:27")
import sys, textwrap
path, prefs = sys.argv[1], sys.argv[2:]
for i, line in enumerate(open(path, errors='replace'), 1):
    if line.startswith('| '):
        cell = line[2:].split(' | ', 1)[0].strip()
        if any(cell.startswith(p) for p in prefs):
            print('--- line %d (%d chars)' % (i, len(line)))
            print('\n'.join(textwrap.wrap(line.rstrip('\n'), 220)))
            print()

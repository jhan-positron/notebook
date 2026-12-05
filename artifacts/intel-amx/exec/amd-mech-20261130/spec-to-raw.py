#!/usr/bin/env python3
"""amd-mech-20261130: write a run list of step 2 with raw event codes, for a perf tool that lacks the event names.

Words: perf = the Linux tool that creates and reads CPU counters. Event code and unit mask = the two numbers that
select one event of the CPU. Run list (spec file) = one run per line, in the format of queue-extra.sh:
<pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>. The hook PERFSTAT_EVENTS names the events.

Why: perf 5.15 on andoria-b1a3 maps the AMD EPYC 9654 to the event table of the older CPU generation. It does not
know 19 of the 35 event names of specs/c1.spec (checked 2026-12-01). This script replaces every event name by the
form "cpu/event=<code>,umask=<mask>,name=<name>/u", with the codes of specs/zen4-event-codes.tsv (from Linux v6.8).
The term "name=" keeps the event name in the output of perf, so counter-summary.py reads the files unchanged.
The generic events cycles and instructions stay as they are. Nothing else of a line changes.

Usage: spec-to-raw.py <spec file> <code table> <output spec file>
"""
import re
import sys

GENERIC = ("cycles", "instructions")


def main():
    spec, table, out = sys.argv[1:4]
    codes = {}
    for line in open(table):
        if line.startswith("#") or not line.strip():
            continue
        name, code, mask = line.rstrip("\n").split("\t")[:3]
        codes[name] = (code, mask)

    def raw(event):
        name, _, modifier = event.partition(":")
        if modifier != "u":
            sys.exit("event %s: only the user-mode form <name>:u is expected" % event)
        if name in GENERIC:
            return event
        if name not in codes:
            sys.exit("event %s is not in the code table %s" % (name, table))
        code, mask = codes[name]
        terms = ["event=%s" % code] + (["umask=%s" % mask] if mask else []) + ["name=%s" % name]
        return "cpu/%s/u" % ",".join(terms)

    lines, changed = [], 0
    for line in open(spec):
        m = re.search(r"PERFSTAT_EVENTS=([^ |]*)", line)
        if line.startswith("#") or not m:
            lines.append(line)
            continue
        new = ",".join(raw(e) for e in m.group(1).split(","))
        lines.append(line[:m.start(1)] + new + line[m.end(1):])
        changed += 1
    head = ("# Made by spec-to-raw.py from %s with the codes of %s.\n"
            "# The events are the same. Only their spelling differs: raw codes for perf 5.15 on andoria-b1a3.\n" % (
                spec.split("/")[-1], table.split("/")[-1]))
    open(out, "w").write(head + "".join(lines))
    print("%d run lines rewritten, output %s" % (changed, out))


if __name__ == "__main__":
    main()

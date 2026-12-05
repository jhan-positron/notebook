#!/usr/bin/env python3
"""Form check of the reply draft for a GitHub comment (read only).

Usage: lang-form-check.py <draft.md>
Prints: line structure, soft line breaks inside paragraphs, table shape,
<details> spacing, markup-risk characters, reference use, word counts.
"""
import re
import sys

path = sys.argv[1]
raw = open(path, encoding="utf-8").read()
lines = raw.split("\n")
if lines and lines[-1] == "":
    lines = lines[:-1]

print(f"file: {path}")
print(f"bytes: {len(raw.encode('utf-8'))}, characters: {len(raw)}, lines: {len(lines)}")
print(f"ends with newline: {raw.endswith(chr(10))}; has CR: {chr(13) in raw}; has tab: {chr(9) in raw}")
nonascii = sorted({c for c in raw if ord(c) > 127})
print(f"non-ASCII characters: {nonascii}")
trail = [i + 1 for i, l in enumerate(lines) if l != l.rstrip()]
print(f"lines with trailing spaces: {trail}")

# 1. Soft line breaks: a non-blank line that directly follows a non-blank
#    line, where neither is a table row, a heading, an HTML tag line or a
#    new list item, becomes a <br> inside a paragraph or list item on GitHub.
def kind(l):
    s = l.strip()
    if s == "":
        return "blank"
    if s.startswith("|"):
        return "table"
    if re.match(r"#{1,6} ", s):
        return "heading"
    if re.match(r"</?(details|summary)\b", s):
        return "html"
    if re.match(r"([-*+]|\d+[.)]) ", s):
        return "item"
    return "text"

print("\n== line kinds ==")
for i, l in enumerate(lines, 1):
    print(f"{i:3d} {kind(l):7s} {len(l):4d} chars  {l[:70]!r}")

print("\n== soft line breaks (text line that follows a non-blank line) ==")
found = False
for i in range(1, len(lines)):
    k0, k1 = kind(lines[i - 1]), kind(lines[i])
    if k1 == "text" and k0 in ("text", "item", "table", "heading"):
        found = True
        print(f"line {i + 1} ({k1}) follows line {i} ({k0}): {lines[i][:80]!r}")
    if k1 == "item" and k0 == "text":
        print(f"note: list item on line {i + 1} follows a text line {i} with no blank line: {lines[i - 1][:60]!r}")
if not found:
    print("none")

# 2. Tables.
print("\n== tables ==")
i = 0
while i < len(lines):
    if kind(lines[i]) == "table":
        j = i
        while j < len(lines) and kind(lines[j]) == "table":
            j += 1
        block = lines[i:j]
        def cells(row):
            s = row.strip()
            s = s[1:] if s.startswith("|") else s
            s = s[:-1] if s.endswith("|") else s
            return [c.strip() for c in re.split(r"(?<!\\)\|", s)]
        counts = [len(cells(r)) for r in block]
        sep_ok = len(block) > 1 and all(re.fullmatch(r":?-{3,}:?", c) for c in cells(block[1]))
        before_blank = i == 0 or kind(lines[i - 1]) == "blank"
        after_blank = j >= len(lines) or kind(lines[j]) == "blank"
        print(f"lines {i + 1}-{j}: rows {len(block)}, cells per row {counts}, separator row ok: {sep_ok}, blank before: {before_blank}, blank after: {after_blank}")
        for r_i, r in enumerate(block):
            for c in cells(r):
                if re.match(r"[-+*] ", c) or re.match(r"[-+]\d", c):
                    print(f"   cell starts with a list or sign character (line {i + 1 + r_i}): {c[:50]!r}")
                if "`" in c and c.count("`") % 2:
                    print(f"   odd number of backticks (line {i + 1 + r_i}): {c[:50]!r}")
        i = j
    else:
        i += 1

# 3. <details> blocks.
print("\n== details blocks ==")
for i, l in enumerate(lines):
    s = l.strip()
    if s.startswith("<details"):
        print(f"line {i + 1} <details>: blank before: {i == 0 or lines[i - 1].strip() == ''}")
    if s.startswith("<summary"):
        nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
        print(f"line {i + 1} {s!r}: blank after: {nxt == ''}")
    if s.startswith("</details"):
        prv = lines[i - 1].strip()
        nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
        print(f"line {i + 1} </details>: blank before: {prv == ''}, blank after: {nxt == ''}")

# 4. Markup-risk characters outside code spans.
print("\n== markup-risk characters outside code spans ==")
def strip_code(l):
    return re.sub(r"`[^`]*`", lambda m: "`" + "x" * (len(m.group(0)) - 2) + "`", l)
for i, l in enumerate(lines, 1):
    s = strip_code(l)
    if kind(l) == "html":
        continue
    hits = []
    if "_" in s:
        hits.append("underscore")
    if "~" in s:
        hits.append("tilde")
    if re.search(r"[<>]", s):
        hits.append("angle bracket")
    if re.search(r"(?<![\w/])#\d+", s):
        hits.append("issue link " + ",".join(re.findall(r"(?<![\w/])#\d+", s)))
    if re.search(r"(?<!\*)\*(?!\*)", s):
        hits.append("single asterisk")
    if re.search(r"\b[0-9a-f]{7,40}\b", s):
        hits.append("bare hex (commit autolink) " + ",".join(re.findall(r"\b[0-9a-f]{7,40}\b", s)))
    if re.search(r"https?://", s):
        hits.append("url")
    if re.search(r"@\w", s):
        hits.append("at-mention")
    if ";" in s:
        hits.append("semicolon")
    if "\\" in s:
        hits.append("backslash")
    if hits:
        print(f"line {i}: {hits}: {l[:90]!r}")

# 5. References.
print("\n== references ==")
ref_head = next((i for i, l in enumerate(lines) if l.strip() == "### References"), None)
body = "\n".join(lines[:ref_head]) if ref_head is not None else raw
refs = "\n".join(lines[ref_head:]) if ref_head is not None else ""
defined = re.findall(r"^- \[Ref(\d+)\]", refs, flags=re.M)
used = re.findall(r"\[Ref(\d+)\]", body)
print(f"defined: {defined}")
print(f"used in body: {sorted(set(used), key=int)} (count per ref: {{}})".format({r: used.count(r) for r in sorted(set(used), key=int)}))
print(f"defined, not used: {[r for r in defined if r not in used]}")
print(f"used, not defined: {sorted(set(r for r in used if r not in defined))}")
first_use = []
for m in re.finditer(r"\[Ref(\d+)\]", body):
    if m.group(1) not in first_use:
        first_use.append(m.group(1))
print(f"order of first use: {first_use}")
print("other bracket citations:", re.findall(r"\[(?!Ref\d+\])(?!\[)[^\]\[]{3,}\]", body))
print("placeholders:", re.findall(r"\[\[[A-Z_]+\]\]", raw))
for m in re.finditer(r"\[Ref\d+\]", body):
    after = body[m.end():m.end() + 2]
    before = body[max(0, m.start() - 1):m.start()]
    if not (after.startswith(".") or after.startswith(" [")) or before != " ":
        ln = body[:m.start()].count("\n") + 1
        print(f"   check placement on line {ln}: ...{body[max(0, m.start() - 40):m.end() + 3]!r}")

# 6. Word counts.
print("\n== word counts ==")
def visible_text(md):
    t = md
    t = re.sub(r"</?(details|summary)>", " ", t)
    t = re.sub(r"^\|[-:| ]+\|\s*$", " ", t, flags=re.M)      # separator rows
    t = re.sub(r"^#{1,6} ", "", t, flags=re.M)
    t = re.sub(r"^\s*- ", "", t, flags=re.M)
    t = t.replace("|", " ").replace("**", "").replace("`", "")
    return t
def count(md):
    toks = visible_text(md).split()
    words = [w for w in toks if re.search(r"[A-Za-z0-9]", w)]
    return len(md.split()), len(words)
inside = re.findall(r"<details>.*?</details>", raw, flags=re.S)
outside = re.sub(r"<details>.*?</details>", "", raw, flags=re.S)
w_all = count(raw)
w_out = count(outside)
print(f"whole comment: {w_all[0]} tokens by whitespace (wc -w), {w_all[1]} words without markup tokens")
print(f"visible part (outside <details>): {w_out[0]} tokens by whitespace, {w_out[1]} words without markup tokens")
for blk in inside:
    title = re.search(r"<summary>(.*?)</summary>", blk).group(1)
    c = count(blk)
    print(f"folded block {title!r}: {c[0]} tokens by whitespace, {c[1]} words without markup tokens")
# by section of the visible part
print("\nvisible part by section (words without markup tokens):")
sec = "Short version"
buf = []
def flush():
    if buf:
        print(f"   {sec!r}: {count(chr(10).join(buf))[1]}")
for l in outside.split("\n"):
    m = re.match(r"#{1,6} (.*)", l)
    if m:
        flush()
        sec = m.group(1)
        buf = []
    else:
        buf.append(l)
flush()

# 7. Sentence lengths (prose lines only).
print("\n== sentences with 30 or more words (tables excluded) ==")
for i, l in enumerate(lines, 1):
    if kind(l) in ("table", "html", "blank", "heading"):
        continue
    s = re.sub(r"^\s*- ", "", l)
    s = s.replace("**", "")
    parts = re.split(r"(?<=[.?!])\s+(?=[A-Z\"`\[(]|On |So |No )", s)
    for p in parts:
        n = len([w for w in p.split() if re.search(r"[A-Za-z0-9]", w)])
        if n >= 30:
            print(f"line {i}: {n} words: {p[:110]!r}...")

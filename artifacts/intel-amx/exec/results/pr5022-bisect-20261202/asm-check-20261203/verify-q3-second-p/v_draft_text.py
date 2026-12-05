#!/usr/bin/env python3
"""Verifier: plain text of the downloaded C++ draft sections (html -> text, python -I safe),
then the sentences that hold the search words."""
import html, re, sys
d = sys.argv[1]
want = {
 "temp.explicit": ["two forms of explicit instantiation", "begins with the extern", "explicit-instantiation:",
                   "shall be present in every translation unit", "explicit instantiation definition that names a function template specialization",
                   "is an explicit instantiation definition", "implicitly instantiated"],
 "temp.fct.spec.general": ["own copy of any static variable"],
 "dcl.stc": ["storage-class-specifier static is implied", "thread_local specifier indicates", "thread storage duration"],
 "basic.stc.thread": ["distinct object or reference per thread", "thread storage duration"],
 "stmt.dcl": ["thread storage duration", "static or thread storage duration"],
 "temp.spec.general": ["explicitly instantiated", "shall be defined", "no diagnostic"],
}
for sec, words in want.items():
    raw = open("%s/%s.html" % (d, sec), encoding="utf-8", errors="replace").read()
    raw = re.sub(r"(?s)<(script|style).*?</\1>", " ", raw)
    t = html.unescape(re.sub(r"<[^>]+>", "", raw))
    t = re.sub(r"[­​]", "", t)
    t = re.sub(r"\s+", " ", t)
    title = re.search(r"\[%s\]" % re.escape(sec), t)
    print("=== [%s]  (%d characters of text)  head: %s" % (sec, len(t), t[:110]))
    for w in words:
        hits = [m.start() for m in re.finditer(re.escape(w), t)]
        print("  -- '%s': %d hit(s)" % (w, len(hits)))
        for h in hits[:3]:
            a = max(0, h - 260); b = min(len(t), h + 330)
            print("     ...%s..." % t[a:b])

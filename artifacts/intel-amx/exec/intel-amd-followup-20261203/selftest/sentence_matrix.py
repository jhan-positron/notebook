#!/usr/bin/env python3
"""TEST ONLY: runs the functions of report/part10.py that write the sentences of part 1 (row3, finding4,
scan_strength) over combinations of verdict words, scan candidates and scan states. It checks that no call fails and
that no text holds "None" or an empty phrase, and it prints each distinct text of the heading and of the limit once,
so that a reader can check them. Usage: sentence_matrix.py [full]   (full: print every distinct row and bullet too)"""
import importlib.util
import itertools
import os
import re
import sys

X = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(X, "report"))
spec = importlib.util.spec_from_file_location("part10", os.path.join(X, "report", "part10.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
W = ("same", "open", "differs, side A is higher")
pairs2 = (("same", "same"), ("same", "open"), ("differs, side A is higher", "same"), ("open", "differs, side A is lower"))
cands = ({"T": [], "X": []}, {"T": [7], "X": []}, {"T": [7], "X": [3, 9]})
# (state of cell T, state of cell X, single runs of the second pass at or above the limit for each cell: None = no complete second pass)
states = (("alone", "alone", None, None), ("two", "alone", [], None), ("two", "alone", [9], None), ("two-not", "alone", [], None), ("two-not", "alone", [9, 12], None),
          ("open", "alone", None, None), ("two", "two", [], []), ("two", "two", [], [4]), ("alone", "two-not", None, []), (None, None, None, None))
texts = {"head": {}, "limit": {}, "row3": {}, "bullet": {}, "night": {}}
n = bad = 0
for a, cand, c_state, c, g, f, d, st, pick in itertools.product(pairs2, cands, ("done", "interim"), pairs2, (None,) + pairs2[:3], (None, pairs2[0], pairs2[1]),
                                                              (None, pairs2[0], pairs2[2]), states, (True, False)):
    def words(ws):
        return {} if ws is None else {(cell, q): ws[i] for i, (cell, _) in enumerate(m.CELLS) for q in ("layer", "rate")}
    E = {"state": "done", "a_words": words(a), "b_words": cand, "c_words": words(c), "d_words": words(d), "e_words": words(d), "f_words": words(f),
         "g_words": words(g), "c_state": c_state, "d_state": "done" if d else "none", "e_state": "done" if d else "none",
         "f_state": "done" if f else "none", "g_state": "done" if g else "none", "pick_ok": {"T": pick, "X": True},
         "scan_state": {"T": st[0], "X": st[1]}, "b2_words": {"T": st[2], "X": st[3]}}
    n += 1
    try:
        r3 = m.row3(E, True, True)
        f4 = m.finding4(E)
    except Exception as e:
        bad += 1
        print("FAILED for", a, cand, c_state, c, g, f, d, st, pick, ":", repr(e))
        continue
    for key, text in (("row3", r3), ("head", f4["head"]), ("limit", f4["limit"]), ("bullet", f4["bullet"]), ("night", f4["night"])):
        if not text or "None" in text or "  " in text or re.search(r"\(\s*\)|: \.|\.\.", text):
            bad += 1
            print("SUSPECT %s for" % key, a, cand, c_state, c, g, f, d, st, pick, ":", text[:300])
        texts[key].setdefault(text, 0)
        texts[key][text] += 1
print("combinations: %d, failed or suspect: %d" % (n, bad))
for key in ("head", "limit") + (("row3", "bullet", "night") if "full" in sys.argv[1:] else ()):
    print("=== %s: %d distinct texts" % (key, len(texts[key])))
    for t, k in sorted(texts[key].items(), key=lambda x: -x[1]):
        print("  [%d] %s" % (k, t))
print("distinct texts: " + ", ".join("%s %d" % (k, len(v)) for k, v in texts.items()))

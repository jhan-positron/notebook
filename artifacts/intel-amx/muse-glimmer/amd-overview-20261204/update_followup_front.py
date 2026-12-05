#!/usr/bin/env python3
"""amd-overview-20261204: bring the entry of the follow-up work (id intel-amd-followup) in data/fronts.json up to date.

The fact file data/fronts.json was read on 2026-12-04 between 21:40 and 23:10 UTC. At that time two queues of the
follow-up work on the Intel machine (aq2 and aq3) had no result. That work ended on 2026-12-05 02:56 UTC. This
script adds its final results. Every number is copied from the note of the session that did the work:
memory/tron-amx-code-work-arrays.md, lines 48 to 55 (read 2026-12-05 03:56 UTC). No number is computed here.
The script does not judge the results: it adds no item to the list of established facts.

Words: front = one line of work in the fact file. AMX = the matrix instruction set of the Intel CPU. Switch build
YB = a test build of tron (the inference program under test) with switches that move the five work arrays of the
AMX code (Q, T, S, P, O). Placement = one setting of the five switches. Setting N = the placement of the nightly
build. Setting N2 = the same layout at a second stack position. Layer time = the mean time of one attention layer
from tron's timers. Size that counts = 1.17 % of the layer time, the limit of that work.

Usage: update_followup_front.py [--check]      (--check prints the new items and writes nothing)
The script is safe to run twice: it finds its own items by their source text and by the mark of its note.
Test only: the environment variable FRONTS_FILE names another fact file.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FRONTS = os.environ.get("FRONTS_FILE", os.path.join(HERE, "data", "fronts.json"))
NOTE = "memory/tron-amx-code-work-arrays.md"
DAY = "2026-12-05"
MARK = "[final results of the follow-up work, 2026-12-05] "


def result(claim, numbers, verdict_word, line):
    return {"claim": claim, "numbers": numbers, "kind": "measured", "verdict_word": verdict_word, "source": "%s:%d" % (NOTE, line), "date": DAY}


NEW_RESULTS = [
    result("On the Intel CPU no tested place of the five work arrays of the AMX code changes the layer time by the size that counts (1.17 %).",
           "Switch build YB, AMX on, Muse Glimmer 30B, prompt 2048, queues aq to aq7, complete 2026-12-05 02:56 UTC. Scan of 40 placements in single runs "
           "against 8 base runs: -0.56 to +1.02 % with 4 users (two passes), -0.30 to +0.54 % with 16 users. Pair comparisons with a rule: no 'differs' in any of them.",
           "no 'differs'", 49),
    result("The placement with the highest mean of the two scan passes is not confirmed by new pairs.",
           "Placement 14: +0.83 % as the mean of the two scan passes, and +0.12 % (-0.11 to +0.36 %) in 12 new pairs.", "not confirmed", 50),
    result("The layout of the nightly build shows no difference between two stack positions on the Intel CPU.",
           "Setting N (Q 3968, T 3008, S 512, P 1792, O 512) against setting N2 (T 704, S 2304, O 2304): -0.47 % in 6 pairs (undecided), -0.07 % in 12 new pairs "
           "(no difference), +0.18 % in 20 more pairs (no rule). All 38 pairs: -0.003 %.", "no difference", 51),
    result("The decode rate of that test is undecided in 6 of its 14 pair comparisons.", "Limit 0.85 %.", "undecided", 52),
    result("With 4 users some engine starts on the Intel machine have a layer time about 1.1 % higher, and the cause is not known.",
           "17 of 176 stored runs lie more than 0.7 % above the median with 4 users, and 0 of 104 with 16 users. The slow starts stood at setting N2 in two queues "
           "(7 of 18 against 0 of 18) and at setting N in the next queue (the 7 highest of 40 starts). Two counts by a rule written first said 'not shown'. "
           "Chance or a property of a queue: not told apart.", "not shown", 53),
]
NEW_OPEN = [
    "Not covered by the scan of the AMX work arrays: the packed query array Q at its own place for each worker (the switch gives all workers one place), "
    "the places outside the 40 of 64 that the scan saw for each array, and a second Intel machine.",
    "The cause of the slow starts with 4 users on the Intel machine is not known.",
]
STALE_OPEN = "The results of the queues aq2"
STALE_WHO = " Two queues of this work (aq2 and aq3) were still running or waiting at the read time of this file."
NEW_WHO = " Its last queue (aq7) ended on 2026-12-05 02:56 UTC, and it released the machine slot of delphi-3b35 at 03:02 UTC."
STALE_QUESTION = "The second scan of the AMX work arrays on the Intel CPU (queues aq2 and aq3) had no result at the read time."
NEW_QUESTION = {"text": "Why do some engine starts with 4 users on the Intel machine have a layer time about 1.1 % higher? The count by a rule said 'not shown' twice, "
                        "and chance is not told apart from a property of a queue.", "source": "%s:53" % NOTE}
STALE_MISSING = "Results of the queues aq2 and aq3 on delphi-3b35."
STALE_QUEUES = "(queues aq, aq2p, aq2, aq3)"
NEW_QUEUES = "(queues aq, aq2p, aq2, aq3, aq4, aq5, aq7)"
PAGE_NOTE = "version of 2026-12-05 03:09 UTC (sections 5.3 to 5.21 hold the second test of the AMX work arrays)"


def main():
    check = "--check" in sys.argv[1:]
    d = json.load(open(FRONTS))
    f = [x for x in d["fronts"] if x["id"] == "intel-amd-followup"][0]
    if check:
        for r in NEW_RESULTS:
            print("-", r["claim"], "|", r["numbers"], "|", r["verdict_word"], "|", r["source"])
        for o in NEW_OPEN:
            print("- open:", o)
        return
    mine = {r["source"] for r in NEW_RESULTS}
    kept = [r for r in f["results"] if not (r["source"] in mine and r.get("date") == DAY)]
    # The closing item of the entry (answered in part) stays the last one.
    tail = [r for r in kept if r["claim"].startswith("The follow-up answers the question")]
    f["results"] = [r for r in kept if r not in tail] + NEW_RESULTS + tail
    f["open"] = [o for o in f["open"] if not o.startswith(STALE_OPEN) and o not in NEW_OPEN] + NEW_OPEN
    if STALE_WHO in f["who"]:
        f["who"] = f["who"].replace(STALE_WHO, NEW_WHO)
    if STALE_QUEUES in f["method"]:
        f["method"] = f["method"].replace(STALE_QUEUES, NEW_QUEUES)
    f["last_day"] = DAY
    if DAY not in f["active_days"]:
        f["active_days"].append(DAY)
    for p in f["pages"]:
        if p["url"].endswith("6q4xAbGcUsUyRE2hR5deDS"):
            p["note"] = PAGE_NOTE
    if NOTE not in f["records"]:
        f["records"].append(NOTE)
    d["open_questions"] = [q for q in d["open_questions"] if q["text"] not in (STALE_QUESTION, NEW_QUESTION["text"])] + [NEW_QUESTION]
    d["not_found"] = [n for n in d["not_found"] if not n.startswith(STALE_MISSING)]
    d["notes"] = [n for n in d["notes"] if not n.startswith(MARK)] + [
        MARK + "The entry of the follow-up work (id intel-amd-followup) got the final results of its test of the AMX work arrays on the Intel CPU. "
               "That test ended on 2026-12-05 02:56 UTC, after the read time of this file. The items are copied from the note memory/tron-amx-code-work-arrays.md "
               "(lines 48 to 55), which the session of that work wrote. Its record is the section 'Part 3' of exec/intel-amd-followup-20261203/intel-queue.md. "
               "The other entries keep their read time."]
    json.dump(d, open(FRONTS, "w"), indent=1, ensure_ascii=False)
    print("fronts.json: %d result items in the entry intel-amd-followup, %d in all; %d open questions; %d missing things"
          % (len(f["results"]), sum(len(x["results"]) for x in d["fronts"]), len(d["open_questions"]), len(d["not_found"])))


if __name__ == "__main__":
    main()

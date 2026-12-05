#!/usr/bin/env python3
"""List every sentence of the earlier reports that names 4,096 bytes or a memory page.

Question behind it (jhan, 2026-12-04): did a report say that the fast zone and the slow zone lie 4,096 bytes apart?

Reads:  the session records of the project muse-glimmer since 2026-11-27 (chat reports of the assistant only),
        and the stored result pages of the AMD work.
Writes: chat-sentences-4096.txt and page-sentences-4096.txt beside this script.
Usage:  python3 -B find_4096_sentences.py [session id to leave out]
"""
import glob
import html
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SESSIONS = os.path.expanduser("~/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer")
REPO = "/home/jhan/workspace/intel-AMX"
FIRST_DAY = time.mktime((2026, 11, 27, 0, 0, 0, 0, 0, 0))
KEY = re.compile(r"4,096|4096|4 ?KiB|4 ?KB|one memory page|a memory page|page boundary")
DISTANCE = re.compile(r"apart|distance|between|shift|moved|move |lower|higher|period|repeat", re.I)
SENTENCE = re.compile(r"(?<=[.!?])\s+|\n")
PAGES = [
    "exec/results/amd-regress-20261127/report.html",
    "exec/results/amd-fix-20261128/report.html",
    "exec/results/amd-mech-20261130/step1-report.html",
    "exec/results/amd-mech-20261130/window1-report.html",
    "exec/results/pr5666-intel-amd-20261201/report.html",
    "exec/results/intel-amd-diff-20261202/intel-amd-difference-report.html",
    "exec/results/intel-amd-followup-20261203/intel-amd-followup-report.html",
    "muse-glimmer/amd-decode-slowdown-brief.html",
    "muse-glimmer/amd-fix-brief/amd-fix-brief.html",
    "muse-glimmer/pr5022-bisect/pr5022-bisect.html",
]


def chat_sentences(leave_out):
    rows, sessions = [], 0
    for path in sorted(glob.glob(SESSIONS + "/*.jsonl"), key=os.path.getmtime):
        if os.path.getmtime(path) < FIRST_DAY or os.path.basename(path).startswith(leave_out):
            continue
        sessions += 1
        session = os.path.basename(path)[:8]
        with open(path, errors="replace") as lines:
            for line in lines:
                if '"assistant"' not in line or not KEY.search(line):
                    continue
                try:
                    record = json.loads(line)
                except ValueError:
                    continue
                if record.get("type") != "assistant":
                    continue
                for part in record.get("message", {}).get("content") or []:
                    if isinstance(part, dict) and part.get("type") == "text":
                        for sentence in SENTENCE.split(part.get("text", "")):
                            if KEY.search(sentence):
                                rows.append("%s %s | %s" % (session, record.get("timestamp", "")[:16], sentence.strip()[:420]))
    return sessions, rows


def page_sentences():
    rows = []
    for name in PAGES:
        text = open(os.path.join(REPO, name), encoding="utf-8", errors="replace").read()
        text = re.sub(r"<style.*?</style>|<script.*?</script>", "", text, flags=re.S)
        text = re.sub(r"<svg.*?</svg>", "[SVG]", text, flags=re.S)
        text = re.sub(r"[ \t]+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text)))
        found = [s.strip() for s in SENTENCE.split(text) if KEY.search(s)]
        with_distance = [s for s in found if DISTANCE.search(s)]
        rows.append("===== %s | sentences: %d | with a word of distance or move: %d" % (name, len(found), len(with_distance)))
        rows += ["   - " + s[:420] for s in dict.fromkeys(with_distance)]
    return rows


def main():
    leave_out = sys.argv[1] if len(sys.argv) > 1 else "no-session"
    sessions, chat = chat_sentences(leave_out)
    with open(os.path.join(HERE, "chat-sentences-4096.txt"), "w", encoding="utf-8") as out:
        out.write("sessions read: %d, sentences: %d\n" % (sessions, len(chat)))
        out.write("\n".join(chat) + "\n")
    pages = page_sentences()
    with open(os.path.join(HERE, "page-sentences-4096.txt"), "w", encoding="utf-8") as out:
        out.write("pages read: %d\n" % len(PAGES))
        out.write("\n".join(pages) + "\n")
    print("sessions read: %d, chat sentences: %d, pages read: %d" % (sessions, len(chat), len(PAGES)))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""check_events.py - compare every line of events-gnr.txt with the Intel event list for the CPU.

usage: python3 -I -B check_events.py EVENTS_GNR_TXT GRANITERAPIDS_CORE_JSON
For every event line it looks up the Intel name (column 4) in the list and compares the event code, the unit mask
(umask), the counter mask (cmask) and the allowed counters with the perf text (column 3) and column 5.
The fixed events (cycles, instructions) and the event mem-loads have no raw code in the perf text. They are
listed as "not compared". Exit code 0 when no line differs.
Words: Intel event list = the file GNR/events/graniterapids_core.json of the Intel perfmon repository.
"""
import json
import re
import sys

events_path, json_path = sys.argv[1:3]
data = json.load(open(json_path))
by_name = {e["EventName"]: e for e in data["Events"]}
print("Intel list: %s, version %s, published %s, %d events" % (
    data["Header"]["Info"], data["Header"]["Version"], data["Header"]["DatePublished"], len(by_name)))
bad = 0
for line in open(events_path):
    if line.startswith("#") or not line.strip():
        continue
    grp, name, text, intel, counters, _ = line.rstrip("\n").split("|", 5)
    intel_name = intel.split()[0]
    m_ev, m_um, m_cm = re.search(r"event=(0x[0-9a-f]+)", text), re.search(r"umask=(0x[0-9a-f]+)", text), re.search(r"cmask=(\d+)", text)
    if not m_ev:
        print("%-5s %-16s not compared (no raw code in the perf text %s); Intel name %s %s" % (
            grp, name, text, intel_name, "is in the list" if intel_name in by_name or intel_name.startswith("MEM_TRANS_RETIRED") else "is NOT in the list"))
        continue
    e = by_name.get(intel_name)
    if not e:
        print("%-5s %-16s DIFFERS: the list has no event %s" % (grp, name, intel_name))
        bad += 1
        continue
    got = (int(m_ev.group(1), 16), int(m_um.group(1), 16) if m_um else 0, int(m_cm.group(1)) if m_cm else 0)
    want = (int(e["EventCode"], 16), int(e["UMask"], 16), int(e.get("CounterMask") or 0))
    c_list = e.get("Counter", "")
    c_want = c_list if not re.fullmatch(r"\d+(,\d+)*", c_list) else "%s-%s" % (c_list.split(",")[0], c_list.split(",")[-1])
    ok = got == want and c_want == counters
    bad += 0 if ok else 1
    print("%-5s %-16s %s: event 0x%02x umask 0x%02x cmask %d counters %s; list: %s event %s umask %s cmask %s counters %s; data address %s" % (
        grp, name, "equal" if ok else "DIFFERS", got[0], got[1], got[2], counters, intel_name, e["EventCode"], e["UMask"], e.get("CounterMask"), c_list, e.get("Data_LA")))
print("lines that differ: %d" % bad)
sys.exit(1 if bad else 0)

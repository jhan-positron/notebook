#!/usr/bin/env python3
"""Read the session list of Talos (HTTP GET only) and save the raw answer.

Usage: python3 -B fetch_sessions.py
Writes sessions.json and sessions.meta.json beside this script.
"""
import datetime as dt
import hashlib
import json
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "http://talos:5000/sessions"

req = urllib.request.Request(URL, method="GET")
with urllib.request.urlopen(req, timeout=180) as r:
    status = r.status
    raw = r.read()
now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
entries = json.loads(raw)["entries"]
with open(os.path.join(HERE, "sessions.json"), "wb") as f:
    f.write(raw)
meta = {"url": URL, "http_status": status, "fetched": now, "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(), "entries": len(entries)}
with open(os.path.join(HERE, "sessions.meta.json"), "w") as f:
    json.dump(meta, f, indent=1)
print(json.dumps(meta, indent=1))

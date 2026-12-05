#!/usr/bin/env python3
# Stop hook: append the final answer of each turn to one file per session.
import json, os, sys, time

d = json.load(sys.stdin)
text = d.get("last_assistant_message") or ""
if not text.strip():
    sys.exit(0)

out = os.path.expanduser("~/workspace/ai-runs/claude-answers")
os.makedirs(out, exist_ok=True)
path = os.path.join(out, f"{os.path.basename(d['cwd'])}-{d['session_id'][:8]}.md")
with open(path, "a") as f:
    f.write(f"\n\n---\n## {time.strftime('%Y-%m-%d %H:%M:%S %Z')}\n\n{text}\n")

print(json.dumps({"systemMessage": f"answer saved: {path}"}))

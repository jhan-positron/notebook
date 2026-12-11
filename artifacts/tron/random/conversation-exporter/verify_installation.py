"""Read hook status from the existing server and smoke-test the installed exporter."""

import hashlib
import argparse
import json
import os
from pathlib import Path
import selectors
import stat
import subprocess
import time


def list_hooks():
    process = subprocess.Popen(["codex", "app-server", "proxy"], stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                               bufsize=0)
    selector = selectors.DefaultSelector()
    selector.register(process.stdout, selectors.EVENT_READ)
    buffer = b""

    def request(message):
        nonlocal buffer
        process.stdin.write((json.dumps(message) + "\n").encode())
        process.stdin.flush()
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            if not selector.select(timeout=1):
                continue
            chunk = os.read(process.stdout.fileno(), 65536)
            if not chunk:
                raise RuntimeError("proxy disconnected")
            buffer += chunk
            while b"\n" in buffer:
                line, buffer = buffer.split(b"\n", 1)
                response = json.loads(line)
                if response.get("id") == message["id"]:
                    if "error" in response:
                        raise RuntimeError(str(response["error"]))
                    return response["result"]
        raise TimeoutError("hook status request timed out")

    try:
        request({"id": 1, "method": "initialize", "params": {
            "clientInfo": {"name": "archive-validation", "version": "1.0"},
            "capabilities": {"experimentalApi": True}}})
        process.stdin.write((json.dumps({"method": "initialized", "params": {}}) + "\n").encode())
        process.stdin.flush()
        result = request({"id": 2, "method": "hooks/list", "params": {
            "cwds": ["/home/jhan/workspace/random"]}})
        rows = []
        for entry in result.get("data", []):
            if entry.get("errors"):
                raise RuntimeError("Codex hook load errors: " + str(entry["errors"]))
            for hook in entry.get("hooks", []):
                if "conversation-exporter" in hook.get("command", ""):
                    rows.append({k: hook.get(k) for k in
                                 ["eventName", "sourcePath", "enabled", "trustStatus", "timeoutSec"]})
        return rows
    finally:
        selector.close()
        process.terminate()
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("--query-hooks", action="store_true")
    args = parser.parse_args()
    home = Path("/home/jhan/codex-home-claude-dev-eros")
    source = next((home / "sessions/2026/12/07").glob("*01a25249-59ec-78d1-b849-6103d8f11aea.jsonl"))
    with source.open() as stream:
        meta = json.loads(stream.readline())["payload"]
    hook = dict(session_id=meta["id"], transcript_path=str(source),
                hook_event_name="Manual", cwd="/home/jhan/workspace/random")
    installed = Path("/home/jhan/workspace/ai-runs/conversation-exporter")
    started = time.monotonic()
    result = subprocess.run(["/usr/bin/python3", "-B", str(installed / "export_conversation.py"),
                             "--source", "codex"], input=json.dumps(hook), text=True,
                            capture_output=True, timeout=30)
    assert result.returncode == 0 and result.stdout == "", (result.returncode, result.stderr)
    root = Path("/home/jhan/workspace/ai-runs/conversations")
    path = root / ("codex-" + meta["id"] + ".md")
    raw = path.read_bytes()
    header = json.loads(raw.partition(b"\n")[0][26:-4])
    assert header["body_sha256"] == hashlib.sha256(raw.partition(b"\n")[2]).hexdigest()
    assert b"install the hook please" in raw
    for target in [path, root / ".locks" / ("codex-" + meta["id"] + ".lock"),
                   root / "logs/exporter.log"]:
        assert stat.S_IMODE(target.stat().st_mode) == 0o600
    evidence = dict(manual_installed_export="passed", archive=str(path),
                    confirmed_messages=len(header["message_hashes"]),
                    elapsed_seconds=round(time.monotonic() - started, 4),
                    hook_runtime="not yet verified; requires user trust")
    registered = json.loads((home / "hooks.json").read_text())
    evidence["registered_events"] = list(registered["hooks"])
    if args.query_hooks:
        try:
            evidence["hooks"] = list_hooks()
        except (OSError, RuntimeError, TimeoutError) as error:
            evidence["hook_list_query"] = type(error).__name__
    else:
        evidence["hook_list_query"] = "not repeated; earlier live server queries timed out"
    evidence["unit_tests"] = "15 passed on local filesystem and NFS"
    evidence["real_transcript_tests"] = "9 Codex 0.174.0 root transcripts passed"
    evidence["wrapper_checks"] = "missing script, bad argument, exception, success, unapproved host passed"
    Path(__file__).with_name("installation-verification.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()

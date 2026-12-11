#!/usr/bin/env python3
"""Report missing/stale exports or preserve an old archive before a baseline reset."""

import argparse
import json
import os
from pathlib import Path
import shlex
import sys

from archive import export, load_header, private_read, session_key
from readers.codex import is_child


def check(config):
    root = Path(config["archive_dir"])
    problems = []
    checked = set()
    for folder in config["transcript_roots"]:
        folder = Path(folder)
        if not folder.is_dir():
            problems.append((str(folder), "source directory unavailable"))
            continue
        for source in folder.rglob("*.jsonl"):
            if source.stat().st_mtime < config["installed_at_epoch"]:
                continue
            try:
                with source.open() as stream:
                    meta = json.loads(stream.readline())["payload"]
                if is_child(meta):
                    continue
                key = session_key(meta["id"])
                checked.add(key)
                path = root / (key + ".md")
                if not path.exists():
                    problems.append((key, "archive missing; check /hooks trust"))
                    continue
                header, _ = load_header(path)
                info = source.stat()
                saved = header["source"]
                if info.st_size != saved["observed_bytes"] or info.st_mtime_ns != saved["mtime_ns"]:
                    problems.append((key, "transcript newer or changed; archive may be stale"))
                if header["supplements"]:
                    problems.append((key, "event text awaiting transcript correspondence"))
            except Exception as error:
                problems.append((source.name, "cannot validate: " + type(error).__name__))
    health_dir = root / ".health"
    if health_dir.exists():
        for path in health_dir.glob("codex-*.json"):
            try:
                row = json.loads(private_read(path))
                if row["status"] not in {"ok", "pending"}:
                    problems.append((row["session"], row["status"] + "; last attempt " + row["time"]))
            except Exception as error:
                problems.append((path.name, "cannot read status: " + type(error).__name__))
    if not root.is_dir():
        problems.append((str(root), "archive directory unavailable"))
    for key, problem in problems:
        print(f"{key}: {problem}")
        if key.startswith("codex-") and (root / (key + ".md")).exists():
            repair = [sys.executable, str(Path(__file__).resolve()), "--repair-session",
                      key[6:], "--source", "codex", "--preserve-current"]
            print("  If history needs a new baseline, preserve it with: " + shlex.join(repair))
    if not problems:
        if checked:
            print(f"Archive status: {len(checked)} recent root session(s) checked; no stale exports found.")
        else:
            print("Archive status: no recent root sessions found; automatic hook execution is not yet verified.")
    return 1 if problems else 0


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("installation.json"))
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--status", action="store_true")
    group.add_argument("--repair-session")
    parser.add_argument("--source", choices=["codex"], default="codex")
    parser.add_argument("--preserve-current", action="store_true")
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    if args.status:
        return check(config)
    if not args.preserve_current:
        parser.error("repair requires --preserve-current")
    path = Path(config["archive_dir"]) / (session_key(args.repair_session) + ".md")
    header, _ = load_header(path)
    hook = dict(hook_event_name="Manual", session_id=args.repair_session,
                transcript_path=header["source"]["path"], cwd=header["cwd"])
    export(hook, config, repair=True)
    print("Preserved the previous version and refreshed " + str(path))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print("Archive check failed: " + type(error).__name__, file=sys.stderr)
        sys.exit(1)

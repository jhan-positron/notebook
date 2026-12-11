#!/usr/bin/env python3
"""Optional Codex launcher. Direct `codex` use remains supported."""

import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--client", choices=["codex"], required=True)
    parser.add_argument("args", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    config = json.loads(Path(__file__).with_name("installation.json").read_text())
    arguments = args.args[1:] if args.args[:1] == ["--"] else args.args
    env = dict(os.environ, CODEX_HOME=config["codex_home"])
    child = subprocess.Popen([config["codex_executable"], *arguments], env=env)
    # The child shares the terminal's process group and receives terminal signals.
    previous = signal.signal(signal.SIGINT, signal.SIG_IGN)
    try:
        result = child.wait()
    finally:
        signal.signal(signal.SIGINT, previous)
    try:
        check = subprocess.run([sys.executable, str(Path(__file__).with_name("check_archive.py")),
                                "--status"], timeout=5)
        if check.returncode:
            print("Conversation archive needs attention; see status above.", file=sys.stderr)
    except (OSError, subprocess.TimeoutExpired):
        print("Conversation archive status could not be checked.", file=sys.stderr)
    return result if result >= 0 else 128 - result


if __name__ == "__main__":
    sys.exit(main())

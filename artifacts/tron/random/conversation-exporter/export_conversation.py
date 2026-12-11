#!/usr/bin/env python3
"""Hook entry point. The registered shell handles errors before Python starts."""

import argparse
import json
import os
from pathlib import Path
import socket
import sys

from archive import export


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", choices=["codex"], required=True)
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("installation.json"))
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    if socket.gethostname().split(".")[0] not in config["approved_hosts"]:
        return 0
    try:
        hook = json.load(sys.stdin)
        if not isinstance(hook, dict):
            raise ValueError("hook_not_object")
        export(hook, config)
    except Exception as error:
        print("Conversation archive failed (" + type(error).__name__ +
              "); run check_archive.py --status.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

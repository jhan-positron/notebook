#!/usr/bin/env python3
"""Save a conversation and return its path as a visible Codex hook message."""

import argparse
import json
import os
from pathlib import Path
import socket
import sys

from archive import ArchiveError, export
from readers.codex import Unsupported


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
        path = export(hook, config)
    except Exception as error:
        # Only our fixed error codes are displayed, never transcript excerpts.
        code = str(error) if isinstance(error, (ArchiveError, Unsupported)) else type(error).__name__
        print(json.dumps({"systemMessage": "Conversation archive failed (" + code +
                          "); run check_archive.py --status."}))
        return 0
    print(json.dumps({"systemMessage": "Conversation saved: " + str(path)} if path else {}))
    return 0


if __name__ == "__main__":
    sys.exit(main())

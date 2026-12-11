#!/usr/bin/env python3
"""Install only this host's Codex Stop hook, without changing its trust or sandbox."""

import json
import os
from pathlib import Path
import shlex
import shutil
import socket
import time

from archive import atomic_write, check_file, encoded, private_dir, private_read, utc

HOME = Path("/home/jhan/codex-home-claude-dev-eros")
DESTINATION = Path("/home/jhan/workspace/ai-runs/conversation-exporter")
ARCHIVES = Path("/home/jhan/workspace/ai-runs/conversations")


def registration():
    script = DESTINATION / "export_conversation.py"
    shell = ("umask 077; case \"$(/usr/bin/hostname -s)\" in claude-dev-eros) ;; *) exit 0 ;; esac; "
             f"/usr/bin/python3 -B {shlex.quote(str(script))} --source codex >/dev/null; "
             "rc=$?; if [ \"$rc\" -ne 0 ]; then "
             "printf 'Conversation archive failed; run check_archive.py --status.\\n' >&2; fi; exit 0")
    return {"type": "command", "command": "/bin/sh -c " + shlex.quote(shell),
            "timeout": 10, "async": False}


def main():
    os.umask(0o077)
    if socket.gethostname().split(".")[0] != "claude-dev-eros":
        raise RuntimeError("wrong_host")
    if Path(os.environ.get("CODEX_HOME", "")) != HOME:
        raise RuntimeError("unexpected_codex_home")
    if DESTINATION.exists():
        raise RuntimeError("exporter_destination_already_exists; inspect before upgrading")
    hook_path = HOME / "hooks.json"
    if hook_path.is_symlink():
        raise RuntimeError("hooks_file_is_symlink")
    original = hook_path.read_bytes() if hook_path.exists() else None
    hooks = json.loads(original) if original else {}
    if not isinstance(hooks, dict) or not isinstance(hooks.get("hooks", {}), dict):
        raise RuntimeError("unexpected_hook_configuration")
    for groups in hooks.get("hooks", {}).values():
        for group in groups:
            for handler in group.get("hooks", []):
                if str(DESTINATION) in handler.get("command", ""):
                    raise RuntimeError("exporter_already_registered")
    private_dir(DESTINATION)
    private_dir(ARCHIVES)
    for folder in (".locks", ".health", "logs", "revisions"):
        private_dir(ARCHIVES / folder)
    source = Path(__file__).resolve().parent
    names = ["archive.py", "export_conversation.py", "check_archive.py", "run_client.py",
             "README.md", "readers/__init__.py", "readers/codex.py"]
    private_dir(DESTINATION / "readers")
    for name in names:
        atomic_write(DESTINATION / name, (source / name).read_bytes())
    manifest = dict(approved_hosts=["claude-dev-eros"], codex_home=str(HOME),
                    codex_executable=str(HOME / "bin/codex"),
                    transcript_roots=[str(HOME / "sessions")], archive_dir=str(ARCHIVES),
                    installed_at=utc(), installed_at_epoch=time.time(), client_version="0.174.0",
                    events=["Stop"], activation="requires_user_hook_trust_and_runtime_validation",
                    hook_file=str(hook_path), previous_hook_file_present=original is not None)
    atomic_write(DESTINATION / "installation.json", encoded(manifest) + b"\n")
    if original is not None:
        atomic_write(DESTINATION / "hooks.before-install.json", original)
    hooks.setdefault("hooks", {}).setdefault("Stop", []).append({"hooks": [registration()]})
    # Detect edits between inspection and installation rather than losing them.
    observed = hook_path.read_bytes() if hook_path.exists() else None
    if observed != original:
        raise RuntimeError("hook_configuration_changed_during_installation")
    # Existing user config may be 0644. Preserve its previous mode, but make a new
    # hooks file private. The archive module deliberately rejects public data files.
    mode = hook_path.stat().st_mode & 0o777 if original is not None else 0o600
    temp = HOME / (".conversation-hooks-" + str(os.getpid()) + ".json")
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(json.dumps(hooks, indent=2).encode() + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temp, mode)
        os.replace(temp, hook_path)
    finally:
        if temp.exists():
            temp.unlink()
    print("Installed exporter:", DESTINATION)
    print("Archive directory:", ARCHIVES)
    print("Registered Stop hook:", hook_path)
    print("Activation pending: user trust through /hooks and actual runtime verification.")


if __name__ == "__main__":
    main()

"""Private, atomic conversation archives. No network access or client calls."""

import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import stat
import tempfile
import time
from datetime import datetime, timezone

from readers.codex import ChildSession, Unsupported, read as read_codex

FORMAT = 2
READER_VERSION = "codex-transcript-v2"
LIMITS = {"Stop": 9.5, "UserPromptSubmit": 1.5, "PreCompact": 9.5,
          "SessionEnd": 2.5, "Interrupt": 2.5, "Manual": 30.0}


class ArchiveError(ValueError):
    pass


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def session_key(session_id):
    if not isinstance(session_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", session_id):
        raise ArchiveError("invalid_session_id")
    return "codex-" + session_id


def private_dir(path):
    path = Path(path)
    if path.is_symlink():
        raise ArchiveError("symlink_directory")
    path.mkdir(mode=0o700, exist_ok=True)
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ArchiveError("unsafe_directory_permissions")
    return path


def check_file(path):
    if not path.exists() and not path.is_symlink():
        return
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ArchiveError("unsafe_file_permissions")


def private_read(path):
    check_file(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        return stream.read()


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def atomic_write(path, data):
    check_file(path)
    fd, name = tempfile.mkstemp(prefix=".archive-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
        sync_directory(path.parent)
    finally:
        if os.path.exists(name):
            os.unlink(name)


@contextlib.contextmanager
def session_lock(root, key):
    folder = private_dir(root / ".locks")
    path = folder / (key + ".lock")
    check_file(path)
    fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    end = time.monotonic() + 0.10
    try:
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= end:
                    raise ArchiveError("lock_busy")
                time.sleep(0.01)
        yield
    finally:
        os.close(fd)


def load_header(path):
    raw = private_read(path)
    first, _, rest = raw.partition(b"\n")
    if not first.startswith(b"<!-- conversation-archive ") or not first.endswith(b" -->"):
        raise ArchiveError("invalid_archive_header")
    header = json.loads(first[26:-4])
    if header.get("format") not in (1, FORMAT) or header.get("body_sha256") != digest(rest):
        raise ArchiveError("archive_modified")
    return header, raw


def snapshot(path, roots, deadline):
    if not isinstance(path, str) or not path:
        raise ArchiveError("missing_transcript_path")
    source = Path(path).expanduser()
    if not source.is_absolute() or source.resolve() != source:
        raise ArchiveError("unsafe_transcript_path")
    if not any(source.is_relative_to(Path(root).resolve()) for root in roots):
        raise ArchiveError("transcript_outside_approved_roots")
    fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise ArchiveError("transcript_not_regular")
        if info.st_size > 256 * 1024 * 1024:
            raise ArchiveError("transcript_exceeds_256_MiB")
        raw = stream.read(info.st_size)
    # A partial trailing line cannot be a committed source prefix.
    complete = raw[:raw.rfind(b"\n") + 1]
    records, position = [], 0
    for line in complete.splitlines(keepends=True):
        if time.monotonic() >= deadline:
            raise ArchiveError("deadline_exhausted")
        try:
            record = json.loads(line)
        except (ValueError, UnicodeError) as error:
            raise ArchiveError("malformed_transcript_record") from error
        if not isinstance(record, dict):
            raise ArchiveError("invalid_transcript_record")
        records.append((position, record))
        position += len(line)
    metadata = dict(path=str(source), device=info.st_dev, inode=info.st_ino,
                    bytes=len(complete), sha256=digest(complete),
                    observed_bytes=info.st_size, mtime_ns=info.st_mtime_ns)
    return records, complete, metadata


def message_hash(message):
    return digest(encoded({k: message[k] for k in
                           ("identity", "speaker", "kind", "text", "attachments", "turn_id")}))


def matches(supplement, messages):
    if not supplement.get("turn_id"):
        return False
    candidates = [m for m in messages if m["turn_id"] == supplement["turn_id"]
                  and m["speaker"] == supplement["speaker"]
                  and m["kind"] == supplement["kind"]]
    return len(candidates) == 1 and candidates[0]["text"] == supplement["text"]


def supplements_for(hook, messages, old, source):
    pending = []
    for supplement in old.get("supplements", []):
        if not matches(supplement, messages):
            pending.append(supplement)
    name = hook.get("hook_event_name")
    field = {"Stop": "last_assistant_message", "UserPromptSubmit": "prompt"}.get(name)
    if field and isinstance(hook.get(field), str) and hook[field]:
        supplement = dict(event=name, turn_id=hook.get("turn_id"), text=hook[field],
                          speaker="assistant" if name == "Stop" else "user",
                          kind="final answer" if name == "Stop" else "prompt",
                          source_bytes=source["bytes"])
        if not matches(supplement, messages):
            same = [s for s in pending if (s["event"], s["turn_id"]) == (name, hook.get("turn_id"))]
            if same and same[0]["text"] != supplement["text"]:
                raise ArchiveError("conflicting_event_supplement")
            if not same:
                pending.append(supplement)
    # Retain an unresolved event for repeated delivery. A newer turn needs repair.
    if old.get("supplements"):
        for supplement in pending:
            if supplement in old["supplements"]:
                newer = any(m["source_position"] >= supplement["source_bytes"] and
                            m["turn_id"] != supplement["turn_id"] for m in messages)
                if newer or hook.get("turn_id") not in (None, supplement["turn_id"]):
                    raise ArchiveError("unresolved_event_supplement")
    return pending


def render(header, messages):
    lines = ["# Codex conversation", "", f"Session: `{header['session_id']}`",
             f"Working directory: {json.dumps(header['cwd'], ensure_ascii=False)}",
             f"Source: {json.dumps(header['source']['path'])}",
             f"Client: {header['client_version']} | Reader: {READER_VERSION}",
             f"Exported: {header['exported_at']} | Confirmed messages: {len(messages)}", ""]
    if header.get("revisions"):
        lines += ["Previous versions (preserved before a manual baseline reset):", ""]
        lines += [f"- [{name}](revisions/{name})" for name in header["revisions"]]
        lines.append("")
    for m in messages:
        lines += [f"## {m['speaker'].capitalize()} — {m['kind']}", "",
                  f"Time: {m.get('timestamp') or 'unknown'}", "", m["text"], ""]
        for attachment in m["attachments"]:
            lines += ["Attachment reference: " + json.dumps(attachment, ensure_ascii=False), ""]
        lines += ["---", ""]
    for s in header["supplements"]:
        lines += ["## Event text — transcript correspondence pending", "",
                  f"Speaker: {s['speaker']} | Event: {s['event']} | Time: unknown", "", s["text"], ""]
    body = "\n".join(lines).encode()
    header["body_sha256"] = digest(body)
    # Escape HTML delimiters so supplied text cannot break the metadata comment.
    metadata = encoded(header).replace(b"<", b"\\u003c").replace(b">", b"\\u003e")
    return b"<!-- conversation-archive " + metadata + b" -->\n" + body


def log_status(root, key, status, hook, elapsed=None):
    row = dict(time=utc(), session=key, event=hook.get("hook_event_name"),
               status=status, host=socket.gethostname(), elapsed_seconds=elapsed)
    logs = private_dir(root / "logs")
    # A global lock also protects rotation across distinct sessions.
    with session_lock(root, "exporter-log"):
        path = logs / "exporter.log"
        check_file(path)
        if path.exists() and path.stat().st_size >= 5 * 1024 * 1024:
            for index in (2, 1):
                previous = logs / ("exporter.log" if index == 1 else "exporter.log.1")
                destination = logs / f"exporter.log.{index}"
                check_file(previous)
                check_file(destination)
                if previous.exists():
                    os.replace(previous, destination)
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        try:
            os.write(fd, encoded(row) + b"\n")
        finally:
            os.close(fd)
    return row


def export(hook, config, repair=False):
    started = time.monotonic()
    event = hook.get("hook_event_name")
    if event not in LIMITS:
        raise ArchiveError("unsupported_hook_event")
    deadline = started + LIMITS[event]
    key = session_key(hook.get("session_id"))
    root = private_dir(Path(config["archive_dir"]))
    health = private_dir(root / ".health")
    path = root / (key + ".md")
    with session_lock(root, key):
        try:
            old, old_raw = load_header(path) if path.exists() or path.is_symlink() else ({}, None)
            for attempt in range(3):
                records, raw, source = snapshot(hook.get("transcript_path"),
                                                config["transcript_roots"], deadline)
                conversation = read_codex(records, hook["session_id"])
                pending = supplements_for(hook, conversation.messages, {} if repair else old, source)
                if event != "Stop" or not pending or attempt == 2 or time.monotonic() + 0.1 >= deadline:
                    break
                time.sleep(0.05)
            messages = [m for m in conversation.messages
                        if m["speaker"] != "assistant" or m["kind"] == "final answer"]
            if not messages and not pending:
                raise ArchiveError("no_visible_messages")
            hashes = [message_hash(m) for m in messages]
            # Format 1 included assistant progress in its confirmed message prefix.
            comparison_hashes = hashes
            if old.get("format") == 1:
                comparison_hashes = [message_hash(m) for m in conversation.messages]
            if (repair and old and not old.get("supplements")
                    and comparison_hashes == old["message_hashes"] and source == old["source"]):
                repair = False
            if old and not repair:
                previous = old["source"]
                if any(source[k] != previous[k] for k in ("path", "device", "inode")):
                    raise ArchiveError("source_replaced")
                size = previous["bytes"]
                if len(raw) < size or digest(raw[:size]) != previous["sha256"]:
                    raise ArchiveError("source_prefix_changed")
                old_hashes = old["message_hashes"]
                if comparison_hashes[:len(old_hashes)] != old_hashes:
                    raise ArchiveError("confirmed_messages_changed")
            revisions = list(old.get("revisions", []))
            if repair and old_raw is not None:
                folder = private_dir(root / "revisions")
                number = 1
                while True:
                    revision = folder / f"{key}.revision-{number:06d}.md"
                    if revision.exists():
                        if digest(private_read(revision)) == digest(old_raw):
                            break
                        number += 1
                        continue
                    fd = os.open(revision, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
                    with os.fdopen(fd, "wb") as stream:
                        stream.write(old_raw)
                        stream.flush()
                        os.fsync(stream.fileno())
                    sync_directory(folder)
                    if digest(private_read(revision)) != digest(old_raw):
                        raise ArchiveError("revision_verification_failed")
                    break
                if revision.name not in revisions:
                    revisions.append(revision.name)
            header = dict(format=FORMAT, session_id=hook["session_id"], source=source,
                          client_version=conversation.metadata.get("cli_version") or "unknown",
                          reader_version=READER_VERSION, host=socket.gethostname(),
                          cwd=hook.get("cwd", conversation.metadata.get("cwd", "unknown")),
                          exported_at=utc(), message_hashes=hashes, supplements=pending,
                          revisions=revisions)
            if time.monotonic() >= deadline:
                raise ArchiveError("deadline_exhausted")
            output = render(header, messages)
            if time.monotonic() >= deadline:
                raise ArchiveError("deadline_exhausted")
            # Avoid rewriting an identical export solely to update its timestamp.
            comparable = {k: v for k, v in header.items() if k not in {"exported_at", "body_sha256"}}
            previous = {k: v for k, v in old.items() if k not in {"exported_at", "body_sha256"}}
            if comparable != previous:
                atomic_write(path, output)
            row = log_status(root, key, "pending" if pending else "ok", hook,
                             round(time.monotonic() - started, 4))
            row["transcript_path"] = source["path"]
            atomic_write(health / (key + ".json"), encoded(row) + b"\n")
            return path
        except ChildSession:
            return None
        except Exception as error:
            # Error messages are fixed codes, never excerpts of conversation text.
            status = str(error) if isinstance(error, (ArchiveError, Unsupported)) else type(error).__name__
            try:
                row = log_status(root, key, status, hook)
                row["transcript_path"] = hook.get("transcript_path")
                atomic_write(health / (key + ".json"), encoded(row) + b"\n")
            except Exception:
                pass
            raise

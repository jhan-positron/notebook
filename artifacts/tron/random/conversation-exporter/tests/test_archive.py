import contextlib
import io
import json
import multiprocessing
import os
from pathlib import Path
import stat
import tempfile
import time
import unittest
from unittest.mock import patch

from archive import ArchiveError, export, load_header, private_dir, session_lock
from check_archive import check


def record(category, payload):
    return {"timestamp": "2026-12-08T00:00:00Z", "type": category, "payload": payload}


def metadata():
    return record("session_meta", dict(id="test-session", cli_version="0.174.0",
                                       source="cli", cwd="/project"))


def turn(number=1, prompt="Same question", answer="Same answer"):
    turn_id = f"turn-{number}"
    return [record("event_msg", dict(type="task_started", turn_id=turn_id)),
            record("response_item", dict(type="message", id=f"context-{number}", role="user",
                                         content=[dict(type="input_text", text="PRIVATE INTERNAL CONTEXT")])),
            record("event_msg", dict(type="item_completed", turn_id=turn_id,
                   item=dict(type="UserMessage", id=f"user-{number}", content=[dict(type="text", text=prompt)]))),
            record("event_msg", dict(type="item_completed", turn_id=turn_id,
                   item=dict(type="AgentMessage", id=f"answer-{number}", phase="final_answer",
                             content=[dict(type="text", text=answer)]))),
            record("response_item", dict(type="message", id=f"answer-{number}", role="assistant",
                   phase="final_answer", content=[dict(type="output_text", text=answer)]))]


def hold_lock(root, ready):
    with session_lock(Path(root), "codex-test-session"):
        ready.set()
        time.sleep(0.5)


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.source = self.base / "session.jsonl"
        self.root = self.base / "output"
        self.config = dict(archive_dir=str(self.root), transcript_roots=[str(self.base)], installed_at_epoch=0)
        self.hook = dict(session_id="test-session", transcript_path=str(self.source), cwd="/project",
                         hook_event_name="Stop", turn_id="turn-1", last_assistant_message="Same answer")
        self.write([metadata(), *turn()])

    def tearDown(self):
        self.temp.cleanup()

    def write(self, records, append=False):
        with self.source.open("a" if append else "w") as stream:
            for row in records:
                stream.write(json.dumps(row) + "\n")

    def run_export(self):
        return export(self.hook, self.config)

    def test_repeated_events_and_identical_turns(self):
        path = self.run_export()
        first = path.read_bytes()
        self.run_export()
        self.assertEqual(first, path.read_bytes())
        self.write(turn(2), append=True)
        self.hook["turn_id"] = "turn-2"
        self.run_export()
        header, raw = load_header(path)
        self.assertEqual(4, len(header["message_hashes"]))
        self.assertEqual(2, raw.decode().count("\nSame question\n"))
        self.assertEqual(2, raw.decode().count("\nSame answer\n"))
        self.assertNotIn(b"PRIVATE INTERNAL", raw)

    def test_only_the_final_assistant_answer_is_saved_verbatim(self):
        answer = "Finished ✓\n```py\n1\n```"
        rows = turn(answer=answer)
        rows.insert(3, record("response_item", dict(type="message", id="progress", role="assistant",
                    phase="commentary", content=[dict(type="output_text", text="Still working")])))
        self.write([metadata(), *rows])
        self.hook["last_assistant_message"] = answer
        header, raw = load_header(self.run_export())
        self.assertEqual(len(header["message_hashes"]), 2)
        self.assertNotIn("## Assistant — progress".encode(), raw)
        self.assertNotIn(b"Still working", raw)
        self.assertIn(b"Same question", raw)
        self.assertIn(answer.encode(), raw)

    def test_partial_tail_then_complete(self):
        path = self.run_export()
        original = path.read_bytes()
        second = (json.dumps(turn(2)[0]) + "\n").encode()
        with self.source.open("ab") as stream:
            stream.write(second[:20])
        self.run_export()
        self.assertEqual(load_header(path)[0]["message_hashes"], load_header_from_bytes(original)["message_hashes"])
        with self.source.open("ab") as stream:
            stream.write(second[20:])
        self.write(turn(2)[1:], append=True)
        self.hook["turn_id"] = "turn-2"
        self.run_export()
        self.assertEqual(4, len(load_header(path)[0]["message_hashes"]))

    def test_delayed_answer_reconciles_once(self):
        self.write([metadata(), *turn()[:-1]])
        path = self.run_export()
        self.assertEqual(1, len(load_header(path)[0]["supplements"]))
        self.write([turn()[-1]], append=True)
        self.run_export()
        header, raw = load_header(path)
        self.assertEqual([], header["supplements"])
        self.assertEqual(1, raw.decode().count("\nSame answer\n"))

    def test_first_prompt_does_not_sleep(self):
        self.write([metadata()])
        self.hook.update(hook_event_name="UserPromptSubmit", prompt="First prompt")
        with patch("archive.time.sleep", side_effect=AssertionError("Unexpected retry")):
            path = self.run_export()
        self.assertEqual("First prompt", load_header(path)[0]["supplements"][0]["text"])

    def test_rewrite_and_repair_preserve_old_bytes(self):
        path = self.run_export()
        old = path.read_bytes()
        self.write([metadata(), *turn(2, answer="New answer")])
        self.hook.update(turn_id="turn-2", last_assistant_message="New answer")
        with self.assertRaises(ArchiveError):
            self.run_export()
        self.assertEqual(old, path.read_bytes())
        export(self.hook, self.config, repair=True)
        header, raw = load_header(path)
        self.assertIn(b"New answer", raw)
        self.assertEqual(old, (self.root / "revisions" / header["revisions"][0]).read_bytes())
        export(self.hook, self.config, repair=True)
        self.assertEqual(1, len(list((self.root / "revisions").glob("*.md"))))

    def test_unresolved_supplement_requires_repair(self):
        self.write([metadata(), *turn()[:-1]])
        path = self.run_export()
        old = path.read_bytes()
        self.write(turn(2, answer="Next answer"), append=True)
        self.hook.update(turn_id="turn-2", last_assistant_message="Next answer")
        with self.assertRaisesRegex(ArchiveError, "unresolved_event"):
            self.run_export()
        self.assertEqual(old, path.read_bytes())
        export(self.hook, self.config, repair=True)
        previous = self.root / "revisions" / load_header(path)[0]["revisions"][0]
        self.assertEqual(old, previous.read_bytes())

    def test_malformed_unknown_and_new_version_preserve_archive(self):
        path = self.run_export()
        old = path.read_bytes()
        for suffix in [b"broken\n", json.dumps(record("unknown", {})).encode()+b"\n"]:
            self.write([metadata(), *turn()])
            with self.source.open("ab") as stream:
                stream.write(suffix)
            with self.assertRaises(ValueError):
                self.run_export()
            self.assertEqual(old, path.read_bytes())
        meta = metadata()
        meta["payload"]["cli_version"] = "0.175.0"
        self.write([meta, *turn()])
        with self.assertRaisesRegex(ValueError, "unsupported_client_version"):
            self.run_export()
        self.assertEqual(old, path.read_bytes())

    def test_child_skip_root_fork_and_compaction(self):
        meta = metadata()
        meta["payload"]["source"] = {"subagent": {"other": "guardian"}}
        self.write([meta, *turn()])
        self.assertIsNone(self.run_export())
        meta = metadata()
        meta["payload"]["forked_from_id"] = "parent-session"
        self.write([meta, *turn(), record("compacted", {"message": "PRIVATE SUMMARY"})])
        self.assertNotIn("PRIVATE SUMMARY", self.run_export().read_text())

    def test_attachment_and_interrupt(self):
        rows = turn()
        rows[2]["payload"]["item"]["content"].append(dict(type="localImage", path="/sample/image.png"))
        rows.append(record("event_msg", dict(type="turn_aborted", turn_id="turn-1")))
        self.write([metadata(), *rows])
        raw = self.run_export().read_text()
        self.assertIn("/sample/image.png", raw)
        self.assertIn("Turn interrupted.", raw)

    def test_lock_contention(self):
        self.run_export()
        ready = multiprocessing.Event()
        process = multiprocessing.Process(target=hold_lock, args=(str(self.root), ready))
        process.start()
        try:
            self.assertTrue(ready.wait(2))
            start = time.monotonic()
            with self.assertRaisesRegex(ArchiveError, "lock_busy"):
                self.run_export()
            self.assertLess(time.monotonic()-start, 0.3)
        finally:
            process.join(3)

    def test_permissions_and_symlinks(self):
        path = self.run_export()
        for target in self.root.rglob("*"):
            self.assertEqual(0o700 if target.is_dir() else 0o600, stat.S_IMODE(target.stat().st_mode))
        path.unlink()
        path.symlink_to(self.source)
        before = self.source.read_bytes()
        with self.assertRaises(ArchiveError):
            self.run_export()
        self.assertEqual(before, self.source.read_bytes())

    def test_failed_replace_keeps_previous_archive(self):
        path = self.run_export()
        before = path.read_bytes()
        self.write(turn(2), append=True)
        self.hook["turn_id"] = "turn-2"
        with patch("archive.os.replace", side_effect=OSError("injected disk failure")):
            with self.assertRaises(OSError):
                self.run_export()
        self.assertEqual(before, path.read_bytes())

    def test_status_detects_missing_and_stale(self):
        with contextlib.redirect_stdout(io.StringIO()) as stream:
            self.assertEqual(1, check(self.config))
        self.assertIn("archive missing", stream.getvalue())
        self.run_export()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0, check(self.config))
        self.write([record("event_msg", dict(type="token_count"))], append=True)
        with contextlib.redirect_stdout(io.StringIO()) as stream:
            self.assertEqual(1, check(self.config))
        self.assertIn("stale", stream.getvalue())

    def test_sanitized_installed_client_fixture(self):
        fixture = Path(__file__).parent / "fixtures/codex-0.174.0-sanitized.jsonl"
        self.source.write_bytes(fixture.read_bytes())
        self.hook.update(session_id="fixture-session", hook_event_name="Manual")
        path = self.run_export()
        header, raw = load_header(path)
        rows = [json.loads(line) for line in fixture.read_text().splitlines()]
        users = sum(r['type']=='event_msg' and r['payload'].get('item',{}).get('type')=='UserMessage' for r in rows)
        finals = sum(r["type"] == "response_item" and r["payload"].get("role") == "assistant"
                     and r["payload"].get("phase") == "final_answer" for r in rows)
        self.assertEqual(users + finals, len(header['message_hashes']))
        self.assertNotIn(b'DO NOT EXPORT INTERNAL CONTEXT', raw)


def load_header_from_bytes(raw):
    return json.loads(raw.partition(b"\n")[0][26:-4])


if __name__ == "__main__":
    unittest.main()

import contextlib
import io
import json
from pathlib import Path
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch

import archive
import export_conversation
from readers.codex import ChildSession, Unsupported, read


def records(version="0.175.0"):
    meta = {"id": "test-session", "source": "cli", "cwd": "/project"}
    if version is not None:
        meta["cli_version"] = version
    return [
        {"type": "session_meta", "payload": meta},
        {"type": "event_msg", "payload": {"type": "task_started", "turn_id": "turn-1"}},
        {"type": "event_msg", "payload": {"type": "item_completed", "turn_id": "turn-1",
          "item": {"type": "UserMessage", "id": "user-1",
                   "content": [{"type": "text", "text": "My question"}]}}},
        {"type": "response_item", "payload": {"type": "message", "id": "answer-1",
          "role": "assistant", "phase": "final_answer",
          "content": [{"type": "output_text", "text": "My answer"}]}},
    ]


class ReaderTests(unittest.TestCase):
    def test_version_is_not_a_compatibility_gate(self):
        expected = None
        for version in ("0.174.0", "0.175.0", "1000.0.0", "development", "", None):
            with self.subTest(version=version):
                result = read(list(enumerate(records(version))), "test-session")
                messages = [(m["speaker"], m["text"]) for m in result.messages]
                self.assertEqual(messages, [("user", "My question"), ("assistant", "My answer")])
                if expected is not None:
                    self.assertEqual(result.messages, expected)
                expected = result.messages

    def test_extra_fields_do_not_change_visible_messages(self):
        original = records()
        extended = records()
        for record in extended:
            record["new_metadata"] = {"example": True}
            record["payload"]["new_metadata"] = "ignored"
        self.assertEqual(read(list(enumerate(original)), "test-session").messages,
                         read(list(enumerate(extended)), "test-session").messages)

    def test_response_accounting_event_does_not_block_export(self):
        original = records()
        extended = original + [{"type": "event_msg", "payload": {
            "type": "raw_response_completed", "response_id": "response-1",
            "guardian": {"model": "codex-auto-review"},
            "token_usage": {"total_tokens": 100}}}]
        self.assertEqual(read(list(enumerate(original)), "test-session").messages,
                         read(list(enumerate(extended)), "test-session").messages)

    def test_malformed_visible_content_is_rejected(self):
        data = records("1000.0.0")
        data[-1]["payload"]["content"][0]["text"] = {"unexpected": True}
        with self.assertRaisesRegex(Unsupported, "text_not_string"):
            read(list(enumerate(data)), "test-session")

    def test_unknown_visible_format_is_rejected(self):
        data = records()
        data[-1]["payload"]["content"][0]["type"] = "new_message_format"
        with self.assertRaisesRegex(Unsupported, "unknown_visible_content_type"):
            read(list(enumerate(data)), "test-session")

    def test_session_identity_is_still_checked(self):
        with self.assertRaisesRegex(Unsupported, "session_id_mismatch"):
            read(list(enumerate(records())), "another-session")

    def test_subagent_is_still_excluded(self):
        data = records()
        data[0]["payload"]["source"] = "subagent"
        with self.assertRaises(ChildSession):
            read(list(enumerate(data)), "test-session")


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root / "rollout.jsonl"
        self.config = {"archive_dir": str(self.root / "archives"),
                       "transcript_roots": [str(self.root)],
                       "approved_hosts": [socket.gethostname().split(".")[0]]}
        self.config_path = self.root / "installation.json"
        self.config_path.write_text(json.dumps(self.config))
        self.hook = {"hook_event_name": "Stop", "session_id": "test-session",
                     "transcript_path": str(self.source), "turn_id": "turn-1",
                     "last_assistant_message": "My answer"}
        self.write_records(records())

    def write_records(self, data):
        self.source.write_text("".join(json.dumps(r) + "\n" for r in data))

    def invoke(self):
        output = io.StringIO()
        args = ["export_conversation.py", "--source", "codex", "--config", str(self.config_path)]
        with patch.object(sys, "argv", args), patch.object(sys, "stdin", io.StringIO(json.dumps(self.hook))), contextlib.redirect_stdout(output):
            status = export_conversation.main()
        return status, json.loads(output.getvalue())

    def test_success_notice_points_to_written_archive(self):
        status, notice = self.invoke()
        self.assertEqual(status, 0)
        path = self.root / "archives/codex-test-session.md"
        self.assertEqual(notice, {"systemMessage": "Conversation saved: " + str(path)})
        header, raw = archive.load_header(path)
        self.assertEqual(header["client_version"], "0.175.0")
        self.assertIn(b"My question", raw)
        self.assertIn(b"My answer", raw)

    def test_missing_version_exports_as_unknown(self):
        self.write_records(records(None))
        path = archive.export(self.hook, self.config)
        self.assertEqual(archive.load_header(path)[0]["client_version"], "unknown")

    def test_old_archive_with_progress_refreshes_on_stop(self):
        data = records()
        data.insert(-1, {"type": "response_item", "payload": {"type": "message",
            "id": "update-1", "role": "assistant", "phase": "commentary",
            "content": [{"type": "output_text", "text": "Still working"}]}})
        self.write_records(data)
        path = archive.export(self.hook, self.config)

        # Recreate the format 1 archive for the exact same transcript.
        header, _ = archive.load_header(path)
        messages = read(list(enumerate(data)), "test-session").messages
        header.update(format=1, message_hashes=[archive.message_hash(m) for m in messages])
        path.write_bytes(archive.render(header, messages))
        self.assertIn(b"Still working", path.read_bytes())

        archive.export(self.hook, self.config)
        current, raw = archive.load_header(path)
        prompt_hash, _, answer_hash = header["message_hashes"]
        self.assertEqual(current["message_hashes"], [prompt_hash, answer_hash])
        self.assertIn(b"Confirmed messages: 2", raw)
        self.assertIn(b"My question", raw)
        self.assertIn(b"My answer", raw)
        self.assertNotIn("## Assistant — progress".encode(), raw)
        self.assertNotIn(b"Still working", raw)
        archive.export(self.hook, self.config)
        self.assertEqual(path.read_bytes(), raw)

    def test_existing_archive_updates_without_losing_history(self):
        self.write_records(records("0.174.0"))
        path = archive.export(self.hook, self.config)
        old_header, _ = archive.load_header(path)
        extended = records("0.174.0") + [
            {"type": "event_msg", "payload": {"type": "item_completed", "turn_id": "turn-2",
             "item": {"type": "UserMessage", "id": "user-2",
                      "content": [{"type": "text", "text": "Next question"}]}}}]
        self.write_records(extended)
        archive.export({**self.hook, "hook_event_name": "Manual", "turn_id": "turn-2"}, self.config)
        new_header, raw = archive.load_header(path)
        self.assertEqual(new_header["message_hashes"][:2], old_header["message_hashes"])
        self.assertIn(b"Next question", raw)

    def test_parse_failure_preserves_archive_and_reports_failure(self):
        path = archive.export(self.hook, self.config)
        original = path.read_bytes()
        with self.source.open("a") as stream:
            stream.write(json.dumps({"type": "response_item", "payload": {"type": "message",
                "id": "bad-answer", "role": "assistant", "phase": "unexpected", "content": []}}) + "\n")
        status, notice = self.invoke()
        self.assertEqual(status, 0)
        self.assertIn("Conversation archive failed (unknown_assistant_phase)", notice["systemMessage"])
        self.assertNotIn("Conversation saved:", notice["systemMessage"])
        self.assertEqual(path.read_bytes(), original)

    def test_child_session_does_not_claim_to_save(self):
        data = records()
        data[0]["payload"]["source"] = "subagent"
        self.write_records(data)
        status, notice = self.invoke()
        self.assertEqual((status, notice), (0, {}))
        self.assertFalse((self.root / "archives/codex-test-session.md").exists())

    def test_stop_supplement_keeps_answer_before_transcript_flush(self):
        self.write_records(records()[:-1])
        status, notice = self.invoke()
        self.assertEqual(status, 0)
        path = self.root / "archives/codex-test-session.md"
        header, raw = archive.load_header(path)
        self.assertEqual(header["supplements"][0]["text"], "My answer")
        self.assertIn(b"My answer", raw)
        self.assertIn(str(path), notice["systemMessage"])


if __name__ == "__main__":
    unittest.main()

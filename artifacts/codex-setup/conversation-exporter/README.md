# Codex conversation archive

The hook saves user prompts and final answers after Codex finishes a response. The next successful export also removes assistant progress updates from older Markdown logs. After a successful save, the Stop hook displays `Conversation saved: <absolute archive path>`. Start Codex normally over SSH.

This installation is for `claude-dev-eros` and `/home/jhan/codex-home-claude-dev-eros`. It installs one `Stop` hook. The reader validates transcript records instead of requiring a particular Codex version. Claude settings and other Codex homes are unchanged. Other lifecycle events remain deferred until actual hook tests pass.

## Activate and verify

1. Open `/hooks` in the Codex client and trust the new conversation-exporter command. The installer never writes trust state or disables the sandbox.
2. Use a normal `workspace-write` session from a project outside the archive folder. Send a short prompt and let its answer finish.
3. Run the status command below. Confirm that the archive contains the prompt and answer, and that `.locks/` and `logs/exporter.log` were updated.

If the existing client does not show the hook, start a new Codex client with the same settings folder. Automatic execution, sandbox access, and flushing at Stop remain unverified until this check succeeds.

Archives: `/home/jhan/workspace/ai-runs/conversations/codex-<session-id>.md`

Status:

```sh
/usr/bin/python3 -B /home/jhan/workspace/ai-runs/conversation-exporter/check_archive.py --status
```

Direct `codex` launches save and display the archive path once the hook is trusted. Codex renders the hook's `systemMessage` as a UI notice. The hook does not change the assistant's answer text. This optional pilot launcher also checks after Codex exits:

```sh
/usr/bin/python3 -B /home/jhan/workspace/ai-runs/conversation-exporter/run_client.py --client codex --
```

## Preservation and limits

Archives are private generated files. Keep manual notes elsewhere. The exporter checks source and message prefixes before atomic replacement. Truncation, unsupported formats, malformed records, and unresolved event text preserve the previous archive. The status command lists problems and a repair command.

Repair copies the complete old archive into `revisions/` before starting a new baseline. The current archive links to preserved versions. Do not run repair merely because a transcript is newer: let a completed response refresh it first.

Only root sessions are saved. Tool output, reasoning, system instructions, expanded skills, and agent-to-agent messages are excluded. Attachment references are kept, but inline image bytes are not copied. Client versions are recorded as metadata only, and a missing version is recorded as `unknown`. Required message fields and recognized record structures are still checked. An incompatible transcript preserves the previous archive and produces a visible failure notice.

The Stop-only pilot cannot guarantee immediate capture of failed or interrupted turns. A later completed response can recover messages still present in the transcript. A forced process kill or lost transcript can leave gaps.

Each export holds a session lock for reading and replacement. It waits at most 0.10 seconds for that lock. Stop allows at most two 0.05-second flush waits and has a 10-second client timeout. Archive failure returns no blocking decision. Export errors go to `logs/exporter.log` and a visible hook message. The shell wrapper reports failures that occur before the Python entry point can handle them.

## Uninstall

Remove only the `Stop` handler whose command invokes this exporter from the Codex home's `hooks.json`. Preserve other handlers. Keep archive files unless you explicitly want to delete saved conversations. The installer records the prior configuration when one existed.

## Development checks

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

Tests cover arbitrary or missing client versions, extra metadata, response accounting events, malformed visible messages, session identity, child sessions, preserved history, late response text, and success or failure notices. The update was also checked against five real transcripts from Codex 0.174.0 and 0.175.0, with unchanged extracted messages.

This implementation is the Codex Stop-only pilot from the reviewed design. It does not claim that the complete Codex-and-Claude design has been deployed.

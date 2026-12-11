# Shared conversation archive for Codex and Claude Code

Date: 2026-12-07  
Status: Revised design proposal. No exporter, launcher, or hook configuration has been installed.

**Short version:** Use one Python program to save readable conversations from Codex and Claude Code. Rebuild each archive from the client's saved conversation, with checks that preserve the previous archive when history is missing or unclear. Start on one host and one Codex home before expanding installation.

## Words used here

- Hook: a command that a client runs at a named event.
- Transcript: the client's saved conversation file, with one JSON record per line.
- Compaction: replacement of older model context with a summary.
- Fixture: a saved, sanitized example used as test input.
- Fork: a new session that inherits some history from another session.
- Rewind: the Claude Code action that returns the conversation to an earlier point.
- Pilot launcher: an optional command that starts a client and shows archive problems after the client exits.
- Codex home: the configuration folder selected by `CODEX_HOME`.
- NFS: network file system. The proposed archive is on shared storage mounted under `/home/jhan`.
- Root session: a session started directly through a client, rather than a built-in child agent.
- Sandbox: restrictions on which files a command can read or write. Codex `workspace-write` normally permits writes only within approved workspace locations.
- Event supplement: text supplied by a hook whose presence in the transcript is not yet established.
- `herdr-agent-state.sh`: the existing Claude session-start helper. Its behavior is outside this change.

## Goal and boundaries

Save human prompts, visible assistant progress, and final answers with their original wording. Keep attachment references where available. Do not promise to preserve attachment bytes.

Exclude reasoning, tool calls, tool results, internal instructions, generated summaries, notifications, and messages sent by other agents. Keep human slash commands and shell inputs when their source records identify them reliably. Label interruptions and queued prompts explicitly.

Both clients can read the archive on request. Reading an archive does not resume the other client's native session. Archive files are generated output. Keep manual notes elsewhere.

Root sessions include direct `claude -p` runs, even when another program launches them. This avoids guessing whether a run is interactive from transcript fields. Built-in child agents remain excluded. The validation suite must include a direct `-p` run and a built-in child-agent run.

## Existing setup and evidence

The reviewer verified these observations on `claude-dev-eros` on 2026-12-07 [Ref4]:

- `/home/jhan/.claude/settings.json` runs `/home/jhan/.claude/hooks/save-answer.py` at `Stop`.
- The saver appends only `last_assistant_message`. It does not prevent duplicate answers.
- Its destination is `/home/jhan/workspace/ai-runs/claude-answers/`. Filenames use the working-directory basename and an eight-character session prefix.
- An unrelated `SessionStart` registration runs `herdr-agent-state.sh`. Preserve it.
- This session uses `/home/jhan/codex-home-claude-dev-eros`. Its `hooks.json` was absent.
- The shared NFS home contains 19 Codex configuration folders, including folders named for different hosts. None had `hooks.json`. This does not mean all 19 are active on this host. Other configuration sources still need an installation audit.
- Installed clients were Claude Code 2.1.337 and codex-cli 0.174.0. Python was 3.10.12.
- The home directory is on NFS. Existing answer files have mode 0644. Do not change historical files in this project.
- All 13 surveyed root sessions in the pilot Codex home started with `workspace-write`. Whether command hooks inherit that restriction remains untested [Ref4].

The reviewer inspected saved transcript structure without printing conversation text. Both clients retained earlier records across observed compactions. No shortened transcript was found. Rewind and edited earlier prompts were not exercised [Ref4].

Both clients document the proposed events. Both warn that transcript formats can change. Claude transcripts can lag behind the current conversation. Claude `Stop` does not cover user interruption [Ref1][Ref2][Ref3].

These observations support a design. They do not establish runtime compatibility. Neither role has run an installed archive hook during this review.

## Installation scope and files

The pilot covers host `claude-dev-eros` and Codex home `/home/jhan/codex-home-claude-dev-eros` only. Other Codex homes are excluded until separately qualified. Install a merged copy of the exporter registrations in each approved home. Do not share `hooks.json` through symlinks. Preserve other hook definitions.

Claude settings are shared across hosts through NFS. The registered shell command must check the host before loading the exporter. During the pilot, other hosts return success immediately. Add a host only after checking its Python version, client versions, shared paths, locking, and filesystem behavior.

Require Python 3.10 or later and the standard library only. Use an absolute interpreter path validated on each approved host. `/usr/bin/python3` below is illustrative until that check passes.

```text
/home/jhan/workspace/ai-runs/
  conversation-exporter/
    export_conversation.py
    check_archive.py
    run_client.py
    readers/claude.py
    readers/codex.py
    tests/fixtures/
    installation.json
  conversations/
    claude-<full-session-id>.md
    codex-<full-session-id>.md
    .locks/
    .health/
    revisions/
    logs/exporter.log
```

`installation.json` records approved hosts, Codex homes, interpreter paths, client versions, and the pilot start time. It does not contain conversation text. `.health/` holds export status and source metadata, not another copy of the conversation.

Create exporter-owned directories with mode 0700 and files with mode 0600. Use `umask 077` and explicit modes, including temporary files, locks, and logs. Reject unsafe existing paths or symlinks rather than following them. Do not change permissions on shared parent directories.

Use the full session ID after validation or reversible filename encoding. Include the tool in the filename. Working-directory changes must not change archive identity. Resume updates the same file. A fork with a new session ID gets a separate file.

Archive headers record the tool, session ID, source path, working directory, host, client version, reader version, export time, and confirmed message count. Use UTC timestamps. Label unavailable message timestamps. Record the processed source byte count and a digest of that prefix for freshness checks.

## Reader interface and selection rules

The exporter reads hook JSON from standard input. `--source claude` or `--source codex` selects the reader. Read only the supplied `transcript_path`. Missing input is an error, not an empty conversation.

Each selected item has a source identity, speaker, kind, original text, optional timestamp, attachment references, and source position. Speakers are `user`, `assistant`, or `event`. Kinds include prompt, queued prompt, slash command, shell input, progress, final answer, unclassified assistant text, and interruption. An event supplement is separately labeled and excluded from confirmed message counts.

The following rules are based on the reviewer's surveys. Fixtures must validate them for the installed versions before installation [Ref4].

### Claude reader

| Source record | Classification and action |
| --- | --- |
| `user` with human origin and original text or text/image blocks | Keep the human prompt and attachment references. Skip embedded tool-result blocks. |
| `attachment` with `queued_command` and human origin | Keep the queued prompt at its source position. Use `commandMode` to distinguish normal, slash, and shell input where verified. |
| Human slash-command or shell-input wrapper | Extract only the original human input using a fixture-backed schema. Skip generated command output and expanded instructions. |
| `assistant` content block of type `text` | Keep visible text. Use record `uuid`, not shared `message.id`, for record identity. |
| Assistant `stop_reason=end_turn` / `tool_use` | Candidate final / progress classification. Preserve unclassified visible text when the reason is absent or ambiguous. Validate grouped blocks before assigning a final label. |
| Tool use, tool result, reasoning, `isMeta`, or `isCompactSummary` | Skip. |
| Origin `peer` or `task-notification`, including queued attachments | Skip. Never relabel these as human prompts. |
| Verified interruption marker | Keep an event marker, not a human prompt. |
| Missing origin in an older schema | Apply a tested version-specific rule. Do not infer human authorship merely from the user role or text prefixes. |

Exclude built-in child sessions using verified hook agent metadata, `isSidechain`, and transcript placement together. Conflicting or unknown classification preserves the old archive and reports unsupported input.

Use append order as the archive's chronology of recorded events. Retain parent identifiers as provenance. This archive includes earlier visible attempts after rewind, rather than presenting only the latest active branch. Mark verified rewind boundaries. Do not infer a rewind from multiple children of `parentUuid`: parallel work also needs a fixture. A format that cannot distinguish visible history from inserted context is unsupported until tested.

### Codex reader

| Source record | Classification and action |
| --- | --- |
| `session_meta` | Read identity and version. Reject child sources marked `subagent`, including structured source variants, or carrying child-specific `parent_thread_id` / `agent_path`. Do not reject a root fork merely for `forked_from_id`. |
| `response_item` of type `message`, assistant role | Use as the authoritative assistant representation. Keep visible content blocks once per native ID. Map `commentary` to progress and `final_answer` to final. |
| `event_msg.item_completed` with `AgentMessage` | Skip the duplicate representation. Do not silently switch representations for an unsupported version. |
| `event_msg.item_completed` with `UserMessage` | Candidate authoritative human-input representation. Validate correspondence with typed prompts and attachments before enabling this schema. |
| `response_item` with user role | Do not independently append it. It can contain environment, skill, or internal context. A version without verified human-input events requires its own fixture-backed rule. |
| Verified human slash command, shell input, or queued prompt | Keep once through its authoritative human-input record. Mark the kind from source metadata. |
| `event_msg.turn_aborted` | Keep an interruption marker. |
| Tool records, reasoning, system/developer context, summaries, peer messages | Skip. |

Select complete visible records. Streaming fragments require a tested assembly rule before support is claimed. Do not append every text-like field. Unknown message-bearing structures produce a diagnostic. Known irrelevant record types can be skipped.

## Rendering and preservation

Choose full rendering from the transcript instead of persistent message state. The observed append behavior makes a second full message store unnecessary [Ref4]. Keep small integrity metadata in the Markdown header.

For each invocation:

1. Acquire the tool/session lock with at most 0.10 seconds of waiting. Validate locking across approved NFS clients before installation.
2. Take a snapshot bounded by the source size at open. Parse complete records. Defer an incomplete trailing record.
3. Select visible items in source order. Build the candidate Markdown in memory or a private temporary file.
4. Compare with the previous archive. Reject fewer confirmed messages, a changed confirmed prefix, source replacement, or a rewritten source prefix. Equal message counts alone do not prove safety.
5. Handle the current event supplement as described below.
6. Replace the Markdown atomically using a private file beside its destination. Update health metadata afterward.

The confirmed-prefix comparison covers identity, kind, and original content. Use a length-delimited digest sequence stored in the header. Do not deduplicate by text. Identical questions at different source positions remain separate messages.

A non-empty transcript that yields zero visible items must not replace a good archive. Malformed complete records and unknown structures also preserve the old file. A first export with unsupported input creates a failure status, not an empty success archive.

A rewritten transcript, including a rewind that actually removes records, preserves the previous archive and records that a manual recovery decision is needed. This version does not merge divergent histories automatically. The guard stops replacement until a later valid transcript resolves the mismatch or the repair procedure below establishes a new baseline.

### Delayed transcript writes

Support Claude event supplements from the first implementation. At `UserPromptSubmit`, the supplement is `prompt`. At `Stop`, it is `last_assistant_message`. Apply the same approach to Codex only after its event fixtures establish the needed mapping.

Do not wait for transcript flushing at `UserPromptSubmit`. Write a supplement from the initial snapshot when needed. At `Stop`, allow at most 0.10 seconds of extra waiting, with at most two retry reads spaced 0.05 seconds apart. Do not retry other events. Stop retrying sooner when the overall deadline leaves insufficient time to render and replace the archive.

When a verified event/turn boundary establishes that text is absent, render it as a labeled final supplement. For Claude, hook `prompt_id` and transcript `promptId` are the candidate link for ordinary prompts. Their equality must be demonstrated by a fixture. Queued prompts and assistant records often lack that field [Ref4].

For records without an identifier, a fallback may use the event's recorded source byte count and a verified turn boundary. The source prefix must remain unchanged. Only consider new records within that turn, following verified parent links where needed. A candidate must have the expected speaker and kind. Text equality alone is insufficient. An answer already within the snapshot needs a separately verified current-turn boundary. If the source cannot establish a unique correspondence, use the unresolved path below.

Capture fixtures for a queued prompt and its hook events, including whether `UserPromptSubmit` fires. Do not assume it does. The next render starts from the transcript again, not from merged message state.

Never infer correspondence from equal text alone. A repeated question or repeated final answer may belong to a new turn. If correspondence is uncertain, retain the current hook text in a separate block labeled “event text; transcript correspondence unknown.” It is not counted as another confirmed message.

Do not discard an old supplement until a verified event/turn mapping establishes its presence in the transcript. If that mapping is unavailable, preserve the old archive and report the unresolved supplement. This is an explicit completeness limit, not permission to guess. A fixture with two identical consecutive turns is an installation prerequisite.

No new transcript-only render can silently erase an earlier supplement. Repeated delivery of the same event must leave archive content unchanged. Supplemental timestamps come from the event if supplied, otherwise remain unknown.

## Repairing a stopped archive

The status command names the tool, session ID, cause, last successful export, and exact repair command. A repair is an explicit choice to use the current transcript as a new baseline while keeping the old archive intact.

Example for the session ID `example-session`:

```text
/usr/bin/python3 /home/jhan/workspace/ai-runs/conversation-exporter/check_archive.py --repair-session example-session --source claude --preserve-current
```

The command uses the recorded source path. It does not discover another transcript or infer correspondence from text. Under the same session lock, it performs these steps:

1. Parse and validate the current transcript into a fresh candidate. Unsupported or malformed input aborts the repair without changing the current archive.
2. Copy the complete existing Markdown, including unresolved supplements, to `revisions/claude-example-session.revision-000001.md`. Choose the next unused number with exclusive creation. Flush the private copy and verify its byte digest before proceeding.
3. Add links in the candidate to all preserved revisions. Label the boundary as a manual baseline reset. The old supplement stays in the preserved revision without being asserted to match any new message.
4. Atomically replace the current Markdown with the fresh candidate and its source metadata. Update health status and remove the stopped status only after success.

If copying or verification fails, keep the old archive and remain stopped. A crash between the copy and replacement leaves the old archive plus a redundant copy. A crash after replacement is recovered from the new header. A repeated repair must recognize the same preserved digest and baseline instead of repeatedly creating identical revisions.

The command never deletes a preserved revision. Future exports retain the revision links. This preserves both versions as separate records of the session. It does not claim that the two versions form one deduplicated conversation. Repeated unresolved events indicate a reader limitation that must be fixed before expansion.

Until either normal correspondence is established or this command succeeds, the archive remains stopped. New messages remain only in the client transcript and can be lost if that source disappears. The status command reports this risk with the repair action.

## Hook command contract

For every event, stdout is empty. The registered command normalizes exporter failures to exit status 0. It emits no decision JSON and never requests another model turn. This removes the intentional per-answer “answer saved” notice.

The success normalization must surround Python itself. A missing script or argument error can exit with status 2 before exporter error handling runs. The registered shell must not use `set -e` or replace itself with Python.

Illustrative Codex `Stop` registration:

```json
{
  "hooks": {
    "Stop": [{
      "hooks": [{
        "type": "command",
        "command": "/bin/sh -c 'umask 077; case \"$(hostname -s)\" in claude-dev-eros) ;; *) exit 0 ;; esac; /usr/bin/python3 /home/jhan/workspace/ai-runs/conversation-exporter/export_conversation.py --source codex >/dev/null; rc=$?; if [ \"$rc\" -ne 0 ]; then printf \"Conversation archive failed; run check_archive.py --status.\\n\" >&2; fi; exit 0'",
        "timeout": 10,
        "async": false
      }]
    }]
  }
}
```

Claude uses the same structure with `--source claude`, merged into existing settings. The example is not installed. Validate its syntax and interpreter path before registration. It handles ordinary Python failures, not an unavailable shell or process termination.

## Events and time budgets

Use synchronous hooks for the first version. This accepts prompt latency in exchange for predictable lifecycle handling. Background work can be canceled at client exit. Claude also does not enforce ordinary async hook timeouts after launch [Ref1][Ref2].

| Client | Event | Configured timeout | Additional flush wait | Documented default or limit | Purpose |
| --- | --- | --- | --- | --- | --- |
| Codex | `Stop` | 10 seconds | At most 0.10 seconds | Default 600 seconds; no smaller event cap stated | Save completed response. |
| Codex | `UserPromptSubmit` | 2 seconds | None | Default 600 seconds; no smaller event cap stated | Save question before generation. |
| Codex | `PreCompact` | 10 seconds | None | Default 600 seconds; no smaller event cap stated | Capture available history. |
| Codex | `Interrupt`, `SessionEnd` | 3 seconds | None | Default 1 second; maximum 3 seconds | Best-effort refresh only. |
| Claude | `Stop`, `StopFailure`, `PreCompact` | 10 seconds | Stop: at most 0.10 seconds; others: none | Command default 600 seconds | Save completion, API failure, or available pre-compaction history. |
| Claude | `UserPromptSubmit` | 2 seconds | None | Default 30 seconds | Save question before generation. |
| Claude | `SessionEnd` | 10 seconds | None | Default budget 1.5 seconds; configurable up to 60 seconds | Synchronous final refresh, including `-p`. |

The documented time values are from the hook references [Ref1][Ref2]. These configured budgets are design choices, not measured completion guarantees.

Set an internal deadline 0.5 seconds shorter than each configured timeout. The 0.10-second lock wait is part of that budget. On lock contention or deadline exhaustion, preserve the archive, log a skipped refresh, and let the next event retry. Do not start replacement after the deadline. Network I/O can exceed internal deadlines, so client cancellation remains a last limit. Qualify behavior during NFS delays and cancellation.

`UserPromptSubmit` can add up to its configured 2-second wait to each prompt. The flush policy itself adds no wait to prompts and at most 0.10 seconds to answers. Parsing, rendering, and I/O still add latency. Measure total latency and long-session behavior before expansion. If full rendering does not fit, retain the last good archive and redesign the performance path. Do not silently omit old history.

Claude has no dedicated interrupt hook in this plan. Its available partial response is captured at the next `UserPromptSubmit`, `SessionEnd`, or manual refresh. An immediate forced exit may lose it. Codex interruption saving is also best effort within 3 seconds.

## Failure visibility and status command

Write structured diagnostics to `/home/jhan/workspace/ai-runs/conversations/logs/exporter.log`. Include time, host, tool, session, event, and a short error code. Exclude message text. Rotate at 5 MiB and keep two previous logs.

The exporter writes errors to stderr if the log is unavailable. The outer wrapper also prints a generic failure message. Hook stderr display varies by client and is not the only user-visible signal.

Provide this command as part of implementation:

```text
/usr/bin/python3 /home/jhan/workspace/ai-runs/conversation-exporter/check_archive.py --status
```

It lists failed, missing, skipped, unresolved, and stale exports. Read only transcript roots in `installation.json`, limited to sessions changed since pilot start. Compare transcript modification time, size, and processed source metadata with the archive. Report newer transcripts as potentially stale even when the appended records are only tool activity. Report inaccessible sources as unknown, never healthy.

### Pilot launcher and who sees failures

Using the launcher changes how Jibin starts a client. Jibin decides whether to adopt it for the pilot. This document does not authorize changing aliases or shell startup files.

Start Codex with:

```text
/usr/bin/python3 /home/jhan/workspace/ai-runs/conversation-exporter/run_client.py --client codex --
```

Start Claude Code with:

```text
/usr/bin/python3 /home/jhan/workspace/ai-runs/conversation-exporter/run_client.py --client claude --
```

Arguments after `--` pass unchanged to the client. The launcher uses a validated absolute client executable from `installation.json`. For Codex it selects the approved Codex home from that manifest. It preserves the terminal streams and signal handling. It returns the client's exit status.

After client exit, the launcher runs `check_archive.py --status` and displays problems in the user's terminal. This catches an untrusted hook that never ran. Limit the status subprocess to 5 seconds. A timeout, nonzero status, or missing program produces a visible warning. An unavailable launcher fails visibly before starting the client. It must not silently fall back to an unchecked launch.

Keep this pilot launcher after the pilot as the automatic terminal warning path. There is no separate background monitor in this design. If Jibin declines the launcher, automatic terminal failure reporting is outside the accepted coverage.

For direct launches, including agents' `claude -p` runs, nobody automatically runs the status command. Their failures appear in a later launcher status check or when Jibin invokes the command manually. Hooks still record diagnostics when possible. This limitation applies after the pilot too. The status program emits no model context.

A crash after Markdown replacement but before health metadata updates is recoverable: the next status check reads the Markdown header. A stale health entry must not replace a newer archive.

## Validation and rollout

The implementation phase must pass these cases with sanitized fixtures and short actual conversations:

- Two turns preserve both questions and answers. Progress appears once. Repeated events do not change message content or counts.
- Two identical consecutive questions and answers remain separate turns. Delayed transcript writes reconcile supplements without duplication or disappearance.
- Slash command, shell input, queued human prompt, notification, peer message, pasted image, and interruption follow the reader tables.
- Compaction, resume, root fork, rewind, parallel tool activity, and source truncation preserve the intended archive or produce an explicit refusal to replace it.
- Repair a stopped archive caused by rewrite and one caused by an unresolved supplement. Verify the old revision byte-for-byte, the new transcript text, retained revision links, and recovery from interruptions at each repair step.
- Built-in child sessions are excluded. Direct Claude `-p` sessions are included.
- Missing path, malformed input, unsupported version/records, and zero-visible-message parses preserve the last good file.
- A missing script, bad argument, and exporter exception produce empty stdout and status 0 through the wrapper. Actual client tests prove prompts proceed and turns end normally.
- A Codex session using `workspace-write`, with its working directory outside the archive tree, must update the archive and lock files. An injected exporter diagnostic must reach the configured log. Inspect actual files and their permissions; exit status 0 alone is insufficient.
- A refused archive write preserves existing files and produces a visible failure through the pilot launcher status check. Test refusal of the log path too. Do not rely on hook stderr as the only evidence.
- Overlapping invocations, cross-host NFS locking, lock timeout, full disk, cancellation, and crashes before/after replacement leave a recoverable archive.
- Measure user-visible delay for each prompt and answer, including a missing current message at hook time. Verify no flush wait at prompt submission and at most 0.10 seconds of flush wait at Stop.
- Long-session tests measure full elapsed time, including interpreter start, lock, read, parse, and NFS writes. Parsing time alone is insufficient.
- Unicode, multiline text, code fences, attachments, timestamps, and private file modes are correct.
- The launcher shows a warning for untrusted/skipped hooks, failed export, missing status program, and inaccessible archive storage.

Rollout order:

1. Audit effective configuration, client versions, interpreter paths, and transcript schemas on the pilot host. Record scope in `installation.json`.
2. Implement readers, renderer, wrapper registration, status command, and pilot launcher. Capture the missing fixtures above. Save reproducible evidence with the implementation.
3. Run manual exports into a temporary directory. Validate safety behavior and performance there.
4. Jibin chooses whether to start the pilot clients through the launcher commands above. Record the resulting failure-notification coverage. Install only the pilot registrations alongside the old Claude saver. Use separate output destinations. Confirm the host gate skips an unapproved host before accessing the exporter.
5. Jibin reviews and trusts each new Codex definition through `/hooks`. Changed definitions require renewed trust. Do not bypass this step. Trust storage across homes has not been tested, so treat every approved home as requiring its own trust check [Ref1].
6. Run one actual `Stop` in each client. For Codex, use `workspace-write` from a working directory outside the archive tree, such as `/home/jhan/workspace/random`. Confirm changes to the archive and lock, and force a diagnostic to verify log access. Inspect permissions and check status through the pilot launcher. Registration and successful command exit are not proof of write access.
7. Test the remaining events, delayed writes, `-p`, resume, compaction, and failure injection. Keep the old saver until comparisons pass.
8. Expand through explicit approved-host and Codex-home entries. Merge a copy per home. Repeat trust and execution checks for each home.
9. Remove only the old Claude answer-saving registration after every host that relied on it is covered or explicitly excluded from migration. Preserve historical answers and the unrelated session-start helper.

## Checks completed during design review

The worker parsed the registration example as JSON and checked its shell syntax. Isolated Python fixtures exercised the extracted command with a missing script, invalid argument, exception, and successful execution. Every case returned status 0 with empty stdout. Each failure produced the wrapper warning. A simulated unapproved hostname skipped the exporter with no output.

These checks used temporary fixture scripts in place of the proposed exporter. No real client hook ran. The exporter, launcher, status command, transcript fixtures, and NFS failure tests remain unimplemented.

## Remaining limits

This design does not promise capture after a forced process kill, machine failure, missing transcript, or unresolved rewrite. It cannot recover history removed before installation. A supplement with unknown correspondence can stop later replacements until repaired.

Codex hook sandbox behavior is an unresolved installation gate. If archive, lock, or log writes are refused, stop the Codex rollout and report the denied paths. Preserve existing archives. The wrapper still returns success so ordinary conversation can continue. The pilot launcher reports missing or stale output even when the hook cannot write its log. Without that launcher, failure visibility retains the direct-launch limitation above.

Do not add folders that the sandbox permits commands to write to, broaden permissions, or disable sandboxing as part of installation. Any sandbox configuration change is a separate decision for Jibin after the denied operation is demonstrated. Retest the same outside-directory scenario after an approved remedy. Until it passes, do not report Codex archiving as enabled or validated.

Reader classification, event correlation, rewind behavior, sandbox access, NFS locking, and runtime budgets remain implementation gates. Documentation and surveys do not replace those tests. No optional raw transcript copy is included in the first version.

## References

- [Ref1] [Codex hooks](https://learn.chatgpt.com/docs/hooks), checked 2026-12-07.
- [Ref2] [Claude Code hooks reference](https://code.claude.com/docs/en/hooks), checked 2026-12-07.
- [Ref3] [Claude Code session management](https://code.claude.com/docs/en/sessions), checked 2026-12-07.
- [Ref4] [Shared review record](./codex-claude-hook-design.md.review.md), session `20261207T205519Z-6b62dd`, rounds 1 through 3 reviewer evidence and references. This includes local configuration observations and transcript surveys. The worker read the survey scripts but has not repeated all survey measurements.

---
name: claude-answer-save-hook
description: "Global Claude Code Stop hook (installed 2026-12-04) appends every final answer to ~/workspace/ai-runs/claude-answers/<cwd basename>-<first 8 chars of session id>.md; also fires for headless `claude -p` runs"
metadata:
  node_type: memory
  type: project
  originSessionId: fdefdee5-88be-4438-ae99-5de21584a6f0
  modified: 2026-12-04T21:23:40.432Z
---

Since 2026-12-04 a Stop hook in `~/.claude/settings.json` runs `python3 /home/jhan/.claude/hooks/save-answer.py` after every answer. It appends the final answer text (`last_assistant_message`) under a time heading to one file per session: `~/workspace/ai-runs/claude-answers/<cwd basename>-<first 8 chars of session id>.md`, and prints `answer saved: <path>` through `systemMessage`.

- jhan asked whether a Stop hook can prompt "save or not" after each answer. It cannot: hooks have no terminal (Claude Code docs, hooks page). jhan chose "save always, print the file name" over a herdr helper pane and over a `decision: block` round trip (2026-12-04).
- The home is on NFS, so the hook applies on every host that shares `~/.claude`.
- The hook also fires for headless runs (`claude -p`), verified with one run. A batch of headless runs adds one file per run to the folder.
- Backup of the settings before the change: `~/.claude/settings.json.bak-20261204`.
- Not verified on 2026-12-04: that the `systemMessage` line shows in an interactive session, and that sessions already running at install time pick the hook up without a restart.

**Why:** jhan kept many herdr panes open only to re-read long answers; the file per session lets a pane be closed.
**How to apply:** when jhan asks where an earlier answer is, look in that folder first. Before a batch of `claude -p` runs, expect files there (or tell jhan). Related: [[herdr-restart-restore-agentsrv]], [[workspace-ai-runs-layout]].

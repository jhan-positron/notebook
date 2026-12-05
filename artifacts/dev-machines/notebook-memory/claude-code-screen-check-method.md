---
name: claude-code-screen-check-method
description: "How to check what the Claude Code screen really shows (herdr pane read, tmux test session), and the 2026-12-04 finding that the save-answer Stop hook line is shown in dim grey"
metadata:
  node_type: memory
  type: reference
  originSessionId: 68febf42-3e0d-4cef-bb27-1a95f9016ce0
  modified: 2026-12-05T03:46:02.338Z
---

Learned 2026-12-04 on claude-dev-eros, Claude Code 2.1.337, `tui: fullscreen`.

- The user runs Claude Code inside herdr (a terminal workspace manager).
  `herdr pane read --source recent --lines 400 "$HERDR_PANE_ID"` returns the
  text of the pane of the running session. Add `--format ansi` for colors.
  It is read only. Use it first when the user says "I do not see X on screen".
- A test session for screen checks: `tmux -L <name> new-session -d` with
  `env -i HOME=... PATH=... TERM=xterm-256color claude --model haiku`, then
  `tmux capture-pane -p` (and `-e` for colors). `env -i` matters: with the
  `HERDR_*` variables the SessionStart hook (`~/.claude/hooks/herdr-agent-state.sh`)
  reports the test session as the session of the user's pane.
- Do not start the test session under the scratchpad. `/tmp` is a git
  repository (`/tmp/.git` exists), so the trust prompt covers all of `/tmp`.
  Use a new folder under `~/workspace/ai-runs/` (trusted through
  `~/workspace`), and remove the folder, its answer files and its transcripts
  afterwards. An entry for the folder stays in `~/.claude.json`.

Finding of that day: the Stop hook `~/.claude/hooks/save-answer.py` (installed
2026-12-04, saves each final answer to
`~/workspace/ai-runs/claude-answers/<folder>-<session id, 8 chars>.md`) works.
Claude Code shows its `systemMessage` as `⎿  Stop says: answer saved: <file>`
in dim grey, directly under the answer and above the "Worked for" line. The
user had overlooked that line. ANSI color codes inside `systemMessage` are
kept on screen (tested with bold yellow). The hook was not changed that day.

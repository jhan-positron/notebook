---
name: skill-install-locations
description: where a user skill must be copied so that both Claude Code and Codex load it; the per-host Codex home folders link their skills entry to ~/.codex/skills
metadata:
  node_type: memory
  type: reference
  originSessionId: 5cdb2f5a-f175-4618-b8b7-827fa31cf48c
  modified: 2026-12-02T20:41:58.624Z
---

A user skill for both tools is two plain copies, kept byte-identical:
`~/.claude/skills/<name>/SKILL.md` and `~/.codex/skills/<name>/SKILL.md`.
Neither skills folder is in a git work tree, so an overwrite has no history
to fall back on. Checked 2026-12-02 from the claude-dev container on dev-eros
(host name claude-dev-eros).

- jhan's request "install the new skill at both codex and claude"
  (2026-12-02) meant these two files.
- On claude-dev-eros, `CODEX_HOME` is `~/codex-home-claude-dev-eros`. 18
  folders named `~/codex-home-<host>` exist. In 17 of them `skills` is a link
  to `~/.codex/skills`, so one copy under `~/.codex/skills` serves all 17.
- `~/codex-home-claude-agentsrv` had no `skills` entry on 2026-12-02. Codex
  with that home folder gets none of these skills. Not changed; say so when a
  skill install must reach Codex in the agentsrv container.
- A running Claude Code session loaded a replaced SKILL.md (text and listed
  description) without a restart on 2026-12-02. Codex was not tested.
- Check with a copy by `cp`, then `sha256sum` on both files, then
  `python3 ~/.codex/skills/.system/skill-creator/scripts/quick_validate.py <skill folder>`
  (it checks only the name and description block).

Related: [[plain-english-inspection-tools]], [[dev-host-choice-2026-11-27]].

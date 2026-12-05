---
name: shell-cd-prints-file-list
description: "On the agent machine every cd in a Bash tool command prints the file list of the target folder (a hook of the shell profile); a cd to /tmp printed about 1,100 lines; use absolute paths, git -C and ninja -C"
metadata:
  type: reference
---

Seen on 2026-11-30 (muse-glimmer session, agent machine claude-agentsrv), and once before the same day in the
mechanism work.

- A `cd <dir>` inside a Bash tool command prints the title escape and the full file list of `<dir>` before the
  output of the command. `cd /tmp && python3 ...` put about 1,100 file names into the tool result.
- The harness also resets the folder after each command, so the `cd` gains nothing.

**How to apply:** do not use `cd` in a command. Pass absolute paths. Use `git -C <tree>`, `ninja -C <dir>`,
`cmake --build <dir>`, and `python3 <absolute script>`. Inside an ssh command for another machine a `cd` is fine.
A script that needs a working folder sets it itself.

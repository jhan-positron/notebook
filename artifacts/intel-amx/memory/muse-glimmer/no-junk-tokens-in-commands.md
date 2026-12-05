---
name: no-junk-tokens-in-commands
description: My lesson of 2026-12-04 - a meaningless token in a shell command got two commands denied by the auto mode classifier; write only tokens with a purpose, and do not retry a denied command nearly unchanged
metadata:
  type: feedback
---

On 2026-12-04 the permission classifier of the auto mode denied two of my shell commands after one command held a meaningless token (a stray word that did nothing).

**Why:** a command with a part that has no purpose looks like an attempt to hide something, and the denial then also hits the next similar command.

**How to apply:** every token of a command has a purpose that the description names. After a denial, do not send nearly the same command again: change the approach or say what was denied.

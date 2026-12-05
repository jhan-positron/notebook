---
name: skill-extension-test-recipe
description: "How to test an edit that widens a skill to new input types - forced old-text baseline, trigger test read from the sub-agent record, and my lesson that a mapping paragraph plus few rules is enough (explain-script, named explain-bash until 2026-12-02)"
metadata:
  node_type: memory
  type: reference
  originSessionId: 5f1faabf-523f-4fe1-ab43-070ae0687d04
  modified: 2026-12-02T02:21:29.799Z
---

Recipe from the extension of the skill explain-bash on 2026-12-01 (bash rules kept, sections for Python, Makefile and CMake added). jhan had it renamed to `explain-script` on 2026-12-02: folders `~/.claude/skills/explain-script` and `~/.codex/skills/explain-script`. The workspace folder, the notebook snapshots and the memory notes of the project titan-cache-perf-crb keep the old name, because they record past work. Workspace: `~/workspace/ai-runs/explain-bash-extend-20261201/` (`gen_page.py`, `summary.json`, `cases.json`, `variants/`, `runs/`). For review skills use [[skill-replay-harness]] instead.

**Body test (does the text give better answers).** One fresh sub-agent per file and per skill text. The prompt says: read this one `SKILL.md` copy, follow it, do not call the Skill tool, write the answer to a file. The old text is run on the new input types too. Blind folder names for the texts (k7, m3, ...) keep the agent from guessing which one is new. Grade each answer against the source file with a short list of facts.

**Trigger test (does the agent pick the skill by itself).** Spawn a sub-agent with only the request, as a user types it, on a file that the body test did not use. Add one control request that must not pick the skill. Then read the record of the sub-agent: `~/.claude/projects/<project>/<session id>/subagents/agent-a<agent name>-*.jsonl`. A `tool_use` block with `name` "Skill" and `input.skill` shows the pick. The last assistant text block is the answer. A sub-agent sees the edited description as soon as the installed file changes.

**My lesson (my reading, not a rule from jhan).** The existing rules carried over to the new file types once one paragraph said how to read them ("command" = statement, make rule, CMake call). A first draft with 19 extra rules made answers up to 92 % longer and its sentences appeared in answers. The installed text keeps 4 rules, each for a case where the old rules give the wrong structure. So: write the mapping first, test, and add a rule only for a difference that a test answer shows.

**Limits seen.** One run per cell is weak: the same rules gave 975 to 1,406 words on one bash file in 4 runs. Fact lists did not separate old and new text (38 of 39 both), the structure of the answers did.

**How to apply:** after such an edit follow [[skill-copies-claude-codex-notebook]] (backup, Codex copy, `agents/openai.yaml` blurb of 25 to 64 characters, description limit).

---
name: tron-constant-spelling-conflict
description: Two skills contradict on constant names in tron shared files (file's own spelling against NAME_<value>); I followed the reviewer rule in the K-row prefetch PR and reported the conflict to jhan on 2026-12-05
metadata:
  type: project
---

The cpp-coding-guide skill asks for uppercase constants with the value as suffix (`PREFETCH_ROWS_AHEAD_8`) in every file. The folks-code-review skill records jhan's decision of 2026-10-06: new or moved code in a shared file matches that file's spelling, and `NAME_<value>` constants stay in the AMX kernel files (amx_attn.cpp, amx_attn_iface.hpp).

**What I did:** in `h/tron/models/self_attention.hpp` (a shared file) the K-row prefetch PR uses `prefetch_rows_ahead` and `row_bytes`, the spelling of that file. Reason: the decision of 2026-10-06 is the more specific rule and comes from the reviewers' record.

**How to apply:** in a tron shared file follow the file's spelling. In the AMX kernel files use the suffix form. I reported the conflict to jhan in the final report of 2026-12-05 and flagged the cpp-coding-guide text for cleanup. Whether he changes the skill is his choice. Check this note against his answer before using it.

Related: [[skill-copies-claude-codex-notebook]].

# Claude Skills Artifacts

Preserved personal Claude Code skill definitions (mutable home-dir storage).
Mirrors: edit the canonical skill, refresh here on the next handoff run.

- `explain-diff-html/SKILL.md` — canonical `delphi-3af6:/home/jhan/.claude/skills/explain-diff-html/SKILL.md` — installed personal skill (explain-diff-html). (handoff: claude_20260622-20260726_check-for-previous-sessions.md)
- `explain-diff-notion/SKILL.md` — canonical `delphi-3af6:/home/jhan/.claude/skills/explain-diff-notion/SKILL.md` — installed personal skill (explain-diff-notion). (handoff: claude_20260622-20260726_check-for-previous-sessions.md)
Moved on 2026-12-04: the canonical folder `~/.claude/skills/explain-bash/` was renamed to `explain-script/` on 2026-12-02, and the mirror folder followed with `git mv`. The `explain-bash/` entry below is history. The current entry is in the 2026-12-04 batch at the end of this file.

- `explain-bash/SKILL.md` — canonical `claude-agentsrv:/home/jhan/.claude/skills/explain-bash/SKILL.md` — installed personal skill (explain-bash: plain-English explanation of shell scripts/commands). (handoff: claude_20260815_create-bash-script-explainer-skill.md)
- `CLAUDE.md` — canonical `claude-agentsrv:/home/jhan/.claude/CLAUDE.md` — the user's global Claude Code instruction file (workspace layout, machine rules, English rules import, coding rules). Registered 2026-09-18. (handoffs: claude_20260912_claude-md-duplication-with-plain-english-skill.md)

## Batch: 2026-10-16 SCOPE:auto run (Claude, claude-agentsrv)

Registered by the 2026-10-16 `SCOPE: auto` handoff run of claude-handoff-generation-prompt.md. `claude-agentsrv` is the podman container on the dev server `agentsrv` (same home directory). Repo path -> canonical path (bytes). Canonical -> repo; edit the canonical file first.

- `PR-description/SKILL.md` -> `claude-agentsrv:/home/jhan/.claude/skills/PR-description/SKILL.md` (11745 bytes). Installed personal skill (PR-description). (handoff: [claude_20261013_pr-4868-description-trim.md](../../handoffs/claude_20261013_pr-4868-description-trim.md))
- `PR-description/evals/evals.json` -> `claude-agentsrv:/home/jhan/.claude/skills/PR-description/evals/evals.json` (1604 bytes). Installed personal skill (PR-description). (handoff: [claude_20261013_pr-4868-description-trim.md](../../handoffs/claude_20261013_pr-4868-description-trim.md))
- `PR-description/references/example-how-to-review.md` -> `claude-agentsrv:/home/jhan/.claude/skills/PR-description/references/example-how-to-review.md` (2807 bytes). Installed personal skill (PR-description). (handoff: [claude_20261013_pr-4868-description-trim.md](../../handoffs/claude_20261013_pr-4868-description-trim.md))
Moved on 2026-11-25: the canonical folder `~/.claude/skills/Wade-code-review/` was renamed to `folks-code-review/` on 2026-11-19, and the mirror folder followed with `git mv`. The 10 `Wade-code-review/` entries below are history. The current entries are in the 2026-11-25 batch at the end of this file.

- `Wade-code-review/SKILL.md` -> `claude-agentsrv:/home/jhan/.claude/skills/Wade-code-review/SKILL.md` (79222 bytes). Installed personal skill (Wade-code-review). (handoff: [claude_20261005-20261006_wade-code-review-skill-for-pr4557.md](../../handoffs/claude_20261005-20261006_wade-code-review-skill-for-pr4557.md))
- `Wade-code-review/agents/openai.yaml` -> `claude-agentsrv:/home/jhan/.claude/skills/Wade-code-review/agents/openai.yaml` (313 bytes). Installed personal skill (Wade-code-review). (handoff: [claude_20261005-20261006_wade-code-review-skill-for-pr4557.md](../../handoffs/claude_20261005-20261006_wade-code-review-skill-for-pr4557.md))
- `Wade-code-review/references/check15/prose.py` -> `claude-agentsrv:/home/jhan/.claude/skills/Wade-code-review/references/check15/prose.py` (1262 bytes). Installed personal skill (Wade-code-review). (handoff: [claude_20261006-20261007_wade-code-review-skill-from-wades-pr-reviews.md](../../handoffs/claude_20261006-20261007_wade-code-review-skill-from-wades-pr-reviews.md))
- `Wade-code-review/references/check15/spell.py` -> `claude-agentsrv:/home/jhan/.claude/skills/Wade-code-review/references/check15/spell.py` (1609 bytes). Installed personal skill (Wade-code-review). (handoff: [claude_20261006-20261007_wade-code-review-skill-from-wades-pr-reviews.md](../../handoffs/claude_20261006-20261007_wade-code-review-skill-from-wades-pr-reviews.md))
- `Wade-code-review/references/check15/step5.py` -> `claude-agentsrv:/home/jhan/.claude/skills/Wade-code-review/references/check15/step5.py` (1861 bytes). Installed personal skill (Wade-code-review). (handoff: [claude_20261006-20261007_wade-code-review-skill-from-wades-pr-reviews.md](../../handoffs/claude_20261006-20261007_wade-code-review-skill-from-wades-pr-reviews.md))
- `Wade-code-review/references/check15/width.py` -> `claude-agentsrv:/home/jhan/.claude/skills/Wade-code-review/references/check15/width.py` (1238 bytes). Installed personal skill (Wade-code-review). (handoff: [claude_20261006-20261007_wade-code-review-skill-from-wades-pr-reviews.md](../../handoffs/claude_20261006-20261007_wade-code-review-skill-from-wades-pr-reviews.md))
- `Wade-code-review/references/pr4557-misses.md` -> `claude-agentsrv:/home/jhan/.claude/skills/Wade-code-review/references/pr4557-misses.md` (13822 bytes). Installed personal skill (Wade-code-review). (handoff: [claude_20261005-20261006_wade-code-review-skill-for-pr4557.md](../../handoffs/claude_20261005-20261006_wade-code-review-skill-for-pr4557.md))
- `Wade-code-review/references/procedures.md` -> `claude-agentsrv:/home/jhan/.claude/skills/Wade-code-review/references/procedures.md` (105059 bytes). Installed personal skill (Wade-code-review). (handoff: [claude_20261005-20261006_wade-code-review-skill-for-pr4557.md](../../handoffs/claude_20261005-20261006_wade-code-review-skill-for-pr4557.md))
- `Wade-code-review/references/wade-corpus.md` -> `claude-agentsrv:/home/jhan/.claude/skills/Wade-code-review/references/wade-corpus.md` (5684 bytes). Installed personal skill (Wade-code-review). (handoff: [claude_20261006-20261007_wade-code-review-skill-from-wades-pr-reviews.md](../../handoffs/claude_20261006-20261007_wade-code-review-skill-from-wades-pr-reviews.md))
- `Wade-code-review/references/wade-style.md` -> `claude-agentsrv:/home/jhan/.claude/skills/Wade-code-review/references/wade-style.md` (27917 bytes). Installed personal skill (Wade-code-review). (handoff: [claude_20261006-20261007_wade-code-review-skill-from-wades-pr-reviews.md](../../handoffs/claude_20261006-20261007_wade-code-review-skill-from-wades-pr-reviews.md))
- `cpp-coding-guide/SKILL.md` -> `claude-agentsrv:/home/jhan/.claude/skills/cpp-coding-guide/SKILL.md` (2577 bytes). Installed personal skill (cpp-coding-guide). (handoff: [claude_20261014_pr4901-questions-txt-directives.md](../../handoffs/claude_20261014_pr4901-questions-txt-directives.md))
- `simplify-cpp-comments/SKILL.md` -> `claude-agentsrv:/home/jhan/.claude/skills/simplify-cpp-comments/SKILL.md` (4903 bytes). Installed personal skill (simplify-cpp-comments). (handoff: [claude_20261014_pr4901-questions-txt-directives.md](../../handoffs/claude_20261014_pr4901-questions-txt-directives.md))

## Codex handoff preservation — 2026-11-02

Prepared from the active Codex home on claude-agentsrv. The review report records the approval decision for this batch. Copied current source files can postdate the historical review conclusions.

This approved topic contains 1 files, 0.012 MiB. The report and companion inventories list every left-behind file. Files above 5 MiB remain at their original locations unless separately approved.

Left behind in this batch:

- `claude-agentsrv:/home/jhan/workspace/intel-AMX/rampup/operand-B.html`: left behind (content conflict: retain repository contents section from 71fc29c pending user decision), 76093 bytes.

- `PR-description/SKILL.md` -> `claude-agentsrv:/home/jhan/.claude/skills/PR-description/SKILL.md` (12139 bytes). registered artifact.
  Related handoffs: [codex_20261018_review-pr5015-using-skills.md](../../handoffs/codex_20261018_review-pr5015-using-skills.md).

## Batch: 2026-11-02 SCOPE:auto run (Claude, claude-agentsrv)

Registered by the 2026-11-02 `SCOPE: auto` handoff run of claude-handoff-generation-prompt.md. `claude-agentsrv` is the podman container on the dev server `agentsrv` (same home directory, same files). Repo path -> canonical path (bytes). Canonical -> repo; edit the canonical file first. Canonical root mapping as before: `claude-agentsrv:/home/jhan/.claude/skills/` -> the topic root.

Covers 1 handoff(s) of 2026-10-16 to 2026-11-02 (see "Related" on each entry). Preserved: 1 files, 0.01 MiB in this topic. Left behind by rule 4 of the prompt for the handoffs of this topic, one reason per file (full per-file inventories in the `.lineage.md` companions named under each report page):

- (no value used): 16144 files
- (scratch directory >60 files, decide at gate): 14670 files
- (provenance): 4700 files
- (size): 38 files
- (provenance: campaign log): 26 files
- (duplicate (held by tests-*.txt)): 20 files
- (provenance: raw workflow output): 8 files
- (scratchpad file not named in the handoff): 7 files
- (regenerable: render check PNG): 4 files
- `no value used` = files under `leaves/` result trees. `scratch directory >60 files` = agent batch trees under session scratchpads. `provenance` = server logs, client streams, .done markers, binaries, raw workflow outputs, subagent journals. `size` = files above 5 MiB. `regenerable: render check PNG` = PNG renders of inline-SVG pages. `scratchpad file not named in the handoff` = files of directory-listed session scratchpads that no handoff names individually. `duplicate` = a copy already held elsewhere (named). `pdftotext extract of a vendor manual`, `text dump of a preserved page`, `directory listing` = rebuilt in minutes from the PDF, the page, or the tree.

### All files of this batch

Repo path -> canonical path (bytes). `origin:` = the session-store or scratchpad path a relocated file was copied from (history only, never fetched again).

Related: [claude_20261020-20261022_pr-5047-perf-regression-vs-pr-4956.md](../../handoffs/claude_20261020-20261022_pr-5047-perf-regression-vs-pr-4956.md)

- `ben-review/SKILL.md` -> `claude-agentsrv:/home/jhan/.claude/skills/ben-review/SKILL.md` (14220 bytes)

## Codex handoff preservation, 2026-11-20

Each path below is relative to this topic. Original files are on claude-agentsrv unless a different host is given.

- `CLAUDE.md` -> `claude-agentsrv:/home/jhan/.claude/CLAUDE.md` (8311 mirror bytes).
- `cpp-coding-guide/SKILL.md` -> `claude-agentsrv:/home/jhan/.claude/skills/cpp-coding-guide/SKILL.md` (4831 mirror bytes).

### Related handoffs


## Batch: 2026-11-25 SCOPE:auto run (Claude, claude-agentsrv)

Registered by the 2026-11-25 `SCOPE: auto` handoff run of claude-handoff-generation-prompt.md. `claude-agentsrv` is the podman container on the dev server `agentsrv` (same home directory, same files). Repo path -> canonical path (bytes). Canonical -> repo; edit the canonical file first. `<skill>/` -> `claude-agentsrv:/home/jhan/.claude/skills/<skill>/`. `CLAUDE.md` -> `claude-agentsrv:/home/jhan/.claude/CLAUDE.md`. `folks-code-review/` is the former `Wade-code-review/`: the canonical folder was renamed on 2026-11-19, and this batch moved the mirror folder with `git mv` and then copied the 10 canonical files over it (4 of them had changed).

Refreshed from their canonical files on 2026-11-25 (registered earlier, content changed since): `CLAUDE.md`, `cpp-coding-guide/SKILL.md`, `explain-bash/SKILL.md`.

Covers 2 handoff(s) written or updated on 2026-11-25 (see "Related" on each entry). Preserved: 14 files, 0.31 MiB in this topic. Files of these handoffs that were not copied, one reason per file (the per-file inventories are in the `.lineage.md` companions named under each report page):

- (scratchpad file not named in the handoff): 306 files
- (no value used: empty file): 75 files
- (pre-edit copy of a file preserved at its current state): 25 files
- held back at the gate (identity capture or raw export, no explicit yes): 6 files

Reason names: `provenance` = logs, compiled binaries, .pyc files, raw workflow outputs and other rule-4 classes of the prompt. `size` = a file above 5 MiB. `regenerable` = a command rebuilds the file. `duplicate (<repo path>)` = the same bytes are already held at that repo path. `vendor material` and `private configuration` = not copied while the repository is public. `held back at the gate` = identity captures of machines (firmware, DMI, sudo rules, process lists) and raw exports of private sources, proposed at the gate and not approved by an explicit yes.

### All files of this batch

Repo path -> canonical path (bytes). `origin:` = the session-store or scratchpad path a relocated file was copied from (history only, never fetched again).

Related: [claude_20261119-20261120_tron-pr-5022-review-comment-authorship.md](../../handoffs/claude_20261119-20261120_tron-pr-5022-review-comment-authorship.md)

- `folks-code-review/SKILL.md` -> `claude-agentsrv:/home/jhan/.claude/skills/folks-code-review/SKILL.md` (92363 bytes)
- `folks-code-review/agents/openai.yaml` -> `claude-agentsrv:/home/jhan/.claude/skills/folks-code-review/agents/openai.yaml` (340 bytes)
- `folks-code-review/references/check15/prose.py` -> `claude-agentsrv:/home/jhan/.claude/skills/folks-code-review/references/check15/prose.py` (1262 bytes)
- `folks-code-review/references/check15/spell.py` -> `claude-agentsrv:/home/jhan/.claude/skills/folks-code-review/references/check15/spell.py` (1609 bytes)
- `folks-code-review/references/check15/step5.py` -> `claude-agentsrv:/home/jhan/.claude/skills/folks-code-review/references/check15/step5.py` (1861 bytes)
- `folks-code-review/references/check15/width.py` -> `claude-agentsrv:/home/jhan/.claude/skills/folks-code-review/references/check15/width.py` (1238 bytes)
- `folks-code-review/references/pr4557-misses.md` -> `claude-agentsrv:/home/jhan/.claude/skills/folks-code-review/references/pr4557-misses.md` (13822 bytes)
- `folks-code-review/references/procedures.md` -> `claude-agentsrv:/home/jhan/.claude/skills/folks-code-review/references/procedures.md` (113157 bytes)
- `folks-code-review/references/wade-corpus.md` -> `claude-agentsrv:/home/jhan/.claude/skills/folks-code-review/references/wade-corpus.md` (6224 bytes)
- `folks-code-review/references/wade-style.md` -> `claude-agentsrv:/home/jhan/.claude/skills/folks-code-review/references/wade-style.md` (27917 bytes)
- `tron-code-review/SKILL.md` -> `claude-agentsrv:/home/jhan/.claude/skills/tron-code-review/SKILL.md` (19702 bytes)

Related: [claude_20261120_plain-english-skill-inspection-report.md](../../handoffs/claude_20261120_plain-english-skill-inspection-report.md)

- `plain-english-experiment/SKILL.md` -> `claude-agentsrv:/home/jhan/.claude/skills/plain-english-experiment/SKILL.md` (10877 bytes)
- `plain-english-experiment/scripts/check_lengths.py` -> `claude-agentsrv:/home/jhan/.claude/skills/plain-english-experiment/scripts/check_lengths.py` (13434 bytes)
- `synced/9f692352-f26b-4069-97fb-0917798e6ccb_c26b559e-a9e0-4e4b-8012-0fe688c7d709/skill-creator/eval-viewer/generate_review.py` -> `claude-agentsrv:/home/jhan/.claude/skills/synced/9f692352-f26b-4069-97fb-0917798e6ccb_c26b559e-a9e0-4e4b-8012-0fe688c7d709/skill-creator/eval-viewer/generate_review.py` (21963 bytes)


## Batch: 2026-12-04 SCOPE:auto run (Claude, claude-dev-eros)

Registered by the 2026-12-04 `SCOPE: auto` handoff run of claude-handoff-generation-prompt.md. `claude-dev-eros` is the podman container on the dev server `dev-eros`, where Claude Code runs since 2026-11-27. It mounts the same home directory as `claude-agentsrv`, so a canonical path that an earlier batch wrote with the host name `claude-agentsrv:` or `agentsrv:` under `/home/jhan` names the same file. `/tmp` is not shared between the two containers. Repo path -> canonical path (bytes). Canonical -> repo; edit the canonical file first.

Mappings used by the new files of this batch (repo prefix -> canonical prefix, files):

- `explain-script/` -> `claude-dev-eros:/home/jhan/.claude/skills/explain-script/` (1 file)
- `plain-english/` -> `claude-dev-eros:/home/jhan/.claude/skills/plain-english/` (1 file)
- `report-investigation/` -> `claude-dev-eros:/home/jhan/.claude/skills/report-investigation/` (1 file)

`explain-script/` is the former `explain-bash/`: the canonical folder was renamed on 2026-12-02, and this batch moved the mirror folder with `git mv` and then copied the canonical file over it.

Refreshed from their canonical files on 2026-12-04 (registered earlier, content changed since): `CLAUDE.md`, `plain-english-experiment/SKILL.md`.

Covers 3 handoff(s) written or updated on 2026-12-04 (see "Related" on each entry). Preserved: 3 files, 0.01 MiB in this topic. Files of these handoffs that were not copied, one reason per file (the per-file inventories are in the `.lineage.md` companions named under each report page):

- (provenance): 4114 files
- (no value used: empty file): 1644 files
- (provenance: raw per-run capture of the engine process (server log, stats dump, memory map, thread list) or a unit-test log; the run record beside the logs folder holds the measured lines): 1012 files
- (size): 343 files
- (provenance: raw tool output above 1 MiB reached by a folder walk, not named in the handoff; a readout or summary file holds its values): 230 files
- (provenance: tool output of the session store): 68 files
- (private configuration: not copied into a public repository): 51 files
- (provenance: compiled binary): 38 files
- (pre-edit copy of a file preserved at its current state): 11 files
- held back at the gate (load snapshot that names the accounts of other users of the machine, no explicit yes): 10 files
- (duplicate (source or compiler output of the private tron repository at a commit the handoff names)): 5 files
- (on delphi-3b35: directory or size not recorded, not fetched): 4 files
- (vendor material: downloaded vendor document, SOURCES.txt beside it names the link; not copied into a public repository): 4 files
- (on andoria-07: directory or size not recorded, not fetched): 2 files
- (regenerable: file of a skill that Claude Code syncs from its skill store): 1 files

Reason names: `provenance` = logs, compiled binaries, .pyc files, raw per-run captures of the engine processes (`l2/logs/`), raw workflow outputs and other rule-4 classes of the prompt. `size` = a file above 5 MiB. `regenerable` = a command rebuilds the file. `duplicate (<repo path>)` = the same bytes are already held at that repo path. `vendor material` and `private configuration` = not copied while the repository is public. `held back at the gate` = load snapshots that name the accounts of other users, files with an internal IP address, an email address or a share key of a published page, raw exports of private sources and process lists; proposed at the gate and not approved by an explicit yes.

### All files of this batch

Repo path -> canonical path (bytes). `origin:` = the session-store or scratchpad path a relocated file was copied from (history only, never fetched again).

Related: [claude_20261201-20261202_explain-bash-skill-for-python-makefile-cmake.md](../../handoffs/claude_20261201-20261202_explain-bash-skill-for-python-makefile-cmake.md)

- `explain-script/SKILL.md` -> `claude-dev-eros:/home/jhan/.claude/skills/explain-script/SKILL.md` (3544 bytes)

Related: [claude_20261202_report-investigation-skill-through-pyramid-lens.md](../../handoffs/claude_20261202_report-investigation-skill-through-pyramid-lens.md)

- `report-investigation/SKILL.md` -> `claude-dev-eros:/home/jhan/.claude/skills/report-investigation/SKILL.md` (4778 bytes)

Related: [claude_20261203-20261204_prompt-echo-rule-in-global-memory.md](../../handoffs/claude_20261203-20261204_prompt-echo-rule-in-global-memory.md)

- `plain-english/SKILL.md` -> `claude-dev-eros:/home/jhan/.claude/skills/plain-english/SKILL.md` (6471 bytes)


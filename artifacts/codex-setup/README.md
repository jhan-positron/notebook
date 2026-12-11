# Preserved Codex setup files

## Short version

These are mirrors of personal instruction files and setup recipes. Edit the canonical source first.


## Codex handoff preservation — 2026-09-18

Canonical files remain authoritative. This batch preserves authored documents, scripts, and compact audit results. Raw logs, source archives, binaries, and browser captures stay at their original locations.

HTML pages retain their canonical workspace evidence links. The mirrors preserve the authored pages but do not make the entire source and raw-data tree available offline. Historical installers require their recorded preconditions and paths.

| Preserved file | Canonical location | Purpose and related handoff |
|---|---|---|
| [shared-codex-skills/install-shared-skills.py](shared-codex-skills/install-shared-skills.py) | `claude-agentsrv:/home/jhan/workspace/random/shared-codex-skills/install-shared-skills.py` | Shared-skill installation recipe or required sibling input. Related: [codex_20260912-20260913_find-cpp-coding-guide-skill-files.md](../../handoffs/codex_20260912-20260913_find-cpp-coding-guide-skill-files.md). |
| [shared-codex-skills/test_shared_skills.py](shared-codex-skills/test_shared_skills.py) | `claude-agentsrv:/home/jhan/workspace/random/shared-codex-skills/test_shared_skills.py` | Shared-skill installation recipe or required sibling input. Related: [codex_20260912-20260913_find-cpp-coding-guide-skill-files.md](../../handoffs/codex_20260912-20260913_find-cpp-coding-guide-skill-files.md). |
| [shared-codex-skills/share-skills.py](shared-codex-skills/share-skills.py) | `claude-agentsrv:/home/jhan/workspace/random/shared-codex-skills/share-skills.py` | Shared-skill installation recipe or required sibling input. Related: [codex_20260912-20260913_find-cpp-coding-guide-skill-files.md](../../handoffs/codex_20260912-20260913_find-cpp-coding-guide-skill-files.md). |
| [shared-codex-skills/verify-discovery.py](shared-codex-skills/verify-discovery.py) | `claude-agentsrv:/home/jhan/workspace/random/shared-codex-skills/verify-discovery.py` | Shared-skill installation recipe or required sibling input. Related: [codex_20260912-20260913_find-cpp-coding-guide-skill-files.md](../../handoffs/codex_20260912-20260913_find-cpp-coding-guide-skill-files.md). |
| [shared-codex-skills/homes.json](shared-codex-skills/homes.json) | `claude-agentsrv:/home/jhan/workspace/random/shared-codex-skills/homes.json` | Shared-skill installation recipe or required sibling input. Related: [codex_20260912-20260913_find-cpp-coding-guide-skill-files.md](../../handoffs/codex_20260912-20260913_find-cpp-coding-guide-skill-files.md). |
| [shared-codex-skills/startup-expected-sha256](shared-codex-skills/startup-expected-sha256) | `claude-agentsrv:/home/jhan/workspace/random/shared-codex-skills/startup-expected-sha256` | Shared-skill installation recipe or required sibling input. Related: [codex_20260912-20260913_find-cpp-coding-guide-skill-files.md](../../handoffs/codex_20260912-20260913_find-cpp-coding-guide-skill-files.md). |
| [shared-codex-skills/jibin.bashrc.positron.proposed](shared-codex-skills/jibin.bashrc.positron.proposed) | `claude-agentsrv:/home/jhan/workspace/random/shared-codex-skills/jibin.bashrc.positron.proposed` | Shared-skill installation recipe or required sibling input. Related: [codex_20260912-20260913_find-cpp-coding-guide-skill-files.md](../../handoffs/codex_20260912-20260913_find-cpp-coding-guide-skill-files.md). |
| [skills/plain-english/SKILL.md](skills/plain-english/SKILL.md) | `claude-agentsrv:/home/jhan/.codex/skills/plain-english/SKILL.md` | Current shared personal skill instructions. Related: [codex_20260911_reimport-updated-plain-english-skill.md](../../handoffs/codex_20260911_reimport-updated-plain-english-skill.md). |
| [skills/cpp-coding-guide/SKILL.md](skills/cpp-coding-guide/SKILL.md) | `claude-agentsrv:/home/jhan/.codex/skills/cpp-coding-guide/SKILL.md` | Current shared personal skill instructions. Related: [codex_20260912_identify-codex-skill-equivalent.md](../../handoffs/codex_20260912_identify-codex-skill-equivalent.md). |

## Handoff preservation — 2026-09-20

Canonical means the original working copy. These files preserve the handoff-rule review and the installed skill wrapper. The historical installation did not record an exact upstream commit. The license is the full notice recovered from the installation transcript.

Root mappings: `handoff-prompt-20260919/` maps to `claude-agentsrv:/home/jhan/tmp/handoff-prompt-2026-09-19/`, except the explicit `review.md` mapping below. `skills/grill-with-docs/` maps to `claude-agentsrv:/home/jhan/codex-home-claude-agentsrv/skills/grill-with-docs/`, except the repository-primary license snapshot. The installed skill remains in its operational location.

- [`handoff-prompt-20260919/review.md`](handoff-prompt-20260919/review.md) — Review of preservation rules, including the later Claude response.
  - Canonical: `claude-agentsrv:/home/jhan/tmp/codex-review-claude-handoff-prompt-2026-09-19.md`
  - Related handoff: [codex_20260920_review-claude-handoff-plan.md](../../handoffs/codex_20260920_review-claude-handoff-plan.md)
  - generator: none (authored review)
  - input: none
  - input built by: none
  - sources: preserved failure analysis, comparison generator, and input table under `artifacts/intel-amx/`; temporary Git fixture left behind (missing on 2026-09-20). Exact paths and sizes are in the inventory.
  - regenerate: none
  - regenerate unverified (authored review; no generator)
  - inventory: [`review.md.lineage.md`](handoff-prompt-20260919/review.md.lineage.md)

- [`handoff-prompt-20260919/CHANGES.md`](handoff-prompt-20260919/CHANGES.md) — Prompt change rationale and adoption history.
  - Canonical: `claude-agentsrv:/home/jhan/tmp/handoff-prompt-2026-09-19/CHANGES.md`
  - Related handoff: [codex_20260920_review-claude-handoff-plan.md](../../handoffs/codex_20260920_review-claude-handoff-plan.md)

- [`handoff-prompt-20260919/VERIFY.md`](handoff-prompt-20260919/VERIFY.md) — Verification findings and accepted fixes.
  - Canonical: `claude-agentsrv:/home/jhan/tmp/handoff-prompt-2026-09-19/VERIFY.md`
  - Related handoff: [codex_20260920_review-claude-handoff-plan.md](../../handoffs/codex_20260920_review-claude-handoff-plan.md)

- [`handoff-prompt-20260919/review.md.lineage.md`](handoff-prompt-20260919/review.md.lineage.md) — Exact evidence inventory and explicit missing temporary-fixture limitation.
  - Canonical: `repository-primary authored lineage inventory`
  - Related handoff: [codex_20260920_review-claude-handoff-plan.md](../../handoffs/codex_20260920_review-claude-handoff-plan.md)

- [`skills/grill-with-docs/SKILL.md`](skills/grill-with-docs/SKILL.md) — installed third-party skill wrapper.
  - Canonical: `claude-agentsrv:/home/jhan/codex-home-claude-agentsrv/skills/grill-with-docs/SKILL.md`
  - Related handoff: [codex_20260919_install-grill-with-docs-skill.md](../../handoffs/codex_20260919_install-grill-with-docs-skill.md)

- [`skills/grill-with-docs/agents/openai.yaml`](skills/grill-with-docs/agents/openai.yaml) — required sibling invocation/display metadata.
  - Canonical: `claude-agentsrv:/home/jhan/codex-home-claude-agentsrv/skills/grill-with-docs/agents/openai.yaml`
  - Related handoff: [codex_20260919_install-grill-with-docs-skill.md](../../handoffs/codex_20260919_install-grill-with-docs-skill.md)

- [`skills/grill-with-docs/LICENSE`](skills/grill-with-docs/LICENSE) — required upstream copyright and permission notice.
  - Canonical: `repository-primary snapshot of the complete upstream license recorded in the installation transcript, line 50`
  - Related handoff: [codex_20260919_install-grill-with-docs-skill.md](../../handoffs/codex_20260919_install-grill-with-docs-skill.md)

Left behind: the temporary Git fixture used in the review was deleted after the check. Its outcome is recorded in the review and transcript. It cannot be restored as raw test output. The adopted prompt and its prior revision are already preserved in Git history.


## Codex handoff preservation — 2026-09-24

Short version: Preserved the approved authored outputs and compact validation records. Canonical means the original working copy. The user approved this batch and its listed relocation paths.

Root mapping additions: `skills/grilling/` and `skills/domain-modeling/` mirror the matching installed folders under `claude-agentsrv:/home/jhan/codex-home-claude-agentsrv/skills/`. These operational installations are not transcript scratch files. The dependency source is mattpocock/skills; the exact installed upstream revision was not recorded.

- `skills/grilling/SKILL.md` — installed skill dependency.
  - Canonical: `claude-agentsrv:/home/jhan/codex-home-claude-agentsrv/skills/grilling/SKILL.md`
  - Related handoffs: handoffs/codex_20260920_grill-with-docs-performance-vocabulary.md
- `skills/grilling/agents/openai.yaml` — installed skill dependency.
  - Canonical: `claude-agentsrv:/home/jhan/codex-home-claude-agentsrv/skills/grilling/agents/openai.yaml`
  - Related handoffs: handoffs/codex_20260920_grill-with-docs-performance-vocabulary.md
- `skills/domain-modeling/ADR-FORMAT.md` — installed skill dependency.
  - Canonical: `claude-agentsrv:/home/jhan/codex-home-claude-agentsrv/skills/domain-modeling/ADR-FORMAT.md`
  - Related handoffs: handoffs/codex_20260920_grill-with-docs-performance-vocabulary.md
- `skills/domain-modeling/CONTEXT-FORMAT.md` — installed skill dependency.
  - Canonical: `claude-agentsrv:/home/jhan/codex-home-claude-agentsrv/skills/domain-modeling/CONTEXT-FORMAT.md`
  - Related handoffs: handoffs/codex_20260920_grill-with-docs-performance-vocabulary.md
- `skills/domain-modeling/SKILL.md` — installed skill dependency.
  - Canonical: `claude-agentsrv:/home/jhan/codex-home-claude-agentsrv/skills/domain-modeling/SKILL.md`
  - Related handoffs: handoffs/codex_20260920_grill-with-docs-performance-vocabulary.md
- `skills/domain-modeling/agents/openai.yaml` — installed skill dependency.
  - Canonical: `claude-agentsrv:/home/jhan/codex-home-claude-agentsrv/skills/domain-modeling/agents/openai.yaml`
  - Related handoffs: handoffs/codex_20260920_grill-with-docs-performance-vocabulary.md

## 2026-10-16 Codex handoff preservation

This batch preserves the current canonical copies listed below. The related handoffs describe the historical chat results. A later change to a canonical document does not change those historical results. File sizes are bytes.

Standalone report generators with fixed output paths were not executed. Their entries record the reason. Existing reports whose input or generator changed were regenerated in scratch using preserved copies. The four checks matched the proposed or existing report bytes.

Files left behind are enumerated in `logs/codex-handoff-20261016-artifacts.json`. They include source checkouts, binaries, rebuildable caches, review screenshots, scheduler process files, and syntax logs summarized by retained results. The two historical humanize-writing install directories are missing. No mirror is deleted.

- Canonical root mapping: `claude-agentsrv:/home/jhan/.codex/skills/` -> `artifacts/codex-setup/skills/`.

### Files

Moved on 2026-11-25: the canonical folder `~/.codex/skills/wade-code-review/` was renamed to `folks-code-review/` on 2026-11-19, and the mirror folder followed with `git mv`. The 10 `skills/wade-code-review/` entries below are history. The current entries are in the 2026-11-25 batch at the end of this file.

- `skills/wade-code-review/SKILL.md` -> `claude-agentsrv:/home/jhan/.codex/skills/wade-code-review/SKILL.md` (79222 bytes). NEW. Groups: installed-wade-skill.
- `skills/wade-code-review/agents/openai.yaml` -> `claude-agentsrv:/home/jhan/.codex/skills/wade-code-review/agents/openai.yaml` (313 bytes). NEW. Groups: installed-wade-skill.
- `skills/wade-code-review/references/check15/prose.py` -> `claude-agentsrv:/home/jhan/.codex/skills/wade-code-review/references/check15/prose.py` (1262 bytes). NEW. Groups: installed-wade-skill.
- `skills/wade-code-review/references/check15/spell.py` -> `claude-agentsrv:/home/jhan/.codex/skills/wade-code-review/references/check15/spell.py` (1609 bytes). NEW. Groups: installed-wade-skill.
- `skills/wade-code-review/references/check15/step5.py` -> `claude-agentsrv:/home/jhan/.codex/skills/wade-code-review/references/check15/step5.py` (1861 bytes). NEW. Groups: installed-wade-skill.
- `skills/wade-code-review/references/check15/width.py` -> `claude-agentsrv:/home/jhan/.codex/skills/wade-code-review/references/check15/width.py` (1238 bytes). NEW. Groups: installed-wade-skill.
- `skills/wade-code-review/references/pr4557-misses.md` -> `claude-agentsrv:/home/jhan/.codex/skills/wade-code-review/references/pr4557-misses.md` (13822 bytes). NEW. Groups: installed-wade-skill.
- `skills/wade-code-review/references/procedures.md` -> `claude-agentsrv:/home/jhan/.codex/skills/wade-code-review/references/procedures.md` (105059 bytes). NEW. Groups: installed-wade-skill.
- `skills/wade-code-review/references/wade-corpus.md` -> `claude-agentsrv:/home/jhan/.codex/skills/wade-code-review/references/wade-corpus.md` (5684 bytes). NEW. Groups: installed-wade-skill.
- `skills/wade-code-review/references/wade-style.md` -> `claude-agentsrv:/home/jhan/.codex/skills/wade-code-review/references/wade-style.md` (27917 bytes). NEW. Groups: installed-wade-skill.

### Related handoffs by file group

- installed-wade-skill: [codex_20261005_analyze-pr4557-review-misses.md](../../handoffs/codex_20261005_analyze-pr4557-review-misses.md), [codex_20261006_update-wade-code-review-skill.md](../../handoffs/codex_20261006_update-wade-code-review-skill.md).

## Codex handoff preservation — 2026-11-02

Prepared from the active Codex home on claude-agentsrv. The review report records the approval decision for this batch. Copied current source files can postdate the historical review conclusions.

This approved topic contains 2 files, 0.014 MiB. The report and companion inventories list every left-behind file. Files above 5 MiB remain at their original locations unless separately approved.

Left behind in this batch:

- `claude-agentsrv:/home/jhan/workspace/intel-AMX/rampup/operand-B.html`: left behind (content conflict: retain repository contents section from 71fc29c pending user decision), 76093 bytes.

- `skills/PR-description/SKILL.md` -> `claude-agentsrv:/home/jhan/.codex/skills/PR-description/SKILL.md` (12139 bytes). document.
  Related handoffs: [codex_20261018_review-pr5015-using-skills.md](../../handoffs/codex_20261018_review-pr5015-using-skills.md).
- `skills/cpp-coding-guide/SKILL.md` -> `claude-agentsrv:/home/jhan/.codex/skills/cpp-coding-guide/SKILL.md` (2577 bytes). registered artifact.

## Batch: 2026-11-02 SCOPE:auto run (Claude, claude-agentsrv)

Registered by the 2026-11-02 `SCOPE: auto` handoff run of claude-handoff-generation-prompt.md. `claude-agentsrv` is the podman container on the dev server `agentsrv` (same home directory, same files). Repo path -> canonical path (bytes). Canonical -> repo; edit the canonical file first. Canonical root mapping as before: `claude-agentsrv:/home/jhan/.codex/skills/` -> `skills/`.

Covers 1 handoff(s) of 2026-10-16 to 2026-11-02 (see "Related" on each entry). Preserved: 11 files, 0.02 MiB in this topic. Left behind by rule 4 of the prompt for the handoffs of this topic, one reason per file (full per-file inventories in the `.lineage.md` companions named under each report page):

- `no value used` = files under `leaves/` result trees. `scratch directory >60 files` = agent batch trees under session scratchpads. `provenance` = server logs, client streams, .done markers, binaries, raw workflow outputs, subagent journals. `size` = files above 5 MiB. `regenerable: render check PNG` = PNG renders of inline-SVG pages. `scratchpad file not named in the handoff` = files of directory-listed session scratchpads that no handoff names individually. `duplicate` = a copy already held elsewhere (named). `pdftotext extract of a vendor manual`, `text dump of a preserved page`, `directory listing` = rebuilt in minutes from the PDF, the page, or the tree.

### All files of this batch

Repo path -> canonical path (bytes). `origin:` = the session-store or scratchpad path a relocated file was copied from (history only, never fetched again).

Related: [claude_20261018_claude-skills-sync-to-codex.md](../../handoffs/claude_20261018_claude-skills-sync-to-codex.md)

- `skills/PR-description/agents/openai.yaml` -> `claude-agentsrv:/home/jhan/.codex/skills/PR-description/agents/openai.yaml` (287 bytes)
- `skills/PR-description/evals/evals.json` -> `claude-agentsrv:/home/jhan/.codex/skills/PR-description/evals/evals.json` (1604 bytes)
- `skills/PR-description/references/example-how-to-review.md` -> `claude-agentsrv:/home/jhan/.codex/skills/PR-description/references/example-how-to-review.md` (2807 bytes)
Moved on 2026-12-04: the canonical folder `~/.codex/skills/explain-bash/` was renamed to `explain-script/` on 2026-12-02, and the mirror folder followed with `git mv`. The 2 `skills/explain-bash/` entries below are history. The current entries are in the 2026-12-04 batch at the end of this file.

- `skills/explain-bash/SKILL.md` -> `claude-agentsrv:/home/jhan/.codex/skills/explain-bash/SKILL.md` (1575 bytes)
- `skills/explain-bash/agents/openai.yaml` -> `claude-agentsrv:/home/jhan/.codex/skills/explain-bash/agents/openai.yaml` (115 bytes)
- `skills/explain-diff-html/SKILL.md` -> `claude-agentsrv:/home/jhan/.codex/skills/explain-diff-html/SKILL.md` (3042 bytes)
- `skills/explain-diff-html/agents/openai.yaml` -> `claude-agentsrv:/home/jhan/.codex/skills/explain-diff-html/agents/openai.yaml` (160 bytes)
- `skills/explain-diff-notion/SKILL.md` -> `claude-agentsrv:/home/jhan/.codex/skills/explain-diff-notion/SKILL.md` (3655 bytes)
- `skills/explain-diff-notion/agents/openai.yaml` -> `claude-agentsrv:/home/jhan/.codex/skills/explain-diff-notion/agents/openai.yaml` (192 bytes)
- `skills/simplify-cpp-comments/SKILL.md` -> `claude-agentsrv:/home/jhan/.codex/skills/simplify-cpp-comments/SKILL.md` (4903 bytes)
- `skills/simplify-cpp-comments/agents/openai.yaml` -> `claude-agentsrv:/home/jhan/.codex/skills/simplify-cpp-comments/agents/openai.yaml` (135 bytes)

## Codex handoff preservation, 2026-11-20

Each path below is relative to this topic. Original files are on claude-agentsrv unless a different host is given.

- `skills/cpp-coding-guide/SKILL.md` -> `claude-agentsrv:/home/jhan/.codex/skills/cpp-coding-guide/SKILL.md` (4831 mirror bytes).
- `skills/inter-agent-review-loop/SKILL.md` -> `claude-agentsrv:/home/jhan/.codex/skills/inter-agent-review-loop/SKILL.md` (9219 mirror bytes).
- `skills/inter-agent-review-loop/agents/openai.yaml` -> `claude-agentsrv:/home/jhan/.codex/skills/inter-agent-review-loop/agents/openai.yaml` (129 mirror bytes).
- `skills/plain-english/SKILL.md` -> `claude-agentsrv:/home/jhan/.codex/skills/plain-english/SKILL.md` (5963 mirror bytes).

### Related handoffs

- [Create inter-agent-review-loop skill](../../handoffs/codex_20261110_create-inter-agent-review-loop-skill.md)

## Batch: 2026-11-25 SCOPE:auto run (Claude, claude-agentsrv)

Registered by the 2026-11-25 `SCOPE: auto` handoff run of claude-handoff-generation-prompt.md. `claude-agentsrv` is the podman container on the dev server `agentsrv` (same home directory, same files). Repo path -> canonical path (bytes). Canonical -> repo; edit the canonical file first. `skills/<skill>/` -> `claude-agentsrv:/home/jhan/.codex/skills/<skill>/`. `skills/folks-code-review/` is the former `skills/wade-code-review/`: the canonical folder was renamed on 2026-11-19, and this batch moved the mirror folder with `git mv` and then copied the 10 canonical files over it (4 of them had changed). New prefixes in this batch: `AGENTS.md` -> `claude-agentsrv:/home/jhan/.codex/AGENTS.md`, `codex-home-claude-agentsrv/` -> `claude-agentsrv:/home/jhan/codex-home-claude-agentsrv/`.

Refreshed from their canonical files on 2026-11-25 (registered earlier, content changed since): `skills/cpp-coding-guide/SKILL.md`, `skills/explain-bash/SKILL.md`.

Covers 4 handoff(s) written or updated on 2026-11-25 (see "Related" on each entry). Preserved: 16 files, 0.30 MiB in this topic. Files of these handoffs that were not copied, one reason per file (the per-file inventories are in the `.lineage.md` companions named under each report page):

- (scratchpad file not named in the handoff): 306 files
- (no value used: empty file): 75 files
- (pre-edit copy of a file preserved at its current state): 25 files
- (private configuration: not copied into a public repository): 9 files
- held back at the gate (identity capture or raw export, no explicit yes): 6 files
- (uncommitted file of the git checkout /home/jhan/workspace/ai-runs/reviewr-test-20261109: that repository preserves it once it is committed): 1 files

Reason names: `provenance` = logs, compiled binaries, .pyc files, raw workflow outputs and other rule-4 classes of the prompt. `size` = a file above 5 MiB. `regenerable` = a command rebuilds the file. `duplicate (<repo path>)` = the same bytes are already held at that repo path. `vendor material` and `private configuration` = not copied while the repository is public. `held back at the gate` = identity captures of machines (firmware, DMI, sudo rules, process lists) and raw exports of private sources, proposed at the gate and not approved by an explicit yes.

### All files of this batch

Repo path -> canonical path (bytes). `origin:` = the session-store or scratchpad path a relocated file was copied from (history only, never fetched again).

Related: [claude_20261109_herdr-reviewr-plugin-install-tar-ownership-error.md](../../handoffs/claude_20261109_herdr-reviewr-plugin-install-tar-ownership-error.md)

- `codex-home-claude-agentsrv/herdr-agent-state.sh` -> `claude-agentsrv:/home/jhan/codex-home-claude-agentsrv/herdr-agent-state.sh` (2966 bytes)
- `codex-home-claude-agentsrv/hooks.json` -> `claude-agentsrv:/home/jhan/codex-home-claude-agentsrv/hooks.json` (274 bytes)

Related: [claude_20261119-20261120_tron-pr-5022-review-comment-authorship.md](../../handoffs/claude_20261119-20261120_tron-pr-5022-review-comment-authorship.md)

- `skills/folks-code-review/SKILL.md` -> `claude-agentsrv:/home/jhan/.codex/skills/folks-code-review/SKILL.md` (92363 bytes)
- `skills/folks-code-review/agents/openai.yaml` -> `claude-agentsrv:/home/jhan/.codex/skills/folks-code-review/agents/openai.yaml` (340 bytes)
- `skills/folks-code-review/references/check15/prose.py` -> `claude-agentsrv:/home/jhan/.codex/skills/folks-code-review/references/check15/prose.py` (1262 bytes)
- `skills/folks-code-review/references/check15/spell.py` -> `claude-agentsrv:/home/jhan/.codex/skills/folks-code-review/references/check15/spell.py` (1609 bytes)
- `skills/folks-code-review/references/check15/step5.py` -> `claude-agentsrv:/home/jhan/.codex/skills/folks-code-review/references/check15/step5.py` (1861 bytes)
- `skills/folks-code-review/references/check15/width.py` -> `claude-agentsrv:/home/jhan/.codex/skills/folks-code-review/references/check15/width.py` (1238 bytes)
- `skills/folks-code-review/references/pr4557-misses.md` -> `claude-agentsrv:/home/jhan/.codex/skills/folks-code-review/references/pr4557-misses.md` (13822 bytes)
- `skills/folks-code-review/references/procedures.md` -> `claude-agentsrv:/home/jhan/.codex/skills/folks-code-review/references/procedures.md` (113157 bytes)
- `skills/folks-code-review/references/wade-corpus.md` -> `claude-agentsrv:/home/jhan/.codex/skills/folks-code-review/references/wade-corpus.md` (6224 bytes)
- `skills/folks-code-review/references/wade-style.md` -> `claude-agentsrv:/home/jhan/.codex/skills/folks-code-review/references/wade-style.md` (27917 bytes)
- `skills/tron-code-review/SKILL.md` -> `claude-agentsrv:/home/jhan/.codex/skills/tron-code-review/SKILL.md` (19702 bytes)

Related: [claude_20261120_agents-running-slow-at-agentsrv-md.md](../../handoffs/claude_20261120_agents-running-slow-at-agentsrv-md.md)

- `AGENTS.md` -> `claude-agentsrv:/home/jhan/.codex/AGENTS.md` (11709 bytes)

Related: [claude_20261120_plain-english-skill-inspection-report.md](../../handoffs/claude_20261120_plain-english-skill-inspection-report.md)

- `skills/plain-english-experiment/SKILL.md` -> `claude-agentsrv:/home/jhan/.codex/skills/plain-english-experiment/SKILL.md` (10877 bytes)
- `skills/plain-english-experiment/scripts/check_lengths.py` -> `claude-agentsrv:/home/jhan/.codex/skills/plain-english-experiment/scripts/check_lengths.py` (13434 bytes)


## Batch: 2026-12-04 SCOPE:auto run (Claude, claude-dev-eros)

Registered by the 2026-12-04 `SCOPE: auto` handoff run of claude-handoff-generation-prompt.md. `claude-dev-eros` is the podman container on the dev server `dev-eros`, where Claude Code runs since 2026-11-27. It mounts the same home directory as `claude-agentsrv`, so a canonical path that an earlier batch wrote with the host name `claude-agentsrv:` or `agentsrv:` under `/home/jhan` names the same file. `/tmp` is not shared between the two containers. Repo path -> canonical path (bytes). Canonical -> repo; edit the canonical file first.

Mappings used by the new files of this batch (repo prefix -> canonical prefix, files):

- `skills/` -> `claude-dev-eros:/home/jhan/.codex/skills/` (3 files)

`skills/explain-script/` is the former `skills/explain-bash/`: the canonical folder was renamed on 2026-12-02, and this batch moved the mirror folder with `git mv` and then copied the 2 canonical files over it.

Refreshed from their canonical files on 2026-12-04 (registered earlier, content changed since): `skills/plain-english-experiment/SKILL.md`, `skills/plain-english/SKILL.md`.

Covers 2 handoff(s) written or updated on 2026-12-04 (see "Related" on each entry). Preserved: 3 files, 0.01 MiB in this topic. Files of these handoffs that were not copied, one reason per file (the per-file inventories are in the `.lineage.md` companions named under each report page):

- (provenance: tool output of the session store): 68 files
- (pre-edit copy of a file preserved at its current state): 8 files
- (regenerable: file of a skill that Claude Code syncs from its skill store): 1 files

Reason names: `provenance` = logs, compiled binaries, .pyc files, raw per-run captures of the engine processes (`l2/logs/`), raw workflow outputs and other rule-4 classes of the prompt. `size` = a file above 5 MiB. `regenerable` = a command rebuilds the file. `duplicate (<repo path>)` = the same bytes are already held at that repo path. `vendor material` and `private configuration` = not copied while the repository is public. `held back at the gate` = load snapshots that name the accounts of other users, files with an internal IP address, an email address or a share key of a published page, raw exports of private sources and process lists; proposed at the gate and not approved by an explicit yes.

### All files of this batch

Repo path -> canonical path (bytes). `origin:` = the session-store or scratchpad path a relocated file was copied from (history only, never fetched again).

Related: [claude_20261201-20261202_explain-bash-skill-for-python-makefile-cmake.md](../../handoffs/claude_20261201-20261202_explain-bash-skill-for-python-makefile-cmake.md)

- `skills/explain-script/SKILL.md` -> `claude-dev-eros:/home/jhan/.codex/skills/explain-script/SKILL.md` (3544 bytes)
- `skills/explain-script/agents/openai.yaml` -> `claude-dev-eros:/home/jhan/.codex/skills/explain-script/agents/openai.yaml` (129 bytes)

Related: [claude_20261202_report-investigation-skill-through-pyramid-lens.md](../../handoffs/claude_20261202_report-investigation-skill-through-pyramid-lens.md)

- `skills/report-investigation/SKILL.md` -> `claude-dev-eros:/home/jhan/.codex/skills/report-investigation/SKILL.md` (4778 bytes)


## Codex conversation exporter preservation — 2026-12-11

Current canonical snapshots captured on claude-dev-eros. Historical installation and review conclusions remain dated in the related handoffs. New proposed root `claude-dev-eros:/home/jhan/workspace/ai-runs/conversation-exporter/` maps to `artifacts/codex-setup/conversation-exporter/`.

Batch: 9 files, 0.042 MiB. Generated conversation archives and personal config.toml are left in their existing storage. The old temporary updater is superseded by the current installed source and is not copied. Source-development and installed trees are preserved separately because each has its own tests and installation history.

Related: [Hook design and installation](../../handoffs/codex_20261207-20261208_run-hook-design-review.md), [Version-neutral logging update](../../handoffs/codex_20261208-20261209_verify-conversation-logging-hook.md), [Final-answer-only logs](../../handoffs/codex_20261210_simplify-codex-conversation-logs.md).

- `conversation-exporter/README.md` -> `claude-dev-eros:/home/jhan/workspace/ai-runs/conversation-exporter/README.md` (4449 bytes). SHA-256: `447dd4284e330f09ca62209d04b00c19560e88b2524b796678977a5a3301c8e4`.
- `conversation-exporter/archive.py` -> `claude-dev-eros:/home/jhan/workspace/ai-runs/conversation-exporter/archive.py` (15383 bytes). SHA-256: `2d50ef88cfd5d7dcccf0e347a71e1161c446e7db332bb672944e68a1cc9b4457`.
- `conversation-exporter/check_archive.py` -> `claude-dev-eros:/home/jhan/workspace/ai-runs/conversation-exporter/check_archive.py` (4365 bytes). SHA-256: `95f5527d445fa0489fd543b7f6ad5e602ceb67ada0fdc3a527b4f3b2ddec85ec`.
- `conversation-exporter/export_conversation.py` -> `claude-dev-eros:/home/jhan/workspace/ai-runs/conversation-exporter/export_conversation.py` (1390 bytes). SHA-256: `0b0c0aa2374997c9b01ce4a6f74e5fd810c86dc017b34cc731b7bfd3120f11af`.
- `conversation-exporter/installation.json` -> `claude-dev-eros:/home/jhan/workspace/ai-runs/conversation-exporter/installation.json` (552 bytes). SHA-256: `ad0b98e8b5272778a7aa896890483e51cfb40aae64d567b43f5e2665778f799d`.
- `conversation-exporter/readers/__init__.py` -> `claude-dev-eros:/home/jhan/workspace/ai-runs/conversation-exporter/readers/__init__.py` (42 bytes). SHA-256: `98dcea31768e51c5ac73cfc45627ee0cec1e9a963a4e9977547f9d324e014a45`.
- `conversation-exporter/readers/codex.py` -> `claude-dev-eros:/home/jhan/workspace/ai-runs/conversation-exporter/readers/codex.py` (6461 bytes). SHA-256: `bc5694b049673ecf57432bf56c985033c544c00eb72c0efc59b49ef5369a0ac6`.
- `conversation-exporter/run_client.py` -> `claude-dev-eros:/home/jhan/workspace/ai-runs/conversation-exporter/run_client.py` (1469 bytes). SHA-256: `1d852ee13e615ac4279ad9f474c693630c19e0af485c92fc59cc0f9bc3d676da`.
- `conversation-exporter/tests/test_exporter.py` -> `claude-dev-eros:/home/jhan/workspace/ai-runs/conversation-exporter/tests/test_exporter.py` (9484 bytes). SHA-256: `6d28e595b0f1e9d5d3a255f3e6d4a1548ca1441d4f3df151cfb9e2fb23a29640`.

# Codex handoff approval report — 2026-12-11

**Batching and publication approved.** The user explicitly approved committing and pushing this 44-file batch. The user approved putting handoffs and conversation-exporter artifacts in the first approval batch and handling measurement/report preservation separately. The exact 44 publication paths are listed below. Source hashes and origin/main were rechecked after that decision; all candidate sources still match and origin/main remains at b9298e27.

## Proposed batch

- 15 NEW handoffs; 4 UNCHANGED existing handoffs; 7 SKIPPED — excluded cwd; 64 helper rollouts ignored.
- 24 new exporter/design artifacts, 200,387 bytes (0.191 MiB); two registry append updates; three run reports. No existing artifact refresh is included.
- Total proposed commit paths: 44 (15 + 24 + 2 + 3). Artifact changes are bundled with the handoff batch.
- Preparation clone `.git`: **250 MiB**. The original workspace `.git` was 248 MiB at discovery.
- All dates use America/Los_Angeles. Titles come from the latest session-index records. Every session-index identity reconciles with a rollout.
- Source and installed exporter tests passed from staged copies: 15 and 14 tests respectively. No live exporter, configuration or hardware was changed by these checks.

## Why approval and batching are requested

The invoked [prompt](../codex-handoff-generation-prompt.md), Step 5.3, says: **“Wait for my explicit approval.”** Its quality bar says: **“If `SCOPE: auto` expands to too much work for one reliable run, ask me to approve a smaller batch or an explicit `add chats:` scope.”**

The chat drafts have substantive evidence. The broader artifact work is not finished: 32,585 registered paths were compared, 56 differ, and the changed measurement/report packages and new CRB report sources need further lineage work. The proposal makes that partial scope explicit; approving it does not certify full artifact preservation.

## Repository handling

`git pull --ff-only` fetched origin/main at `b9298e27` but aborted because seven existing untracked December 4 handoff/report files would be overwritten. They remain untouched. Preparation uses `claude-dev-eros:/tmp/codex-handoff-20261211-repo`. The original modified HTML and older untracked files are excluded from this batch. The requested prompt matches the version in the preparation checkout byte for byte.

## Scoped chats

| Status | Exact chat title | Output |
|---|---|---|
| NEW | Analyze throughput scaling anomaly | [codex_20261205_analyze-throughput-scaling-anomaly.md](../handoffs/codex_20261205_analyze-throughput-scaling-anomaly.md) |
| NEW | Diagnose kernel scaling regression | [codex_20261206-20261207_diagnose-kernel-scaling-regression.md](../handoffs/codex_20261206-20261207_diagnose-kernel-scaling-regression.md) |
| NEW | Run hook design review | [codex_20261207-20261208_run-hook-design-review.md](../handoffs/codex_20261207-20261208_run-hook-design-review.md) |
| NEW | Install glow | [codex_20261208_install-glow.md](../handoffs/codex_20261208_install-glow.md) |
| NEW | Review prefetcher hypothesis | [codex_20261208_review-prefetcher-hypothesis.md](../handoffs/codex_20261208_review-prefetcher-hypothesis.md) |
| NEW | Review test results table | [codex_20261208_review-test-results-table.md](../handoffs/codex_20261208_review-test-results-table.md) |
| NEW | Rank asmread scaling hypotheses | [codex_20261208-20261210_rank-asmread-scaling-hypotheses.md](../handoffs/codex_20261208-20261210_rank-asmread-scaling-hypotheses.md) |
| NEW | Restore Codex keyboard settings | [codex_20261208_restore-codex-keyboard-settings.md](../handoffs/codex_20261208_restore-codex-keyboard-settings.md) |
| NEW | Verify conversation logging hook | [codex_20261208-20261209_verify-conversation-logging-hook.md](../handoffs/codex_20261208-20261209_verify-conversation-logging-hook.md) |
| NEW | Check Positron holiday schedule | [codex_20261209_check-positron-holiday-schedule.md](../handoffs/codex_20261209_check-positron-holiday-schedule.md) |
| NEW | Refine load prefetch hypothesis | [codex_20261210_refine-load-prefetch-hypothesis.md](../handoffs/codex_20261210_refine-load-prefetch-hypothesis.md) |
| NEW | Simplify Codex conversation logs | [codex_20261210_simplify-codex-conversation-logs.md](../handoffs/codex_20261210_simplify-codex-conversation-logs.md) |
| NEW | Suggest causal chain alternatives | [codex_20261210_suggest-causal-chain-alternatives.md](../handoffs/codex_20261210_suggest-causal-chain-alternatives.md) |
| NEW | Request prefetch plan review | [codex_20261210_request-prefetch-plan-review.md](../handoffs/codex_20261210_request-prefetch-plan-review.md) |
| NEW | Generate Codex handoff | [codex_20261211_generate-codex-handoff.md](../handoffs/codex_20261211_generate-codex-handoff.md) |
| UNCHANGED | Review PR5666 placement handoff | [codex_20261130_review-pr5666-placement-handoff.md](../handoffs/codex_20261130_review-pr5666-placement-handoff.md) |
| UNCHANGED | Draft present-investigation-report | [codex_20261130-20261201_draft-present-investigation-report.md](../handoffs/codex_20261130-20261201_draft-present-investigation-report.md) |
| UNCHANGED | Evaluate skill against Pyramid | [codex_20261202_evaluate-skill-against-pyramid.md](../handoffs/codex_20261202_evaluate-skill-against-pyramid.md) |
| UNCHANGED | Generate Codex handoff | [codex_20261204_generate-codex-handoff.md](../handoffs/codex_20261204_generate-codex-handoff.md) |
| SKIPPED — excluded cwd | Run each file in a fresh session | `/home/jhan/self/ai`; substantive content not read |
| SKIPPED — excluded cwd | Run per-file sessions sequentially | `/home/jhan/self/ai`; substantive content not read |
| SKIPPED — excluded cwd | Compare these two products | `/home/jhan/self/ai`; substantive content not read |
| SKIPPED — excluded cwd | Compare ARKG/XBI stock performance | `/home/jhan/self/ai`; substantive content not read |
| SKIPPED — excluded cwd | Follow batch-run.md instructions | `/home/jhan/self/ai`; substantive content not read |
| SKIPPED — excluded cwd | Manage up effectively | `/home/jhan/self/ai`; substantive content not read |
| SKIPPED — excluded cwd | Execute ../input-2-ai/batch-run.md | `/home/jhan/self/ai`; substantive content not read |

## Full headers and evidence for proposed handoffs

### NEW — handoffs/codex_20261205_analyze-throughput-scaling-anomaly.md

# Handoff: Analyze throughput scaling anomaly

> Generated by Codex (Linux CLI) on 2026-12-11.

- Activity dates: 2026-12-05 to 2026-12-05
  (source: Codex transcript timestamps; timezone: America/Los_Angeles)
- Codex chat: "Analyze throughput scaling anomaly"
  (Project: /home/jhan/workspace/titan/cache-perf/crb/new-test-kernel; cwd: claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/new-test-kernel; source: local Linux CLI)
  - Thread id: 01a24a2b-b8b2-7dc2-9589-43d35dae4058
  - Transcript: claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/05/rollout-2026-12-05T23-05-09-01a24a2b-b8b2-7dc2-9589-43d35dae4058.jsonl
  - App link: codex://threads/01a24a2b-b8b2-7dc2-9589-43d35dae4058

Body summary: The strongest same-boot comparison in this chat was 311.8 GB/s for the new loop, 470.3 with 96 NOPs per 256 bytes, and 469.4 for the old loop at 120 cores. The diagnosis proposes an interaction between load issue rate, prefetch timing and useful request concurrency. No particular hardware limiter was proven.

Evidence coverage: `claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/05/rollout-2026-12-05T23-05-09-01a24a2b-b8b2-7dc2-9589-43d35dae4058.jsonl`; substantive user/assistant messages and relevant tool commands/results reviewed. Helper/private reasoning records were not used as handoff prose.

### NEW — handoffs/codex_20261206-20261207_diagnose-kernel-scaling-regression.md

# Handoff: Diagnose kernel scaling regression

> Generated by Codex (Linux CLI) on 2026-12-11.

- Activity dates: 2026-12-06 to 2026-12-07
  (source: Codex transcript timestamps; timezone: America/Los_Angeles)
- Codex chat: "Diagnose kernel scaling regression"
  (Project: /home/jhan/workspace/titan/cache-perf/crb/new-test-kernel; cwd: claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/new-test-kernel; source: local Linux CLI)
  - Thread id: 01a24e32-7f33-7e71-bfa2-e94a66ba18f5
  - Transcript: claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/06/rollout-2026-12-06T17-51-01-01a24e32-7f33-7e71-bfa2-e94a66ba18f5.jsonl
  - App link: codex://threads/01a24e32-7f33-7e71-bfa2-e94a66ba18f5

Body summary: The review reproduced the numerical report and 53 local sampler checks passed. In the reviewed 120-core comparison, padding recovered 315.8 to 468.7 GB/s against 468.0 for the old loop. A separate measurement gave 60.0 versus 27.4 memory-stall cycles per 64 bytes on chip 0, at essentially equal core clock. At 48 cores the new loop was 24.0% slower split 24+24, versus 0.63% slower on one chip. The hardware cause and power throttling remained unverified in this chat.

Evidence coverage: `claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/06/rollout-2026-12-06T17-51-01-01a24e32-7f33-7e71-bfa2-e94a66ba18f5.jsonl`; substantive user/assistant messages and relevant tool commands/results reviewed. Helper/private reasoning records were not used as handoff prose.

### NEW — handoffs/codex_20261207-20261208_run-hook-design-review.md

# Handoff: Run hook design review

> Generated by Codex (Linux CLI) on 2026-12-11.

- Activity dates: 2026-12-07 to 2026-12-08
  (source: Codex transcript timestamps; timezone: America/Los_Angeles)
- Codex chat: "Run hook design review"
  (Project: /home/jhan/workspace/random; cwd: claude-dev-eros:/home/jhan/workspace/random; source: local Linux CLI)
  - Thread id: 01a25249-59ec-78d1-b849-6103d8f11aea
  - Transcript: claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/07/rollout-2026-12-07T12-54-28-01a25249-59ec-78d1-b849-6103d8f11aea.jsonl
  - App link: codex://threads/01a25249-59ec-78d1-b849-6103d8f11aea

Body summary: The Stop hook was registered in the active Codex home. The installation did not change sandbox settings or shell aliases. At this chat’s end automatic execution still awaited hook trust and runtime validation; the live status API did not respond. Subsequent chats diagnosed the initial exact-version restriction and updated the exporter.

Evidence coverage: `claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/07/rollout-2026-12-07T12-54-28-01a25249-59ec-78d1-b849-6103d8f11aea.jsonl`; substantive user/assistant messages and relevant tool commands/results reviewed. Helper/private reasoning records were not used as handoff prose.

### NEW — handoffs/codex_20261208_install-glow.md

# Handoff: Install glow

> Generated by Codex (Linux CLI) on 2026-12-11.

- Activity dates: 2026-12-08 to 2026-12-08
  (source: Codex transcript timestamps; timezone: America/Los_Angeles)
- Codex chat: "Install glow"
  (Project: /home/jhan/workspace/random; cwd: claude-dev-eros:/home/jhan/workspace/random; source: local Linux CLI)
  - Thread id: 01a25683-86e6-7ff3-85bd-6497d959aa05
  - Transcript: claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/08/rollout-2026-12-08T08-36-30-01a25683-86e6-7ff3-85bd-6497d959aa05.jsonl
  - App link: codex://threads/01a25683-86e6-7ff3-85bd-6497d959aa05

Body summary: The transcript confirms Glow 3.1.0 installed successfully at /home/jhan/.local/bin/glow.

Evidence coverage: `claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/08/rollout-2026-12-08T08-36-30-01a25683-86e6-7ff3-85bd-6497d959aa05.jsonl`; substantive user/assistant messages and relevant tool commands/results reviewed. Helper/private reasoning records were not used as handoff prose.

### NEW — handoffs/codex_20261208_review-prefetcher-hypothesis.md

# Handoff: Review prefetcher hypothesis

> Generated by Codex (Linux CLI) on 2026-12-11.

- Activity dates: 2026-12-08 to 2026-12-08
  (source: Codex transcript timestamps; timezone: America/Los_Angeles)
- Codex chat: "Review prefetcher hypothesis"
  (Project: /home/jhan/workspace/titan/cache-perf/crb/new-test-kernel; cwd: claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/new-test-kernel; source: local Linux CLI)
  - Thread id: 01a2571e-537a-7de1-9a44-8e077d4cd7c7
  - Transcript: claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/08/rollout-2026-12-08T11-25-34-01a2571e-537a-7de1-9a44-8e077d4cd7c7.jsonl
  - App link: codex://threads/01a2571e-537a-7de1-9a44-8e077d4cd7c7

Body summary: The review completed in round 3. Source checks covered counter definitions, run conditions, the original loops, and what a proposed prefetch experiment could establish. Completion applies to the submitted report, not to proof of the hypothesis.

Evidence coverage: `claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/08/rollout-2026-12-08T11-25-34-01a2571e-537a-7de1-9a44-8e077d4cd7c7.jsonl`; substantive user/assistant messages and relevant tool commands/results reviewed. Helper/private reasoning records were not used as handoff prose.

### NEW — handoffs/codex_20261208_review-test-results-table.md

# Handoff: Review test results table

> Generated by Codex (Linux CLI) on 2026-12-11.

- Activity dates: 2026-12-08 to 2026-12-08
  (source: Codex transcript timestamps; timezone: America/Los_Angeles)
- Codex chat: "Review test results table"
  (Project: /home/jhan/workspace/titan/cache-perf/crb/new-test-kernel; cwd: claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/new-test-kernel; source: local Linux CLI)
  - Thread id: 01a25775-7463-7292-84a2-a944a87992d4
  - Transcript: claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/08/rollout-2026-12-08T13-00-45-01a25775-7463-7292-84a2-a944a87992d4.jsonl
  - App link: codex://threads/01a25775-7463-7292-84a2-a944a87992d4

Body summary: The rebuilt document matched the submitted SHA-256 8b06a4778d47ab3ab1aa658c5746d8fb23aa11e1807a4710e6b524170393e712. An independent check agreed with all 233 Table 1h rows covering 96,398 target windows. The final submitted report contained 19 tables and 1,380 body rows. Review completed with No further comments.

Evidence coverage: `claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/08/rollout-2026-12-08T13-00-45-01a25775-7463-7292-84a2-a944a87992d4.jsonl`; substantive user/assistant messages and relevant tool commands/results reviewed. Helper/private reasoning records were not used as handoff prose.

### NEW — handoffs/codex_20261208-20261210_rank-asmread-scaling-hypotheses.md

# Handoff: Rank asmread scaling hypotheses

> Generated by Codex (Linux CLI) on 2026-12-11.

- Activity dates: 2026-12-08 to 2026-12-10
  (source: Codex transcript timestamps; timezone: America/Los_Angeles)
- Codex chat: "Rank asmread scaling hypotheses"
  (Project: /home/jhan/workspace/titan/cache-perf/crb/new-test-kernel; cwd: claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/new-test-kernel; source: local Linux CLI)
  - Thread id: 01a259a8-43a2-7b81-b557-e3fc095a7143
  - Transcript: claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/08/rollout-2026-12-08T23-15-29-01a259a8-43a2-7b81-b557-e3fc095a7143.jsonl
  - App link: codex://threads/01a259a8-43a2-7b81-b557-e3fc095a7143

Body summary: The strongest interaction evidence was a mixed-loop experiment: changing only mesh 1 to the padded loop improved unchanged mesh 0 from 175.7 to 349.8 GB/s. Total throughput moved from 302.9 to 457.9 GB/s, and both padded reached 549.1. The exact hardware mechanism remained hypothetical. The transcript has later bookkeeping through December 10, which determines the filename end date.

Evidence coverage: `claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/08/rollout-2026-12-08T23-15-29-01a259a8-43a2-7b81-b557-e3fc095a7143.jsonl`; substantive user/assistant messages and relevant tool commands/results reviewed. Helper/private reasoning records were not used as handoff prose.

### NEW — handoffs/codex_20261208_restore-codex-keyboard-settings.md

# Handoff: Restore Codex keyboard settings

> Generated by Codex (Linux CLI) on 2026-12-11.

- Activity dates: 2026-12-08 to 2026-12-08
  (source: Codex transcript timestamps; timezone: America/Los_Angeles)
- Codex chat: "Restore Codex keyboard settings"
  (Project: /home/jhan/workspace/random; cwd: claude-dev-eros:/home/jhan/workspace/random; source: local Linux CLI)
  - Thread id: 01a259b1-ca60-75c2-8124-8409e3a8d25e
  - Transcript: claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/08/rollout-2026-12-08T23-25-53-01a259b1-ca60-75c2-8124-8409e3a8d25e.jsonl
  - App link: codex://threads/01a259b1-ca60-75c2-8124-8409e3a8d25e

Body summary: The preferences were present in Claude Code but absent from Codex. The transcript found no evidence that an update erased them. The edited file is the active claude-dev-eros Codex home config, including tui.vim_mode_default = true.

Evidence coverage: `claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/08/rollout-2026-12-08T23-25-53-01a259b1-ca60-75c2-8124-8409e3a8d25e.jsonl`; substantive user/assistant messages and relevant tool commands/results reviewed. Helper/private reasoning records were not used as handoff prose.

### NEW — handoffs/codex_20261208-20261209_verify-conversation-logging-hook.md

# Handoff: Verify conversation logging hook

> Generated by Codex (Linux CLI) on 2026-12-11.

- Activity dates: 2026-12-08 to 2026-12-09
  (source: Codex transcript timestamps; timezone: America/Los_Angeles)
- Codex chat: "Verify conversation logging hook"
  (Project: /home/jhan/workspace/titan/cache-perf/crb/new-test-kernel; cwd: claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/new-test-kernel; source: local Linux CLI)
  - Thread id: 01a259b7-67bb-7121-a8ea-ccf19623b768
  - Transcript: claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/08/rollout-2026-12-08T23-32-01-01a259b7-67bb-7121-a8ea-ccf19623b768.jsonl
  - App link: codex://threads/01a259b7-67bb-7121-a8ea-ccf19623b768

Body summary: At this chat’s end the tested update was not installed. The prepared installer was /tmp/conversation-exporter-update-bdbawhq8/install_update.py. The raw transcripts existed independently of the failing Markdown hook. Later logging work must be consulted before applying this old installer.

Evidence coverage: `claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/08/rollout-2026-12-08T23-32-01-01a259b7-67bb-7121-a8ea-ccf19623b768.jsonl`; substantive user/assistant messages and relevant tool commands/results reviewed. Helper/private reasoning records were not used as handoff prose.

### NEW — handoffs/codex_20261209_check-positron-holiday-schedule.md

# Handoff: Check Positron holiday schedule

> Generated by Codex (Linux CLI) on 2026-12-11.

- Activity dates: 2026-12-09 to 2026-12-09
  (source: Codex transcript timestamps; timezone: America/Los_Angeles)
- Codex chat: "Check Positron holiday schedule"
  (Project: /home/jhan/workspace/random; cwd: claude-dev-eros:/home/jhan/workspace/random; source: local Linux CLI)
  - Thread id: 01a25c94-1e02-7b70-a456-ce96c53cd2f3
  - Transcript: claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/09/rollout-2026-12-09T12-52-20-01a25c94-1e02-7b70-a456-ce96c53cd2f3.jsonl
  - App link: codex://threads/01a25c94-1e02-7b70-a456-ce96c53cd2f3

Body summary: The chat found neither December 24 nor December 31 listed as company holidays for 2026. Christmas Day, December 25, was the only listed December holiday. Source: https://positronai.slack.com/archives/C058CD7M3Q8/p1791481115264569. No later announcement adding either eve was found in that search.

Evidence coverage: `claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/09/rollout-2026-12-09T12-52-20-01a25c94-1e02-7b70-a456-ce96c53cd2f3.jsonl`; substantive user/assistant messages and relevant tool commands/results reviewed. Helper/private reasoning records were not used as handoff prose.

### NEW — handoffs/codex_20261210_refine-load-prefetch-hypothesis.md

# Handoff: Refine load prefetch hypothesis

> Generated by Codex (Linux CLI) on 2026-12-11.

- Activity dates: 2026-12-10 to 2026-12-10
  (source: Codex transcript timestamps; timezone: America/Los_Angeles)
- Codex chat: "Refine load prefetch hypothesis"
  (Project: /home/jhan/workspace/titan/cache-perf/crb/new-test-kernel; cwd: claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/new-test-kernel; source: local Linux CLI)
  - Thread id: 01a2620d-85b2-7083-8f04-654c63d55697
  - Transcript: claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/10/rollout-2026-12-10T14-23-03-01a2620d-85b2-7083-8f04-654c63d55697.jsonl
  - App link: codex://threads/01a2620d-85b2-7083-8f04-654c63d55697

Body summary: The recorded near-one L2 hardware-prefetch access per useful line in all three kernels contradicts the fewer-L2-prefetch-accesses explanation. Retesting confirms that observation; a late-prefetch explanation is a separate hypothesis. The plan requires reproducing the slowdown before counter comparisons. SPE availability and late-prefetch decoding are gates, not established capabilities. No new hardware experiments ran in this chat.

Evidence coverage: `claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/10/rollout-2026-12-10T14-23-03-01a2620d-85b2-7083-8f04-654c63d55697.jsonl`; substantive user/assistant messages and relevant tool commands/results reviewed. Helper/private reasoning records were not used as handoff prose.

### NEW — handoffs/codex_20261210_simplify-codex-conversation-logs.md

# Handoff: Simplify Codex conversation logs

> Generated by Codex (Linux CLI) on 2026-12-11.

- Activity dates: 2026-12-10 to 2026-12-10
  (source: Codex transcript timestamps; timezone: America/Los_Angeles)
- Codex chat: "Simplify Codex conversation logs"
  (Project: /home/jhan/workspace/random; cwd: claude-dev-eros:/home/jhan/workspace/random; source: local Linux CLI)
  - Thread id: 01a262f5-216b-74a3-843a-8e52dd2bf7e7
  - Transcript: claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/10/rollout-2026-12-10T18-36-01-01a262f5-216b-74a3-843a-8e52dd2bf7e7.jsonl
  - App link: codex://threads/01a262f5-216b-74a3-843a-8e52dd2bf7e7

Body summary: The installed hook saves prompts and final answers and skips Assistant — progress sections. The refreshed cited log retained all seven prompts and five final answers verbatim with zero progress sections. Other existing logs migrate on their next export.

Evidence coverage: `claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/10/rollout-2026-12-10T18-36-01-01a262f5-216b-74a3-843a-8e52dd2bf7e7.jsonl`; substantive user/assistant messages and relevant tool commands/results reviewed. Helper/private reasoning records were not used as handoff prose.

### NEW — handoffs/codex_20261210_suggest-causal-chain-alternatives.md

# Handoff: Suggest causal chain alternatives

> Generated by Codex (Linux CLI) on 2026-12-11.

- Activity dates: 2026-12-10 to 2026-12-10
  (source: Codex transcript timestamps; timezone: America/Los_Angeles)
- Codex chat: "Suggest causal chain alternatives"
  (Project: /home/jhan/workspace/titan/cache-perf/crb/new-test-kernel; cwd: claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/new-test-kernel; source: local Linux CLI)
  - Thread id: 01a2630c-5f94-7c83-8389-54e5a66b97a1
  - Transcript: claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/10/rollout-2026-12-10T19-01-25-01a2630c-5f94-7c83-8389-54e5a66b97a1.jsonl
  - App link: codex://threads/01a2630c-5f94-7c83-8389-54e5a66b97a1

Body summary: The response provided wording suggestions only; no document was changed.

Evidence coverage: `claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/10/rollout-2026-12-10T19-01-25-01a2630c-5f94-7c83-8389-54e5a66b97a1.jsonl`; substantive user/assistant messages and relevant tool commands/results reviewed. Helper/private reasoning records were not used as handoff prose.

### NEW — handoffs/codex_20261210_request-prefetch-plan-review.md

# Handoff: Request prefetch plan review

> Generated by Codex (Linux CLI) on 2026-12-11.

- Activity dates: 2026-12-10 to 2026-12-10
  (source: Codex transcript timestamps; timezone: America/Los_Angeles)
- Codex chat: "Request prefetch plan review"
  (Project: /home/jhan/workspace/titan/cache-perf/crb/new-test-kernel; cwd: claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/new-test-kernel; source: local Linux CLI)
  - Thread id: 01a2633f-acf6-7500-adee-a568e17112e3
  - Transcript: claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/10/rollout-2026-12-10T19-57-27-01a2633f-acf6-7500-adee-a568e17112e3.jsonl
  - App link: codex://threads/01a2633f-acf6-7500-adee-a568e17112e3

Body summary: The plan review is complete. The plan distinguishes inside-core STALL_BACKEND_MEM from directional mesh-link stalls. Both archived slowdown layouts showed more northbound stalls per useful line on both meshes; per-second increase appeared only on mesh 1 at 64+56 workers. The review used archived data. New CRB experiments, including the feasibility-dependent prefetch on/off comparison, remained pending.

Evidence coverage: `claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/10/rollout-2026-12-10T19-57-27-01a2633f-acf6-7500-adee-a568e17112e3.jsonl`; substantive user/assistant messages and relevant tool commands/results reviewed. Helper/private reasoning records were not used as handoff prose.

### NEW — handoffs/codex_20261211_generate-codex-handoff.md

# Handoff: December 11 Codex handoff preparation

> Generated by Codex (Linux CLI) on 2026-12-11.

- Activity dates: 2026-12-11 to 2026-12-11
  (source: Codex transcript timestamps; timezone: America/Los_Angeles)
- Codex chat: "Generate Codex handoff"
  (Project: /home/jhan/workspace/notebook; cwd: claude-dev-eros:/home/jhan/workspace/notebook; source: local Linux CLI)
  - Thread id: 01a26752-6220-7501-8283-4486a12ee61f
  - Transcript: claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/11/rollout-2026-12-11T14-56-22-01a26752-6220-7501-8283-4486a12ee61f.jsonl
  - App link: codex://threads/01a26752-6220-7501-8283-4486a12ee61f

Body summary: Prepared 15 handoffs and a 24-file exporter package, audited 32,585 registered artifacts, and isolated work after a pull collision. Publication and artifact batching remain pending.

Evidence coverage: `claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/11/rollout-2026-12-11T14-56-22-01a26752-6220-7501-8283-4486a12ee61f.jsonl`; substantive user/assistant messages and relevant tool commands/results reviewed. Helper/private reasoning records were not used as handoff prose.

### UNCHANGED — handoffs/codex_20261130_review-pr5666-placement-handoff.md

# Handoff: completed review of the general placement plan

> Generated by Codex (Linux CLI) on 2026-12-04.

- Activity dates: 2026-11-30 to 2026-11-30
  (source: Codex transcript timestamps; timezone: America/Los_Angeles)
- Codex chat: "Review PR5666 placement handoff"
  (Project: /home/jhan/workspace/intel-AMX/muse-glimmer; cwd: claude-dev-eros:/home/jhan/workspace/intel-AMX/muse-glimmer; source: local Linux CLI)
  - Thread id: 01a22f17-1112-7361-abb7-0f0c39121f9e
  - Transcript: claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/11/30/rollout-2026-11-30T16-52-50-01a22f17-1112-7361-abb7-0f0c39121f9e.jsonl
  - App link: codex://threads/01a22f17-1112-7361-abb7-0f0c39121f9e

No transcript activity after 2026-11-30 (America/Los_Angeles); header and stable identity checked.

### UNCHANGED — handoffs/codex_20261130-20261201_draft-present-investigation-report.md

# Handoff: create and install the investigation-report skill

> Generated by Codex (Linux CLI) on 2026-12-04.

- Activity dates: 2026-11-30 to 2026-12-01
  (source: Codex transcript timestamps; timezone: America/Los_Angeles)
- Codex chat: "Draft present-investigation-report"
  (Project: /home/jhan/workspace/random; cwd: claude-dev-eros:/home/jhan/workspace/random; source: local Linux CLI)
  - Thread id: 01a22f23-8149-7fc2-940b-9eed76cdd347
  - Transcript: claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/11/30/rollout-2026-11-30T17-06-25-01a22f23-8149-7fc2-940b-9eed76cdd347.jsonl
  - App link: codex://threads/01a22f23-8149-7fc2-940b-9eed76cdd347

No transcript activity after 2026-12-01 (America/Los_Angeles); header and stable identity checked.

### UNCHANGED — handoffs/codex_20261202_evaluate-skill-against-pyramid.md

# Handoff: Pyramid revision of the investigation-report skill

> Generated by Codex (Linux CLI) on 2026-12-04.

- Activity dates: 2026-12-02 to 2026-12-02
  (source: Codex transcript timestamps; timezone: America/Los_Angeles)
- Codex chat: "Evaluate skill against Pyramid"
  (Project: /home/jhan/workspace/random; cwd: claude-dev-eros:/home/jhan/workspace/random; source: local Linux CLI)
  - Thread id: 01a23809-b3cf-7201-90cc-37f5f18019e6
  - Transcript: claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/02/rollout-2026-12-02T10-34-49-01a23809-b3cf-7201-90cc-37f5f18019e6.jsonl
  - App link: codex://threads/01a23809-b3cf-7201-90cc-37f5f18019e6

No transcript activity after 2026-12-02 (America/Los_Angeles); header and stable identity checked.

### UNCHANGED — handoffs/codex_20261204_generate-codex-handoff.md

# Handoff: December 4 Codex handoff preparation

> Generated by Codex (Linux CLI) on 2026-12-04.

- Activity dates: 2026-12-04 to 2026-12-04
  (source: Codex transcript timestamps; timezone: America/Los_Angeles)
- Codex chat: "Generate Codex handoff"
  (Project: /home/jhan/workspace/notebook; cwd: claude-dev-eros:/home/jhan/workspace/notebook; source: local Linux CLI)
  - Thread id: 01a2448d-8115-7482-b910-cbda5ad8c4e2
  - Transcript: claude-dev-eros:/home/jhan/codex-home-claude-dev-eros/sessions/2026/12/04/rollout-2026-12-04T20-54-14-01a2448d-8115-7482-b910-cbda5ad8c4e2.jsonl
  - App link: codex://threads/01a2448d-8115-7482-b910-cbda5ad8c4e2

No transcript activity after 2026-12-04 (America/Los_Angeles); header and stable identity checked.

## Exact artifact proposals

New prefix proposed: `claude-dev-eros:/home/jhan/workspace/ai-runs/conversation-exporter/` → `artifacts/codex-setup/conversation-exporter/`. The source-development tree uses the registered `random/` mapping under `artifacts/tron/`. Both preserve current canonical bytes, which may postdate the historical review.

| Action | Proposed repo path | Canonical source | Bytes |
|---|---|---|---:|
| NEW | `artifacts/tron/random/conversation-exporter/README.md` | `claude-dev-eros:/home/jhan/workspace/random/conversation-exporter/README.md` | 3853 |
| NEW | `artifacts/tron/random/conversation-exporter/archive.py` | `claude-dev-eros:/home/jhan/workspace/random/conversation-exporter/archive.py` | 15363 |
| NEW | `artifacts/tron/random/conversation-exporter/check_archive.py` | `claude-dev-eros:/home/jhan/workspace/random/conversation-exporter/check_archive.py` | 4365 |
| NEW | `artifacts/tron/random/conversation-exporter/export_conversation.py` | `claude-dev-eros:/home/jhan/workspace/random/conversation-exporter/export_conversation.py` | 1050 |
| NEW | `artifacts/tron/random/conversation-exporter/install_codex.py` | `claude-dev-eros:/home/jhan/workspace/random/conversation-exporter/install_codex.py` | 4586 |
| NEW | `artifacts/tron/random/conversation-exporter/installation-verification.json` | `claude-dev-eros:/home/jhan/workspace/random/conversation-exporter/installation-verification.json` | 603 |
| NEW | `artifacts/tron/random/conversation-exporter/readers/__init__.py` | `claude-dev-eros:/home/jhan/workspace/random/conversation-exporter/readers/__init__.py` | 42 |
| NEW | `artifacts/tron/random/conversation-exporter/readers/codex.py` | `claude-dev-eros:/home/jhan/workspace/random/conversation-exporter/readers/codex.py` | 6528 |
| NEW | `artifacts/tron/random/conversation-exporter/run_client.py` | `claude-dev-eros:/home/jhan/workspace/random/conversation-exporter/run_client.py` | 1469 |
| NEW | `artifacts/tron/random/conversation-exporter/tests/fixtures/codex-0.174.0-sanitized.jsonl` | `claude-dev-eros:/home/jhan/workspace/random/conversation-exporter/tests/fixtures/codex-0.174.0-sanitized.jsonl` | 27690 |
| NEW | `artifacts/tron/random/conversation-exporter/tests/real-validation.json` | `claude-dev-eros:/home/jhan/workspace/random/conversation-exporter/tests/real-validation.json` | 872 |
| NEW | `artifacts/tron/random/conversation-exporter/tests/test_archive.py` | `claude-dev-eros:/home/jhan/workspace/random/conversation-exporter/tests/test_archive.py` | 11609 |
| NEW | `artifacts/tron/random/conversation-exporter/verify_installation.py` | `claude-dev-eros:/home/jhan/workspace/random/conversation-exporter/verify_installation.py` | 5314 |
| NEW | `artifacts/tron/random/codex-claude-hook-design.md` | `claude-dev-eros:/home/jhan/workspace/random/codex-claude-hook-design.md` | 32087 |
| NEW | `artifacts/tron/random/codex-claude-hook-design.md.review.md` | `claude-dev-eros:/home/jhan/workspace/random/codex-claude-hook-design.md.review.md` | 41361 |
| NEW | `artifacts/codex-setup/conversation-exporter/README.md` | `claude-dev-eros:/home/jhan/workspace/ai-runs/conversation-exporter/README.md` | 4449 |
| NEW | `artifacts/codex-setup/conversation-exporter/archive.py` | `claude-dev-eros:/home/jhan/workspace/ai-runs/conversation-exporter/archive.py` | 15383 |
| NEW | `artifacts/codex-setup/conversation-exporter/check_archive.py` | `claude-dev-eros:/home/jhan/workspace/ai-runs/conversation-exporter/check_archive.py` | 4365 |
| NEW | `artifacts/codex-setup/conversation-exporter/export_conversation.py` | `claude-dev-eros:/home/jhan/workspace/ai-runs/conversation-exporter/export_conversation.py` | 1390 |
| NEW | `artifacts/codex-setup/conversation-exporter/installation.json` | `claude-dev-eros:/home/jhan/workspace/ai-runs/conversation-exporter/installation.json` | 552 |
| NEW | `artifacts/codex-setup/conversation-exporter/readers/__init__.py` | `claude-dev-eros:/home/jhan/workspace/ai-runs/conversation-exporter/readers/__init__.py` | 42 |
| NEW | `artifacts/codex-setup/conversation-exporter/readers/codex.py` | `claude-dev-eros:/home/jhan/workspace/ai-runs/conversation-exporter/readers/codex.py` | 6461 |
| NEW | `artifacts/codex-setup/conversation-exporter/run_client.py` | `claude-dev-eros:/home/jhan/workspace/ai-runs/conversation-exporter/run_client.py` | 1469 |
| NEW | `artifacts/codex-setup/conversation-exporter/tests/test_exporter.py` | `claude-dev-eros:/home/jhan/workspace/ai-runs/conversation-exporter/tests/test_exporter.py` | 9484 |
| UPDATE registry | `artifacts/tron/README.md` | Exact append staged in /tmp/codex-handoff-20261211-stage/artifacts/tron/README.md | 176693 |
| UPDATE registry | `artifacts/codex-setup/README.md` | Exact append staged in /tmp/codex-handoff-20261211-stage/artifacts/codex-setup/README.md | 30910 |

The two README appends and every source hash are in [the exact proposal](codex-handoff-20261211-proposal.json). Staged files are under `claude-dev-eros:/tmp/codex-handoff-20261211-stage/`.

Left behind: generated conversation archives (personal transcript outputs, not needed to restore the exporter); complete personal config.toml and Claude keybindings (settings changes are described in the handoff); installed Glow binary (downloadable binary); the older temporary exporter updater (superseded by the preserved installed implementation). No session-store relocation is proposed in this batch.

## Required artifact audit — exceptions

| Result | Files |
|---|---:|
| identical | 31505 |
| different | 56 |
| canonical-missing | 13 |
| unverified | 898 |
| mapping-unverified (path absent) | 113 |

The [artifact audit JSON](codex-handoff-20261211-artifacts.json) names every exception, each unreachable mirror, and the unresolved mappings. The comparison inventory contains 32,585 paths. The additional 111 unmapped paths were not certified.

### CANONICAL MISSING — keep the notebook mirrors

**13 registered canonical paths are missing on reachable storage. The repo mirrors may be the only surviving copies. Restore to the intended canonical location or deliberately update/deregister the mapping; no restoration or deletion is authorized by this first-batch proposal.**

- `claude-agentsrv:/home/jhan/codex-home-claude-agentsrv/skills/domain-modeling/ADR-FORMAT.md` — mirror `artifacts/codex-setup/skills/domain-modeling/ADR-FORMAT.md`.
- `claude-agentsrv:/home/jhan/codex-home-claude-agentsrv/skills/domain-modeling/CONTEXT-FORMAT.md` — mirror `artifacts/codex-setup/skills/domain-modeling/CONTEXT-FORMAT.md`.
- `claude-agentsrv:/home/jhan/codex-home-claude-agentsrv/herdr-agent-state.sh` — mirror `artifacts/codex-setup/codex-home-claude-agentsrv/herdr-agent-state.sh`.
- `claude-agentsrv:/home/jhan/codex-home-claude-agentsrv/hooks.json` — mirror `artifacts/codex-setup/codex-home-claude-agentsrv/hooks.json`.
- `claude-agentsrv:/home/jhan/workspace/titan/cache-perf/.claude/scheduled_tasks.lock` — mirror `artifacts/titan/cache-perf/.claude/scheduled_tasks.lock`.
- `claude-agentsrv:/home/jhan/workspace/titan/cache-perf/asimov/message-to-jesse.md` — mirror `artifacts/titan/cache-perf/asimov/message-to-jesse.md`.
- `delphi-3bda:/scratch/jhan/flat_freq_tests/scripts/apply_tron84_rinzler_AB.sh` — mirror `artifacts/delphi-flat-freq/test-scripts/apply_tron84_rinzler_AB.sh`.
- `claude-agentsrv:/home/jhan/codex-home-claude-agentsrv/skills/grill-with-docs/SKILL.md` — mirror `artifacts/codex-setup/skills/grill-with-docs/SKILL.md`.
- `claude-agentsrv:/home/jhan/codex-home-claude-agentsrv/skills/grill-with-docs/agents/openai.yaml` — mirror `artifacts/codex-setup/skills/grill-with-docs/agents/openai.yaml`.
- `claude-agentsrv:/home/jhan/codex-home-claude-agentsrv/skills/grilling/SKILL.md` — mirror `artifacts/codex-setup/skills/grilling/SKILL.md`.
- `claude-agentsrv:/home/jhan/codex-home-claude-agentsrv/skills/grilling/agents/openai.yaml` — mirror `artifacts/codex-setup/skills/grilling/agents/openai.yaml`.
- `claude-agentsrv:/home/jhan/codex-home-claude-agentsrv/skills/domain-modeling/SKILL.md` — mirror `artifacts/codex-setup/skills/domain-modeling/SKILL.md`.
- `claude-agentsrv:/home/jhan/codex-home-claude-agentsrv/skills/domain-modeling/agents/openai.yaml` — mirror `artifacts/codex-setup/skills/domain-modeling/agents/openai.yaml`.

### Changed mirrors — deferred, not approved for refresh in this batch

All 56 changed paths are listed below. Measurement-candidate labels identify records requiring a consistent report/generator/input decision, not an automatic refresh. Diff counts compare current canonical text with origin/main.

- refresh pending: `artifacts/claude-skills/CLAUDE.md` (+2/-1 lines); canonical `claude-agentsrv:/home/jhan/.claude/CLAUDE.md`.
- refresh pending: `artifacts/claude-skills/plain-english-experiment/SKILL.md` (+28/-1 lines); canonical `claude-agentsrv:/home/jhan/.claude/skills/plain-english-experiment/SKILL.md`.
- refresh pending: `artifacts/tron/memory/MEMORY.md` (+1/-0 lines); canonical `claude-agentsrv:/home/jhan/.claude/projects/-home-jhan-workspace-random/memory/MEMORY.md`.
- refresh pending: `artifacts/titan/memory/cache-perf-crb/MEMORY.md` (+27/-4 lines); canonical `claude-agentsrv:/home/jhan/.claude/projects/-home-jhan-workspace-titan-cache-perf-crb/memory/MEMORY.md`.
- refresh pending: `artifacts/titan/memory/cache-perf-crb/review-loop-claim-defect-classes.md` (+68/-2 lines); canonical `claude-agentsrv:/home/jhan/.claude/projects/-home-jhan-workspace-titan-cache-perf-crb/memory/review-loop-claim-defect-classes.md`.
- refresh pending: `artifacts/titan/cache-perf/crb/tmp/agent-scratch/proxy-examples-2026-11-12/worker/record.html` (+0/-5 lines); canonical `claude-agentsrv:/home/jhan/workspace/titan/cache-perf/crb/tmp/agent-scratch/proxy-examples-2026-11-12/worker/record.html`.
- refresh pending: `artifacts/titan/memory/cache-perf-crb/arm-welcome-kit-crb-resources.md` (+14/-0 lines); canonical `claude-agentsrv:/home/jhan/.claude/projects/-home-jhan-workspace-titan-cache-perf-crb/memory/arm-welcome-kit-crb-resources.md`.
- refresh pending: `artifacts/titan/memory/cache-perf-crb/crb-check-dimm-count-every-use.md` (+3/-2 lines); canonical `claude-agentsrv:/home/jhan/.claude/projects/-home-jhan-workspace-titan-cache-perf-crb/memory/crb-check-dimm-count-every-use.md`.
- refresh pending: `artifacts/titan/memory/cache-perf-crb/crb-ssh-login-first-command.md` (+2/-0 lines); canonical `claude-agentsrv:/home/jhan/.claude/projects/-home-jhan-workspace-titan-cache-perf-crb/memory/crb-ssh-login-first-command.md`.
- refresh pending: `artifacts/titan/memory/cache-perf-crb/crb-changelog-request-2026-11-24.md` (+3/-1 lines); canonical `claude-agentsrv:/home/jhan/.claude/projects/-home-jhan-workspace-titan-cache-perf-crb/memory/crb-changelog-request-2026-11-24.md`.
- refresh pending: `artifacts/titan/memory/cache-perf-crb/crb-hw-record-2026-11-24.md` (+10/-0 lines); canonical `claude-agentsrv:/home/jhan/.claude/projects/-home-jhan-workspace-titan-cache-perf-crb/memory/crb-hw-record-2026-11-24.md`.
- refresh pending: `artifacts/dev-machines/herdr-config/sessions/claude-agentsrv/session.json` (+80/-187 lines); canonical `claude-agentsrv:/home/jhan/.config/herdr/sessions/claude-agentsrv/session.json`.
- refresh pending: `artifacts/intel-amx/rampup/operand-B.html` (+1/-27 lines); canonical `claude-agentsrv:/home/jhan/workspace/intel-AMX/rampup/operand-B.html`.
- refresh pending: `artifacts/intel-amx/exec/scratch-relocated/1f595414/ig.html` (+0/-5 lines); canonical `claude-agentsrv:/home/jhan/workspace/intel-AMX/exec/scratch-relocated/1f595414/ig.html`.
- refresh pending: `artifacts/intel-amx/memory/muse-glimmer/MEMORY.md` (+30/-21 lines); canonical `claude-agentsrv:/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/memory/MEMORY.md`.
- refresh pending: `artifacts/intel-amx/memory/muse-glimmer/review-replies-keep-simple.md` (+4/-0 lines); canonical `claude-agentsrv:/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/memory/review-replies-keep-simple.md`.
- refresh pending: `artifacts/intel-amx/memory/muse-glimmer/tron-main-merge-queue-squash.md` (+5/-1 lines); canonical `claude-agentsrv:/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/memory/tron-main-merge-queue-squash.md`.
- refresh pending: `artifacts/intel-amx/memory/muse-glimmer/tron-manual-legacy-ci-run.md` (+11/-2 lines); canonical `claude-agentsrv:/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/memory/tron-manual-legacy-ci-run.md`.
- refresh pending: `artifacts/intel-amx/memory/muse-glimmer/cloud-scheduled-task-facts.md` (+2/-0 lines); canonical `claude-agentsrv:/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/memory/cloud-scheduled-task-facts.md`.
- refresh pending: `artifacts/intel-amx/memory/muse-glimmer/pr5022-cloud-watch.md` (+6/-3 lines); canonical `claude-agentsrv:/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/memory/pr5022-cloud-watch.md`.
- refresh pending: `artifacts/intel-amx/memory/muse-glimmer/tron-commit-hook-on-agentsrv.md` (+4/-1 lines); canonical `claude-agentsrv:/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/memory/tron-commit-hook-on-agentsrv.md`.
- refresh pending: `artifacts/intel-amx/memory/muse-glimmer/pr5022-nightly-watch.md` (+38/-1 lines); canonical `claude-agentsrv:/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/memory/pr5022-nightly-watch.md`.
- refresh pending: `artifacts/intel-amx/memory/muse-glimmer/talos-rest-api.md` (+9/-1 lines); canonical `claude-agentsrv:/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/memory/talos-rest-api.md`.
- refresh pending: `artifacts/intel-amx/memory/muse-glimmer/name-the-items-behind-a-collective-term.md` (+2/-0 lines); canonical `claude-dev-eros:/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/memory/name-the-items-behind-a-collective-term.md`.
- refresh pending: `artifacts/intel-amx/memory/muse-glimmer/intel-amd-difference-plan.md` (+4/-0 lines); canonical `claude-dev-eros:/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/memory/intel-amd-difference-plan.md`.
- refresh pending: `artifacts/intel-amx/memory/muse-glimmer/peer-sync-verify-identity.md` (+3/-0 lines); canonical `claude-dev-eros:/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/memory/peer-sync-verify-identity.md`.
- refresh pending: `artifacts/intel-amx/memory/muse-glimmer/report-part1-fit-and-claim-lessons.md` (+34/-0 lines); canonical `claude-dev-eros:/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/memory/report-part1-fit-and-claim-lessons.md`.
- refresh pending: `artifacts/intel-amx/memory/muse-glimmer/kprefetch-pr-work.md` (+161/-41 lines); canonical `claude-dev-eros:/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/memory/kprefetch-pr-work.md`.
- refresh pending: `artifacts/intel-amx/memory/muse-glimmer/test-readout-before-queue-ends.md` (+9/-1 lines); canonical `claude-dev-eros:/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/memory/test-readout-before-queue-ends.md`.
- refresh pending: `artifacts/intel-amx/memory/muse-glimmer/amd-fix-execution.md` (+3/-1 lines); canonical `claude-dev-eros:/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/memory/amd-fix-execution.md`.
- refresh pending: `artifacts/intel-amx/muse-glimmer/amd-overview-20261204/content.py` (+82/-8 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/muse-glimmer/amd-overview-20261204/content.py`.
- refresh pending: `artifacts/intel-amx/muse-glimmer/amd-overview-20261204/build_page.py` (+32/-7 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/muse-glimmer/amd-overview-20261204/build_page.py`.
- refresh pending: `artifacts/intel-amx/muse-glimmer/amd-overview-20261204/svgkit.py` (+30/-14 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/muse-glimmer/amd-overview-20261204/svgkit.py`.
- refresh pending: `artifacts/intel-amx/muse-glimmer/amd-overview-20261204/content_item2.py` (+415/-49 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/muse-glimmer/amd-overview-20261204/content_item2.py`.
- refresh pending: `artifacts/intel-amx/muse-glimmer/amd-overview-20261204/content_item1.py` (+4/-4 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/muse-glimmer/amd-overview-20261204/content_item1.py`.
- measurement changed: `artifacts/intel-amx/muse-glimmer/amd-overview-20261204/data/fronts.json` (+445/-24 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/muse-glimmer/amd-overview-20261204/data/fronts.json`.
- refresh pending: `artifacts/intel-amx/muse-glimmer/amd-overview-20261204/out/index.html` (+2564/-118 lines); canonical `claude-agentsrv:/home/jhan/workspace/intel-AMX/muse-glimmer/amd-overview-20261204/out/index.html`.
- refresh pending: `artifacts/intel-amx/exec/intel-amd-followup-20261203/README.md` (+3/-0 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/README.md`.
- refresh pending: `artifacts/intel-amx/exec/intel-amd-followup-20261203/intel-queue.md` (+107/-3 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/intel-queue.md`.
- refresh pending: `artifacts/intel-amx/exec/intel-amd-followup-20261203/report/report_text.py` (+37/-11 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/report/report_text.py`.
- refresh pending: `artifacts/intel-amx/exec/intel-amd-followup-20261203/report/gen_report.py` (+20/-0 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/report/gen_report.py`.
- refresh pending: `artifacts/intel-amx/exec/intel-amd-followup-20261203/report/part8.py` (+1/-1 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/report/part8.py`.
- refresh pending: `artifacts/intel-amx/exec/intel-amd-followup-20261203/report/part10.py` (+299/-46 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/report/part10.py`.
- measurement changed: `artifacts/intel-amx/exec/results/intel-amd-followup-20261203/report-inputs.json` (+16/-0 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/report-inputs.json`.
- measurement changed: `artifacts/intel-amx/exec/results/intel-amd-followup-20261203/report-part1-numbers.tsv` (+3/-3 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/report-part1-numbers.tsv`.
- refresh pending: `artifacts/intel-amx/exec/results/intel-amd-followup-20261203/intel-amd-followup-report.html` (+11/-16 lines); canonical `claude-agentsrv:/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/intel-amd-followup-report.html`.
- measurement changed: `artifacts/intel-amx/exec/results/intel-amd-followup-20261203/delphi-3b35/icap-slot.txt` (+6/-0 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35/icap-slot.txt`.
- measurement changed: `artifacts/intel-amx/exec/results/amd-mech-20261130/andoria-b1a3/queue-extra.log` (+745/-0 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3/queue-extra.log`.
- measurement changed: `artifacts/intel-amx/exec/results/amd-mech-20261130/andoria-b1a3/l2-chain.log` (+3032/-0 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3/l2-chain.log`.
- measurement changed: `artifacts/intel-amx/exec/results/kprefetch-pr-20261204/delphi-3b35/identity-amxon.txt` (+2/-0 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/exec/results/kprefetch-pr-20261204/delphi-3b35/identity-amxon.txt`.
- measurement changed: `artifacts/intel-amx/exec/results/kprefetch-pr-20261204/delphi-3b35/s7.log` (+494/-0 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/exec/results/kprefetch-pr-20261204/delphi-3b35/s7.log`.
- measurement changed: `artifacts/intel-amx/exec/results/kprefetch-pr-20261204/delphi-3b35/rt-results.txt` (+3308/-0 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/exec/results/kprefetch-pr-20261204/delphi-3b35/rt-results.txt`.
- measurement changed: `artifacts/intel-amx/exec/results/kprefetch-pr-20261204/delphi-3b35/identity-amxoff.txt` (+2/-0 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/exec/results/kprefetch-pr-20261204/delphi-3b35/identity-amxoff.txt`.
- refresh pending: `artifacts/intel-amx/exec/kprefetch-pr-20261204/readout.py` (+54/-0 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/exec/kprefetch-pr-20261204/readout.py`.
- refresh pending: `artifacts/intel-amx/exec/kprefetch-pr-20261204/README.md` (+697/-0 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/exec/kprefetch-pr-20261204/README.md`.
- refresh pending: `artifacts/intel-amx/exec/kprefetch-pr-20261204/pr-body.md` (+76/-73 lines); canonical `claude-dev-eros:/home/jhan/workspace/intel-AMX/exec/kprefetch-pr-20261204/pr-body.md`.

Keep these related sets together during the next review:

- AMD overview: `artifacts/intel-amx/muse-glimmer/amd-overview-20261204/` (page, generator modules and `data/fronts.json`).
- Intel/AMD follow-up: `artifacts/intel-amx/exec/intel-amd-followup-20261203/report/` and `artifacts/intel-amx/exec/results/intel-amd-followup-20261203/` (report page, modules, JSON input and TSV numbers).
- K-prefetch: `artifacts/intel-amx/exec/kprefetch-pr-20261204/` and `artifacts/intel-amx/exec/results/kprefetch-pr-20261204/` (readout, report and measured records).
- Other changed measured source files must be traced to every affected report before accepting refreshed bytes. No content-frozen choice has been recorded.

### New CRB reports — lineage batch pending

Known dependencies were added to the handoffs. Full source-by-source classifications, byte totals, mirror paths and regeneration checks are **not ready**, so these pages/data are not copied in this first batch. Untracked data inside ai-proj is not assumed Git-preserved: its table generator, December 5 core-count files and December 11 throughput-map files were untracked at inspection.

- lineage unknown (complete preservation inventory pending): `claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/new-test-kernel/status/codex-analysis.md`
  - generator: none (agent-authored analysis)
  - input: none
  - input built by: none
  - sources: `claude-dev-eros:/home/jhan/workspace/ai-proj/arm-crb/tests/2026-12-05-core-count`; `claude-dev-eros:/home/jhan/workspace/ai-proj/arm-crb/tests/2026-11-26-whole-chip-7200-manual-010958Z`; `claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/tmp/agent-scratch/w120-2026-11-15/FINDINGS.md`
  - regenerate: none
  - computed-from: file count, MiB, per-file paths and left-behind decisions require the next lineage walk; not estimated.
- lineage unknown (complete preservation inventory pending): `claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/new-test-kernel/status/increase-core-count-test-results.html`
  - generator: unavailable (generator identification pending transcript/source lineage review)
  - input: unavailable (lineage review pending)
  - input built by: unavailable (lineage review pending)
  - sources: `claude-dev-eros:/home/jhan/workspace/ai-proj/arm-crb/tests/2026-12-05-core-count`
  - regenerate: unavailable (generator and complete input inventory not yet established)
  - computed-from: file count, MiB, per-file paths and left-behind decisions require the next lineage walk; not estimated.
- lineage unknown (complete preservation inventory pending): `claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/new-test-kernel/status/power-record-run-design.md`
  - generator: none (agent-authored design)
  - input: none
  - input built by: design_numbers.py and related analysis scripts in claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/tmp/agent-scratch/power-run-2026-12-06
  - sources: `claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/tmp/agent-scratch/power-run-2026-12-06`; `claude-dev-eros:/home/jhan/workspace/ai-proj/arm-crb/tests/2026-12-05-core-count`; `claude-dev-eros:/home/jhan/workspace/ai-proj/arm-crb/tests/2026-11-15-whole-chip-read-drop`; `claude-dev-eros:/home/jhan/workspace/ai-proj/arm-crb/tests/2026-11-26-whole-chip-7200-manual-010958Z`
  - regenerate: none
  - computed-from: file count, MiB, per-file paths and left-behind decisions require the next lineage walk; not estimated.
- lineage unknown (complete preservation inventory pending): `claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/new-test-kernel/status/prefetcher-hypothesis.md`
  - generator: none (agent-authored answer)
  - input: none
  - input built by: k120_rates.py, prefetch_counters_20261115.py and core_counters_20261115.py cited by the report; canonical paths require lineage review
  - sources: `claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/tmp/agent-scratch/w120-2026-11-15/FINDINGS.md`; `claude-dev-eros:/home/jhan/workspace/ai-proj/arm-crb/tests/2026-11-15-whole-chip-read-drop`; `claude-dev-eros:/home/jhan/workspace/ai-proj/arm-crb/tests/2026-12-07-numa2-old-kernel`; `claude-dev-eros:/home/jhan/workspace/ai-proj/arm-crb/tests/2026-12-05-core-count`
  - regenerate: none
  - computed-from: file count, MiB, per-file paths and left-behind decisions require the next lineage walk; not estimated.
- lineage unknown (complete preservation inventory pending): `claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/new-test-kernel/status/test-results-in-a-table.md`
  - generator: claude-dev-eros:/home/jhan/workspace/ai-proj/arm-crb/code/results-table-2026-12-08/mk_table.py
  - input: claude-dev-eros:/home/jhan/workspace/ai-proj/arm-crb/code/results-table-2026-12-08/ (collect.py, rawread.py, template.md, texts.py, published.py and checks)
  - input built by: none (generator reads raw result files directly; published.py contains copied reference values)
  - sources: `claude-dev-eros:/home/jhan/workspace/ai-proj/arm-crb/tests`; `claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/tmp/agent-scratch/w120-2026-11-15/FINDINGS.md`; `claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/tmp/agent-scratch/results-table-2026-12-08`
  - regenerate: python3 -B /home/jhan/workspace/ai-proj/arm-crb/code/results-table-2026-12-08/mk_table.py --tests /home/jhan/workspace/ai-proj/arm-crb/tests --out <OUT> --facts <OUT>.facts.json
  - computed-from: file count, MiB, per-file paths and left-behind decisions require the next lineage walk; not estimated.
- lineage unknown (complete preservation inventory pending): `claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/new-test-kernel/status/load-prefetch-pipeline.html`
  - generator: none (agent-authored HTML and JavaScript)
  - input: none; hand-edited after initial creation
  - input built by: none
  - sources: `claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/tmp/agent-scratch/w120-2026-11-15/FINDINGS.md`; `claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/new-test-kernel/status/prefetcher-hypothesis.md`; `claude-dev-eros:/home/jhan/workspace/ai-proj/arm-crb/tests/2026-11-15-whole-chip-read-drop`; `claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/tmp/agent-scratch/prefetcher-docs-2026-12-06`
  - regenerate: none
  - computed-from: file count, MiB, per-file paths and left-behind decisions require the next lineage walk; not estimated.
- lineage unknown (complete preservation inventory pending): `claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/new-test-kernel/status/confirm-prefetch-hypothesis-plan.md`
  - generator: none (agent-authored plan)
  - input: none; hand-edited through six review rounds
  - input built by: validation scripts in claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/tmp/agent-scratch/review-confirm-prefetch-plan-2026-12-11
  - sources: `claude-dev-eros:/home/jhan/workspace/ai-proj/arm-crb/tests/2026-11-15-whole-chip-read-drop`; `claude-dev-eros:/home/jhan/workspace/ai-proj/arm-crb/tests/2026-12-07-padded-loop`; `claude-dev-eros:/home/jhan/workspace/ai-proj/arm-crb/tests/2026-12-07-numa2-old-kernel`; `claude-dev-eros:/home/jhan/workspace/ai-proj/arm-crb/tests/2026-12-11-throughput-map`; `claude-dev-eros:/home/jhan/workspace/titan/cache-perf/crb/tmp/agent-scratch/review-confirm-prefetch-plan-2026-12-11`
  - regenerate: none
  - computed-from: file count, MiB, per-file paths and left-behind decisions require the next lineage walk; not estimated.

Historical lineage backfill also remains incomplete, including the previously recorded 2026-08-30 intel-amx preservation section. Existing foreign handoffs remain untouched; any eventual labels must stay in their README entries while the handoffs are frozen.

### Remote and unresolved mirrors

898 paths are unverified because their registered host/private filesystem was unreachable (870 on the old claude-agentsrv container; 28 on DESKTOP-CI2JA7M). Unreachable is not missing. Another 113 inferred canonical paths were absent, and 111 paths still need mapping/classification. Their exact paths and errors appear in the audit JSON.

## Historical handoffs outside this local inventory

These do not expand automatic scope. Frozen items are not checkable from this machine and were not edited.

| Status | Handoff | Reason |
|---|---|---|
| FROZEN | `handoffs/codex_2026-06-01-2026-06-11_fix-code-connection-error.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-01-2026-06-11_story-2814-re-populate-hwcache-block-on-demand.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-03-2026-06-11_intel-snc3.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-03-2026-06-11_interpreter-gold.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-05-2026-06-07_delphi-3af6-enable-snc3-runner.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-05-2026-06-11_map-bios-settings.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-05_can-you-connect-to-the-codex-which-is-currently-running-tasks-at.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-05_how-to-print-all-the-bios-config-of-this-machine.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-06-2026-06-07_please-act-per-readme-md.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-07_please-act-per-readme-md.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-08-2026-06-10_pr-2906-perf-test.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-08-2026-06-11_clarify-tronperf-trace-timing.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-08-2026-06-16_story-2814-re-populate-hwcache-block-on-demand.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-09-2026-07-28_random.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-09_please-delete-a-session-called-exit.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-11_create-transfer-zip.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-14-2026-06-17_interpreter-bootstrap.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-15-2026-06-17_generate-gold-command-table.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-17_plan-xeon-6-perf-actions.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-19-2026-06-20_generate-cmn-centric-diagram.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-19_fix-windows-transcription.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-20-2026-06-24_capture-token-walk-actions.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-21_pal-mcp-automation.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-22-2026-06-24_run-runtron-like-ci.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-22-2026-06-30_configure-xeon-6-core-speeds.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-22_review-action-plan.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-22_run-hostname-and-pwd.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-23_fix-prompt-send-and-input-lag.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-27_update-remote-pal-mcp-server.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-28-2026-06-29_add-arm-acp-c-c-examples.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-29-2026-06-30_explore-core-power-feature.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-29_document-tron-thread-pinning.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-30-2026-07-02_root-cause-flat-freq-not-working.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-30_check-bios-setup-lock.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-06-30_check-speed-select-config.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-07-04-2026-08-02_generate-and-push-codex-handoff-to-github.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-07-04_update-remote-pal-mcp-server.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-07-11_update-remote-pal-mcp-server.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-07-17_review-attached-file.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-07-22-2026-07-23_follow-readme-instructions.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-07-23-2026-07-24_visualize-tron-kv-cache.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-07-23-2026-07-27_explain-pr3385-diff.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-07-24_weekly-review.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-07-25_update-remote-pal-mcp-server.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-07-28_debug-tron-decode-fluctuation.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-07-28_generate-ramp-up-html-files.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-07-29-2026-07-30_review-claude-test-report.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-07-30-2026-07-31_inspect-tron-moe-randomness.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-07-30_interpret-pmu-instruction-scoping.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-07-31_weekly-review.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-08-01_review-tron-performance-analyses.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-08-01_update-remote-pal-mcp-server.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-08-02_benchmark-pr-2934-on-3af6.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-08-02_scope-runbook-permissions.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_2026-08-02_write-perfetto-cheat-sheet.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260811-20260813_review-decode-sync-investigation.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260815_check-codex-version.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260816-20260817_build-perf-model-notion-page.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260816_review-fpgastat-runbook.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260816_ssh-from-container-to-wsl.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260819-20260820_update-codex-handoff-cross-platform.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260819-20260825_can-you-access-my-notion-pages.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260819_check-ci-notion-and-codex-auth.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260820-20260821_what-linux-tools-to-view-markdown-at-console.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260822_answer-page-fault-and-l1-cache-questions.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260824_find-software-dev-server-hostname.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260826_recommend-office-safe-photo-sites.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260830_act-per-codex-handoff-generation-prompt.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260830_review-token-30-debug-plan.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260831_review-weekly-meetup-reply.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260904_generate-codex-handoff.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260904_resolve-mirror-arena-k-format.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260904_update-codex-cli-to-0-153-3.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260908_review-kv-memory-order-and-page-share-counters.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260908_review-pr-3879.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260909-20260912_resolve-tron-issue-4303.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260911_check-amx-ci-after-pr3879.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260911_check-claude-code-skill-support.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260911_check-pr3879-benchmark-trigger.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260911_follow-handoff-generation-prompt.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260911_reimport-updated-plain-english-skill.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260911_use-claude-code-skill-in-codex.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260912-20260913_find-cpp-coding-guide-skill-files.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260912-20260913_illustrate-amx-operand-b.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260912_identify-codex-skill-equivalent.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260912_list-and-select-existing-sessions.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260912_resume-task.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260913-20260914_follow-input-2-ai-to-codex-md.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260913_codex-could-not-find-bubblewrap-on.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260913_review-amx-and-mirror-sketch.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260915_review-pr-4424.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260915_review-pr4424-code.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260918_apply-handoff-generation-prompt.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260918_install-pandoc.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260918_trace-fpga-decode-tps-loss.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260919-20260921_internalize-input-2-ai-concepts.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260919_explain-grill-with-docs-skill.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260919_install-grill-with-docs-skill.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260920-20260921_explain-pr4424-shared-save.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260920-20260928_issue-4500-ingest-and-runtime-scope.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260920_assess-grill-with-docs-for-distill.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260920_grill-with-docs-performance-vocabulary.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260920_review-claude-handoff-plan.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260921_add-tensor-type-support.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260921_explain-block-store-like-pr4424.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260921_explain-pr4424-k-layout-hiding.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260921_incorporate-tensor-design-review.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260921_regenerate-tensor-type-design.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260921_suggest-an-amx-perf-label.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260922_check-confucius4-compatibility.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260922_incorporate-tensor-design-review.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260923_redesign-kv-object-lifetimes.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260924_find-decode-fuse-counter-example.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260924_follow-handoff-generation-prompt.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20260925_schedule-daily-amx-monitoring.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261004_explain-gqa-decode-dimensions.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261004_explain-qk-tile-register-usage.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261005_analyze-pr4557-review-misses.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261005_build-live-stock-tracker.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261005_find-intel-speed-select-guide.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261006_trace-delphi-performance-reversal.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261006_update-wade-code-review-skill.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261007-20261008_assess-humanfia-for-pr-4424.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261007_build-tron-timing-intuition.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261007_install-humanize-for-codex-claude.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261008_clone-and-review-pr4424-draft.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261008_review-new-pr-iteratively.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261008_review-pr-4824-scope.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261009-20261010_monitor-and-review-draft-pr.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261009_add-amx-alert-expected-ranges.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261009_diagram-pr4424-code-changes.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261009_push-diagramming-code-changes-md.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261009_review-pr-4424-split-plan.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261009_review-split-handoff-md.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261010-20261011_review-split-pr4887.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261010_review-pr2-handoff-md.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261011-20261012_review-pr-after-pr3-handoff-md.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261011_review-pr3-handoff-md.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261012_refine-pr4868-pr4887-pr4898-pr4901.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261012_review-pr4-handoff-md.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261012_review-split-pr4901.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261016_follow-codex-handoff-prompt.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261018_configure-chrome-pr-shortcut.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261018_review-pr5015-using-skills.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261020-20261021_plan-phoenix-crb-testing.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261020_explain-pr-5047-line-by-line.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261021_clarify-nohz-full-kernel-support.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261021_identify-arm-session-owners.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261030_build-browser-html-editor.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261101-20261104_review-run2-plan-md.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261101_explain-cache-coherency-briefly.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261101_review-plan-and-comment.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261102-20261108_review-cme-profiling-plan.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261102_follow-handoff-generation-prompt.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261108_plan-l3-interpretation-tests.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261109_find-html-files-with-raw-prompts.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261109_review-claude-mesh-answers.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261110-20261111_review-pr5186-fix.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261110_create-inter-agent-review-loop-skill.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261110_review-asimov-cme-perf-html.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261110_review-memory-hierarchy-brief.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261110_start-claude-review-loop-c1nano.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261110_start-claude-review-loop-hop-latency.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261111_review-crb-memory-hierarchy.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261112_monitor-and-review-k-cread-md.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261112_review-asimov-mesh-map-html.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261112_review-memory-hierarchy-changes.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261113-20261114_review-results-md.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261113_configure-notion-mcp-server.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261113_monitor-inter-agent-review-loop.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261113_review-kernel-update.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261115-20261116_one-thing-does-not-make-sense-to-me.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261120_fix-codex-update-ownership-error.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261120_generate-a-codex-handoff.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261120_inspect-plain-english-skill.md` | not checkable from this machine; transcript host is not reachable |
| FROZEN | `handoffs/codex_20261120_update-codex-to-0-167-2.md` | not checkable from this machine; transcript host is not reachable |

## Approval choices

The user approved committing and pushing the exact 44-path first batch. Measurement/report preservation remains a separate batch; this approval does not authorize restoration, relocation or measurement refreshes.

Source hashes and upstream were rechecked. Approved artifact bytes were copied into the isolated checkout and the preservation annotations were updated. Publication will use the approved paths only. After pushing, fetch and compare every approved local file’s Git blob ID against origin/main.

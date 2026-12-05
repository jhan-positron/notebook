---
name: tron-build-machine-rule
description: "Where tron builds run: the Codex instruction file names sw-dev-01, the Claude instruction file has no rule, my builds of 2026-11-25 to 28 ran on delphi-3b35; jhan's decision is pending (2026-11-28)"
metadata:
  type: project
---

Found on 2026-11-28 in the review of `muse-glimmer/status/fix-amd-regression.md` (reviewer finding F8, a Codex agent).

- `~/.codex/AGENTS.md`, section "dev build machine": "Use general Linux server sw-dev-01 if you need to build tron. There is a container, claude-box you can use". The Codex reviewer treats this as jhan's current rule.
- `~/.claude/CLAUDE.md` has no build machine rule, and its backup of 2026-11-12 had none either.
- My builds for PR 5022 and for the AMD slowdown work (2026-11-25 to 2026-11-28) ran on delphi-3b35 (clang 19, preset native, CPUs 96-143, low priority). Binaries from there run unchanged on the andoria machines (Ubuntu 22.04, glibc 2.35). The agent machine has no Nix store and cannot build.
- An older note (2026-08-28, parent project memory `claude-box-tron-build-env.md`) says builds on sw-dev-01 ran in a container inside a Nix shell. Whether such a binary starts on the test machines is not known. I have not logged in to sw-dev-01.

State: the reviewed fix plan builds on sw-dev-01 by default and first checks that a build of commit d78690db from there equals the earlier build Y (its step S0 item 6). Builds on delphi-3b35 are an exception that needs jhan's choice (decision 6 of the plan). jhan has not answered yet.

Update 2026-11-28 19:25 UTC (the session that executes the fix plan): the check of step S0 item 6 passed on the listings. The container on sw-dev-01 now has the tool chain of delphi-3b35, and its build of commit d78690db has both attention kernels equal to build Y, the same TLS size and the same `.text` size ([[sw-dev-01-tron-build-container]]). So the builds E, M and F of the fix plan run on sw-dev-01, and decision 6 is not needed for them. jhan has still not said which machine is the rule for Claude sessions.

**How to apply:** build tron on sw-dev-01 in the container (recipe in [[sw-dev-01-tron-build-container]]). Before another plan uses delphi-3b35 for a build, say why and name this point. Update this note when jhan decides.

Related: [[amd-regress-execution]], [[delphi-3b35-ab-runtron-recipe]].

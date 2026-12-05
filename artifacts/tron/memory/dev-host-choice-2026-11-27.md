---
name: dev-host-choice-2026-11-27
description: "Study of which shared host should carry jhan's claude-dev agent container; all 8 dev hosts share the same per-user caps; dev pool was the least loaded; report and data paths"
metadata:
  node_type: memory
  type: project
  originSessionId: 1487f633-5155-4e97-9496-ecee0b922859
  modified: 2026-11-28T17:34:56.033Z
---

On 2026-11-27 jhan asked which machine to use as primary AI agent server (criteria: least load overall, most resource per user; load from the week of 2026-11-16 because 11-23 to 11-27 was a holiday week).

Facts found:

- The same Ansible drop-in (`CPUQuota=800%`, `MemoryMax=64G`, `MemorySwapMax=8G`, `TasksMax=8192`) is on agentsrv, alpha, sw-dev-01 and every dev pool member (read on each host 2026-11-27). So no shared dev host gives more than 8 CPUs per user; LSF is the way to more.
- The dev pool (`<user>.dev.positron.internal`, members dev-ceres, dev-eros, dev-pallas, dev-tycho, dev-vesta; dev-medina left 2026-11-25) is 32 vCPUs / 157 GiB per member, Ubuntu 24.04.5, podman 5.8.2, and its docs name agents and rootless podman as intended uses. 16 users were assigned on 2026-11-27. jhan had no assignment; the first DNS lookup or ssh of `jhan.dev.positron.internal` creates one, so I did not do it.
- Work-hours busy vCPUs, week of 11-16: agentsrv 10.2 of 32 (17 active users, all 13 "Server Load High" alerts), alpha 3.6 of 32, sw-dev-01 1.5 of 16 (swap full, /data 88% full), pool members 0.03 to 0.42 of 32.
- A claude-dev container was up on agentsrv, alpha and sw-dev-01. The session that did this study ran in the one on sw-dev-01 (hostname `claude-sw-dev-01`, nproc 16). The agent CPU guard lists only `agentsrv|claude-agentsrv`, so it does not pin on sw-dev-01 or on a pool host.

Recommendation given: dev pool first, then alpha, sw-dev-01, agentsrv. jhan had not decided when the session ended.

Report: `~/workspace/random/from-claude/agent-server-choice-2026-11-27.html`; scripts and data in the folder of the same name (`pull.py`, `analyze.py`, `build_report.py`).

**Why:** the choice may be revisited when the pool fills up (infra said on 2026-10-29 it was still an early rollout).

**How to apply:** to re-check, rerun `pull.py` with a new week, then `analyze.py` and `build_report.py`. If jhan moves to a new host, remind them to add its host names to the guard's list. See [[lab-metrics-and-docs-access]], [[agent-cpu-guard]], [[agentsrv-per-user-slice-caps]], [[alpha-vs-sw-dev-01-load-study]].

Update 2026-11-27 (later the same day): jhan said the hardware team asked for exclusive use of alpha (a Slack announcement plus a direct message to jhan), so alpha is not an option for jhan. I found no public announcement and did not search direct messages. jhan's claude-dev container was still up on alpha at that time. Fallback order is now: dev pool, sw-dev-01, agentsrv.

Pool onboarding facts (read on dev-eros): no sign-up, plain `ssh jhan@jhan.dev.positron.internal`; rootless podman storage is `/data/podman-rootless/$USER` (local disk); jhan has a subuid entry there; jhan has no linger on the pool (`/var/lib/systemd/linger/` held one other user), so a long-lived container needs `loginctl enable-linger` (not tested).

Setup done 2026-11-27 about 18:57 PST, at jhan's request (jhan's first login got dev-eros):

- `claude-dev` runs on dev-eros (container hostname `claude-dev-eros`), started by `claude-dev.service`; linger enabled with plain `loginctl enable-linger` (no sudo needed).
- `~/claude-container/claude-box` has a `dev-*` case branch (backup `claude-box.bak-devpool-20261128T025557Z`); new `~/.config/containers/storage-devpool.conf` (native overlay, graphroot `/data/podman-rootless/jhan`); new `~/dev-eros-setup.sh`; guard matches `dev-*|claude-dev-*` with CPUs 26-31 (verified nproc=6 in the container).
- Image on dev-eros: `localhost/claude-dev:latest` = base 634a9fb8eadb + a tar of etc, usr, var/lib, var/cache from the agentsrv container's overlay upper dir (read from the agentsrv host, no exec, no commit). A plain `podman commit` was rejected because that container's /tmp holds 27 GB. Inputs and Containerfile: `/scratch/jhan/claude-dev-transfer-20261127/`.
- A new pool member needs, once: load or build that image, `mkdir` the four folders nix, tron-main, codex-home, etc-nix under `/var/tmp/jhan/persist` (claude-box does not create them; `podman run` fails with exit 125 and "statfs ... no such file"), enable linger, and a `dev-<name>-setup.sh`.
- Codex 0.172.0 installed in the dev-eros container on 2026-11-27 22:13 PST at jhan's request, with the official script `https://chatgpt.com/codex/install.sh`. New per-container file `~/claude-dev-eros-setup.sh` (read through `jibin.bashrc.positron.dev`, which sources `$(hostname)-setup.sh`) exports `CODEX_INSTALL_DIR=$HOME/codex-home-claude-dev-eros/bin` and puts it on PATH. Reason: without that variable the installer and `codex update` rewrite the shared link `~/.local/bin/codex` (it points into the agentsrv container's Codex home and is dangling everywhere else), and the installer appends a PATH block to `~/.bashrc` when its link folder is not on PATH. Verified: `codex update` honours the variable (tested with a throwaway HOME); shared link and startup files unchanged. Any further container that gets Codex needs the same two lines in its own `claude-<host>-setup.sh`.
- dev-eros Codex `config.toml` (host path `/var/tmp/jhan/persist/codex-home/config.toml`): the guard block, plus jhan's own model lines, plus `approvals_reviewer = "auto_review"` added 2026-11-28 at jhan's request. See [[agent-cpu-guard]] for the sandbox finding and the hook in the same setup file.
- Why Codex asked for permission on dev-eros (2026-11-28): the agentsrv and sw-dev-01 containers both carry `approvals_reviewer = "auto_review"` in their own Codex home (approval requests go to an automatic reviewer, approval_policy stays on-request); a fresh Codex home lacks it, so its sessions record `approvals_reviewer: user`. The setting is per Codex home, not a container property. Any new container's Codex home needs that line. Check without a model call: `codex debug prompt-input hi` contains "`approvals_reviewer` is `auto_review`". Claude Code needs nothing per host: `~/.claude/settings.json` (shared home) has `defaultMode: auto`; measured on dev-eros with `claude -p ... --output-format stream-json --verbose` (init line reports permissionMode).
- jhan logged Codex in on dev-eros on 2026-11-27 evening. Still different from agentsrv there: 1 trusted project against 26 (Codex asks once per new folder; list not copied), no hooks, no notion MCP server, no aps marketplace entry; /nix is empty.
- 2026-11-28 re-check at jhan's request: the cap on dev-eros is live (slice `cpu.max` 800000 100000, lab docs page using/devpool states 8 CPUs / 64 GiB / 8 GiB swap, only root exempt), so the guard stays. /data on the pool has no per-user quota; filer quotas are 500 GiB /home and 1 TiB /scratch per user on every host.
- Trap: `claude-dev.service` is enabled through the shared home, so any ssh login of jhan on a host starts `claude-box start` there. My read-only logins to the other four pool members ran it (it failed) and left small empty folders under /var/tmp/jhan.

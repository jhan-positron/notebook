# Note: running the Asimov emulator with my own agents

Written 2026-11-26 by Claude Code, from the session of 2026-11-24.
Session id: `c2b16a44-9547-430d-94e1-af6e41e98140`.

**Date of the facts:** 2026-11-24, 17:30 PST, unless a line gives another
date. On 2026-11-26 only local files were checked again (section 11). Slack,
the emulator queue and the account state were **not** read again.

## Short version

- The knowledge for emulator runs now sits in two skills and one rule that
  Claude Code and Codex both load.
- A first run is prepared at the Spokane emulator, but it is not launched and
  it waits for Jibin's yes.
- Alexey requested the GA13 account on 2026-11-24, and no welcome mail was
  reported by 17:30 PST that day.

## Words used here

- **Asimov emulator**: a Cadence Palladium Z3 machine that runs the Asimov
  chip design. One second of chip time takes about 2,781 s of wall time at
  GA13 [Ref6].
- **GA13**: the Cadence cloud site. It has two launch hosts with 18 emulator
  boards each.
- **Spokane**: the local site. It has one emulator with 4 boards.
- **Release**: a dated copy of the `asimov` repository with prebuilt models.
  The name has the form `aMMDDHHMM`, for example `a10181848`.
- **Model**: one prebuilt variant of the chip inside a release.
- **`hemi_rtws_tlm`**: the default model (one half of the chip, with a
  reduced TWS block). It takes 4 boards.
- **Boot stack**: the asimov-os version that a release boots with. It fixes
  the SCP firmware, TF-A and the address map.
- **SCP**: the system control processor. Its firmware runs before Linux.
- **`run.sh`**: the one script that starts every emulator run
  (`emu/common/scripts/run.sh` in the `asimov` repository).
- **Queue**: the shared list of run requests. Each request has a number, for
  example #4045.
- **Skill**: a folder of instructions that an agent loads when a task needs
  it.
- **Team skill**: `palladium-emulation`, the team's run procedure.
- **Own skill**: `asimov-emu-models`, written in this session.
- **CME**: the Arm matrix-math unit beside each CPU cluster.
- **`cme-perf`, row set `pf`**: Jacob's test program for the CME, and its 12
  rows that measure prefetch.
- **SMS, OCM, SPM**: three memories that the test reads. SMS is the normal
  RAM of Linux. OCM is on-chip memory. SPM is an on-chip SRAM block.
- **RPRFM**: an Arm instruction that asks for a range of memory before the
  read reaches it.
- **Okta**: the login service of Cadence.
- **agentsrv**: the server where the agents run, inside a container named
  claude-dev.
- **`alpha`, `palladium-94a4`**: two lab hosts. `palladium-94a4` drives the
  Spokane emulator.
- **est.**: an estimate, not a measurement.
- **People**: Jeremy (asked for this work), Jesse Zhang (ran the emulator
  for Jibin until now), Jacob Geldbach (wrote the setup notes and the CME
  test), Alexey A (builds the releases and files account requests), Mitchell
  Stokes (lab hardware).

## 1. Goal

- Jeremy asked Jibin on 2026-11-23 to run the emulator directly, not through
  Jesse [Ref1].
- Jibin's question to the agent: how can every Claude Code session and Codex
  use the knowledge for these runs?
- The answer that was built: keep the facts in files that both tools load.
  Do not keep them in one session's memory.

## 2. Where the knowledge lives

```
 Claude Code session              Codex session
        |                               |
 ~/.claude/CLAUDE.md             ~/.codex/AGENTS.md
        |                               |
        +---- rule "# emulator" --------+
              (same 14 lines in both)
                       |
          +------------+-------------+
          |                          |
   team skill                   own skill
   palladium-emulation          asimov-emu-models
   HOW to run                   WHICH model, and
   (queue, stop, storage)       how far it is checked
```

| Item | Path | State |
|---|---|---|
| Own skill, real folder | `~/workspace/notebook/skills/asimov-emu-models/` | 3 files, 487 lines. **Not committed** to the notebook repository. |
| `SKILL.md` | same folder | The procedure: check for a new release, choose a model, qualify a model. No dated facts. |
| `models.md` | same folder | Dated table of releases, models, boot stacks, baselines, and a check log. Read it before every run. |
| `ga13-rules.md` | same folder | GA13 account, ssh, licence and sharing rules from Jacob's notes. |
| Links to the own skill | `~/.claude/skills/asimov-emu-models`, `~/.codex/skills/asimov-emu-models` | Both point to the real folder. |
| Team skill | plugin `palladium-emulation` from `positron-ai/aps-agent-skills` | Installed for Claude Code (user scope) and for Codex on agentsrv. |
| Global rule | section `# emulator` in `~/.claude/CLAUDE.md` and `~/.codex/AGENTS.md` | Present in both. |
| Repository clones | `~/dev/` (8 clones, Jacob's `AGENTS.md`, a `CLAUDE.md` link) | Start emulator sessions there. |
| Build and run trees | `/scratch/jhan/agent-builds/` | Holds the prepared first run (section 5). |

The rule that both tools read says:

- Load the team skill before any emulation action.
- Load the own skill and read `models.md` before choosing a release, a model
  or a boot stack.
- Check the table again when its newest check is older than 7 days.
- The default model is `hemi_rtws_tlm`. Use `--run-only` on a published
  release.
- **Every launch, build, stop and delete on a shared filer needs Jibin's yes
  for that one action.**

## 3. The two sites

| | GA13 (Cadence cloud) | Spokane (local) |
|---|---|---|
| Boards | 18 on each of 2 hosts | 4 |
| Entry host | `ga13ut01.cadence.com` (login only) | `alpha` or `palladium-94a4` |
| Launch host | `ga13pd01`, `ga13pd02` | `palladium-94a4` |
| Release folder | `/projects/positronem/asimov/` | `/emu/asimov/` |
| Account | personal Cadence account, **not issued yet** | Jibin's lab login, works now |
| Read by an agent of Jibin | no | yes, on 2026-11-23 and 2026-11-24 |

- From the claude-dev container, `ssh jhan@alpha` and
  `ssh jhan@palladium-94a4` work without a password [Ref4].
- The container itself has no `/tools`, `/emu`, `/ice` or `/projects`
  folder. So every emulator command goes through one of those two hosts.
- The Spokane queue file is `/ice/infra/asimov-emu/queue.sqlite3`. Agents
  read it. Agents never write it.

## 4. Models: the main facts of the table

The full table is `models.md` [Ref12]. These are the facts that decide a
run.

- **No catalog exists.** Alexey posts each release in Slack #emulation. A
  model that no post names must be tested by us [Ref1].
- **Stored results of Jibin** (runs 013 to 016) were measured on GA13
  release `a10280100`, model `hemi_rtws_tlm`, with Jesse's own firmware
  builds [Ref6].
- **Newest GA13 release in the table:** `a11171703`, announced 2026-11-18.
  Its post does **not** name `hemi_rtws_tlm`. It names `hemi_gc_rtws_tlm`
  and five other models as "Linux booted" [Ref7].
- **Newest GA13 release whose post names `hemi_rtws_tlm`:** `a11112150`,
  announced 2026-11-12, with asimov-os v0.0.23 [Ref7].
- **Since GA13 release `a11040933`** every hemi model includes the PCIe
  VirtualBridge. A run then needs a VirtualBridge licence seat [Ref7].
- **Spokane:** 68 release folders, 11 read. The newest one with a
  `hemi_rtws_tlm` build is `a11131100`. Its status is `unknown` [Ref4].
- **Spokane `a10181848`:** status `boots`. Alexey's own run record of
  2026-10-19 says `linux: booted` [Ref4]. It has the same RTL commit
  (`5645dbfd1`) as Jacob's GA13 request #4045 [Ref5].
- No row is checked against the GA13 folders. No agent of Jibin has had
  GA13 access.

## 5. First run: prepared, not launched

Jibin approved the idea on 2026-11-24: repeat a known row set before any
change. The launch itself still needs a yes.

| Item | Value |
|---|---|
| What | repeat of Jacob's GA13 request #4045 (`cme-perf`, row set `pf`) |
| Where | Spokane, started on `palladium-94a4` |
| Model | release `a10181848`, `hemi_rtws_tlm`, RTL commit `5645dbfd1`, 4 boards |
| Run tree | `/scratch/jhan/agent-builds/asimov-a10181848-pf` (658 MB, 22 links into the release) |
| Boot files | `/scratch/jhan/agent-builds/cme-perf-pf2/os/` (copy of Jacob's files, 12 of 12 checksums match) |
| Launch script | `/scratch/jhan/agent-builds/cme-perf-pf2/launch-spokane-pf.sh` |
| Length | 3,600,000,000 cycles, which is 1.8 s of chip time |
| Wall time | 80 to 95 minutes (est.) |
| Reference files of #4045 | `/scratch/jhan/agent-builds/cme-perf-pf2/ref-run-4045/` |

The core of the launch script:

```
HEMI_LINUX_BOOT=1 EMU_VDEBUG_PORT=8293
ASIMOV_OS_DIR=/scratch/jhan/agent-builds/cme-perf-pf2/os
emu/common/scripts/run.sh --task emu --test hemi_tlm --rtws \
  --run-only --run-cycles 3600000000 --timelimit 10800
```

The script first checks the host name, the 12 checksums, the commit and the
build profile. It stops with a clear word if one check fails.

Planned start, after the yes (a tmux session on the driver host):

```
ssh jhan@palladium-94a4 "tmux new-session -d -s <name> \
  'bash /scratch/jhan/agent-builds/cme-perf-pf2/launch-spokane-pf.sh \
   > /scratch/jhan/agent-builds/cme-perf-pf2/launch-<stamp>.log 2>&1'"
```

**What the yes covers:**

- All 4 Spokane boards for the whole run. Other requests wait in the queue.
- Writes into Alexey's release build folder
  (`/emu/asimov/a10181848/results/build.hemi_rtws_tlm.z3`).
  - The scripts of that commit run inside the linked folder. Their header
    calls this "fine for reuse" [Ref8].
  - The run overwrites 5 firmware hex files there.
  - It deletes and rewrites the console-log folder `uartout/` and 2 log
    files. Those files are leftovers of Jacob's test of 2026-10-19 [Ref4].
  - It appends to the message log `xe.msg`.
- A queue row without a job description. The `run.sh` of that commit has no
  such option [Ref8]. Text for anyone who asks: "First self-run by Jibin:
  repeat of the CME prefetch bench on hemi_rtws_tlm, to compare Spokane with
  the GA13 reference numbers."

**Two differences from Jacob's run:**

- A shorter cycle limit. Jacob's limit was 5,000,000,000 cycles, and a
  watcher stopped the run. The end marker `CME,done` came near 1.5 s of chip
  time (est.). His report says 1.03 s. That number is Linux uptime. The SCP
  firmware ran 0.45 s before Linux started [Ref5]. A limit of 1.8 s lets the
  run end without a stop from outside.
- No private link folder. At GA13 Jacob kept the release folder unwritten
  with a private folder of links. That folder could not be read from the
  container. So this run uses the standard link.

**Health checks after the launch** (from the team skill [Ref3]):

- Within 5 minutes: a queue line, or "acquired 4 boards" in the log.
- Within 10 minutes: `emu.log` is past the line `xc tbrun`.
- The console logs appear only at the end of the run
  (`uartout/uart_0.log` for the SCP, `uartout/uart_1.log` for Linux).

**Pass test:**

1. `python3 .../ref-run-4045/tool/check_cme_perf.py <run dir>/uartout/uart_1.log --rows pf`
   prints `cme-perf: PASS`.
2. Each row is compared with #4045.

Reference numbers of #4045, one CME on CPU 8, linear read [Ref5]:

| Memory | Hardware prefetcher only | With RPRFM, 1 KiB ahead |
|---|---|---|
| SMS | 34.520 GB/s | 36.891 GB/s |
| OCM | 22.083 GB/s | 23.306 GB/s |
| SPM | 14.583 GB/s | 14.581 GB/s |

Hypothesis: every row equals #4045. Reason: the RTL commit, the firmware and
the test binary are the same. The Spokane run is the test of this
hypothesis.

Checks done before the launch request, all read-only [Ref4][Ref8]:

- The old scripts use the same queue format as the queue file (same insert
  rule, migration version 3).
- The Cadence tool versions that the commit needs exist under
  `/tools/cadence` (WXE 25.08.003, IXCOM 25.08.003, PDAPP 25.06.200,
  Xcelium 25.09.004).
- Spokane queue request 1997 (4 boards, 4,400,000,000 cycles) finished with
  exit code 0 on 2026-11-24. It ran 100 minutes, from 14:10 to 15:50 PST.
- At 17:25 PST no request held boards, and no emulator process ran on
  `palladium-94a4`.

## 6. GA13 account

- Jibin asked Alexey by direct message on 2026-11-24 at 15:39 PST.
- Alexey answered at 15:43 PST: "no need to sign nda for emu cloud. I just
  requested access for you." [Ref2]
- Two earlier requests took one to two days [Ref9].
- Cadence sends a three-part mail titled "Welcome to the Positron Emulation
  Colo - GA Chamber" [Ref10].

Steps for Jibin when the mail arrives (agents never type passwords):

1. Okta: open `cadence.okta.com`. Log in as `<user name>@vcad.cadence.com`
   with the part 3 password. Set a new password and an authenticator app.
2. From `alpha` or agentsrv, run
   `ssh-copy-id -i ~/.ssh/id_ed25519.pub <user name>@ga13ut01.cadence.com`
   and type the part 2 password. The Notion page says not to change that
   password [Ref10].
3. Tell the agent the user name.

Then the agent adds the ssh entries from `ga13-rules.md`, tests the three
hosts, and reads the GA13 release folders.

Insufficient data on two points. The first login will show both.

- Whether ssh works before the Okta step.
- Whether the three GA13 hosts share one home folder.

## 7. Rules that bind every agent

- One yes from Jibin covers one launch, build, stop or delete on a shared
  filer.
- Agents never type or handle passwords, passphrases or tokens.
- Agents never write to the queue file. They never touch rows, processes or
  folders of other users.
- Always start a run through `run.sh`.
- Never use `--build` on a published release without the emulation owners.
- One run per clone of the repository.
- Do not run `git worktree prune`. Remove a worktree only with
  `git worktree remove`, on the host that created it [Ref11].

## 8. Environment facts found on the way

- Codex keeps one home folder per host
  (`CODEX_HOME=$HOME/codex-home-$HOSTNAME`). Only its `skills` folder is
  shared. So a Codex plugin install reaches one host only.
- `codex debug prompt-input "<text>"` prints the prompt that Codex would
  send. It makes no model call. It shows whether a skill or rule is loaded.
- Jibin's shell profile redefines `cd` to print a listing. Use absolute
  paths, or `bash --noprofile --norc -c '...'`.
- `palladium-94a4` has 128 CPUs and mounts `/home`, `/scratch`, `/emu`,
  `/tools` and `/ice`. The variable `MODULESHOME` must be unset for a run
  there.
- `ga13ut01.cadence.com` resolves and answers on port 22 from the
  container. No login was tried.

## 9. Corrections to earlier statements of the agent

| Earlier statement | Correct statement | Source |
|---|---|---|
| "The Spokane emulator failed its last four requests." | True until 2026-11-23. Request 1997 finished with exit code 0 on 2026-11-24. | [Ref4] |
| "Jesse names an NDA as an earlier step. Insufficient data." | The emulation cloud needs no NDA. | [Ref2] |
| "`CME,done` at about 1.03 s chip" (Jacob's report, repeated by the agent) | 1.03 s is Linux uptime. The chip time is near 1.5 s (est.). | [Ref5] |
| "`ASIMOV_OS_DIR` does not survive the ssh hop." (first draft of the launch script) | The scripts forward it. The script comment was fixed before any use. | [Ref8] |

## 10. Open items

| # | Item | Who |
|---|---|---|
| 1 | Yes or no for the prepared Spokane launch (section 5). Option: tell Alexey first, since the run writes into his release folder. | Jibin |
| 2 | First logins at GA13 when the mail arrives, then the user name to the agent (section 6). | Jibin |
| 3 | Add the ssh entries, test the 3 GA13 hosts, read the GA13 folders, update `models.md`. | agent, after item 2 |
| 4 | Commit `skills/asimov-emu-models/` to the notebook repository. Jibin has not asked for a commit. | Jibin decides |
| 5 | Confirm the status `perf-qualified` of GA13 `a10280100`. The agent set it. | Jibin |
| 6 | Codex homes on other hosts lack the team skill and the link to `~/.codex/AGENTS.md`. | agent, when asked |
| 7 | `~/.codex/AGENTS.md` lacks the section "workspace layout" that `~/.claude/CLAUDE.md` has. | agent, when asked |
| 8 | Claude Code sessions that were already running need `/reload-plugins` to see the team skill. | Jibin |
| 9 | Jacob's `~/dev/AGENTS.md` sets a PR format and "no AI attribution". Both conflict with Jibin's PR-description skill. Not resolved. | Jibin decides |
| 10 | No test prompts were run on the own skill. | agent, when asked |

Not read (scope that was skipped):

- The GA13 folders. Whether GA13 `a10181848` still exists is unknown.
- 57 of the 68 Spokane release folders.
- Jacob's CME files 01 and 05, and his setup files 02, 03 and scripts.
- The Cadence welcome mail. The agent does not open it, because it holds
  passwords.

## 11. Checked again on 2026-11-26 (local files only)

- The run tree, the boot-file folder and the launch script exist.
- The folder `cme-perf-pf2/` holds no `launch-*.log` file. So the agent's
  planned launch did not run.
- `skills/asimov-emu-models/` is still untracked in the notebook
  repository.
- Both skill links exist. `~/dev` holds the 8 clones.
- `~/.ssh/config` has no `ga13` entry.

## 12. How to continue

- Same session: `cd /home/jhan/workspace/titan/cache-perf/asimov`, then
  `claude --resume c2b16a44-9547-430d-94e1-af6e41e98140` (on agentsrv, in
  the claude-dev container).
- New session, Claude Code or Codex: start in `~/dev`. Say what you want to
  run. The rule `# emulator` makes the agent load both skills.
- The agent's own memory note is
  `asimov-emulator-self-serve-sources.md` in the memory folder of this
  project. It points to the same files.

## References

- [Ref1] Slack direct messages between Jesse Zhang and Jibin, 2026-10-30 and 2026-11-23.
- [Ref2] Slack direct messages between Jibin and Alexey A, 2026-11-24, 15:39 to 15:43 PST.
- [Ref3] Team skill `palladium-emulation`, `SKILL.md` (610 lines), plugin version `1b0801cc8809`.
- [Ref4] Read-only commands on `alpha`, `palladium-94a4` and agentsrv, 2026-11-23 and 2026-11-24: the queue file, `run.sh --show-in-use`, `/emu/asimov/`, `/tools/cadence`.
- [Ref5] `/scratch/jgeldbach/asimov-dpa-stress/palladium/cme-perf-pf2/` (`README.md`, `MANIFEST.md`, and `results/run-4045/`: `RUN-REPORT.md`, `runcmeperf-pf2.sh`, `uartout/`).
- [Ref6] Jesse's run records, `results/membench-jibin-013` to `-016/README.md` in this folder's parent, section "Platform".
- [Ref7] Slack #emulation, release posts by Alexey A of 2026-11-05, 2026-11-10, 2026-11-12 and 2026-11-18. Read up to 2026-11-24, 14:36 PST.
- [Ref8] `asimov` repository at commit `5645dbfd1`: `emu/common/scripts/run.sh`, `link_results.sh`, `emu_env.sh`, and `emu/hemi_tlm/scripts/run_emu.sh`.
- [Ref9] Slack #emulation: account requests of 2026-10-27 and 2026-11-09, with Alexey's answers.
- [Ref10] Notion page "Cadence Cloud (Emulation) Getting Started", last edited 2026-08-04.
- [Ref11] Jacob Geldbach, `/scratch/jgeldbach/env-setup-general/04-emulation.md` and `~/dev/AGENTS.md`, dated 2026-11-02.
- [Ref12] The own skill: `~/workspace/notebook/skills/asimov-emu-models/` (`SKILL.md`, `models.md`, `ga13-rules.md`).

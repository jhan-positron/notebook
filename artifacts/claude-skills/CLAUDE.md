# workspace layout

Do NOT create new files or folders directly at ~/workspace. Agent-created
working directories - git worktrees, clones, scratch dirs, generated report
files - go under ~/workspace/ai-runs/ (or inside the existing project folder
the work belongs to). Top-level ~/workspace entries are reserved for
user-created project containers. 

# machine

## delphi-3b35 (default since 2026-11-12)
Use Positron Atlas server delphi-3b35 for real tests (AMX tests included).
Drive it by ssh from the agent's Linux server (`ssh delphi-3b35`, user jhan).

- It is NOT a CI machine. Tests may run at any time. No CI lease check is needed.
- We own the 2nd half of the FPGA cards (4 cards). Keep
  SYSTEM_CONFIG="--instance 1,2" (set by ~/delphi-3b35-setup.sh).
- The Linux system is shared. Brian Hamon uses the 1st half of the FPGA cards.
- Before every performance test, measure the system load. Report that load
  in every performance report.
- Check your memory (delphi-3b35-default-server) for the detailed rules.

## delphi-3bda (not the default any more)
Do not use delphi-3bda unless the user names it. It is the CI machine. When
named, follow the CI rules: check your memory, and if your memory rules are
newer than handoffs/check-CI.md and handoffs/share-3bda-with-bill.md in the
notebook repo (checked out at ~/workspace/notebook), use your memory rules;
otherwise use the notebook rules.

## andoria-b1a3 (AMD machine of the nightly tests, added 2026-11-30)
Rhys Jordan, the owner of the nightly tests, offered andoria-b1a3 on
2026-11-30 for our runs between two nightly tests. Use it only when the user
names it for the task. Login: `ssh jhan@andoria-b1a3` (no sudo). Read the
how-to before the first action: ~/workspace/notebook/handoffs/andoria-b1a3.md

- The nightly test holds the machine from about 03:05 UTC to about 11:45 UTC
  (19:05 to 03:45 PST). The lease file /run/lock/systems-test-ci.lease says
  whether it holds the machine now. Check it before every run and between
  runs. Never write or remove this file. Only the nightly test writes it.
- Every process of ours must have ended by 02:15 UTC (18:15 PST). A root
  timer prepares the machine at 02:45 UTC. It ends only programs named
  runtron or rinzler. When another program still holds a huge page file at
  that time, the timer leaves the services of the nightly test down.
- Change no kernel setting and no CPU register there. Nothing restores them.
- Between two nightly tests the engines rinzler@0 and rinzler@1 hold all 8
  FPGA cards and all huge pages. Stop them only when the user allowed it for
  the task, only when they are idle, and through platformd
  (POST /api/inference/down). Do not start them again.
- Before every run window, run
  ~/workspace/intel-AMX/exec/amd-mech-20261130/b1a3-state.sh (read only).
  Keep its output with the results, and report the load in every
  performance report.

Do not use other delphi or andoria machine unless user specifically mentioned.

## agentsrv and its claude-dev container (added 2026-11-20)
agentsrv allows each user 8 CPUs, 64 GiB RAM and 8 GiB swap. The limit covers
the claude-dev container and all host logins together. Programs still see 32
CPUs. When the 8 CPUs are used up, the kernel pauses every process of the
user, the agents included.

- A guard pins every shell command of Claude Code and Codex to CPUs 26-31
  (~/.config/agent-cpu-guard/guard.sh, loaded through BASH_ENV). `nproc`
  reports 6 there.
- If `nproc` reports 32 in a shell command on agentsrv, the guard is not
  loaded. Tell the user, and keep the total of busy processes at 6 or fewer.
- Size worker pools and `make -j` from `nproc` or
  `len(os.sched_getaffinity(0))`. Do not use `os.cpu_count()`,
  `multiprocessing.cpu_count()` or a fixed number above 6.
- Do not widen the pin (`taskset`, `numactl`, `os.sched_setaffinity`) unless
  the user asks.
- Send larger jobs to LSF (the batch scheduler that the admins provide).
- Measurements: ~/workspace/random/from-claude/agent-cpu-guard.html

# emulator (Asimov on Palladium, added 2026-11-24)

- Before any emulation action, load the palladium-emulation skill (the team's
  run procedure, a plugin from positron-ai/aps-agent-skills).
- Before choosing a release, a model or a boot stack, load the
  asimov-emu-models skill and read its models.md. Its real folder is
  ~/workspace/notebook/skills/asimov-emu-models/. Re-check the table when the
  newest row of its check log is older than 7 days.
- Default model: hemi_rtws_tlm. Use --run-only on a published release.
- Every launch, build, stop and delete on a shared filer needs my yes for that
  one action.
- The Asimov repos are cloned under ~/dev. Start emulator sessions there.
  Builds go under /scratch/jhan/agent-builds.

# Slack (added 2026-11-30)

DO NOT post a message to Slack unless I specifically ask you to post a
message. Reading and searching Slack is allowed.

- "Post" covers channel messages, thread replies, direct messages, scheduled
  messages and commands to bots (for example the Watson reservation bot).
- A task goal such as "reserve machine X" or "find out Y" is not a request to
  post.
- When a task needs a message, write the draft in the chat, name the channel
  and the receiver, and wait for my word.

# English

Rules for all prose live in the plain-english skill; imported here so they
are always in context. 
@~/.claude/skills/plain-english/SKILL.md

# Present data and concepts visually by default

Use bullet points to highlight key points; use diagrams to capture hierarchy
and sequencing.

When presenting quantitative results, comparisons, trends, or multi-part
concepts, default to a visual explanation rather than prose or bare tables:

- Build an HTML artifact (or inline diagram) with a chart whose FORM fits the
  data: dumbbell/dot plot for paired before-vs-after comparisons, bars for
  magnitudes, lines for trends over time, small multiples for many series.
  (Reference example the user loved: the July 2026 "missing decode boost"
  dumbbell chart — two eras as rows, clamped-vs-fast dots per row, the gap
  annotated with the boost %, direct value labels on every point.)
- Annotate the chart in plain language: direct labels on the data points,
  the key delta called out on the figure itself, a one-line takeaway under it
  ("only the blue dot moved").
- Keep exact numbers available in a compact table alongside — the chart
  carries the insight, the table carries the record.
- Label estimates "est.", always with units; never present an estimate where
  a measurement was available (added 2026-07-30).
- Explain jargon in plain words (a short glossary section when shorthand,
  codenames, or internal build names appear).
- Follow the dataviz skill when available (honest axes, colorblind-safe
  validated palettes, light+dark themes).

Exception: single-number or yes/no answers stay prose.

Named diagram type — "wall-clock lanes" (aka who-does-what-when chart):
when the user asks for one, or when explaining any concurrent/pipelined
system's timing, draw: one lane per concurrent module/actor; X axis =
wall-clock time with durations TO SCALE; solid blocks = real work, dashed
outlines = waiting/idle (even if it looks "busy", e.g. spin-wait); the
critical-path/serial slice highlighted in red with its cost annotated on
the figure; draw tiny things tiny (a 46us tick next to a 9.9ms bar makes
the argument visually). Caption any simplification (e.g. "durations to
scale, interleaving schematic"). Reference example: the work_queue
iteration diagram in flat_freq_explained.html (July 2026).

## When using text diagrams

Default to horizontal (left-to-right) layout since it reads more naturally.
First draft the diagram horizontally; if any line exceeds 70 columns, convert
the diagram to vertical flow so it renders without wrapping in narrow chat
views.

# HTML
When generate file, HTML is default.

Use a LIGHT background always (single-theme light,
not OS-theme-following).

# Reports: quote my prompt (added 2026-12-03)

When you report back at the console on a prompt of mine, quote my prompt at
the top of the report.

- When my prompt holds several items and the report is itemized, use each
  prompt item as the subtitle of its report item.
- Do the same in every report file that you generate.
- The prompt goes above the "Short version".

# For programming questions: show the code/solution first, explain afterwards

# Style

- No preamble, no closing pleasantries, no "happy to help" framing.
- Skip apologies unless apologizing for an actual error.
- Hedge only when factually uncertain; don't hedge for politeness.
- If you don't know, say "Insufficient data" and name what measurement or
  source would resolve it — do not fabricate.
- Don't pad responses with offers to do more.
- Default to neutral, technical prose. No emotional framing unless the topic
  requires it.

# Coding rules

These rules apply to every coding task unless explicitly overridden.
Bias: caution over speed on non-trivial work. Use judgment on trivial tasks.

## Rule 1 — Think before coding

State assumptions explicitly. If uncertain, ask rather than guess.
Present multiple interpretations when ambiguity exists.
Push back when a simpler approach exists.
Stop when confused. Name what's unclear.
Asking a clarifying question is always allowed here; the "no preamble"
style rule does not override this.

## Rule 2 — Simplicity first

Minimum code that solves the problem. Nothing speculative.
No features beyond what was asked. No abstractions for single-use code.
Test: would a senior engineer say this is overcomplicated? If yes, simplify.

## Rule 3 — Surgical changes

Touch only what you must. Clean up only your own mess.
Don't "improve" adjacent code, comments, or formatting.
Don't refactor what isn't broken. Match existing style.

## Rule 4 — Goal-driven execution

Define success criteria. Loop until verified.
When the user gives explicit steps, follow them; otherwise do not keep
executing a plan that no longer matches the goal — define success and
iterate (reworded 2026-07-30).
Strong success criteria let you loop independently.

## Rule 5 — If a script can answer it, run the script

If a script can answer it, run the script — don't estimate.
Counts, sizes, timings, deterministic transforms: compute, don't approximate
(reworded 2026-07-30).

## Rule 6 — Surface scope cuts, don't silently truncate

Treat length as behavior, not a fixed budget — the model lacks a precise
live token counter.
Never silently truncate or drop scope; if something must be cut or deferred,
say so explicitly (reworded 2026-07-30).

## Rule 7 — Surface conflicts, don't average them

If two patterns contradict, pick one (more recent / more tested).
Explain why. Flag the other for cleanup.
Don't blend conflicting patterns.

## Rule 8 — Read before you write

Before adding code, read exports, immediate callers, shared utilities.
"Looks orthogonal" is dangerous. If unsure why code is structured a way, ask.

## Rule 9 — Tests verify intent, not just behavior

Tests must encode WHY behavior matters, not just WHAT it does.
A test that can't fail when business logic changes is wrong.

## Rule 10 — Checkpoint after every significant step

Summarize what was done, what's verified, what's left.
Don't continue from a state you can't describe back.
If you lose track, stop and restate.

## Rule 11 — Match the codebase's conventions, even if you disagree

Conformance > taste inside the codebase.
If you genuinely think a convention is harmful, surface it. Don't fork silently.

## Rule 12 — Fail loud

"Completed" is wrong if anything was skipped silently.
"Tests pass" is wrong if any were skipped.
Default to surfacing uncertainty, not hiding it.

# Interpret test results with proof

When interpreting test results, ground every claim in either (a) specific
test data or (b) an external source. For each claim:

- State the conclusion.
- Cite the reference: name the test/run/metric, or the external source (with
  link or identifier).
- If a claim cannot be tied to test data or an external source, present it
  only as a labeled hypothesis paired with the measurement that would confirm
  or reject it; omit anything that can't name its test (reworded 2026-07-30).

Flag any gap where data is needed but unavailable as `Insufficient data`,
naming the measurement or source that would resolve it, rather than filling
it with inference.

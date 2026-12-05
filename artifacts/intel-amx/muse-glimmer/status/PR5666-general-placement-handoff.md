# Handoff: the general placement work after tron PR 5666

Written 2026-12-01 00:46 UTC by the Claude session that wrote the reply on a general design on the PR
[Ref2]. Revised 2026-12-01 01:15 UTC after round 1 of the review, 01:34 UTC after round 2 and 01:41 UTC
after round 3 (the findings are in the review record beside this file). The second revision also takes in a
change of the base: since 00:36 another session executes plan A, and at 01:19 it finished run scripts for the
nightly machine (section 4). It is for the agent that jhan starts next, and for the agent that reviews this
file. All times are UTC. Paths without a leading `/` or `~` are relative to
`/home/jhan/workspace/intel-AMX`.

## Short version

jhan decided on 2026-12-01 that PR 5666 does not wait for the general work, and left the choice of the work
items to this session. Item A (find the cause) is in execution by another session since 00:36, and item B
starts: a check that scans the stack position of a finished build on the machine of the nightly tests, with
the run scripts that the session of item A made for that machine. Items C (a placing form for the second
kernel) and D (shared code) wait until item A has confirmed a cause or has stopped, and jhan has then chosen
the remedy.

## Words used here

- **tron**: the inference program under test. **rinzler**: its production server. **runtron**: its command-line
  tool.
- **PR 5666**: https://github.com/positron-ai/tron/pull/5666, a draft. It gives the two work arrays of one
  attention kernel a constant offset inside a memory page [Ref1].
- **Kernel**: the compiled attention function of one model shape (`apply_page_range`, with `apply_page_tok`
  inlined). It computes attention on the CPU. **Second kernel**: the kernel of llama-3.1-8b. PR 5666 changes the
  kernel of Muse Glimmer 30B only.
- **`s_pages`**: the score array of the kernel, a local variable on the stack. **Wrapper**: the type
  `page_placed<T, offset>` of PR 5666. It gives a local variable a constant offset.
- **Offset**: the start address of a variable modulo 4,096 bytes (one memory page).
- **Stack position**: the place of the stack frames of a worker thread, modulo 4,096 bytes. **glibc setting**:
  the environment variable `GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes>` (512 by default). It moves
  the stack position of every thread without a rebuild. glibc is the C library.
- **Nightly test**: the system test that installs the newest tron package every night and measures decode
  rates. **Nightly machine**: andoria-b1a3, with 2 AMD EPYC 9654 CPUs and 8 FPGA cards. An FPGA card is the
  accelerator that runs the dense part of a model.
- **Lease, prep step, engines, platformd, run window**: terms of the nightly machine. The how-to defines them
  [Ref6]. In short: the lease is the file that the nightly test holds while it runs. The prep step is a root
  timer at 02:45 that prepares the machine. The engines are the two rinzler services of the nightly test.
  platformd is their control service. A run window is the part of a day in which we run our work.
- **Cell**: one model with one load. **Cell G**: Muse Glimmer 30B, 2 engines of 4 cards, 8 users, prompt 1024.
  **Cell L**: llama-3.1-8b, 4 engines of 2 cards, 32 users, prompt 4096. Both generate 1,536 tokens per request.
- **Arm**: one rinzler file under test, by its letter in the run scripts. **x**: the file of the nightly package
  of 2026-11-25 (normal rates). **y**: the file of 2026-11-26 (first low night). **S**: our build of commit
  `986cdca562`, whose kernels equal those of the PR head. **F**: our build with both kernels placed.
- **Pilot run**: one run with tron's own attention timers (`TRON_ATTN_STATS=1`), about 60 to 100 s long.
  **Layer time**: the time of one attention layer on the CPU from these timers, in microseconds (us).
  **Reference run**: a pilot run of arm x or y at the default glibc setting.
- **T**: the limit for a difference of layer times in the fix work. It is half of the nightly loss, as time per
  layer: 2.6 us in cell G and 5.3 us in cell L.
- **Queue**: one list of pilot runs that a script runs one after the other on the test machine.
- **Scan**: 16 pilot runs of one arm at 16 glibc settings. **Spread**: the slowest layer time of a scan minus the
  fastest. **Pilot comparison**: fresh pairs of pilot runs of two settings, with a verdict from the 97.5 %
  interval of the paired differences. **Block**: 4 such pairs with 6 reference runs, run as one queue.
- **Hard deadline, work end, cleanup end**: the three times that end a run window of item B (section 5.2). The
  hard deadline is 02:15, the time by which every process of ours has ended [Ref6].
- **Session of plan A**: the Claude session that wrote plan A and executes it since 2026-12-01 00:36 [Ref12].
- **The base**: the run scripts for andoria-b1a3 in `exec/amd-mech-20261130/b1a3/`, made by the session of
  plan A [Ref12]. Three of its terms: the **stop time** is the time after which a queue starts no run and is
  ended. The **stop flag** is a file that a script writes when a rule forbids the next run. The **cleanup**
  (the base calls it sweep) ends what a queue left behind and checks the result. The base is not the **base
  build**: that is our build of the commit of the nightly files, without a placement (arm M).
- **Decode rate**: generated tokens per second per user (TPS).
- **Nightly watch**: our daily read of the nightly results. Its band is the normal value of a series +-0.75 %
  [Ref9].
- **Plan A**: the plan for item A, `muse-glimmer/status/PR5666-root-cause.md` [Ref4].
- **AMD CPU, Intel CPU**: AMD EPYC 9654 and Intel Xeon 6962P. **AMX**: the matrix instruction set of Intel CPUs.
- **est.**: estimate.

## 1. The decisions behind this handoff

### 1.1 jhan's decisions

jhan asked on the PR for a general solution in place of the specific fix [Ref1]. The reply on the PR closed
with two open points: whether PR 5666 waits for the general work, and which work items start [Ref2]. jhan
answered in the chat on 2026-12-01:

> my decision:
> 1. no, PR 5666 does not need to wait for general work
> 2. you call it which work items to start.
>
> Please write a handoff md file to status/, another agent will review it

### 1.2 The call of this session

| Item | What it is | Call |
|---|---|---|
| A | Find the cause inside the CPU [Ref4]. | In execution since 2026-12-01 00:36, by the session of plan A, on jhan's order there [Ref12]. |
| B | Detect: scan the stack position of a finished build, as a check that can repeat. | Starts now. |
| C | Find a placing form that passes for the second kernel on both CPU models. | Waits for the end of item A and for jhan's choice of the remedy (section 7). |
| D | Move the parts of the chosen remedy that other kernels can use into shared code. With a placing form these are the wrapper, the test build mode and the recipe. | Waits until the chosen remedy has passed for both kernels on both CPU models. With a placing form that is the end of item C. With a loop change it is the end of the plan of that change. |
| PR 5666 | The fix of one kernel. | Continues by itself (section 8). |

```
PR 5666   ---- its own steps (section 8) ----------> merge

item A    === in execution ===> step 5 confirms a cause,
                                or plan A stops
                                      |
item B    == B1 ==> B2 ==> B3         v
          add to    run     standing  jhan chooses
          scripts   window  form      the remedy
                                      |
                       +--------------+--------------+
                       v                             v
item C    a placing form: item C         a loop change: its own plan
                       |                             |
                       +--------------+--------------+
                                      v
item D    . . . . waits until the remedy has passed . . . . .
```

### 1.3 Why this order

- **Item A runs.**
  - jhan asked for the cause in the first comment on the PR [Ref3].
  - jhan ordered its execution on 2026-12-01 00:36, in the chat of the session of plan A. This session learned
    it at 01:22 from the record of that session [Ref12].
  - Its result decides what items C and D are: a rule for the offset, a change of the loop that removes the
    effect, or a placing form.
  - Its plan has a stop rule and a proposed budget of two working days [Ref4].
- **Item B starts.**
  - It needs no change of the tron source. Its test files exist [Ref5].
  - Item C will use the check as one part of its acceptance test (section 7).
  - Plan A does not use the check as its acceptance test. Step 5 of plan A confirms a cause by controlled
    comparisons of its own (section 6). The two items share the run scripts.
  - The run scripts for the nightly machine exist since 2026-12-01 01:19. The session of plan A made them for
    its own runs [Ref12]. Step B1 adds the parts of the check to them.
  - Run window 1 of plan A holds the first runs of ours on the nightly machine. It starts with smoke runs and
    one controlled comparison [Ref12]. Step B2 comes after it.
  - It shows whether the llama-3.1-8b kernel of one nightly file depends on the stack position on the nightly
    machine. The file is the one of 2026-11-26 (arm y). PR 5666 leaves that model open: on andoria-11 the
    layer time of the base build spreads by 56.4 us (6.0 %) over 16 stack positions [Ref2]. A statement on a
    later nightly file needs a run of that file (section 5.3).
  - Why it runs on the nightly machine, and not on andoria-11 where the scripts of the fix work run:
    - Plan A runs on andoria-b1a3, and the scripts with the rules of that machine exist [Ref12].
    - The stored results already hold these scans for andoria-11, except for arm S [Ref5].
    - Any other andoria machine needs jhan to name it.
- **Item C waits.**
  - The cause can replace the placement. A placing form that is built now can be made useless by the result of
    item A.
  - Only step 5 of plan A shows this in tron: whether one change removes the effect for both models, and what
    that change costs [Ref4]. So item C waits for step 5, and not for the lead of step 4.
  - Each candidate form costs builds and runs on both CPU models, est. half a working day.
  - llama-3.1-8b with 32 users is inside its normal band in the nightly test today: 29.54 TPS as the median of
    the last 5 nights, against a normal value of 29.68 TPS (-0.47 %, and the band is +-0.75 %) [Ref9].
- **Item D waits.** A shared wrapper must first pass for a second kernel. With the second kernel placed, the
  wrapper of PR 5666 cost 0.59 % of the decode rate on the Intel CPU with AMX (97.5 % interval -0.97 % to
  -0.21 %, 8 paired runs) [Ref2].

## 2. Your task

### 2.1 The goal

- Item B is done in three steps: the parts of the check are added to the base, and its open rules are closed
  (B1). The check has run on andoria-b1a3 with a verdict for each line of its run list (B2). A proposal for
  its standing form is with jhan (B3).
- Item A runs by its own plan, in its own session. Section 6 says how the two items share the machine and the
  scripts.

### 2.2 Done when

- B1: every dry check of section 5.2 has passed, with its output stored.
- B2: every line of the run list of section 5.3 has a verdict by the rules of section 5.1, or is reported as
  not run with the reason. Or a stop point of section 10 is reached and jhan has the report.
- B3: jhan has the proposal of section 5.4.

### 2.3 What you deliver

1. The scripts of the check, with a README that holds the design, the rules and a state table (newest entry
   last). Section 5.2 says in which folder they live.
2. The results in `exec/results/placement-check-20261201/andoria-b1a3/`, with the output of the state reader
   for every run window.
3. A result page as an HTML file with a light background: one chart per scan (the layer time over the 16
   settings, with the reference runs and the limit), the table of verdicts with intervals, the load of the
   machine, and what did not run.
4. A report to jhan in the chat at each point that section 10 names.

### 2.4 Not your task

- Items C and D.
- Any change of the tron source, any push, any text or label on the PR, any CI run.
- The content of plan A, and the folder `exec/amd-mech-20261130/` of its session. Change nothing there, unless
  you are that session or jhan gives you plan A too.
- The nightly watch. Another session runs it.
- The PR comment on huge pages. Another session answered it (section 8).

## 3. Read first, in this order

1. This file.
2. The rules of the nightly machine: `~/.claude/CLAUDE.md`, section "andoria-b1a3", and the how-to
   `~/workspace/notebook/handoffs/andoria-b1a3.md` [Ref6].
3. The reply on the general design [Ref2], and its record `exec/pr5666-general-20261130/README.md`.
4. Plan A, at least its first section and its section on the machine [Ref4]. Then the record of its
   execution, `exec/amd-mech-20261130/README.md`: the sections "Run scripts for andoria-b1a3" and "Run window
   1 on andoria-b1a3", and the newest rows of its state table [Ref12]. The first section of plan A is older
   than its execution.
5. The rules of the fix work for pilot runs: section 4.4 of `muse-glimmer/status/fix-amd-regression.md`
   (rule 2 pilot comparison, rule 3 scan, rule 4 noisy queue, rule 5 selection) [Ref7]. Section 5.1 of this
   file says where the check differs from them.
6. The record of the fix work, `exec/amd-fix-20261128/README.md`: the rows "S3c", "S5 item 1" and the rows of
   build I show the scan and the comparison in use [Ref5].
7. The scripts that you reuse:
   - The base, `exec/amd-mech-20261130/b1a3/` [Ref12]:
     - the rules of the machine: `guard-b1a3.sh`, `watchdog-b1a3.sh`, `engines-down-b1a3.sh`, `sweep-b1a3.sh`,
       `settings-andoria-b1a3.sh`, `dry-tests.sh`;
     - the queues and the read-out: `queue-pairs.sh`, `queue-extra.sh`, `scan-summary.py`,
       `pilot-compare.py`, and `attnstats-summary.py` (`scan-summary.py` loads it);
     - one run: `l2-chain.sh`, `l2-run.sh`, `l2-start.sh`, `l2-stop.sh`, `l2-prepare-arms.sh`;
     - the helpers of a run: `l2-load.py` (the load client), `load-snapshot.py` (the load of the machine) and
       `filepages.py` (`l2-run.sh` and `l2-prepare-arms.sh` call it).
   - From the fix folder `exec/amd-fix-20261128/` [Ref10]: `queue-glibc-scan.sh`, the scan queue. The base has
     none.

## 4. What exists today

| Item | State on 2026-12-01 01:25 |
|---|---|
| PR 5666 | A draft at head `31d665ab90`, label `Skip benchmarks`. The CI build and test jobs have not run. 5 conversation comments (read at 00:45). |
| Reply on the general design | Posted 00:16 as comment 7296135311 [Ref2]. It names the items A to D. |
| Plan A | In execution since 00:36 by its session, on jhan's order in the chat of that session. jhan's decisions there at 00:45: the stop of the nightly engines is allowed for that task, and the first runs with cards start when the nightly test releases the lease, at about 11:45 on 2026-12-01. No step with cards has run. Its run window 1 is designed: smoke runs, one controlled comparison, then the counter runs of step 2 [Ref12]. |
| Run scripts for andoria-b1a3 | The base: `exec/amd-mech-20261130/b1a3/`, finished at 01:19 by the session of plan A. It has a stop time, a lease read, a watchdog and a cleanup per queue, and a script for the stop of the nightly engines. 62 dry tests pass. It has no scan queue. Some rules that the review of this handoff asked for are open in it (section 5.2) [Ref12]. |
| Scan and comparison scripts of the fix work | In `exec/amd-fix-20261128/`. They ran on andoria-11 and andoria-07. A queue runs on after a failed run, and the read-out can give a verdict from a queue with missing runs [Ref10]. The base took the two read-out scripts without a change [Ref12]. |
| Stored results of the check | andoria-11, spread over 16 settings: base build 3.2 us (cell G) and 56.4 us (cell L). Test build with the score array at a measured offset: 1.0 us and 4.5 us [Ref2] [Ref5]. |
| Files to test | Nightly files x and y: `~/workspace/ai-runs/amd-regress-20261127-debs/unpacked/` (205 MB per package). Builds S and F: `~/workspace/ai-runs/amd-fix-20261128-stage/unpacked/` (109 MB per build). The settings file of andoria-11 holds their sha256 values. |
| andoria-b1a3 | Offered by the owner of the nightly tests on 2026-11-30. No run of ours with cards has happened there. The engines hold all 8 cards and all 280 huge pages between two nightly tests. The jhan account can count events with `perf stat` since 00:37. Sampling with data addresses does not work under its kernel [Ref6] [Ref12]. |
| Nightly series, AMD | Muse Glimmer 30B with 8 users: 78.32 TPS as the median of the 5 nights since PR 5022, against a normal value of 79.75 TPS (-1.79 %). The nightly report of 2026-11-30 says FAILED on the limit of the slowest request. llama-3.1-8b with 32 users: 29.54 TPS against 29.68 TPS (-0.47 %), inside its band [Ref9]. |

## 5. Work item B: the stack position check

### 5.1 What the check is

The check answers one question for one rinzler file in one cell: does the layer time depend on the stack
position? It follows the two-stage method of the fix work [Ref7]. It differs from that method in the selection
(rule 2) and in the rule for a valid queue (rule 4). These rules are fixed now, before any run:

1. **Scan** (exploring). 16 pilot runs of the arm at the glibc settings 512 + k x 256 bytes, k = 0 to 15, in
   a random order with a fixed seed. 6 reference runs: arms x and y at the start, in the middle and at the end
   (`queue-glibc-scan.sh`).
2. **Selection.** The comparison takes the slowest and the fastest setting of the scan (the fields
   `raw_slowest` and `raw_fastest` of `scan-summary.py`).
   - Rule 5 of the fix work is not used. It takes a setting only when its two neighbours differ from it by at
     most T. In the stored scan of the base build in cell L on andoria-11, it gives 3,840 bytes for the
     slowest and for the fastest setting. The slowest and the fastest setting of that scan are 2,304 and
     1,792 bytes, and they are 56.43 us apart [Ref5].
   - The two settings must differ. When they are equal, no comparison runs, and the verdict is "not decided".
   - The comparison uses fresh runs. So it does not use the data of the selection a second time. Its own
     sample still has uncertainty: the verdict comes from a 97.5 % interval.
3. **Pilot comparison** (controlled). One block is 4 fresh pairs, the slowest setting against the fastest,
   with 6 reference runs (`queue-pairs.sh`, `pilot-compare.py`). The verdict of the first valid block is
   "differs", "same" or "open". After "open", one more block runs. The verdict then comes from the 8 pairs of
   the first two valid blocks, and an "open" stays.
4. **Valid queue.** A scan or a block is used only when it is valid. Valid means all three:
   - Complete. Every planned run has its marker `.ok` and the timers of every engine. A scan has 16 runs at
     16 different settings and 6 reference runs at the default setting. A block has 8 runs in 4 pairs and 6
     reference runs. The settings are read from the recorded environment of the engines.
   - Quiet. The three reference runs of each arm span at most T.
   - Fresh. No run name of the queue existed before the queue started. `l2-run.sh` skips a run whose marker
     `.ok` exists, so an old run would count as a new one [Ref10].

   What follows when a queue is not valid:
   - No selection and no verdict comes from it. No run of it enters a later result.
   - Complete, and not quiet: the queue runs once more. Every run gets a new pass number, the reference runs
     included. When the second queue is not quiet either, the verdict of the line is "not decided".
   - Not complete: the line ends without a verdict. The report names the missing run and the reason (a
     failed run, a refused run, the work end, or the lease).
5. **Verdict of the check.**
   - "depends on the stack position": the comparison says "differs". One pair of settings that differs by
     more than T shows the dependence.
   - "no dependence found within T": the comparison says "same", and no other setting of the scan lies more
     than T above the fastest setting. The comparison covers the tested pair. The scan covers the other 14
     settings with one run each.
   - "not decided": the comparison is open after 8 pairs. Or the comparison says "same", and another setting
     of the scan lies more than T above the fastest setting. The report then names these settings as not
     tested. Or a queue was not quiet twice.
6. **T** is 2.6 us in cell G and 5.3 us in cell L in the run window of step B2. These are the values of the fix
   work, so the results compare with andoria-11. Step B3 proposes the standing limit.

Known limits of the check:

- The settings are 256 bytes apart. So the scan can miss the slowest position. On andoria-11 the scan of the
  base build showed 3.2 us in cell G, and the controlled test of the worst offset showed 4.60 us [Ref2].
- Each setting of the scan has one run. A slow setting can read fast by chance. The check then does not test
  it.
- A verdict holds for the tested file. Another build of the same commit is another file (section 5.3).
- It moves stack data only. No test of this work moved heap data or static data.
- On andoria-b1a3 no tool has shown the real stack position or the real address of an array yet. The account
  can count events there since 2026-12-01. A sampler of the stack pointer is not tried on this machine
  [Ref12]. Until one works there, the check works with the settings alone.
- A variable at a constant slow offset passes the check. The check finds a dependence, not a slow place.

### 5.2 Step B1: add the check to the run scripts of andoria-b1a3 (no machine, est. one working day)

**The base.** Run scripts for andoria-b1a3 exist since 2026-12-01 01:19: the folder
`exec/amd-mech-20261130/b1a3/`. The session of plan A made them from the scripts of the fix work, for its own
runs. Its 62 dry tests pass, and no run with cards has happened [Ref12]. The how-to names this folder as the run
scripts of the machine [Ref6]. So B1 does not write the rules of the machine a second time. It builds on the
base.

Where B1 works depends on decision 2 of section 12:

- One session for both items (recommended): B1 adds its files to the folder of the base, and it changes the
  base where a rule below is open.
- Two sessions: B1 works in a copy of the base, `exec/placement-check-20261201/`. It changes no file of the
  session of plan A. It reports every change of a rule script to jhan: `guard-b1a3.sh`, `watchdog-b1a3.sh`,
  `engines-down-b1a3.sh`, `sweep-b1a3.sh` and the queue scripts. The two copies must not differ without a
  decision.

**The three times of a run window of item B.** A window ends at the first 02:15 after its start. That time
lies on the next calendar day when the window starts before midnight.

```
      runs          cleanup, checks      reserve
 ----------------|-----------------|-----------------|
              work end        cleanup end      hard deadline
               01:45             02:00             02:15
```

- **Hard deadline**: 02:15. No process of ours is alive on the machine at this time [Ref6].
- **Work end**: 30 minutes before the hard deadline. A queue of item B gets the work end as its stop time. No
  run starts that cannot end before it. When a queue still runs at the work end, its forced cleanup begins at
  that time. After the work end, only a cleanup runs.
- **Cleanup end**: 15 minutes before the hard deadline. By then the cleanup has ended, the end check has
  passed, and the last state read is stored. After it, nobody logs in to the machine before the next window.
- The queues of plan A use one stop time, 02:10, with their cleanup after it [Ref12]. That is the choice of
  plan A. This handoff does not change it.

**What the base has.** B1 keeps these parts as they are [Ref12]:

- A stop time per queue. A run starts only when its est. end plus 120 s lies before the stop time. The wait
  for the queue lock and the wait after a refused run end at the stop time.
- A lease read before every run. A file in which one of the two fields cannot be found counts as busy. Two
  cases are open (rule 11 below).
- A refusal of every run while a nightly engine is up.
- A watchdog per queue, in a session of its own. It ends the queue at the stop time, on a busy lease, and
  when a nightly engine comes up. It ends with its queue.
- A cleanup after every queue, by its watchdog. It ends the processes of the session of the queue, and other
  processes of the account stay. For engines, mounts and run files its scope is wider than one queue (rule 3
  below).
- One lock for every queue of ours on the machine: `/var/tmp/jhan/queue.lock`.
- `export LOAD_ALLOW_USERS=1` in the settings file: a login of another account does not refuse a run. The
  owner of the nightly tests logs in to this machine on some days, and his processes were idle [Ref6]. The
  export matters, because `load-snapshot.py` reads the variable from its environment. The two load limits of
  a run stay: 50 % of one CPU for a process of another account, and 0.5 % for all CPUs together.
- The values of the machine. Our engines listen on 127.0.0.1, from port 13100 on. The CPU lists come from the
  nightly engines. The lists for the layout with 4 engines are an est. of the base, and cell L uses them.
- No restore of huge page files. The lists of `/dev/hugepages` before and after a queue are stored.

**What B1 adds or changes.** The middle column says what the base does today [Ref12].

| # | Rule | The base today | Work of B1 |
|---|---|---|---|
| 1 | **The approved window.** One hard deadline per window, with its date, from jhan's go. No queue starts without it, after it, or on another day. | The caller types the stop time of each queue. Every time in the future that is at most 23 hours away is accepted. So a start on a day without a go can pass. | A window file, written once when jhan gives the go. It holds the approved hard deadline in seconds since 1970. One script gives every queue its stop time from this file. It refuses when the file is missing, when the approved deadline is not the first 02:15:00 after the present time, when the window is closed, and between 02:15 and 11:00. A wait before the first queue, for example for a busy lease, ends at the work end of the approved window. |
| 2 | **A close is final.** After the close of a window, no queue starts a run. Only a new go opens a window again. | The stop flag ends a queue before its next run. But every queue removes the stop flag when it has the lock. So a queue that waits for the lock during a close by hand starts its runs after the close. | The close writes the state "closed" into the window file before the cleanup starts. A queue reads the state after its wait for the lock and before every run. No queue changes the state. |
| 3 | **Ownership, through the cleanup.** The shutdown ends only processes that the queue started. It also finds a process that left the session of the queue. The same holds for the statistics mounts and the run files of its engines. A process of the account that is not recognized is listed and reported, and it is not ended. No queue starts a run while the cleanup of an earlier queue runs. The cleanup by the watchdog, the cleanup by hand and the dry tests use the same test of ownership. | Ours are the processes whose program file lies under `/var/tmp/jhan`, and the processes in the session of the queue that started after the queue. A process that left that session and runs another file is not found. The cleanup acts on every arm tree: it ends every engine under `/var/tmp/jhan`, releases every mount there, and removes every pid file and every run file of the account. The queue gives the lock back when it exits, and its watchdog cleans up after that. So the next queue can start while the cleanup of the queue before it still runs, and that cleanup can end the engines of the next queue. The check mode of the cleanup lists every process of the account, but its verdict does not use the list. The dry tests have no bystander of the same account. | The queue runs under a root process that asks the kernel for every orphan below it (a child subreaper). Every process that the queue starts then stays a descendant of the root, and the root lives until its last child has ended. Ours are the descendants of the root. The root is accepted by its process number and its start time. A proof of this ran on the agent machine [Ref13]. The root takes the queue lock, and it gives the lock back only when the cleanup of its queue has ended. After it has the lock, the queue also waits until no watchdog of an earlier queue is alive. Each run writes its engines, its mounts and its run files into a list of the queue. Both cleanup paths act only on the descendants of the root and on the entries of that list. The end check lists every process of the account that is neither ours nor part of the login of the check. |
| 4 | **The stop of the nightly engines.** The checks hold when the request goes out, and a conflict after it shows. | `engines-down-b1a3.sh` reads the lease once, at its start. Then it reads the units, the engine log, the connections and the state of platformd, and it sends the request. It takes no lock, and it has no check of the time. It reads no lease directly before the request, and none after it. | The script takes the queue lock. It checks the time: at least 60 minutes to the work end. It reads the lease once more as its last action before the request. It reads the lease again after the request, and in every step of the watch. |
| 5 | **A queue stops at the first run that does not end complete.** | A queue ends at once when a rule of the machine stopped a run. After a failed run it goes on, and `queue-pairs.sh` then writes `done`. | The scan queue and the block queue of item B stop at that run. They write the marker `stopped` with the name of the run. Only a queue whose runs all ended complete writes `done`. |
| 6 | **The gate** of rule 4 of section 5.1 (complete, quiet, fresh), before every selection and every verdict. | `scan-summary.py` and `pilot-compare.py` are the files of the fix work. The first selects from a scan with missing runs. The second gives a verdict with missing reference runs [Ref10]. | A gate script. A queue refuses to start when a record of one of its run names exists. The README holds the pass numbers of every queue before the queue starts, also for a repeat. |
| 7 | **The scan queue.** | The base has a queue for pilot comparisons and a queue for runs from a list. It has no scan queue. | `queue-glibc-scan.sh` of the fix folder, with the changes that the base made to `queue-pairs.sh`. |
| 8 | **Selection and verdict**: rules 2 and 5 of section 5.1. | Not there. | A script that reads the gate, the scan and the blocks, and writes the verdict of a line. |
| 9 | **Helper files.** Every file that a script can call is in the folder. | `l2-run.sh` keeps every hook of the fix work (a hook starts a measurement tool during the load). Its hook `FREQ` calls `freq-sample.py`, and that file is not in the folder. | Item B uses no hook. The test of the staged folder knows the helper of each hook. A hook whose helper is missing is taken out of the staged script, or the test fails. |
| 10 | **Paths.** The results of item B go to `exec/results/placement-check-20261201/`. | The name `amd-mech-20261130` is written into the scripts. | The name becomes a setting of the queue. |
| 11 | **The lease read.** "Not busy" needs a positive reading. Every other case blocks. | The read tests the file with an existence test. A path that cannot be inspected then reads like an absent file. The two fields are taken out with text patterns, and the record is not validated. | A reader with the same two results. "Not busy" holds in two cases only. One: the folder `/run/lock` can be listed, and it holds no lease file. Two: the file holds one valid record, and its state is not `busy` or its expiry time has passed. A valid record is a JSON object with a text field `state` and a number field `expires_at_epoch`. Every failed read and every record that is not valid counts as busy. |
| 12 | **Positive evidence that the nightly engines are idle.** A missing record or a failed inspection leaves the engines running. | One idle statistics line of one engine can pass the test, also when the other active engine has no statistics line. The age of that line has no limit. The time of the last write of the log is printed and not used. When the inspection of the connections fails, the result reads like "no connection". | Before the request, all of this must hold. Each active unit has a statistics line of its own in the log, written after that unit became active, and the newest such line shows no open and no busy session. The part of the log that was read reaches back over the whole quiet interval of 10 minutes. The inspection of the connections ended without an error, and it shows no connection from another host. |
| 13 | **The result of a cleanup, per queue.** A queue is handed back only with the result of its own cleanup. | The watchdog writes `watchdog ends` as the last line of its log, also after a cleanup that failed. The log is appended to, so an old `SWEEP-CLEAN` can stand in it. The check mode of the cleanup prints the run files of engines that are left, but its verdict does not use them. | The cleanup writes one result record for each start of a queue. A queue counts as handed back when this record says "clean" and its watchdog has ended. The end of the watchdog is tested by its process number and its start time. "Clean" includes that no run file of an engine of this queue is left in `/var/log/positron`. Such a file can stop the nightly account from starting its engine [Ref12]. |

Facts that you can rely on, and one that you verify:

- `l2-start.sh` starts every engine with an empty environment (`env -i`) and gives it `--instance` on the
  command line. So the value `SYSTEM_CONFIG="--instance 1,2"` of the ssh shell does not reach the engine. Verify
  it in the record of the first run [Ref6].
- A pilot run takes about 61 s in cell G and 100 s in cell L (22 runs in 22 and in 37 minutes on andoria-11)
  [Ref5]. The base uses 120 s and 180 s as the est. length of such a run [Ref12].

Dry checks, all without the machine. Store each output in the results folder. Run the 62 dry tests of the base
first. They must pass. They hold the cases of the lease read, of the stop time and of a queue that hangs
[Ref12]. Then add the cases below. Each new test of a guard also runs once with the guard taken out. It must
fail then. This shows that the test can fail.

1. **The staged folder.** Copy the folder the way a queue gets it on the machine. In the copy:
   - `bash -n` passes on every shell file, and `python3 -m py_compile` on every Python file;
   - every file that a script calls or loads is there, hook by hook (rule 9);
   - the eight files that the base took from the fix folder without a change still have the sha256 of their
     source files [Ref12];
   - `LOAD_ALLOW_USERS=1` reaches `load-snapshot.py`. With a stand-in for the program `who` that names another
     account, the last line of the load check does not name a logged-in account. Without the export it does.
2. **The approved window** (rule 1), with a made-up clock:
   - a window that opens at 23:50 and a window that opens at 00:10 get the same hard deadline, the next 02:15;
   - a start between 02:15 and 11:00 is refused;
   - a start after the approved hard deadline is refused, also at a time of day that would be allowed;
   - a run whose est. end lies after the work end is refused;
   - a wait for a busy lease ends at the work end.
3. **The close** (rule 2):
   - a queue waits for the lock, the window is closed, and the lock gets free: the queue starts no run;
   - a queue that starts after the close is refused.
4. **Ownership** (rule 3). The stand-in for a queue starts a plain child, a child that ignores the signal
   TERM, a child in a session of its own, and a child with an empty environment. A bystander of the same
   account runs outside the queue. The case passes when all of this holds before the made-up hard deadline:
   - no process of the queue is left, and its root and its watchdog have ended;
   - the bystander is alive;
   - the end check names the bystander as not recognized, and does not end it.

   A second case has two queues. The second queue is started while the cleanup of the first one runs. The
   case passes when all of this holds:
   - the second queue starts its first run only after that cleanup has ended;
   - the cleanup of the first queue touches no process, no mount and no run file of the second queue;
   - the bystander is alive.

   The cleanup by hand runs through the same two cases.
5. **The lease read** (rule 11), on made-up files and folders:
   - "not busy": a folder that can be listed and holds no lease file, a valid record after its expiry time,
     and a valid record with a state other than `busy`;
   - busy: a valid record with the state `busy` and an expiry time in the future;
   - busy: a folder that cannot be listed, a file that cannot be read, an empty file, a text that is no JSON,
     a JSON list, a record without one of the two fields, and an expiry time that is no number.
6. **The stop of the nightly engines** (rules 4 and 12), with stand-ins for platformd, for the units, for the
   engine log, for the inspection of the connections and for the lease:
   - all checks pass: one request;
   - the lease is busy at the last read before the request: no request;
   - the engine log shows a load line in the last 10 minutes: no request;
   - one active engine has no statistics line of its own: no request;
   - the part of the log that was read does not reach back 10 minutes: no request;
   - the inspection of the connections fails: no request;
   - less than 60 minutes are left to the work end: no request;
   - a queue holds the lock: no request while it holds it;
   - the lease turns busy after the request: the last line says so, and the exit code is not 0.
7. **The result of a cleanup** (rule 13):
   - a cleanup that fails gives the record "not clean", although the watchdog ends;
   - a record of an earlier start of a queue with the same name is not taken for the new start;
   - a run file of an engine of the queue that is left gives "not clean".
8. **One full dry queue per case**, with a stand-in for `l2-run.sh` that writes made-up timer files: scan,
   gate, selection, comparison, verdict.
   - a planted dependence gives "depends on the stack position";
   - data without a dependence gives "no dependence found within T";
   - the layer times of the stored scan of cell L (`s5scan-L.json`) give the settings 2,304 and 1,792 bytes,
     and not 3,840 twice [Ref5];
   - "same" for the pair, with a third setting more than T above the fastest: "not decided", with that
     setting named;
   - a failed reference run: no verdict;
   - a scan with one setting missing: no verdict;
   - a queue that is not quiet twice: "not decided", and no run of the two queues is in the record of the
     verdict;
   - a repeat that names an old pass number is refused.
9. **The files to test.** The sha256 of the four files (arms x, y, S, F) against the settings file.

No dry check starts an engine or runs the load client `l2-load.py`. Their first test on this machine is a
smoke run of plan A in its run window 1 [Ref12].

Report to jhan after B1, with the request of section 5.3.

### 5.3 Step B2: the run window of item B on andoria-b1a3

**Ask jhan first. All three are needed, for item B:**

1. jhan names andoria-b1a3 for item B.
2. The go for the run window of one named day. Its approved hard deadline is the first 02:15 after the start
   of that window.
3. The yes for the stop of the nightly engines for item B. jhan's yes of 2026-12-01 covers the root-cause plan
   only [Ref6].

**When.** B2 runs after run window 1 of plan A. That window is planned for 2026-12-01, from the release of the
lease at about 11:45. It holds the first runs of ours on this machine: two smoke runs, one controlled
comparison with reference runs of the files x and y, and the counter runs [Ref12]. B2 does not run in that
window unless jhan says so.

A day on the machine [Ref6]:

```
UTC  03:05       11:45                      02:15   02:45  03:05
      |  nightly  |       our window         |  off  | prep | nightly
      | lease busy|      lease absent        |       |      |
```

The end of our window has the three times of section 5.2: the work end at 01:45, the cleanup end at 02:00
and the hard deadline at 02:15. Start early in the window. The run list needs est. 3 hours. The three times
are a guard, and not a plan.

**Order in the window:**

1. Run the state reader (`exec/amd-mech-20261130/b1a3-state.sh`) and store its output. The lease must not be
   busy, and a lease that cannot be read counts as busy. When it is busy, wait: the lease decides, not the
   clock [Ref6]. The wait ends at the work end of the approved window.
2. Write the window file (rule 1 of section 5.2). Write the approved hard deadline, with its date, into the
   README. Copy the scripts to the local folder, as the base does.
3. Stop the nightly engines with `engines-down-b1a3.sh stop`, with the additions of the rules 4 and 12 of
   section 5.2.
   - Its checks [Ref12]: the lease, the age of the units (at least 10 minutes), the engine log (its last 10
     minutes hold nothing but idle statistics lines), no connection from another host on the ports 80, 3000
     to 3020 and 13000 to 13020, and an answer of platformd.
   - Then the request `POST http://localhost:8080/api/inference/down`, a wait of up to 180 s until the units
     are down, and a watch of 5 minutes.
   - Any last line other than `ENGINES-DOWN`: run nothing, and report. This stop has not run on this machine
     before [Ref6].
   - When the engines are down already, the script says `ENGINES-DOWN` and stops nothing.
   - What stays open: the nightly test can take the machine between the last lease read and the moment at
     which platformd has stopped the engines. Nothing of ours prevents that, because the nightly test does not
     look at a lock of ours. The request alone may take up to 60 s. The lease reads after the request and
     during the watch show such a case. Then run nothing, and report to jhan at once, with the content of the
     lease. Do not start the engines.
4. **Smoke run**: one pilot run of arm y in cell G. It must end complete (the marker `.ok`, and timers of both
   engines). Its record must show the sha256 of the file, the `--instance` values and 44 huge pages per engine.
   After the queue, its cleanup record must say "clean", and its watchdog must have ended (rule 13).
   - Expected: tron reuses the huge page files `slice-<k>-of-8` of the stopped engines and resizes them. This
     was seen on andoria-11 [Ref6].
   - When the engines of ours get no huge pages or cannot open the cards: stop and report. A delete of a file
     of another account needs jhan's yes.
5. **Validation**: 3 reference runs each of arm x and arm y in cell G. It has two parts:
   - Quiet: the three runs of each arm span at most T.
   - The known difference: the mean of y is more than T above the mean of x. On andoria-11 the two arms gave
     about 220.7 us and 225.5 us [Ref5].

   Run window 1 of plan A gives a first look at this difference: its comparison queue holds 3 reference runs
   of each file [Ref12]. That look is a lead. The validation uses its own runs.

   When a part does not pass, stop and report. What each failure means:
   - Not quiet: the layer time of one file differs too much from run to run on this machine for the limit T.
   - No known difference: the difference between the two files at their default settings did not repeat on
     this machine. This part compares two builds. It does not say whether the layer time of file y depends
     on the stack position: another setting of y can still be slow. Line 1 of the run list would answer
     that. It then runs only on jhan's go, because the known answer of the method did not repeat.
6. **The run list.** Each line is the check of section 5.1: one scan (22 runs) and one block (14 runs). The
   predictions are fixed now.

   | # | Arm | Cell | Prediction | Time (est.) |
   |---|---|---|---|---|
   | 1 | y, the nightly file of 2026-11-26 | G | depends on the stack position | 37 min |
   | 2 | S, the kernels of PR 5666 | G | no dependence found within T | 37 min |
   | 3 | y | L | depends on the stack position | 60 min |
   | 4, only when time is left | F, both kernels placed | L | no dependence found within T | 60 min |

   - Write the pass numbers and the queue names into the README before the first queue starts.
   - With the smoke run, the validation and the first copy of the files, lines 1 to 3 need est. 2 hours 45
     minutes.
   - A second block adds est. 14 minutes in cell G and 23 minutes in cell L. A repeat of a scan adds est. 22
     and 37 minutes.
   - Lines 1 and 3 test the file of 2026-11-26. On 2026-12-01 the machine had the package of 2026-11-30
     installed [Ref6]. Both come from commit `d78690db`. Nightly builds of one commit still differ as files:
     the packages of 11-26, 11-27 and 11-28 hold three rinzler files with three different sha256 values
     [Ref10]. So a verdict of line 1 or 3 is a statement on the file of 2026-11-26 only.
7. **End of the window.** Close the window as soon as the last run of the day has ended. Do not leave it open
   until the work end.
   - The close writes the state "closed" first (rule 2 of section 5.2). After it, no queue starts a run.
   - After every queue: its cleanup record says "clean", and its watchdog has ended (rule 13 of section
     5.2).
   - Before the cleanup end, run the end check: `sweep-b1a3.sh check`, the list of the processes of the
     account that are not recognized (rule 3), the list of `/dev/hugepages`, and one more output of the state
     reader. Store all of it.
   - A process of ours that is left: end it with the cleanup of item B, which acts only on what the queue
     owns (rule 3). Report to jhan at once.
   - A process of the account that is not recognized: report it. Do not end it.
   - After the cleanup end: no login and no command on the machine before the next window.
   - Do not start the engines. The copied files stay in the local folder for the next window. Record their
     size. A line of the run list that did not fit before the work end is reported as not run.
8. **The next morning.** Read whether the nightly test started at about 03:05 and gave its series (from
   Talos, the service that stores the nightly results, or from the run list of the nightly workflow on
   GitHub). Report it. When the nightly test did not start or failed early, report to jhan at once, with
   what you find. Do not act on the machine.

**What the results mean:**

| Result | Meaning | What follows |
|---|---|---|
| Lines 1 and 2 as predicted | The check separates the nightly file of 2026-11-26 from the build of PR 5666 on the nightly machine. | Report. It is extra evidence for the PR (section 8). |
| Line 1 "no dependence found" | The position effect of that file does not show at this level on this machine. | Stop and report. Plan A assumes the effect. |
| Line 2 "depends" | The placement does not remove the dependence on this machine. | Stop and report. It concerns PR 5666. |
| Line 3, any verdict | It says whether the llama-3.1-8b kernel in the file of 2026-11-26 depends on the stack position here. It is no statement on the file of a later night. | Report. It is the starting value for item C. |
| Any line "not decided", or without a verdict | No result for that line. | Report it with the reason. Run it again only on jhan's go. |

### 5.4 Step B3: the standing form of the check (a proposal, no machine)

Write a proposal for jhan after B2. It holds:

- **The standing limit.** T comes from one incident. Give two candidates with their numbers: the span of the
  reference runs that B2 measured on andoria-b1a3, and the layer-time difference that moves the decode rate by
  0.75 % (the band of the nightly watch [Ref9]). Recommend one.
- **The file that a standing check tests.** A verdict holds for one file (section 5.1). So a standing check
  takes the rinzler file of the newest nightly package, with its sha256 on record. Say how the file gets from
  the package to the test.
- **Where the check runs regularly.** The standing check is a run of the finished rinzler file under the
  nightly load, as in B2. Give each option with its cost measured in B2:
  - a weekly run by an agent in our window (it needs a standing go from jhan and from the owner of the nightly
    tests),
  - a phase of the nightly test itself (it needs its owner and a change in another repository).
- **A diagnostic beside the check.** The stand-alone test program of step 3 of plan A builds its own loop
  from a header of tron [Ref4]. It can show the mechanism. It cannot show a change that lies only in the
  compiled kernel of the shipped file, or in its stack layout. So it does not replace the check. Its cost is
  est. a few seconds per point until plan A measures it. B2 does not measure it.
- **What triggers a check outside the schedule**, for example a change of a CPU kernel or of the thread-local
  storage size of the program.

B3 changes no repository. A change of the nightly test or of tron's CI needs jhan's go and its own pull
request.

## 6. Work item A: the cause

- Plan A is `muse-glimmer/status/PR5666-root-cause.md` [Ref4]. This handoff does not change it.
- Its session executes it since 2026-12-01 00:36, on jhan's order. The record of that session holds the state
  [Ref12].
- Recommendation: the session of plan A executes item B too. It made the base, and both items use the same
  machine and the same run scripts. One session then holds one record of the machine use. jhan decides
  (section 12).

Where the two items meet:

1. **The shared parts** are the machine, the base and the lock `/var/tmp/jhan/queue.lock`. The rules of the
   machine hold for every queue of ours: the stop time, the lease, the nightly engines and the cleanup.
2. **The valid-queue rule is a rule of item B.** It is rule 4 of section 5.1, and it does not bind plan A.
   - Step 2 of plan A has 48 counter runs from a run list: 12 event groups, with 2 runs per group and side.
     This queue is no scan and no block. It keeps the validation of its own record [Ref12].
   - Step 5 of plan A has comparisons of 4 pairs with 6 reference runs. The three parts of the rule fit such
     a queue: complete, quiet and fresh. Whether plan A takes them is a matter of its session and of jhan.
3. **The acceptance test is not shared.** Step 5 of plan A confirms a cause by controlled comparisons at
   fixed offsets of the array: the switch off and the switch on, each at the offsets 512 and 2,304, and the
   switch on against off at one offset [Ref4]. The check of section 5.1 cannot give these results. It scans
   the stack position of one finished file. It sets no array offset and no switch.
4. **The order of the windows.** Run window 1 belongs to plan A, and its design is fixed [Ref12]. Item B does
   not run in it unless jhan says so. In a later shared window, the timing runs of the test program of plan A
   come after the runs with cards. With the nightly engines down no engine thread spins, so that program gets
   quiet cores for its repeat rule of 0.3 %.
5. **One queue at a time.** Every queue of ours on andoria-b1a3 takes the one lock. A queue that finds it held
   waits, at most until its stop time.
6. **CPU registers.** The machine rule says: change no kernel setting and no CPU register there [Ref6]. So
   row 8 of step 4 of plan A (single prefetchers switched off) does not run on andoria-b1a3, unless jhan lifts
   the rule for it.
7. **The test program and B3.** When step 3 of plan A shows the slow range in the stand-alone program, B3
   names it as a diagnostic beside the check (section 5.4). It does not replace the check of the finished
   file.
8. **The end of plan A decides the next item.** Section 7 says how.
9. **What this session found in the base.** The open rules of section 5.2 (rows 1 to 6 and 11 to 13 of its
   table) also
   concern the queues of plan A. This session did not tell the session of plan A. jhan has the list (section
   12).

## 7. Work items C and D: not started

Item C waits for two things: the end of plan A, and jhan's choice of the remedy.

- Plan A ends in one of two ways. Step 5 confirms a cause in tron by its controlled comparisons. Or plan A
  stops: by its stop rule after step 4, or at the end of its budget [Ref4].
- A lead from step 4 does not start item C. Step 4 is exploring, and it runs in the test program, not in
  tron.
- After the report of plan A, jhan chooses the remedy:

| End of plan A | Remedy to choose from | Item C |
|---|---|---|
| Step 5 confirms a change that removes the effect for both models, for example the prefetch instruction. | That change in place of the placement, or a placing form. Step 6 of plan A names this decision [Ref4]. | It starts only when jhan chooses a placing form. The other choice needs a plan of its own, with the full tests on both CPU models. |
| Step 5 confirms a cause, and no single change removes the effect for both models. | A placing form. The cause may give a rule for the offset. | It starts on jhan's go. |
| Plan A stops without a cause. | A placing form with measured offsets. | It starts on jhan's go. |

- Item C then needs a plan file of its own, with a review, before any build. Its acceptance has four parts:
  1. the check of section 5.1 for both models on the AMD CPU,
  2. decode rates on the Intel CPU with AMX on and with AMX off, by the decision rule of the fix work [Ref7],
  3. identical tokens against the base build,
  4. a compare of the kernel listings.
- Facts that item C starts from [Ref2]:
  - Offset 3,008 of `s_pages` removes the dependence of llama-3.1-8b on the AMD CPU. The first commit of
    PR 5666, `3a2ab20de8`, held that row.
  - With that row the decode rate on the Intel CPU with AMX is 0.59 % below the base build.
  - A test form without the page-aligned stack frame showed no loss on the Intel CPU. On the AMD CPU its
    llama-3.1-8b layer time depended on the stack position again: +5.73 us between two positions (97.5 %
    interval +1.74 to +9.72 us, 4 paired runs).
  - Candidates, not built: the array in the scratch memory of the worker (`attn_accum`), or separate stack
    frames for the AMX path and the dot-product loop.
- **Item D starts** when the chosen remedy has passed for both kernels on both CPU models. Its content
  follows the remedy. With a placing form, the wrapper, the test build mode and the recipe move into shared
  code. With a change of the loop, the check and its guard test are the parts that stay to share.

## 8. PR 5666: continues

jhan decided that the PR does not wait. Its steps are not part of this handoff. They are listed here, and
none of them is done. Each one needs jhan's word:

1. The label `Run CI`. Without it the CI skips the build and test jobs of a draft.
2. One run of the CMake workflow (`cmake-single-platform.yml`). It is the only CI pipeline that builds the AMX
   code.
3. The step from draft to ready for review.
4. Two edits of the description: the definition of "kernel" (the compiled function is `apply_page_range`, with
   `apply_page_tok` inlined), and the open items, which still ask whether the PR waits.
5. `dot_q`: the PR wraps it, although the controlled test shows no effect of its place (+0.15 us, 97.5 %
   interval -0.91 to +1.20 us) [Ref2]. Recommendation: keep the tested form. A plain `dot_q` is a new build
   that needs the listing check and a measurement.

What item B adds for the PR: the verdicts of lines 1 and 2 of the run list, on the machine of the nightly
tests. The PR does not wait for them.

One comment on the PR was open when this handoff was written. The PR uses 4,096 bytes as the memory page
size. jhan asked on 2026-12-01 00:27 whether huge pages of 2 MB or 1 GB change the result [Ref8].

- Another session answered it on 2026-12-01 01:19, on jhan's word in its chat: comment 7297375527 [Ref14].
  The answer in short: the code of the PR never reads the page size. In the 8 runs with sampled memory
  accesses, the key vectors lay on pages of 1 GB, and the two work arrays lay on thread stacks with pages of
  4,096 bytes. The speed with the work arrays on a huge page is not measured.
- The points below are what this session found on the same question. They agree with the answer.
- What the records hold [Ref11]:
  - tron maps its own data from huge page files of 1 GB.
  - Direct, for the 13 runs on andoria-11 that have stack pointer samples: the stacks of the worker threads
    lay on memory pages of 4 kB.
    - A stack pointer sample of a worker thread points into the stack of that thread. All 776,472 samples of
      these runs lie in mappings of 8 MB without a file. 8 MB is the default size of a thread stack. The
      kernel reports a page size of 4 kB for each of these mappings.
    - None of these mappings holds 1 MB or more in memory. So none holds a transparent huge page (a page of
      2 MB that the kernel puts behind normal memory by itself).
    - The 13 runs cover the arms F and S in cell G, and the arms F, M, S, t, x and y in cell L. M is the
      base build, and t is a test arm of the fix work. 22,460 of the samples lie inside the kernel of run
      `G__S__p7202`.
  - Corroborating, for the other runs: `l2-run.sh` stores the list of the memory mappings of every engine.
    - andoria-11 has 196,316 mappings of the same kind (no file, readable and writable, 8 MB) in 2,886
      engine records of 921 runs. 193,879 of them report 4 kB. The other 2,437 hold no page in memory, and
      the kernel reports no page size for them.
    - 3,282 of them hold 1 MB or more, and these show 0 kB of transparent huge pages.
    - andoria-07 shows the same in 84 engine records of 42 runs: 8,151 of 8,215 mappings report 4 kB, and
      64 hold no page.
    - This selection goes by size and rights. It does not prove that each such mapping is a worker stack,
      or that every worker stack is such a mapping.
  - So the stack arrays lay on pages of 4 kB in the 13 sampled runs. The records of the other runs show
    nothing against it, and they are no direct proof.
- What the records do not hold: a run with the thread stacks on huge pages. This controlled comparison is
  open.
- Plan A has a setting for the page size of the key data in its test program. It has none for the page size
  behind the stack arrays.
- Insufficient data for the open half. Two measurements would give it: a scan of the offset of `s_pages`
  with the thread stacks on huge pages, and the page size setting of plan A for the key data.

## 9. Rules that bind you

- **andoria-b1a3**, from `~/.claude/CLAUDE.md` and the how-to [Ref6]:
  - Use it only when jhan names it for the task. Every run window needs jhan's go. Every stop of the engines
    needs jhan's yes. jhan's yes of 2026-12-01 covers the root-cause plan only.
  - Read the lease before every run and between runs. Never write or remove it. A lease that cannot be read
    counts as busy.
  - Every process of ours has ended by 02:15. For this, section 5.2 sets the work end of item B at 01:45 and
    its cleanup end at 02:00.
  - Change no kernel setting, no CPU register and no file in `/etc`.
  - Stop the engines only when they are idle, and only through platformd. Do not start them again.
  - Run the state reader before every run window. Keep its output. Report the load in every performance
    report.
- **Other machines.** No other andoria or delphi machine unless jhan names it. Item B needs no Intel run.
- **tron.** No push, no PR text, no label, no CI run and no review reply without jhan's word. Item B needs no
  build. If a build is needed after all, it runs in the container on sw-dev-01 (`build-swdev.sh` of the fix
  folder).
- **Slack.** No post, no thread reply and no bot command without jhan's specific word. Write the draft in the
  chat.
- **The agent machine.** Keep at most 6 busy processes, and size worker pools from `nproc`. Never use `cd` in
  a shell command: use absolute paths.
- **Files.** The results of item B go to `exec/results/placement-check-20261201/`. Section 5.2 says where the
  scripts go. Create nothing at the top of `~/workspace`. Do not edit the record or the scripts of another
  session, unless you are that session or jhan gave you its plan.
- **Rules before data.** Write every run list, read-out and verdict rule into the README before the run
  starts. A change after the first data is a new test with a new name.
- **Reports.** Follow `~/.claude/skills/plain-english/SKILL.md`. Tie every claim to a run or a file. Mark an
  estimate "est.". Say what did not run.

## 10. When you stop and ask jhan, and what you report

Stop, and report in the chat:

1. After B1, before any use of andoria-b1a3: the three requests of section 5.3.
2. When the lease turns busy during the window or cannot be read, or another account runs a test on the
   machine.
3. When `engines-down-b1a3.sh` ends with a last line other than `ENGINES-DOWN`, or the lease is busy after its
   request.
4. When the smoke run or a part of the validation of section 5.3 does not pass.
5. When a queue stops because a run failed.
6. When line 1 or line 2 of the run list does not come out as predicted.
7. When the cleanup record of a queue does not say "clean", or the end check finds a process of ours, or it
   names a process of the account that is not recognized.
8. When anything would need a delete of a file of another account, a kernel setting, a CPU register or a push.
9. At the end of the run window, with the results.
10. The next morning, with the state of the nightly test.
11. After B3, with the proposal.

A report holds: what ran, each verdict with its interval, the load of the machine, what did not run and why,
and what is open with jhan.

## 11. Risks and limits

| # | Risk | What shows it | What follows |
|---|---|---|---|
| 1 | A process of ours runs into the nightly test. | The watchdog of each queue, the cleanup after it, and the end check before the cleanup end. | The three times of the window (section 5.2). A process of ours that is found is ended by the cleanup of item B, with a report at once. A process that is not recognized is reported, and not ended. |
| 2 | The engines do not stay down, or do not stop. | Step 3 of the window, and the refusal of every run while a nightly engine is up. | No run. Report. |
| 3 | The engines of ours get no huge pages after the stop. | The smoke run. | Stop. A delete needs jhan's yes. |
| 4 | The nightly test does not come back after our window. | The read of the next morning. | Report at once. No action on the machine. |
| 5 | The machine shows other numbers than andoria-11 (other kernel, 5.15 against 6.8). | The validation. | A result, with a report. No retuning of a rule after the data. |
| 6 | The scan misses a slow position between two settings. | Not shown by the check. | Known limit. Step B3 can propose 32 settings. |
| 7 | Two agents use the machine at the same time. | The one lock of the base. | The second queue waits, at most until its stop time. |
| 8 | The scripts pass their dry checks and fail on the machine. | The smoke run. | Fix, store the change in the README, run the dry checks again, then ask for a new go. |
| 9 | A queue in cell L is not quiet. On andoria-11, three queues of the fix work were not quiet by the reference runs of file y: their spans were 7.5, 7.7 and 10.4 us, above T = 5.3 us [Ref5]. | The gate (rule 6 of section 5.2). | One repeat. After that, line 3 or 4 ends "not decided". No rule changes after the data. |
| 10 | The watchdog of a queue does not run, for example after a reboot of the machine. | The end check before the cleanup end. | Every run still tests the stop time at its start. The cleanup by hand ends what the queue owns, and jhan gets a report. |
| 11 | The nightly test takes the machine between the last lease read and the moment at which platformd has stopped the engines. No bound of this time is measured, and the request may take up to 60 s. | The lease reads after the request and during the watch, and the lease read before every run. | No run. Report to jhan at once, with the content of the lease. Do not start the engines. |
| 12 | Two copies of the rule scripts differ, when two sessions work. | A diff of the two folders before every window of item B. | No run of item B with a rule script that differs from the base without a decision. Report to jhan. |
| 13 | The CPU lists of the layout with 4 engines are an est. of the base. The lists of andoria-b1a3 also differ from the lists of andoria-11 [Ref12]. | The reference runs of each queue in cell L. | A result, with a report. The numbers of cell L may not compare with andoria-11. |

Limits of this handoff:

- The order of the items is the call of this session. jhan can change it.
- The predictions of the run list come from andoria-11. No run with cards has happened on andoria-b1a3.
- The base is the work of another session, and it can change. This handoff describes it as read on
  2026-12-01 01:25 [Ref12]. Read it again before B1.
- The rules of the table of section 5.2 are written here. No script has them yet. B1 builds and tests them.
- The column "The base today" of that table comes from a reading of the scripts. No script of the base was
  run for it, and no case of it was reproduced.
- The proof of the root process ran on the agent machine, with kernel 6.8. andoria-b1a3 has kernel 5.15. The
  kernel call that it uses exists since Linux 3.4, and it is not tried on andoria-b1a3 [Ref13].
- T comes from one incident. B3 proposes a limit with a basis of its own.

## 12. Decisions needed from jhan

1. **For B2**: the machine named for item B, the go for its run window, and the yes for the stop of the
   nightly engines for item B. The go names the day on which the window starts. Its approved hard deadline is
   then the next 02:15.
2. **Who executes item B**: the session of plan A (recommended), or another agent that works in a copy of the
   base.
3. **The open rules of the base**: rows 1 to 6 and 11 to 13 of the table of section 5.2 also concern the
   queues of plan A,
   and its run window 1 starts on 2026-12-01 at about 11:45. This session did not tell the session of plan A.
   jhan decides whether that session gets the list before its window.
4. **Plan A**: jhan gave two of its four decisions on 2026-12-01 00:45, in the chat of its session: the start
   of the first runs with cards, and the yes for the stop of the nightly engines [Ref12]. The record of that
   session names no decision on the prefetcher switch, the second machine and the budget [Ref4].
5. **After B2**: the standing limit and the standing form of the check (step B3).
6. **PR 5666**: the five steps of section 8.

## References

- [Ref1] PR 5666: https://github.com/positron-ai/tron/pull/5666. jhan's comment that asks for a general
  solution: https://github.com/positron-ai/tron/pull/5666#issuecomment-7294790709
- [Ref2] The reply on the general design, 2026-12-01 00:16:
  https://github.com/positron-ai/tron/pull/5666#issuecomment-7296135311. Its text, its checks and the scripts
  that recompute its numbers: `exec/pr5666-general-20261130/` (`reply.md`, `README.md`, `scans.py`,
  `pairs.py`).
- [Ref3] jhan's first comment on the PR, 2026-11-30 05:42 ("please investigate"):
  https://github.com/positron-ai/tron/pull/5666#issuecomment-7269929520
- [Ref4] Plan A: `muse-glimmer/status/PR5666-root-cause.md`. Its first section holds the state of 2026-12-01
  00:25, before its execution started. [Ref12] holds the state after that.
- [Ref5] The record of the fix work: `exec/amd-fix-20261128/README.md`. Scans and comparisons in use: the rows
  "S3c, cell G, scan" (2026-11-29 02:55), "S3c, cell L, scan" (03:32), "S5 item 1" (04:31 and 05:08) and the
  rows of build I (2026-11-29 21:32 to 22:53, with the start and end time of each queue). Queues of cell L
  that were not quiet: the rows of 2026-11-29 05:48, 2026-11-30 00:02 and 2026-11-30 00:27. Results:
  `exec/results/amd-fix-20261128/andoria-11/l2/logs/` (`s3c-G.json`, `s3c-L.json`, `s5scan-G.json`,
  `s5scan-L.json`, `s3c-G-compare.json`, `s3c-L-compare.json`).
- [Ref6] The how-to of the nightly machine: `~/workspace/notebook/handoffs/andoria-b1a3.md` (read again on
  2026-12-01 01:25, after its update of that day), and the section "andoria-b1a3" of `~/.claude/CLAUDE.md`.
  Facts of the machine:
  `exec/results/amd-mech-20261130/andoria-b1a3-facts-20261201.txt`. The state reader:
  `exec/amd-mech-20261130/b1a3-state.sh`.
- [Ref7] The reviewed plan of the fix work: `muse-glimmer/status/fix-amd-regression.md`, section 4.4 "Rules"
  (the pilot comparison, the scan, the noisy queue, the selection, and the limit T) and section 6
  "Acceptance".
- [Ref8] jhan's comment on huge pages, 2026-12-01 00:27:
  https://github.com/positron-ai/tron/pull/5666#issuecomment-7296352853
- [Ref9] The nightly watch: `muse-glimmer/pr5022-nightly-watch/status.json`, generated 2026-11-30 15:13 (the
  summary lines of andoria-b1a3 and the notes of the night of 2026-11-30).
- [Ref10] The run scripts of the fix work as they are on 2026-12-01, in `exec/amd-fix-20261128/`:
  - `queue-glibc-scan.sh` lines 26 and 39 to 48, and `queue-pairs.sh` lines 32 and 46 to 56: the wait for the
    lock has no limit, and no run result is checked before the marker `done`.
  - `l2-chain.sh` lines 42 to 49: 120 s of wait after a refused or a void run. The queues set 120 tries.
  - `l2-stop.sh` lines 12 and 13: 30 s per engine. `l2-run.sh` line 50: a run with a marker `.ok` is skipped.
  - `l2-run.sh` lines 57, 65 and 214, and `l2-prepare-arms.sh` line 34: the calls of `load-snapshot.py`,
    `filepages.py` and `l2-load.py`. `scan-summary.py` line 58: it loads `attnstats-summary.py`.
  - `scan-summary.py` lines 198 to 213: missing runs are listed, and the selection still runs.
    `pilot-compare.py` lines 86 to 92: missing reference runs give `noisy` = false.
  - `settings-andoria-11.sh` lines 52 to 62: three packages of commit `d78690db` with three different sha256
    values of the rinzler file.
  - `exec/lib-guard.sh` lines 30 to 33 (`ci_lease_busy`): a read error counts as "not busy".
- [Ref11] The page size behind the thread stacks, checked 2026-12-01: `exec/pr5666-general-20261130/` with
  `stack_pages_samples.py` (every run with stack pointer samples), `stack_pages.py` (the samples inside the
  kernel of one run), `stack_pages_sweep.py` (every engine record) and their output
  `stack-pages-20261201.txt`. Source data: `exec/results/amd-fix-20261128/<machine>/l2/logs/`, the files
  `*.sp.gz`, `*.maps`, `*.numa_maps` and `*.smaps`.
- [Ref12] The execution of plan A by its session, and the base. The record:
  `exec/amd-mech-20261130/README.md`, with the rows of its state table from 2026-12-01 00:36 to 01:19 and the
  sections "Run scripts for andoria-b1a3" and "Run window 1 on andoria-b1a3". The base:
  `exec/amd-mech-20261130/b1a3/`, read on 2026-12-01 01:25:
  - `guard-b1a3.sh` lines 25 to 38 (the lease read), 40 to 51 (the nightly engines), 53 to 62 (the stop time:
    every time in the future up to 23 hours away), 64 to 82 (the start check of a run), 105 to 144 (which
    processes count as ours) and 146 to 196 (the cleanup).
  - In the cleanup, lines 160 to 183: it acts on the pid files and the mounts of every arm tree, and on
    every run file of the account in `/var/log/positron`. Its comment in lines 150 to 152 says why a run file
    of ours matters: a nightly engine cannot write over it.
  - `watchdog-b1a3.sh` lines 25 to 58. Lines 56 to 59: the cleanup, and then the line `watchdog ends` in
    every case. `sweep-b1a3.sh` lines 22 to 31 (its check mode; the run files are printed in line 28 and are
    not part of the verdict in line 30).
  - `engines-down-b1a3.sh` line 38 (its one lease read), lines 42 to 110 (the idle checks) and lines 113 to
    114 (the request). In the idle checks, lines 66 to 95 hold the test of the engine log, and lines 101 to
    105 the inspection of the connections.
  - `queue-pairs.sh` lines 36 to 45 (the wait for the lock, and in line 44 the removal of the stop flag),
    line 48 (the watchdog starts without the lock) and lines 56 to 74 (the end marker). `queue-extra.sh`
    lines 40 to 47 and 66 to 78.
  - `settings-andoria-b1a3.sh` lines 30 to 32 (`export LOAD_ALLOW_USERS=1`) and 50 to 59 (the ports and the
    CPU lists). `l2-chain.sh` line 52 (the est. length of a run).
  - `dry-tests.sh`, with its output `exec/results/amd-mech-20261130/b1a3-dry-tests-20261201.txt`.
  - Eight files equal the files of the fix folder byte for byte: `attnstats-summary.py`, `filepages.py`,
    `l2-load.py`, `l2-start.sh`, `l2-stop.sh`, `load-snapshot.py`, `pilot-compare.py` and `scan-summary.py`.
    `freq-sample.py` is not in the folder, and line 127 of `l2-run.sh` calls it.
- [Ref13] The proof of the root process, 2026-12-01, on the agent machine:
  `exec/pr5666-general-20261130/ownership-proof/` with `window_exec.py` (the root), `owned.py` (the list of
  its descendants), `proof.sh` (the test) and its output `proof-20261201.txt` (10 checks pass).
- [Ref14] The answer on huge pages, 2026-12-01 01:19, by another session:
  https://github.com/positron-ai/tron/pull/5666#issuecomment-7297375527. Its record:
  `exec/pr5666-hugepage-20261130/README.md`.

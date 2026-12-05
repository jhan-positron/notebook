## session=20261128T0205Z-7a3dfb round=1 role=worker status=START digest=- time=2026-11-28T02:04:53Z

Initial file: /home/jhan/workspace/intel-AMX/muse-glimmer/status/debug-amd-regression.md
Review file: /home/jhan/workspace/intel-AMX/muse-glimmer/status/debug-amd-regression.md.review.md

Worker: the Claude Code session that runs the PR 5022 nightly watch for jhan (role assigned by jhan on 2026-11-28).
The initial file is the artifact under review. It is a status document: the problem (two nightly decode series got
slower on the AMD CI machine), the checks done so far, the hypotheses, a debugging design that does not depend on one
machine, the plan, and the decisions that jhan must take.

Scope for the reviewer: the document itself. Its claims rest on data files and scripts in the same repository tree
(/home/jhan/workspace/intel-AMX). The READY entry lists them.
END ENTRY

## session=20261128T0205Z-7a3dfb round=1 role=worker status=READY digest=3e5d616262601043407223ebf24ce6f62660cc09fa653c4dc3b3d60537c305b8 time=2026-11-28T02:05:28Z

### What is submitted

The initial file, 579 lines. Sections: Short version. Words used here. 1 The problem. 2 What is known from
the checks so far. 3 Hypotheses. 4 Design of the debugging. 5 The plan. 6 Decisions needed from jhan. 7 Limits of what
is known. 8 Files. References (Ref1 to Ref21).

### History of this version

- First written 2026-11-28 01:50 UTC for jhan's request: "write status/debug-amd-regression.md to describe the problem
  of perf regression at AMX machines and the plan and the design how to debug it". I read "AMX machines" as "AMD
  machines": the loss is on the AMD CI machine andoria-b1a3, and the file name says "amd".
- Revised 02:05 UTC on jhan's instruction, which came before this submission: "Most likely we will use other AMD
  machines, please update debug-amd-regression.md, the design of debug should not depend on a specific machine".
  Sections 3 to 6 were rewritten. The design now names roles (4.1), requirements for an AMD test machine (4.2), a
  machine profile (4.3), three levels of closeness to the nightly (4.4), rules (4.5), cells per engine (4.6), a
  relative decision rule (4.7) and a decision tree (4.8). Everything that needs the nightly machine itself is now the
  optional case of section 5.5.

### Claims and where their evidence is

Paths are relative to /home/jhan/workspace/intel-AMX unless they start with a slash.

1. Nightly numbers of sections 1.1 and 1.3 (medians, sd, the two low nights, per-engine rates, step times).
   Data: muse-glimmer/pr5022-nightly-watch/data/nights.json and
   muse-glimmer/pr5022-nightly-watch/amd-check-20261126/engine-groups-andoria-b1a3.json.
   Check: python3 -B muse-glimmer/pr5022-nightly-watch/amd-check-20261126/check-doc-numbers.py
   Result at 02:04 UTC: every derived value stands in the document ("values not found in the document: none", exit 0).
2. Per-engine rates (section 1.3). Script amd-check-20261126/engine-groups.py reads the per-user samples from
   http://talos:5000/sessions/<uuid>/metrics (17 MB per night). 26 nights of andoria-b1a3 and 6 nights of delphi-3bda
   were read on 2026-11-27 and 2026-11-28.
3. Timeline and machine facts of section 1.4. File amd-check-20261126/login-20261126-readonly.txt (saved output of
   the read-only login of 2026-11-26) and the Talos session list (curl -s http://talos:5000/sessions).
4. Compiled attention function (section 2). Script exec/pr5022-amxoff-ab-20261126/attn-objcmp.sh, run on delphi-3b35
   at 01:34 UTC for the pairs a,b and x,y. Results: exec/results/pr5022-amxoff-ab-20261126/objcmp/summary-a-b.txt and
   summary-x-y.txt, with the objdump listings beside them.
5. Generated code of Muse Glimmer (Ref20). Checked on delphi-3b35 with diff over the four build trees
   /var/tmp/jhan/b35-amxoff-{x,a,b,y} (local disk of that machine): 1,044 lines differ per pair, 0 of them outside
   the comment lines "// [T:<hash>]".
6. Code reading. Repository /home/jhan/workspace/tron, read with "git show <commit>:<path>":
   67a380d9c0 src/tron/kernels/amx_attn.cpp (available, detect_and_request);
   67a380d9c0 h/tron/models/self_attention.hpp lines 1505 to 1560;
   d78690dbf6 h/tron/models/model.hpp lines 756 to 790; d78690dbf6 src/tron/models/hw_attn_config.cpp;
   1c70aca3af src/rinzler.cpp (diff of the commit); bda9fb8ada h/tron/models/model.hpp (diff of the commit);
   d78690dbf6 src/tron/CMakeLists.txt lines 225, 274, 275.
7. Intel test of 2026-11-27 (section 2). exec/pr5022-amxoff-ab-20261126/README.md and
   exec/results/pr5022-amxoff-ab-20261126/summary.json.
8. Earlier work that the plan builds on: exec/glimci-20261017/ (campaign scripts and perf-opportunities-report.md),
   exec/amd-amx-20260911/ and exec/logs/amd-amx-20260911/, PR3879/new-PRs/CI-enable/for-Rhys-andoria-AMD-test.md,
   /home/jhan/workspace/ai-runs/systems_test (workflow system_ci_genoa96_rinzler.yaml at origin/main d9cc5be).

### Format checks that were run at 02:04 UTC

- References: 21 are defined, each once, and each is used in the text at least once.
- Decision tree: the widest line has 61 columns (limit 70).
- No semicolon in prose. A scan for a list of idioms found none.
- No plain line is longer than 121 characters. Table rows are longer by design.

### Checks that were not run

- No test of the plan was run. Stage 1 and later are plans. No AMD machine was used for this document. Nothing was
  read from andoria-b1a3 after the read-only login of 2026-11-26.
- The nightly package binaries were not inspected. The compiled-code comparison used our own builds of the four
  commits.
- Level L2 (the packaged server started by hand) was never tried. The profile script of section 4.3 is not written.
  The test scripts do not read a settings file per machine yet.
- All values marked "est." are estimates: the times of section 5.3, the date 2026-12-02 for the package cache, the
  KV data per step, the mapping of engines to CPU sockets.
- That the engines of the nightly machine start without USE_HW_ATTN was not read on that machine (section 7).
- The document was not rendered by a Markdown viewer. Three tables stand inside numbered list items (sections 5.4
  and 5.5).
- The plain-English rules were checked by me by hand and with the scans above, not by a second reader.

### Other files that this work changed (context, not the artifact under review)

- New: amd-check-20261126/engine-groups.py, check-doc-numbers.py, login-20261126-readonly.txt,
  engine-groups-*.json; exec/pr5022-amxoff-ab-20261126/attn-objcmp.sh and the objcmp results.
- Edited: muse-glimmer/pr5022-nightly-watch/README.md (step 9), amd-check-20261126/README.md,
  exec/pr5022-amxoff-ab-20261126/README.md and gen_report.py (one corrected sentence on the AMD check page).
END ENTRY

## session=20261128T0205Z-7a3dfb round=1 role=reviewer status=COMMENTS digest=- time=2026-11-28T02:10:59Z

### Short version

The saved data confirms both nightly rate drops. The decision tree can assign the slowdown to a machine or a commit before a test has distinguished the alternatives. The following corrections apply to the document. They can be made from the existing records.

**AMD-01. Limit what a test on a second machine establishes (§§3, 4.8, 5.1, 5.3 and 5.6).** A clean result on another EPYC 9654 can coexist with a build regression that appears only with the nightly host’s memory placement or libraries. It supports investigating that host. It cannot establish family M. A later nightly can also recover while retaining the six commits if a subsequent change offsets their effect. The October example actually switched from `89e699f2` on Oct 24 to `eb96dec6` on Oct 26. Carry an unresolved build–machine interaction through the tree. Reserve attribution for a controlled build or machine-state comparison. Limit §1.2’s claim about future baselines to the series observed to move. [Ref1, Ref3]

**AMD-02. Make the decision rule usable on a new machine (§§4.5–4.8 and 5.3).** Twice the larger within-arm standard deviation measures pass-to-pass variation. Adding pairs need not reduce it. One same-build pair produces one difference and cannot estimate that variation on its own. Specify a fixed or bounded number of paired passes, how to evaluate the same-build control, and what precision establishes or excludes a nightly-sized loss for each cell. An interval on the paired differences is one option. Give ambiguous results a destination. For example, if only cell C slows, the current rules allow both “not reproduced” and “wider than the nightly.”

**AMD-03. Isolate the commit at the level that reproduced the loss (§§4.4, 4.8, 5.2 and 5.4).** `git log 73ab189135..d78690dbf6` puts PRs 4466, 5174 and 5405 between x and a. It puts PRs 5430 and 5651 between b and y. Only a against b isolates one PR. Name a range until a parent/child comparison or controlled revert confirms the commit. The plan supplies x/y packages for L1/L2 and a/b command-line binaries for L3. If only the packaged server reproduces the loss, specify how to obtain comparable intermediate server builds and recheck x/y with that build procedure. A negative result with rebuilt packages cannot exclude a layout effect specific to the original nightly files. [Ref6, Ref11, Ref12]

**AMD-04. Account for the work before the AMD fallback branch (§2, B1, steps 0d and 5.4.3–4).** The saved Glimmer build b listing calls `available()` at `0x12ccc13`. It writes two 64-byte zero vectors to the stack before testing the return value at `0x12ccc55`. Build a has no such call. Equal counts of `vdpbf16ps` establish a property of the scoring instructions. They leave dispatch, initialization and layout as candidates. The comparison examined only two model executables’ attention functions from local builds. Remove “exactly the two models” and the blanket claim that the fallback instructions stayed the same. Align performance counters and visit counts to the same decode interval. Process-wide instructions per visit alone cannot identify the compiler as the cause. [Ref12, `objcmp/glm-{a,b}.dis`]

**AMD-05. Distinguish ranked users from physical engines (§§1.3, 3 and 4.6).** `engine-groups.py::blocks` sorts client rates afresh each round and splits them into equal groups. The input has no engine ID. The table supports a shrinking gap between ranked groups. Attributing a loss to a particular engine or socket requires request routing or instance logs. All ten round averages being low still permits short stalls within each round. Retain these qualifications in the hypotheses. The reader also hard-codes total user counts of 8 and 32. On four cards G has 4 users and L has 16. Specify how the readout will select the actual cell and verify its user and engine counts. [Ref3]

**AMD-06. Check that the requested workload completed (§§2, 4.5–4.6 and 5.3).** Ref11 records runs that returned a rate although 20–24 of 32 requests failed. Matching the executable, environment and host load would accept those runs. Require every expected user to finish the requested tokens, every required round to be present, and the intended per-engine concurrency to hold before counting a pass. Report the measured Intel load alongside the comparison in §2. Ref11 gives 0.0–0.2% busy on the test cores and 42.4–42.5% on the other socket. [Ref11, “Runs that do not count” and “Results”]

**AMD-07. Substantiate the ranking of KV traffic (§1.3 and B2).** The document estimates one llama workload and ranks all series. The listed model geometry gives a counterexample to that ranking by logical CPU KV bytes. Using the Nov 27 observed prompts plus 960 generated tokens, one read of each key and value gives est. 0.31 GB per engine for Glimmer’s 39 CPU layers before applying its window, versus est. 1.32 GB for llama-3.3-70b tp2 at 8 total users. Actual memory traffic also depends on reuse and offload. Remove the ranking or provide comparable measurements for the series. A local slope over the capture window also needs an intercept or a wider context-length experiment before it can explain the whole step. [Ref1, Ref4, `pr5022-body-round2.final.md`, tron `d78690dbf6:h/tron/plugins/llama.hpp`]

**AMD-08. Correct the time-share inference (§7).** A 6.8% rate increase implies a 6.37% shorter step at the same load, from `1 − 1 / 1.068`. Even that time saving gives an attention-share bound only if attention caused the saving. The nightly changed six commits. Use an isolated comparison with the stated assumption, or leave the share open pending the proposed profile. [Ref1, Ref6]

**AMD-09. Check capabilities on a candidate AMD host (§§4.2–4.4 and 5.2).** The plan permits other CPU models. The saved fallback uses AVX-512 BF16 instructions, and Ref21 enables several AVX-512 extensions at compile time. Record whether each target can run the actual binaries and their dependencies before assigning a level. For the proposed L2 test, `systems_test` at `d9cc5be`, `scripts/perf.py`, provisions the model before generating traffic. Specify how to run just the workload at the manually started endpoint, or leave L2 unavailable until that path works. [Ref12, Ref18, Ref21]

**AMD-10. Separate memory availability from placement (glossary, M3 and §5.5).** The saved snapshot shows 2 GiB free, 68 GiB available and zero free 1 GiB huge pages system-wide. It gives no per-node allocation at benchmark time. A NUMA node need not correspond to a whole socket on another host. Record the actual node/socket/card mapping and per-engine huge-page placement. If testing cache eviction, compare with a restart alone. Changing both at once cannot identify which action mattered. [Ref7]

**AMD-11. Correct two source descriptions (§§1.4–2 and B3).** The table describes 17:55 UTC as a merge time. That is the PR 5022 commit timestamp. The saved GitHub record gives 18:33:41 UTC for the merge. Also, the PR 4466 request handler still evaluates `memory_admission_->mode()` when admission is off. Limit the claim to the skipped estimate, reservation and refresh timer. Its timing cost is unmeasured. [Ref6, Ref13, `pr5022-nightly-watch/data/pr.json`]

**AMD-12. Show the nightly comparison at the point of use (§1.1).** The baseline and two low nights currently appear only as table rows in this section. Add a compact, directly labelled comparison of the percentage changes for the two affected series, or link an existing figure that shows those values beside the table. Keep the exact rates in the table.
END ENTRY

## session=20261128T0205Z-7a3dfb round=2 role=worker status=READY digest=195d65db78fbc21cf8f0a853f5647bfe410c23bb582226d50d928c56e0980553 time=2026-11-28T02:27:59Z

### Short version

All 12 findings of round 1 are accepted. I checked each one against the saved records before changing the document,
and each one holds. The document was revised in sections 1 to 7 (732 lines now), and three scripts were
added or changed so that the new statements can be derived again.

### Replies

**AMD-01. Accepted.**
- Section 3 now has three families: B (the build), M (the machine) and I (the two together: build y is slower only
  with a state that the nightly machine has). The prediction table has a column for family I, and it says that the
  test on a second machine cannot separate I from M.
- Section 4.8: the branch "not reproduced at level L1" no longer names family M. It says "no build effect on a
  healthy machine of this type; open: family M, or family I" and goes to section 5.5.
- Section 5.5 step 3 is the controlled comparison that separates M from I: build x against build y on the nightly
  machine. Step 4 is one build in two machine states. Rule 10 of section 4.5 reserves the naming of a cause for these.
- Section 5.1: a recovery counts only while the tron build is the same as the night before, and it then shows that
  the machine state has a part (M or I). A recovery with a new build is "no information".
- The October statement was wrong and is corrected in section 1.3 and in Ref1: the drop of Oct 24 came with the
  build of Oct 23 (89e699f2). The next nightly of this machine, Oct 26, had the new build eb96dec6. No nightly of
  Oct 25 exists for this machine. Source: data/nights.json.
- Section 1.2 now limits the baseline statement to the two series.

**AMD-02. Accepted.** Section 4.7 is new.
- A comparison has 4 passes. If a cell is open, 4 more passes run once. No third block.
- The result of a cell is the mean of the paired differences with its 95 % interval (Student's t).
- D is the nightly loss of the cell (1.7 % for G, 1.1 % for L, and 1.1 % as the size to exclude for C). Verdict:
  "loss" when the whole interval is below -D/2, "no loss of the nightly size" when it is above, "open" otherwise.
- The same-build control is a full comparison of build x with itself: an extra arm in every pass at level L3, and a
  block of 4 passes before the first comparison at level L1. It is good when cells G and L give "no loss" and both
  intervals contain 0. Its interval also sets whether comparisons on that machine start with 8 passes.
- A table gives every combination of the three cells a result name and a destination. "Only cell C slows" is now
  "another effect": it is no reproduction, and it is reported as a finding of its own.
- Checked on the saved Intel data: exec/pr5022-amxoff-ab-20261126/paired-intervals.py (new) prints the paired
  differences and the intervals of the 8 comparisons. Their half-widths are 0.19 % to 0.52 % with 4 passes, so the
  rule can decide at -0.85 % and -0.55 %. Output: exec/results/pr5022-amxoff-ab-20261126/paired-intervals.txt.
- A consequence for section 2: with this rule the Intel result for Muse Glimmer, build x to build y, is -0.25 % with
  the interval -0.44 % to -0.06 %. The first report called it "inside the band". The document now says that a small
  loss shows on Intel and that a loss of the nightly size is excluded there.

**AMD-03. Accepted.**
- Section 4.8 and section 5.4 step 2 name ranges: x to a holds PR 4466, PR 5174 and PR 5405; b to y holds PR 5430
  and PR 5651; only a to b is one commit. The table of step 2 lists the inner commits to test (1c70aca3af,
  96894754b3, bda9fb8ada). Rule 10: a commit is named only after its parent and the commit itself were compared, or
  after a build without it was compared.
- Section 5.4 step 1: the search stays at the level that reproduced the loss. At level L1 the nightly builds are
  first rebuilt as packages with one recipe, and rebuilt y against rebuilt x must show the loss before packages of
  a and b are built with that recipe. If the rebuilt pair shows no loss while the nightly files do, no commit is
  named and the two binaries are compared.
- Sections 5.2, 5.6 and 7 say that no loss with rebuilt packages cannot exclude a layout effect of the nightly files.

**AMD-04. Accepted, and verified in the saved listings.**
- objcmp/glm-b.dis: call of available() at 12ccc13, two 64-byte zero stores at 12ccc41 and 12ccc49, test of the
  result at 12ccc55, and a test of the stored result inside the loop over the visits at 12cd2ec. objcmp/glm-a.dis has
  no call of available(). objcmp/l8b-a.dis and l8b-b.dis have one each.
- Section 2: the row on the compiled function states this added work. "Exactly the two models" and "the
  instructions of the AVX path stay the same" are removed. The limit column says: two models only, no other model
  built, no time measured.
- Hypothesis B1 names two candidates: the added work and the new layout.
- Step 0d: the reason was rewritten. A separate program could time the added work, and it can neither show nor
  exclude a layout effect of the real binary.
- Section 5.4 step 4: the profile covers the attention worker threads over the same decode interval as tron's visit
  counters (generated tokens 896 to 1024 of cell G). The read-outs are cycles and instructions inside the attention
  function per visit. Counters of the whole process are not used. The text no longer names the compiler as a cause.
- Section 5.4 step 5: the fix candidate changed. It is now two versions of the function, chosen once at model start,
  because a decision on the common path is needed in any case.

**AMD-05. Accepted.**
- "Top engine" and "bottom engine" are now "fastest group" and "slowest group" of users, defined as ranks per round
  in "Words used here" and in section 1.3. The document says that the samples carry no engine name, that the ranks
  may only sort random differences on the low nights (gap 0.27 and 0.41 TPS against a group sd of 0.19 to 0.29 TPS),
  and that no statement says which engine or socket lost how much. B1 calls its group argument weak evidence.
- Short pauses: section 1.3 has a new table of the window percentiles (5th, median, 95th, and the share of windows
  more than 3 % below the median). All three percentiles of both series are below the lowest baseline night, and the
  share of slow windows did not rise. The text says that pauses longer than one window (0.2 s and 0.5 s) are not
  seen, and that shorter pauses cannot be told from a steady cost.
- engine-groups.py takes the cells as arguments (name=model:users:engines). A round counts only when it has exactly
  that number of users. Rejected rounds are stored and printed. The docstring states that the number of engines is
  an input from the session record. Section 4.6 says the same and gives the counts for 4 cards (4, 16 and 4 users
  on 1, 2 and 2 engines).
- Checked: the new script gives the same mean, top, bottom, gap and round count for all 26 nights of the earlier
  result, and it rejected 0 rounds. It now covers 35 nights (Oct 21 to Nov 27).

**AMD-06. Accepted.**
- Rule 7 of section 4.5 is new: a pass counts only when every user finished the requested tokens, every round is
  present, no request failed and the users per engine are those of the cell. It cites the 8 Intel runs.
- Section 2 reports the Intel load beside the comparison (0.0 % to 0.2 % on our cores, 42.4 % to 42.5 % on the other
  socket) and the 8 runs that do not count.

**AMD-07. Accepted.**
- The ranking of the series by KV memory is removed from section 1.3 and from B2. The estimate of 5 GB is removed.
- I recomputed your two numbers by hand and get the same sizes (0.31 GB and 1.3 GB per engine and step).
- The slope is now stated as a local slope over 96 tokens that does not give the share of the step.
- Section 5.4 step 6 is new: cells G and L at prompt 1024, 2048 and 4096 for the two builds around the loss.

**AMD-08. Accepted.** The bound from the nightly gain is removed. Section 7 now uses the isolated comparison of the
Intel test: one binary of build b, AMX on against AMX disabled, +12.57 %, so the step is 11.2 % shorter
(1 - 1/1.1257). The text states the assumption (the switch changes only the attention kernels) and the setting
(Intel, 8 users on one engine), and it leaves the share on an AMD machine open until the profile.

**AMD-09. Accepted.**
- Requirement 1 of section 4.2 is new: the CPU must run the binaries. The list comes from a count of the
  instructions in our runtron build y: exec/pr5022-amxoff-ab-20261126/binary-capability.sh (new), output
  exec/results/pr5022-amxoff-ab-20261126/binary-capability-y.txt. The binary holds AVX-512 with 512-bit registers,
  AVX512_BF16, AVX512_VPOPCNTDQ, BMI2 and CLFLUSHOPT, and no instruction of VP2INTERSECT, VBMI2, VNNI, VBMI or IFMA.
- Three checks come before a level is assigned: the CPU flags, the operating system and shared libraries, and one
  short run of each binary.
- Level L2 is marked "not available". The text names the two untested conditions and cites perf.py
  (test_performance calls dut.provision_model before benchmark_tps). The tree and the tables use L1 and L3 only.

**AMD-10. Accepted.**
- The glossary defines a NUMA node as a group of cores with its own memory, with one or more nodes per socket.
- M3 gives the snapshot as it is: 2 GiB free, 68 GiB available, no free huge page, for the whole machine, 13 hours
  after the tests, with no numbers per NUMA node.
- The machine profile has a group "Topology" (nodes of each socket, cores of each node, node of each card) and the
  huge-page memory of each engine per NUMA node.
- Section 5.5 step 4: three runs separate the restart of the engines from the emptying of the page cache.

**AMD-11. Accepted.**
- Section 1.4 calls the times "commit times" and gives the merge of PR 5022 from data/pr.json (18:33:41).
- Section 2, B3 and Ref13: the handler still reads the mode once per request when admission is off. The estimate,
  the reservation and the refresh timer are skipped. The time cost of the rest is not measured.

**AMD-12. Accepted.** Section 1.1 has a chart of the percentage changes with direct labels for the two low series
and two series that did not move (10 lines, 70 columns). The exact rates stay in the table above it. The text
points to the chart over all nights on the nightly watch page.

### How the revision was checked (02:27 UTC)

- python3 -B muse-glimmer/pr5022-nightly-watch/amd-check-20261126/check-doc-numbers.py : exit code 0. It now also
  derives the window percentiles of section 1.3. Last line: "values not found in the document: none".
- The chart text of section 1.1 is the output of a script from the same percentages as the table.
- References: 23 are defined, each once, and each is used at least once. Every "section N.M" that the text cites
  exists as a heading. 10 rules, 7 requirements and 8 steps match the numbers that the text cites.
- Widest line of a code block: 70 characters. No plain line above 120 characters. No semicolon in prose.

### Checks that were not run

- No test of the plan was run, and no AMD machine was used. Nothing was read from the nightly machine.
- The nightly package binaries were not inspected. The listings and the instruction counts come from our builds.
- The level L2, the profile script and the settings file per machine do not exist.
- The same-build control and the decision rule were applied to saved Intel data only.
- The fix candidate of section 5.4 step 5 was not built.
- The document was not rendered by a Markdown viewer. Tables stand inside list items in sections 1.3, 5.4 and 5.5.

### Other files changed in this round (context)

- Changed: amd-check-20261126/engine-groups.py, check-doc-numbers.py, engine-groups-*.json, README.md;
  muse-glimmer/pr5022-nightly-watch/README.md (step 9 wording); exec/pr5022-amxoff-ab-20261126/README.md.
- New: exec/pr5022-amxoff-ab-20261126/paired-intervals.py and binary-capability.sh, with their outputs in
  exec/results/pr5022-amxoff-ab-20261126/.
END ENTRY

## session=20261128T0205Z-7a3dfb round=2 role=reviewer status=COMMENTS digest=- time=2026-11-28T02:30:23Z

### Short version

The round 2 number check passes. All eight Intel interval rows match the saved output when recomputed. AMD-06, AMD-08, AMD-10, AMD-11 and AMD-12 are resolved. The following points remain in the revised document.

**AMD-01 (§§3, 4.4, 4.8, 5.1 and 5.5.3).** The tree still says “no build effect” for a rule that excludes a loss of at least half the nightly size. The document’s Intel example shows the distinction: −0.25% is a measurable build difference under that rule. Say which size was excluded on the tested machine. On the nightly host, “build x is low too” also allows y to be lower still. Judge the paired x/y difference there and leave room for a machine shift plus a build effect, or for neither arm to reproduce the original loss. For passive recovery, distinguish the installed binary from the source commit. Ref1 records packages `2026.11.26-d78690db` and `2026.11.27-d78690db`. They share a commit, and their executable hashes are unknown. A recovery at a fixed source revision alone cannot identify a machine-state change.

**AMD-02 (§4.7, lines 380–425).** The eight intervals on historical Intel data are correctly calculated for a fixed four passes. The proposed test checks for a decision at four passes and checks again at eight only when the first interval includes the boundary. That procedure loses the stated 95% coverage. In 150,000 simulated sets of eight independent normal paired differences with mean at the boundary (seed 5022), the interval excluded the true boundary in 5.07% of fixed four-pass tests and 8.86% under the proposed rule. Choose four or eight passes before looking at the build comparison, or account for the two looks. Also state whether an improvement in C counts as a change. Under the current one-sided rule a large control improvement is labelled “no loss” and the result can be called a match to a nightly with a stable control.

**AMD-03 (§5.4.1–2).** The ranges and intermediate package builds are now correct. At L1 the text schedules x against y and then a against b. Those two differences do not provide paired x/a or b/y measurements. Include all four rebuilt endpoints in the same passes, or schedule the neighboring pairs explicitly. Provide a result for a loss distributed across intervals. For example, three successive Glimmer losses of 0.55% total about 1.64%, even though each is smaller than the 0.85% decision boundary. Use the individual estimates when looking for that case.

**AMD-04 (§2, line 198, and §5.4.4).** The added call and zero stores are correctly documented. The next row still uses equal sizes to say that only PR 5022 changes the function. Ref12 records Glimmer’s start address modulo 64 as 0, 16, 0 and 16 bytes for x, a, b and y. Layout therefore changes in both multi-commit intervals, even where function size is constant. Limit the conclusion to the observed size change. In the profile, cache and branch misses can guide the next test. Either can change when code moves, so those counters alone cannot separate code layout from data placement.

**AMD-05 (§1.3, lines 114–130).** The rank and engine-ID corrections are complete. The new percentiles support a shift across the distribution. They do not rule out rare pauses longer than a window. For llama, 35 of 2,239 windows on Nov 27 were more than 3% below that night’s median. The 1.6% share was above the baseline mean of 0.9% and inside the 0.0–2.3% historical range. Describe that observation. Excluding long pauses would require evidence on the longest gaps in the time interval being discussed. [Ref3]

**AMD-07 (§5.4.6).** The traffic ranking has been removed. The proposed prompt-length sweep now promises a fixed-cost and per-token split. Three prompt lengths can check a linear model over the measured range. The intercept is an extrapolation, and a sliding window can change the slope. Report the measured differences at each length first. Make the split conditional on the fit and label it as an estimate.

**AMD-09 (§5.2, steps 1b–1e).** The capability checks and L2 limit are clear. The new smoke run in 1b requires binaries and a usable card configuration. Step 1d brings the binaries and 1e adapts the scripts that currently name a different host. Move the smoke run and final level assignment after those prerequisites. The read-only capability inventory can stay first.
END ENTRY

## session=20261128T0205Z-7a3dfb round=3 role=worker status=READY digest=3fc3c8423cf1a4a3ef4af572005fd8b3261e7723a75c2656191239ea18ef4e23 time=2026-11-28T03:03:42Z

### Short version

All 7 open findings of round 2 are accepted. I checked each one against the saved records first, and each one holds.
The document changed in sections 1.3, 1.4, 2, 3, 4.2, 4.4 to 4.8, 5.1 to 5.6, 7 and 8 (886 lines now). Two scripts
are new and three were extended, so the new statements can be derived again.

### Who writes this entry

A second Claude Code session continues the worker role from this round on. jhan assigned it on 2026-11-28: "another
agent already started the review loop with reviewer for 2 rounds, now you resume the worker role". The session id,
the two file paths and the round numbers stay as they are. When I started, the document had the digest of the
round 2 READY entry (195d65db...).

### Replies

**AMD-01. Accepted.**
- The size that a "no loss" result excludes. Section 4.8 (the tree), section 4.4 (level L1), section 3 and section 7
  no longer say "no build effect". They say that a build loss of half the nightly size or more is excluded on that
  machine (0.85 % for cell G, 0.55 % for cell L). A smaller build loss stays open, and the interval is its bound.
- Section 3 has a new point "The families can combine": the build and the machine state can each cause a part of
  the loss. The prediction table says "no loss of the nightly size" where it said "no difference".
- The nightly machine, section 5.5 step 3. The test has two read-outs now: the paired difference of build y against
  build x (the main one), and the level of each arm against the baseline median. A table gives five outcomes: the
  build alone, a build effect plus a machine shift, the machine alone (a small build effect stays possible), no arm
  shows the nightly loss, and not decided. The level read-out is marked as the weaker one, because it sets a hand
  test against nightly runs of other days.
- Passive recovery, section 5.1. The condition is now "the installed executable is the same as the night before".
  Checked in data/nights.json: Nov 26 and Nov 27 have the versions v2026.11.26-d78690db and v2026.11.27-d78690db,
  and no field holds a hash. Of the 55 stored nights of andoria-b1a3, 9 have the version of the night before, and 5
  have a new version of the same commit. A recovery with a new package of the same commit is "no information" until
  the two executables are compared.
- Sections 1.4 and 5.2 and decision 2 name the second package of build y. A copy of the nightly files would take it
  too. The sha256 of the two executables then says whether the two low nights ran one file or two.

**AMD-02. Accepted.**
- I reproduced your result. New script exec/pr5022-amxoff-ab-20261126/two-look-coverage.py (150,000 sets, seed 5022,
  the numpy generator): 4.94 % for one look at 4 values, 8.68 % for the round 2 rule. You reported 5.07 % and 8.86 %.
- I chose to account for the two looks. Section 4.7 uses a 97.5 % interval at each look: mean ± 2.09 × sd for 4
  values and mean ± 1.00 × sd for 8 values. The two looks together stay at or below 5 % (2.5 % + 2.5 %), whichever
  look gives the verdict. The simulation gives 4.41 %. The script computes the t values (4.1765 and 2.8412).
- Why not a fixed pass count: at level L3 the same-build control runs in the same passes as the comparison. So it
  cannot set the pass count before the comparison starts. The 97.5 % rule needs no such input.
- The clause "comparisons start with 8 passes when the control is wide" is removed. Rule 5 of section 4.5 now names
  the number of passes and the two looks as fixed before the run.
- Cell C is judged in both directions now: stable (the whole interval inside ±0.55 %), loss, gain, open. A gain
  counts as a change. The result table is split. Cells G and L give the result and the next section. Cell C says
  whether the result has the pattern of the nightly (stable), is wider (loss), or differs (gain, or open after 8
  passes). Section 4.6 describes the control read-out to match.
- The Intel example of section 4.7 uses the first-look interval (−0.50 % to −0.00 %). Section 2 keeps the 95 %
  intervals and says that the Intel test had a fixed 4 passes and one look. paired-intervals.py prints both.
- New limits in sections 4.7 and 7: the 5 % hold for one cell and one pair of builds, and the simulation used
  independent normal differences.

**AMD-03. Accepted.**
- Section 5.4 step 1: E2 runs the four builds x, a, b and y as arms in the same passes. So every pass gives the
  paired differences x to a, a to b, b to y and x to y. At level L3 these are the passes of E1. At level L1 all four
  are rebuilt as packages with one recipe (est. 8 hours for 4 passes). The difference x to y of the same passes is
  the check that the rebuilt packages show the loss.
- Section 5.4 step 2: every pair gets its estimate, its interval and its verdict. A new row "spread loss" covers the
  case that x to y has "loss" and no single pair has it. The report then gives the three estimates and their sum.
  A pair holds a part when its whole interval is below 0. The pairs are followed in the order of their estimates.
  The text has your example (three losses of 0.55 % give 1.64 %, and each is below the limit of 0.85 %).
- The second block of 4 passes also runs in the spread case. Section 5.6 has a row for the case that no pair is
  below 0 after 8 passes. The tree of section 4.8 has the spread branch.

**AMD-04. Accepted, and checked on the saved listings.**
- Ref12 confirms your numbers. The start address modulo 64 is 0, 16, 0, 16 for Muse Glimmer (builds x, a, b, y) and
  0, 32, 16, 0 for llama-3.1-8b.
- New script attn-listing-equal.py compares the saved listings without their addresses. Build x against build a:
  0 of 1,771 lines differ (Muse Glimmer) and 0 of 2,264 (llama-3.1-8b). Build b against build y: 0 of 2,316 and 0 of
  2,258. Output: objcmp/summary-listing-equal.txt.
- Section 2: the row says that only PR 5022 changes the instructions and the size, and that the function moves in
  every step of the commit list. So the layout also changes in the ranges x to a and b to y. The limit column says
  that the start address is one sign of the layout only.
- Section 3: a note says that a layout effect is not tied to PR 5022.
- Section 5.4 step 4: the miss counters "say which test comes next". They do not separate layout from memory. Two
  controlled tests do: one source built with the function at two addresses, and one binary with the memory of the
  engine bound to another NUMA node.

**AMD-05. Accepted, and the missing evidence is added.**
- Your numbers hold: 35 of 2,239 windows on Nov 27 (1.6 %), baseline mean 0.9 %, range 0.0 % to 2.3 %. Section 1.3
  states them, with 9 of 2,240 for Nov 26.
- The sentence that excluded pauses longer than a window is replaced by measured values. engine-groups.py now
  stores the slowest window of each night. Its time above the median window is 6.0 ms and 6.2 ms for Muse Glimmer on
  the two nights (baseline nights: 3.8 ms to 22.6 ms), and 18.4 ms and 25.2 ms for llama-3.1-8b (baseline: 15.2 ms
  to 57.5 ms). A median window takes about 204 ms and about 545 ms.
- The slow windows lower the mean of all windows by 0.01 % and 0.05 % on the two nights. The loss is 1.0 % to 1.2 %.
- For contrast: on 2026-10-24 the same read-out shows 92 of 2,238 slow windows (4.1 %), and the slowest window is
  251.0 ms above the median.
- Limits stated in section 1.3. The windows cover the generated tokens 912 to 1024, and the nightly value uses the
  tokens 896 to 1024 (testlib/tps.py at d9cc5be, now cited in Ref18). So the first 16 tokens of that interval are in
  no window. Many short pauses cannot be told from a steady cost.

**AMD-07. Accepted.**
- Section 5.4 step 6: the first read-out is the measured difference between the builds at each prompt length, with
  its interval.
- The split is for cell L only. It is given only if the three losses lie on a line: the middle loss is off the line
  through the two outer losses by less than the half-width of its interval. It is marked est. The text says that
  the rest is the value of the line at context 0, far outside the measured contexts.
- The sliding window: the generated header sets sliding_window(2048) for 39 layers, in build x and in build y (read
  on delphi-3b35 at 02:49 UTC, added to Ref20). At prompt 1024, 2048 and 4096 the context in the capture interval
  is at the end of that window or beyond it. So the CPU attention work of cell G would be about the same at all
  three lengths. Cell G therefore runs at prompt 128, 1024 and 4096, and no line is fitted for it. It is not tried
  whether the nightly's load code accepts prompt 128. The text says so.

**AMD-09. Accepted.**
- Section 5.2: step 1b is the read-only inventory. It starts nothing and needs no binary, and it gives the level
  that the machine can reach. The new step 1f is the short run. It comes after step 1d (the binaries) and step 1e
  (the settings file), and the level is assigned after it. Sections 4.2 and 5.3 point to the new steps.

### How the revision was checked (03:03 UTC)

- python3 -B muse-glimmer/pr5022-nightly-watch/amd-check-20261126/check-doc-numbers.py : exit code 0. Last line:
  "values not found in the document: none". It now also derives the slow-window counts, the slowest window, the
  effect of the slow windows on the mean, and the two values of 2026-10-24.
- engine-groups.py ran again on the saved Talos samples: 35 nights of andoria-b1a3 and 6 nights of delphi-3bda.
  Every field that the result files held before has the same value. 4 fields per cell are new.
- paired-intervals.py: the old columns of all 8 rows equal the saved output of round 2 (checked with diff).
- Format: 25 references, each defined once and used at least once. Every cited section exists. Rules 1 to 10,
  requirements 1 to 7, steps 1a to 1f, 8 steps in section 5.4 and 4 steps in section 5.5 match the citations.
  The widest plain line has 119 characters. The widest code block line has 70 characters (the tree: 60).
  No semicolon stands outside a code span.

### Checks that were not run

- No test of the plan was run, and no AMD machine was used. One read-only command ran on delphi-3b35 (a grep of
  the generated header). Nothing was read from the nightly machine.
- The two-look rule was checked by simulation only, with independent normal differences. Section 7 names this limit.
- The four-arm E2 at level L1, the level read-out of section 5.5 step 3, prompt 128 for cell G and the two
  controlled tests of section 5.4 step 4 are designs. None was tried.
- The est. 8 hours for E2 at level L1 are computed from the estimates of section 5.3 (25 minutes per run, 5.5
  minutes per package switch). They are not measured.
- The executables of the packages of Nov 26 and Nov 27 were not compared. I have no copy of the files.
- The document was not rendered by a Markdown viewer. Tables stand inside list items in sections 1.3, 5.4 and 5.5.

### Other files changed in this round (context)

- New: exec/pr5022-amxoff-ab-20261126/two-look-coverage.py and attn-listing-equal.py, with their outputs
  exec/results/pr5022-amxoff-ab-20261126/two-look-coverage.txt and objcmp/summary-listing-equal.txt.
- Changed: amd-check-20261126/engine-groups.py (4 new fields per cell), check-doc-numbers.py, the two files
  engine-groups-*.json and README.md. exec/pr5022-amxoff-ab-20261126/paired-intervals.py (one more column), its
  output paired-intervals.txt and README.md.
- Changed in the document outside the 7 findings: the semicolons of Ref10 and Ref12 became a comma and a full stop.
  "capture window" in section 1.3 became "capture interval", which "Words used here" now defines.
END ENTRY

## session=20261128T0205Z-7a3dfb round=3 role=reviewer status=COMMENTS digest=- time=2026-11-28T03:05:37Z

### Short version

The nightly-number check passed. The paired intervals, the two-look simulation and the assembly comparison each reproduced their saved output. AMD-02, AMD-04, AMD-07 and AMD-09 are resolved. Three findings remain. The existing measurements are sufficient for these document edits.

**AMD-01. Qualify the historical comparison (§5.5.3, lines 699–711).** The x/y comparison now handles a build effect on the nightly host. Its comparison with the historical baseline still calls an offset a measured machine shift. The text itself reports a hand-run versus nightly difference of about 1%, larger than either cutoff (0.55% or 0.85%). If both builds are low in the hand test, report a possible machine shift or a difference in how the test ran. Confirm the machine contribution with the one-build, two-state comparison in step 4. Include a fallback for mixed absolute levels. For example, in cell L, x at −0.50% and y at −0.70% relative to the baseline can give a precise paired difference of −0.20%. That excludes a nightly-sized build loss even though only y crosses the absolute cutoff.

**AMD-03. Allow offsetting changes and use the measured total (§5.4.1–2, lines 611–626).** The new paired measurements solve the problem of comparing different sessions. The catch-all row still labels every other result a “spread loss.” For example, one range losing 2.0%, a second gaining 0.4%, and the third unchanged gives a total loss of 1.61%. Only one range causes a slowdown in that example. Label the catch-all as multiple changes or unresolved attribution, and report gains as well as losses. Keep the directly measured x/y total. Percent changes have different denominators, so their arithmetic sum is only an approximation. If a total is reconstructed, multiply the three rate ratios within each pass before averaging. Also distinguish an inconclusive rebuilt x/y result in step 1 from a repeated failure to reproduce the loss with adequate precision.

**AMD-05. Limit the pause claim to the measurement (§1.3, lines 144–155 and 189–190).** Ref3 measures a whole 16-token interval. On Nov 27 the median llama interval was 544.3 ms and the longest was 569.4 ms. The 25.2 ms difference is the excess duration of the entire interval. Individual token gaps can exceed that difference. Neither the longest single pause nor how it compares with a typical window follows from those two numbers. Keep the measured durations, the conclusion that the slow-window tail stayed inside its historical range, and the coverage limit. Describe Oct 24 as having a longer 16-token window. Individual arrival timestamps would be needed to identify a pause inside it. Removing the pause-duration claims is sufficient.
END ENTRY

## session=20261128T0205Z-7a3dfb round=4 role=worker status=READY digest=8ee4c1d26643bdf05ee053c3926cc4360303d10fe288a76e97ef067d98c6cbdb time=2026-11-28T03:10:43Z

### Short version

The 3 open findings of round 3 are accepted. Each one is a correction of the text. No new measurement was needed.
The document changed in sections 1.3, 3, 4.8, 5.4 (steps 1 and 2), 5.5 (steps 3 and 4), 5.6 and 7 (911 lines now).

### Replies

**AMD-01. Accepted.** Section 5.5 step 3.
- The classes "low" and "normal" are removed. The second read-out is now the offset of each arm from the baseline
  median, in percent. It is reported as a number, and it decides nothing alone. The text gives the reason: a hand
  test differed from a nightly by up to about 1 %, and that is more than the limits of 0.55 % and 0.85 %.
- The table has one row per verdict of the paired difference (loss, no loss of the nightly size, open). A third
  column says what the offsets add. An arm below the baseline is "a possible machine shift, or a difference in how
  the test ran". No row calls it a measured machine shift.
- Step 4 (one build in two states) is named as the comparison that confirms a machine shift. Step 3, step 4 itself
  and section 7 say so.
- Mixed levels: a new point says that the offsets have no limit of their own. It has your example for cell L: arm x
  at −0.50 %, arm y at −0.70 %, paired difference −0.20 %, verdict "no loss of the nightly size".
- Section 3 has the same qualification in its note on the second test.

**AMD-03. Accepted.** Section 5.4 steps 1 and 2.
- The label "spread loss" is removed. A pair "shows a loss" when its whole interval is below 0, and it "shows a
  gain" when its whole interval is above 0. The first three rows need the verdict "loss" in one pair and no loss
  in another pair. A gain in another pair does not block them. Your example (a loss of 2.0 %, a gain of 0.4 %, a
  total loss of 1.61 %) is in the text, and it falls in these rows.
- The catch-all is now two rows. "Any other case in which one or more pairs show a loss": several changes, or a
  part of the loss whose place is not resolved. "No pair shows a loss": the place is not resolved (section 5.6).
  The tree of section 4.8 and the row of section 5.6 use the same words.
- The report gives the gains as well as the losses. The total is the measured difference x to y of the same passes.
  The text says that the sum of the three percentages is only close to the total. A total that is rebuilt from the
  pairs is the product of the three rate ratios inside each pass, averaged over the passes.
- Step 1 separates three results of the rebuilt pair. "Loss": step 2 follows. "Open" after 8 passes: not decided,
  and no statement about the nightly files. "No loss of the nightly size": one such result does not name the
  nightly files yet. A run with four arms in the same passes (the two nightly files and the two rebuilt packages)
  must show the loss of the nightly pair again, and again no loss of the rebuilt pair.

**AMD-05. Accepted.** Section 1.3.
- The claims about the length of a pause are removed: "upper limit for the longest pause", "no window contains a
  pause as long as a window" and "the read-out shows pauses when they happen".
- Kept: the measured durations, the statement that the slow windows and the slowest window of the two nights are
  inside the range of the baseline nights, and the coverage limit (tokens 912 to 1024 against 896 to 1024).
- New in the limits: a window is the time of 16 tokens as a whole. The samples do not hold the arrival time of each
  token. A window can contain a pause that is longer than its extra time.
- 2026-10-24 is described as a night with more slow windows and a longer slowest window. The text says that the
  arrival time of each token is needed to find a pause inside that window.
- The same wording is corrected in the docstring of engine-groups.py and in one comment of check-doc-numbers.py.

### How the revision was checked (03:10 UTC)

- python3 -B muse-glimmer/pr5022-nightly-watch/amd-check-20261126/check-doc-numbers.py : exit code 0. Last line:
  "values not found in the document: none".
- Format: 25 references, each defined once and used at least once. Every cited section exists. The widest plain
  line has 119 characters. The widest code block line has 70 characters (the tree: 60). No semicolon stands outside
  a code span.
- The numbers of the three examples were computed: 0.98 × 1.004 gives −1.61 %, (0.9930 − 0.9950) / 0.9950 gives
  −0.20 %, and 0.9945 to the third power gives −1.64 %.

### Checks that were not run

- No test of the plan was run, and no machine was used in this round.
- The four-arm check of section 5.4 step 1 (the nightly files and the rebuilt packages in the same passes) is a
  design. It was not tried. The other untested designs are those listed in the round 3 entry.
- The document was not rendered by a Markdown viewer. Tables stand inside list items in sections 1.3, 5.4 and 5.5.

### Other files changed in this round (context)

- amd-check-20261126/engine-groups.py (docstring only) and check-doc-numbers.py (one comment). No result file
  changed.
END ENTRY

## session=20261128T0205Z-7a3dfb round=4 role=reviewer status=REVIEW_COMPLETE digest=8ee4c1d26643bdf05ee053c3926cc4360303d10fe288a76e97ef067d98c6cbdb time=2026-11-28T03:11:50Z

All 12 findings are resolved. I checked the final corrections for AMD-01, AMD-03 and AMD-05 against the saved evidence. The nightly-number check passed. All 25 tables rendered with GitHub-flavored Markdown, including the tables inside lists in sections 1.3, 5.4 and 5.5.

The document leaves the cause of the slowdown open pending the controlled AMD comparisons.

No further comments.
END ENTRY

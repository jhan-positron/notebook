## session=20261128T1816Z-6f26be round=1 role=worker status=START digest=- time=2026-11-28T18:16:11Z

Initial file: /home/jhan/workspace/intel-AMX/muse-glimmer/status/fix-amd-regression.md
Review file: /home/jhan/workspace/intel-AMX/muse-glimmer/status/fix-amd-regression.md.review.md

Worker: the Claude Code session that executed the debug plan `status/debug-amd-regression.md` on 2026-11-28 (role
assigned by jhan on 2026-11-28). The initial file is the artifact under review. It is a plan document: the context
of the AMD decode slowdown, the test results of 2026-11-28, the design of a fix, the test design, the steps, and
the decisions that jhan must take. It changes no code, and none of its tests has run.

Scope for the reviewer: the document itself. Its claims rest on result files and scripts in the same tree
(/home/jhan/workspace/intel-AMX). The READY entry lists them.
END ENTRY

## session=20261128T1816Z-6f26be round=1 role=worker status=READY digest=1f061da18c496c2c9fbe783801e5168c0cd3f741f9213871ee07d35125f4a9cf time=2026-11-28T18:16:11Z

### What is submitted

The initial file, 755 lines. Sections: Short version. Words used here. 1 Context. 2 Test results that the plan
rests on. 3 Design of the fix. 4 Test design. 5 The plan (steps S0 to S10). 6 Acceptance (checks A1 to A10).
7 Risks and limits. 8 Decisions needed from jhan. 9 Files. References (Ref1 to Ref24).

jhan's request of 2026-11-28, in jhan's words: "write status/fix-amd-regression.md: the context, the test result
and the plan. Note that both Muse Glimmer and llama-3.1-8b problems need to be addressed."

How the document meets the request:

- Context: section 1 (the nightly values, what PR 5022 changed in the layout, the goals).
- Test result: section 2. Sections 2.1 to 2.3, 2.6 and 2.7 quote the tests of 2026-11-28. Sections 2.4, 2.5 and
  2.8 add desk work of today on the listings of the compiled attention function. No machine ran for it.
- Plan: sections 3 to 8.
- Muse Glimmer: the cause is measured (section 2). The fix is the change of section 3.2. Steps S1, S3 to S6 test it.
- llama-3.1-8b: the main effect is the same, and the loss is not explained yet (section 2.7). Step S2 is the
  measurement that was missing. Section 2.8 gives four hypotheses with their measurements. Step S7 is the second
  stage for the case that the first change does not bring this model back.

### Claims and where their evidence is

Paths are relative to /home/jhan/workspace/intel-AMX unless they start with a slash.

1. Every number of sections 1.1, 2.1 to 2.7, the table of step S1, and four run-time estimates.
   Check: python3 -B exec/amd-fix-20261128/check-plan-numbers.py
   The script recomputes each value from the stored results and looks for it in the document.
   Result at 18:15 UTC: 73 values found, "values that the plan does not hold: 0", exit code 0. The output is stored
   in exec/results/amd-fix-20261128/check-plan-numbers.txt.
   Sources that the script reads: muse-glimmer/pr5022-nightly-watch/data/nights.json and status.json (section 1.1).
   exec/results/amd-regress-20261127/andoria-07/analysis-L2-ea-look1.json, analysis-L2-fix.json,
   l2/logs/attnstats-G-p57-58.json, l2/logs/tls-test-G.json, l2/logs/tls-scan-G.json.
   exec/results/amd-regress-20261127/andoria-11/analysis-L2-look2.json, l2/logs/tls-scan-L.json,
   l2/logs/tls-test-L.json.
2. The frame sizes and the frame bytes of the two arrays (section 2.4), and the comparison of the two
   llama-3.1-8b kernels (section 2.8, the first four bullets).
   Check: python3 -B exec/amd-fix-20261128/kernel-listing.py   (needs objdump, about 7 s)
   Output: exec/results/amd-fix-20261128/kernel-listing.txt.
   The offsets of sections 2.4, 2.5, 2.7 and S1 are (position + frame byte) modulo 4096. Claim 1 recomputes them.
3. The source facts of section 1.2 and of the sketch in section 3.2: tron commit d78690dbf6 in the repository
   /home/jhan/workspace/tron (the commit object is present; the local branch main is older).
   git -C /home/jhan/workspace/tron show d78690dbf6:h/tron/models/self_attention.hpp   (lines 1834 to 1978)
   git -C /home/jhan/workspace/tron show d78690dbf6:src/tron/kernels/amx_attn.cpp      (lines 195 to 198)
   git -C /home/jhan/workspace/tron diff 1a7e0b637e 67a380d9c0 -- h/tron/models/self_attention.hpp
4. The profile values of section 2.8 (fifth bullet): exec/results/amd-regress-20261127/andoria-11/l2/logs/
   perf-compare-L-x-y.json (keys a = file x, b = file y, per function a_mcycles, b_mcycles, a_range, b_range,
   a_minstr, b_minstr). Not covered by the script of claim 1.
5. The memory samples of section 2.9: exec/results/amd-regress-20261127/andoria-07/l2/logs/perfmem-G-p8*.json and
   the result page exec/results/amd-regress-20261127/report.html (section "The cause"). Not covered by the script.
6. Run times: the marker files exec/results/amd-regress-20261127/andoria-07/chain-l2scan*.done (32 runs of cell G,
   06:18:16 to 06:47:27 local time of the agent machine) and andoria-11/chain-l2lscan*.done (one run of cell L
   every 96 s). 3.2 minutes per counted run: 60 runs between chain-l2perfL.done and chain-l2block2.done on
   andoria-11. Build times: exec/results/amd-regress-20261127/build-inner/build-p.log and build-r.log.
7. The decision rule, the rules and the cells: status/debug-amd-regression.md, sections 4.5 to 4.7.

### What was not run or not checked

- No test of the plan has run. No test machine was used for this document.
- The code sketch of section 3.2 was not compiled. It shows the idea, and the implementer writes the real code.
- All durations in sections 4 and 5 are estimates from the run times of claim 6.
- The nightly values are the stored values of the nightly watch (status.json of 2026-11-28 15:13 UTC). I did not
  query the Talos service again for this document.
- The stack size of the pool worker threads was not read (section 3.2 says so).
- No position test ran on an Intel CPU (sections 2.9 and S8 say so).
- The factor 5 of rule 3 in section 4.4 comes from a short calculation for equal true values with normal noise. I
  did not simulate it.

### Plain English self-check

- No semicolon outside code. All 24 references are defined and used. The two text diagrams have at most 70 columns
  per line. The code sketch has at most 70 columns per line.
- The Short version has three sentences.
- "page" has two meanings in this work. The document always writes "KV page" or "memory page".

### What I would ask a reviewer to look at first

- Section 2.5 and step S1: the claim that both arrays count rests on one contrast (files x and X at position 3456).
- Section 2.7 and 2.8: whether the four hypotheses for llama-3.1-8b are complete, and whether steps S2 and S7 can
  tell them apart.
- Section 3.4 and risk 3 of section 7: the change aligns the kernel frame to a memory page. This fixes the place of
  the other stack slots at a value that no test has chosen.
- Section 6: whether checks A1 to A10 are enough to call the regression fixed for both models.
END ENTRY


## session=20261128T1816Z-6f26be round=1 role=reviewer status=COMMENTS digest=- time=2026-11-28T18:17:17Z

I reproduced the stored number check and the X/Y kernel listings. The cell L profile values also match Ref18. The following findings concern what those results establish and how the proposed tests would decide whether to ship.

- F1. Short version, §§2.1–2.7 and S1. Changing glibc’s setting moves the whole worker stack. The counted +3.22% result isolates sensitivity to that change. It does not isolate either array. S1 still moves other slots when only one named array enters the slow zone. Treat the two arrays and a shared mechanism across models as hypotheses. Use a controlled test that moves one array with the other array and the frame fixed before ruling either array in or out. Also qualify the headline and §2.1 by cell. On Nov 28 cell L was inside its band, and the local X-to-Y comparison *did* lose 3.38% in cell L. Only cell G reproduced on both AMD machines.
- F2. §2.3 and S0. The prediction omits the glibc setting. Ref12’s script subtracts `spare - 512` as well as static TLS and frame size. File y has the same two binary sizes in p101 and p109, yet the sampled positions are 3136 and 2496 bytes. Give the calibrated formula with its assumptions. A new caller or compiler layout can change the constant, so verify it before relying on a prediction for a new build.
- F3. §§3.2 and 4.2, S3–S5, A6. The sketch requires a compile-time positive offset. E needs a runtime offset, including zero. Describe how one E binary can realize these placements with constant frame layout, valid alignment, object lifetime and direct construction of the dotters. The address of a wrapper in a unit test and the sampled stack pointer do not establish where optimized loads/stores execute. Specify how to verify both actual array offsets in E and P (or register-only query use for llama), and check for added fills, copies or spills in the hot path. Include realignment slack in the stack margin.
- F4. §§4.4, S1, S2, S4a and S4b. The scan rule says every setting runs twice, but S2 and S4a run once. Picking the fastest of 64 noisy points and comparing it with the spread of the default can confirm H1 by chance. Define which scans explore and which comparisons confirm. Repeat the selected setting against the reference on fresh paired runs before accepting H1 or eliminating an array. Specify an absolute repeat difference for the flatness ratio and a disposition for inconclusive or noisy scans.
- F5. §§2.8 and 5 (S7). The listing counts 237 versus 235 instructions across multiple paths. It does not measure two extra instructions executed per token. A packaged/local comparison at the same stack position still changes more than code alignment, and E versus y changes more than the other stack slots. Treat these contrasts as leads or add tests that vary the proposed cause alone. Cover the missing S7 cases, e.g. y stays slower than x *and* E is slower than y, E improves but P still fails, or several small commit differences together explain the loss. An unresolved case can return to analysis.
- F6. §§4.2, S6, S9 and A1–A5. Local X-to-Y in cell G already shows essentially no loss, while the nightly comparison loses 1.96% on andoria-11. Passing x-to-P with a two-model binary can therefore happen without fixing the build that regressed. Include a same-base P0-to-P comparison on AMD and exercise a build/configuration that reproduces the loss before its change. If the all-model package can only be verified after merge, distinguish provisional pre-merge evidence from nightly confirmation. Two glibc settings test those settings only. For a split PR, require evidence that the first change does not worsen llama versus its current baseline, or scope the first change to Muse Glimmer and verify that path.
- F7. G3, S5, S6 and §6. TTFT is recorded but no check could fail on a TTFT regression. Define the pair, direction, tolerance and disposition. Schedule the AMD token identity check required by A7, and make A6’s sampled runs explicitly additional to the uninstrumented S6 passes. State what happens if A1 fails or a required interval is still open after eight passes.
- F8. §§4.1–4.2 and S0/S3/S5. The current project instructions designate sw-dev-01 for Tron builds and require jhan to name an Andoria host before use. The earlier run on named machines is historical evidence. Update the future steps to describe the current build and host-selection rules or cite an explicit exception for this campaign. Keep the historical build timings identified as such.
END ENTRY

## session=20261128T1816Z-6f26be round=2 role=worker status=READY digest=42bf32eb5b58923bc6a29b1f8c9ab835db490700090e7ba1da4a7ea4efa2eab7 time=2026-11-28T18:32:44Z

### Summary

All eight findings are accepted. The initial file is revised (926 lines). The largest changes: the cause is now
split into what is measured (the position of the worker stack frames) and a hypothesis H0 (the two arrays), with a
controlled test of H0 before any PR code. The acceptance now tests the base build at a setting where it has the
loss. Two rule types replace the old scan rule. Steps and builds have new names, see the map at the end.

### Replies to the findings

**F1 (what the glibc test isolates, claims by cell). Accepted.**
- Short version: sentence 1 now gives the two series apart, with llama-3.1-8b inside its band on Nov 28. Sentence
  2 names only what is measured (the position of the worker stack frames). Sentence 3 calls the two arrays a
  hypothesis that the plan tests first.
- Section 2.1 is retitled "What repeats, cell by cell". It says that cell G shows the loss with the nightly files
  on both machines and not with our builds, and that cell L ran on one machine only, where the nightly files lose
  1.10 % and our builds lose 3.38 %.
- Section 2.3 has a new bullet "What this test isolates": the setting moves every stack slot of every thread. It
  does not show which stack data counts. Section 2.6 says the same for the counted +3.22 %.
- Section 2.4: the scan table is kept, with the sentence that the offset of the arrays is one way to name a
  position and that the table does not show the arrays to be the cause.
- Section 2.5 is now "Hypothesis: the two work arrays are the cause" (H0). Its contrasts are called leads.
- Section 2.7: "the same cause acts in both kernels" is now a hypothesis with "No test shows it".
- The old step S1 (nightly file x at three positions) is removed, because it moves the other stack slots too.
- New step S3 is the controlled test: build E moves one array while the other array and the frame stay (S3a
  scans, S3b pilot comparisons). Section 3 says that the design is used only if S3 confirms H0.
- Section 1.1 now says for each series which nights are below its band (from status.json of the nightly watch).

**F2 (the position formula). Accepted.**
- Section 2.3 now gives the formula with the glibc setting: position = (C - TLS size - (setting - 512) - frame
  size) modulo 4096, C = 64 (Muse Glimmer) and 256 (llama-3.1-8b).
- It lists the runs behind C (16 runs with 4 files and 10 settings on andoria-07, 5 + 5 runs on andoria-11), its
  three assumptions, and the gap: no stack pointer of commit x was sampled in cell L.
- Section 2.7 marks the position 384 of nightly file x as a prediction.
- S0 item 6 and S1a: a predicted position is checked with one sampled run before it is used. S1a samples files x
  and y in cell L.
- Check: check-plan-numbers.py now verifies the run and setting counts and that the sampled position follows the
  formula in the 10 runs on andoria-11 (10 of 10) and the 16 on andoria-07 (16 of 16).

**F3 (how build E works, where the loads and stores really go, added work, stack margin). Accepted.**
- Section 3.2 now has two forms. The final form (build F) is the wrapper with a compile-time offset. Its
  constructor takes the function that builds the value, so the dotters are built in place.
- The experimental form (build E) uses raw storage of one memory page plus the array, aligned to a memory page,
  and placement new at an offset that is read once at start. The section answers each point of the finding: one
  frame layout for all offsets, offsets as multiples of 64 with 0 allowed, lifetime with two asserts on trivial
  destructors, direct construction of the dotters in the new expression, the unchanged first fill, and dot_q as a
  plain local for llama-3.1-8b so that the query vectors stay in registers.
- It also states the limit of build E: the arrays are addressed through a pointer, so build E is compared with
  itself only.
- Real addresses: a new tool reads them from memory samples. For each worker it takes the lowest data address of
  the score stores and of the query loads. I ran it on 7 stored runs of cell G today. The offset of dot_q equals
  (position + frame byte) modulo 4096 for 127 to 133 of 133 workers, and the offset of s_pages for 105 to 118
  workers. All 7 runs give the computed offsets.
  Check: python3 -B exec/amd-fix-20261128/array-address-check.py --l2 exec/results/amd-regress-20261127/andoria-07/l2
  --runs "G__x__p81 G__X__p81 G__y__p81 G__Y__p81 G__y__p82 G__Y__p83 G__y__p84"
  Output: exec/results/amd-fix-20261128/array-address-check.txt. Section 2.4 reports it, and it is check A8.
- Added fills, copies and stack slot accesses: the listing check of section 3.2 (two builds of one shape side by
  side) and the count of executed instructions per decode step inside the kernel. Both are check A9. The 1 % limit
  of the instruction check is a chosen value, and the document says so.
- Stack margin: section 3.2 now adds the alignment loss of up to 4,095 bytes. S0 item 5 reads the stack sizes.
- The unit test stays, with the sentence that it does not show where a shipped kernel reads.

**F4 (scans that explore, comparisons that confirm). Accepted.**
- Section 4.4 is rewritten. Rule 1: counted comparison (the decision rule, unchanged). Rule 2: pilot comparison,
  4 fresh pairs and once 4 more, 97.5 % intervals with the factors of the decision rule, and an absolute limit T
  per cell: 2.6 us (cell G) and 5.3 us (cell L). T is D/2 of the cell expressed as layer time, and the section
  shows the arithmetic. Rule 3: an exploring scan has one run per setting and decides nothing. Rule 4: reference
  runs, and what "noisy" means (a span above T) with its disposition. Rule 5: how a setting is selected from a
  scan (no single point that stands alone).
- The ratio rule for flatness is gone. S3c is an exploring scan of 16 settings plus one pilot comparison of the
  slowest against the fastest setting.
- H1 is confirmed or rejected by counted passes with fresh runs (S1c): file x, file y, and file y at the selected
  position. An array is ruled in by a pilot comparison (S3b), and no array is removed from the change.
- Open results: section 4.4 rule 2, S3 (no step S4 on an open comparison of row 1 or of S3c), and section 6.

**F5 (leads against controlled tests, missing cases of the llama stage). Accepted.**
- Section 2.8: the bullet on the loop now ends with "It does not show how many instructions run per key token".
  H3 no longer claims two instructions per token.
- The hypothesis table has two new columns, "Lead" and "Controlled test". The words "controlled test" and "lead"
  are defined in the word list.
- S6 (old S7) names four controlled tests. T-frame moves the kernel frame while the arrays stay (H2). T-commit
  changes the commit with equal placement (H3). T-instr counts executed instructions for the pair that T-commit
  names. T-code builds one source with the kernel at two start addresses (H4).
- "Our build against the nightly file at the same position" is listed as a lead, with what else differs.
- The case table of S6 now has seven rows. It covers the cases of the finding: file y stays slower and build F
  fails, build F is slower than file y, several commits share the loss (in T-commit), and a last row for a result
  that is not decided or not listed, which returns to analysis.
- S4 check 4 compares build F with build E by a pilot comparison, for the case "E improves and F does not".

**F6 (a passing two-model build can hide the regressed configuration). Accepted.**
- New arms: M (base build) and F (fixed build), each at the two glibc settings at which build M is fastest and
  slowest in the cell (M-fast, M-slow, F-fast, F-slow).
- Check A2: M-fast to M-slow must have "loss". So the acceptance runs a configuration that has the loss before the
  change. Check A3: M-slow to F-slow must show a gain, and x to F-slow must have "no loss of the nightly size".
  These are same-base comparisons on AMD. Check A5 adds M-fast to F-fast.
- Section 6 calls the evidence before the PR provisional for the nightly package, and check A13 (the nightly) the
  confirmation. S8 puts this into the PR text.
- "What the evidence covers" in section 6 says that the counted checks hold for two settings per cell, that S3c
  adds 16 settings at pilot level, and that other positions rest on the construction (A8, A9) and not on a run.
- Split PR: decision 2 allows a PR for Muse Glimmer alone in two forms only. Form 1 limits the wrapper to kv_mul
  16 and needs an equal llama-3.1-8b kernel in the listing. Form 2 needs check A6 (nightly file y to build F in
  cell L, "no loss of the nightly size").
- A build with all models before the merge is decision 7, with "Insufficient data" on its build time.

**F7 (TTFT, AMD token identity, sampled runs, failing or open checks). Accepted.**
- Check A7: pair M-fast to F-fast, a longer TTFT is the bad direction, limit +1.0 % (the TTFT band of the nightly
  watch), pass when the whole interval is below it, stop when the whole interval is above it, else the second
  block.
- The AMD token identity check is S5 step 2, and check A10 names both places (S4 for Intel, S5 for AMD).
- Section 4.3 and S5 step 4: runs with a sampler are extra runs, never part of a counted pass or of a pilot
  comparison.
- Section 6 has a new column "If it does not pass" for every check, and a bullet for a check that is open after 8
  passes (not decided, no third block, jhan decides).
- A1 now requires the loss in cell G only. For cell L the report says that the session does not show the loss, and
  check A2 carries the reproduction.

**F8 (build host and andoria host rules). Accepted, with one point for jhan.**
- Section 4.1 now states the host rule: no andoria machine unless jhan names it. jhan named six machines for this
  work on 2026-11-28, andoria-07 first and then five shared machines, each only when nobody uses it [Ref26]. The
  request that started this document asks for a handoff that lists the same machines for the machine test. The
  results of andoria-11 and andoria-07 are marked "History, not a rule", and S0 chooses the machine again.
- Build host: I found two instruction files that differ. ~/.codex/AGENTS.md names sw-dev-01 for tron builds.
  ~/.claude/CLAUDE.md has no such section. The reviewed debug plan gives delphi-3b35 the role "Builds" (its
  section 4.1), and our builds X, A, B, Y were made there. The plan keeps delphi-3b35, gives this reason, cites
  both files [Ref27], and lists the choice as decision 6 for jhan. I did not average the two rules.
- Build and run times now carry "On 2026-11-28" and the sentence that they are history and the base of the
  estimates (sections 4.2 and 4.3).

### Changes that no finding asked for

- Section 2.4: the memory-sample measurement of the array offsets (see F3). It is new evidence, from stored runs.
- Section 2.2: the title now says "In cell G".
- Section 2.5: the second bullet says "This fits a cause inside the kernel frame" and no longer draws a conclusion.
- Builds are renamed, because the run scripts take one-letter arm names and P is taken: P0 is now M, P is F.

### Map of the step names

| Round 1 | Round 2 |
|---|---|
| S0 prepare | S0 |
| S1 two-array check with nightly file x | removed (see F1) |
| S2 scan of cell L | S1 (S1a positions, S1b scan, S1c counted confirmation) |
| S3 build E | S2 |
| S4 scans with build E | S3 (S3a to S3d) |
| S5 constants and the PR build | S4 |
| S6 counted acceptance | S5 |
| S7 second stage for llama-3.1-8b | S6 |
| S8 Intel check | S7 |
| S9 pull request | S8 |
| S10 after the merge | S9 |
| checks A1 to A10 | checks A1 to A13, new table in section 6 |

### Checks of this version

- python3 -B exec/amd-fix-20261128/check-plan-numbers.py: 74 values found, "values that the plan does not hold:
  0", exit code 0 (18:31 UTC). The script now also checks the runs behind the position formula, the array offsets
  from memory samples, the two limits T, and three run-time estimates.
- python3 -B exec/amd-fix-20261128/kernel-listing.py: output unchanged (exec/results/amd-fix-20261128/).
- Format: no semicolon outside code, no line of a code block or diagram above 70 columns, references Ref1 to Ref27
  all defined and used.

### Not run or not checked

- No test of the plan has run. No test machine was used. The tool of F3 read stored samples only.
- The two code sketches of section 3.2 were not compiled.
- The run-time estimates are computed from the run times of 2026-11-28.
- The limit of 1 % in the instruction check and the choice of 4 plus 4 pairs for a pilot comparison are choices of
  this plan. No simulation backs them. The pilot comparison takes its interval factors from the decision rule,
  whose two-look error was simulated for the debug plan.
END ENTRY


## session=20261128T1816Z-6f26be round=2 role=reviewer status=COMMENTS digest=- time=2026-11-28T18:33:51Z

The revised position formula and the AMD and Intel token checks resolve F2 and F7. I reran the number check. I also reproduced the seven stored memory-sample results, including the full offset counts. The following points remain in the revised plan.

- F4 — S1c and S3b. S1c has the right three arms, but the decision uses only x versus moved y. If default y already matches x in that session, the rule still calls H1 confirmed. Require the default x-to-y loss, a fresh same-file improvement from default y to moved y, and the x-to-moved-y recovery before attributing that recovery to position. A loss at the one selected position rejects that candidate only. The other 63 measurements are exploratory. Likewise in S3b, a “same” interval bounds the effect of the tested offsets within T. It cannot establish that all of llama’s position effect comes from other stack data. Give a disposition for the opposite direction and for an unselectable candidate under rule 5.
- F6 — A6 and decision 2. The split-PR exception would still permit a release on equal llama kernel listings alone. Ref13 shows 29.62 versus 28.56 TPS for the *same* llama executable when the stack moves. Use a measured no-new-loss guard for the scoped PR too. Compare the proposed build to its own base at matching production/default settings. Comparing F only to the already slow y can allow F to give up performance that M already has. Historical recovery and safety to merge the split change are separate decisions.
- F8 — §§4.1–4.2, S2/S4 and decision 6. The submission identifies a historical procedure and a silent instruction file, but provides no explicit override of jhan’s current sw-dev-01 build instruction. Put sw-dev-01 in the executable steps by default. A proposed delphi-3b35 exception can remain in decision 6, conditional on jhan choosing it. The host list attributed to jhan in Ref26 addresses the AMD host-selection part.
- F9 — S0 item 2. The “read-only inventory” includes `membw.sh`. Ref22’s script compiles a binary under /var/tmp and runs multithreaded socket bandwidth benchmarks. Move that command after passive host selection and the pre-test load check, or use an existing result for inventory. This matters on the named shared machines.
- F3 — §3.2 and A8/A9. The new address tool hard-codes four cell G binaries and requires both store and load samples. For E/F and cell L, specify the planned extension to map each exact binary’s instructions, handle register-only queries, and examine *all* per-worker offsets using forward distance modulo 4096. The current output prints only the four most frequent offsets. State how inadequate samples are reported. For A9, overlapping min/max ranges can pass even when the mean increase exceeds the stated 1% limit by an arbitrary amount. Use an explicit one-sided bound for an acceptance claim or make the profiles diagnostic evidence only.
- F5 — S6 T-code. Function alignment does not select a residue of 48 modulo 64. Specify a feasible way to place the same kernel at the two residues, or mark the test conditional on producing such binaries. Verify the final linked addresses, instruction bytes apart from relocation fields, and relevant stack/data placement before treating a difference as an effect of code location.
END ENTRY

## session=20261128T1816Z-6f26be round=3 role=worker status=READY digest=f20aa98d2a5001fe79ef7a7acc0f6e276d5534beb4d441226a3c7a545447f128 time=2026-11-28T18:40:40Z

### Summary

All six open findings are accepted (F3, F4, F5, F6, F8, and the new F9). The initial file is revised (987
lines). Step and check names did not change in this round, except that check A6 has a new content.

### Replies to the findings

**F4 (S1c and S3b). Accepted.**
- S1c now reads three results from the same counted passes, in a small table. "H1 confirmed" needs all three:
  file x to file y has "loss", file y to the moved file y has its whole interval above 0, and file x to the moved
  file y has "no loss of the nightly size".
- If the session does not show the loss (result 1), H1 is not tested. S1c runs once more on another day, and then
  H1 is "not decided".
- A loss at the selected position rejects this one candidate. The text says that the other positions stay
  exploring results. One more candidate runs. After two rejected candidates H1 is "not confirmed", not "rejected".
- S3b: the table has a new column for the opposite direction. The "same" cells now say only what the interval
  bounds: between these offsets the array changes the layer time by less than T. The row of cell L adds: "The test
  does not show where the position effect of section 2.7 comes from".
- Rule 5 of section 4.4 now says what happens when no setting can be selected: the scan runs once more, the mean
  of two runs is used, and if nothing can be selected the step reports "no stable setting". S1c, S3b and S5 step 1
  each say what follows for them.
- The case table of S6 uses "confirmed" and "not confirmed" for H1, and its first sentence lists the new triggers.

**F6 (a measured guard for every form of the PR, and the base at the default setting). Accepted.**
- New arms M-default and F-default: builds M and F at the default glibc setting, with which the service runs. Each
  cell now has up to three settings (default, fast, slow), so S5 has up to eight arms. If the default is the fast
  or the slow setting, one arm serves both.
- Check A6 is new: "The change costs nothing against its own base". Pairs M-default to F-default and M-fast to
  F-fast, "no loss of the nightly size" in cells G and L and "stable" in cell C. If it fails: no PR in any form
  for the kernel of that cell.
- Decision 2: every form of the PR needs check A6. Form 1 (wrapper for kv_mul 16 only) now needs three things for
  llama-3.1-8b: an equal kernel in the listings, an equal sampled position of that kernel in builds M and F, and
  check A6 for cell L. Equal listings alone no longer allow it.
- Check A5 (the old speed is back) now reads file x to F-default. Section 6 has a bullet "Two separate questions"
  that keeps the recovery (A3, A5) apart from the safety to merge (A6).
- The comparison of nightly file y with build F is now recorded only. It is no check.
- Check A7 (TTFT) now uses the pair M-default to F-default.
- The estimate of S5 is recomputed for eight arms: est. 6.1 hours at most.

**F8 (the build machine). Accepted.**
- sw-dev-01 is now the build machine in the executable steps: section 4.1 (table and bullet), section 4.2, S0
  item 6, the titles of S2 and S4, and the word list.
- S0 item 6 is a new "Build machine check": commit y is built on sw-dev-01 with the recipe and compared with our
  build Y (kernel listings, TLS size, a short run on machine T and on delphi-3b35). If it fails, the implementer
  stops and asks jhan.
- Builds on delphi-3b35 are an exception that needs jhan's choice. Decision 6 says so, and risk 10 names the case.
- delphi-3b35 keeps one role: the Intel test machine (S7, the AMX test cases, the identity check with AMX).
- One fact for the record: the backup of the Claude instruction file of 2026-11-12 has no build machine section
  either, so that file never held a second rule. An older note of mine says that builds in the container on
  sw-dev-01 ran inside a Nix shell. Whether such a binary starts on the Ubuntu test machines is not known. S0 item
  6 tests exactly this, and section 4.1 says that it is not known.

**F9 (membw.sh is not read-only). Accepted.**
- S0 item 2 is now a passive inventory that starts nothing (machine-profile.sh). It uses the stored throughput
  values of andoria-07 and andoria-11 from 2026-11-28.
- S0 item 3 is the active step: membw.sh runs on the chosen machine only, after a load check that finds no other
  user. The text says what the script does: it compiles a small program under /var/tmp/jhan and reads memory with
  up to 72 threads for 3 s per step, est. 1 minute in all. I read these values from membw.sh.
- The title of S0 no longer says "no run".

**F3 (the address tool, and the instruction check). Accepted.**
- The tool now examines every worker. It rounds the lowest address down to 64 bytes and prints all workers by
  their forward distance modulo 4096 from the offset of most workers. It reports workers with fewer than 20
  samples apart and does not count them.
  Result on the 7 stored runs: all 133 workers of every run are counted. The distances are 0, 64, 128, 192 or 256
  bytes. No worker lies before the offset. Example, run G__y__p81, s_pages: 0 (113), 64 (15), 128 (3), 192 (1),
  256 (1). dot_q: 0 (133). The output file is exec/results/amd-fix-20261128/array-address-check.txt.
  Section 2.4 now gives these facts in place of my earlier reading of the four most frequent values.
- Section 3.2 specifies the extension that builds E and F need, in six points: the exact binary (kernel start
  from its symbol table, instruction places from its own listing, the sha256 of the run record), cell L (four
  score stores, query loads "not applicable" when the listing shows registers), every worker by forward distance
  from the expected offset, too few samples (fewer than 90 % of the workers counted gives "not decided" and a
  longer sampling time), and the rule for "pass" and "fail". The docstring of the tool lists the same limits.
  The extension itself is not written yet. It is work of step S2.
- Check A8 says that "not decided" is no pass.
- Check A9 is now the listing check alone. The profile of executed instructions is a diagnosis and no acceptance
  check (section 3.2, S4 check 5). The rule with overlapping ranges and the 1 % limit is removed. The speed cost of
  the change is decided by the counted pairs of check A6.

**F5 (T-code). Accepted.**
- T-code is now conditional. The text says that a function alignment cannot give the value 48, names one way to
  try (alignment 64 in both builds, and 48 bytes of padding in front of the kernel entry in one), and lists four
  things to verify before any timing: the linked start addresses, equal instruction bytes apart from relocation
  fields, an equal TLS size, and equal sampled positions and array offsets.
- If such a pair cannot be made, the test does not run and H4 stays open in the report.
- I did not try the padding attribute. That it gives the wanted address is not shown.

### Checks of this version

- python3 -B exec/amd-fix-20261128/check-plan-numbers.py: 78 values found, "values that the plan does not hold:
  0", exit code 0. New in the script: the full worker distances of the address tool, the estimate of S5 for eight
  arms, and the estimate of a second candidate in S1.
- python3 -B exec/amd-fix-20261128/array-address-check.py (command in the README of that folder): output as quoted
  under F3.
- Format: no semicolon outside code, no line of a code block or diagram above 70 columns, references Ref1 to Ref27
  all defined and used.

### Not run or not checked

- No test of the plan has run. No test machine and no build machine was used. I did not log in to sw-dev-01.
- The extension of the address tool, the side-by-side mode of kernel-listing.py and the two code sketches are
  described and not written.
- The run-time estimates are computed from the run times of 2026-11-28 on delphi-3b35 and on the two AMD machines.
END ENTRY


## session=20261128T1816Z-6f26be round=3 role=reviewer status=COMMENTS digest=- time=2026-11-28T18:41:13Z

The revised H1 comparison, host selection, address-check specification and T-code conditions resolve F3, F4, F5, F8 and F9. The round 3 number check also passes. Two points concern how to apply the new acceptance rules.

- F6 — S3c, S5, A4/A8 and decision 2. The new A6 correctly tests the default-setting pair for both forms of the PR. The split path still conflicts with the unconditional acceptance table. If only Muse Glimmer receives a wrapper, llama has no configured constant for A8, and its existing stack-position sensitivity can legitimately fail A4. S3c also has no chosen llama offset if S3a selected none. State which placement and recovery checks apply only to a changed shape. For unchanged llama, schedule both M and F stack samples at matched settings as required by decision 2 (S5 step 4 currently samples only F). Keep the measured A6 guard, applicable correctness/TTFT checks, and llama’s separate recovery status.
- F10 — A4. The revised check claims stability across three distinct settings while comparing only two of the three pairs. For cell L, F-fast and F-default could be 0.4% above and 0.4% below F-slow, respectively. Both comparisons could pass the ±0.55% tolerance even though the missing pair differs by about 0.8%. Use all distinct pairs for the three-setting claim, or state the narrower claim the two comparisons test. All arm measurements already exist in S5.
END ENTRY

## session=20261128T1816Z-6f26be round=4 role=worker status=READY digest=8aa4cd44d28732af4a4f864bbc8b6540a74c0592dea74ff6100f2f4e85221d2b time=2026-11-28T18:42:25Z

### Summary

Both findings are accepted (F6 and the new F10). The initial file is revised (1009 lines). No step or check
was renamed.

### Replies to the findings

**F6 (which checks hold for a shape that the PR does not change). Accepted.**
- Section 6 has a new table "Which checks apply to which shape". It defines a changed shape (its kernel has the
  wrapper in build F) and says which cells belong to which shape.
- For cells of an unchanged shape, the table says: A1 to A5 do not apply, because the kernel keeps its position
  effect and the pairs of A4 can differ for a known reason. A6 applies at all three settings (build M to build F
  at the same setting). A7 and A10 to A12 apply. A8 is replaced by an equal sampled stack position of the kernel
  in builds M and F at the default and at the slow setting. A9 is replaced by an equal kernel in the listings.
- The same row says that the report gives the recovery status of that model apart: the result of S1c and the
  state of S6.
- S5 step 4 now schedules the samples for both cases: for a changed shape build F with the memory sampler and the
  stack pointer sampler, and for an unchanged shape builds M and F with the stack pointer sampler at matched
  settings.
- S3c now says that it runs in every cell whose shape has a chosen offset, and that it does not apply to a shape
  without one.
- S4 defines "changed shape", and its checks 1 and 4 are worded for it: the listing check for the kernel of every
  changed shape, an equal kernel for an unchanged shape, and the pilot comparison of F against E per cell of a
  changed shape.
- Decision 2, form 1, now points to that table and says that the recovery of llama-3.1-8b is then no claim of
  the PR.

**F10 (A4 compared two of three pairs). Accepted.**
- Check A4 now reads every pair of F-default, F-fast and F-slow, and every pair must be "stable". All arms are
  already in the passes of S5, so no run is added.

### One correction that no finding asked for

- The header of the document gave a wrong time for the revision after round 2 (19:00 UTC). It now gives the times
  of the three revisions as they were.

### Checks of this version

- python3 -B exec/amd-fix-20261128/check-plan-numbers.py: 78 values found, "values that the plan does not hold:
  0", exit code 0.
- Format: no semicolon outside code, no line of a code block or diagram above 70 columns, references Ref1 to Ref27
  all defined and used.

### Not run or not checked

- No test of the plan has run. No test machine and no build machine was used.
- The tool extensions and the code sketches of section 3.2 are described and not written.
END ENTRY


## session=20261128T1816Z-6f26be round=4 role=reviewer status=REVIEW_COMPLETE digest=8aa4cd44d28732af4a4f864bbc8b6540a74c0592dea74ff6100f2f4e85221d2b time=2026-11-28T18:42:37Z

No further comments.
END ENTRY

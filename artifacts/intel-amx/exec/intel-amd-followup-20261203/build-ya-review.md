# Review of the patch of the switch build (2026-12-04)

## Short version

Three reviewer agents read the patch `build-ya.patch` and the compiled first form of the switch build before the
timing runs. They reported 13 findings: 3 minor and 10 notes, none that changes a result of tron and none that
blocks the runs. The checking agents confirmed 10 of them and judged 3 as not real for this use. The review
changed the plan in four points: a second form of the build (YB), a control of the
patch against the unpatched build (part D), a comparison of the nightly-like placement with the base placement
(part E), and a corrected P offset for that placement.

## Words used here

- **tron**: the inference program under test. **rinzler**: its production server. **runtron**: its command-line tool.
- **AMX**: an instruction set of the Intel CPU. **AMX code**: the code path of tron that handles a full, fully
  visible KV page (64 key tokens) with AMX.
- **Build Y**: the probe build, commit `8ea3868a3f`. **Build YA**: build Y plus `build-ya.patch`, the first form
  of the switch build. **Build YB**: build Y plus `build-yb.patch`, the second form. The queues run YB.
- **Offset**: the start address of an array modulo 4,096 bytes. **Placement**: one offset for each of the five
  work arrays of the AMX code.
- **Q, T, S, P, O**: the five arrays (packed query, `s_transposed`, `s_pages`, the bf16 weights `P`, `amx_o`).
- **QK kernel**: `qk_rowmajor_128x4`, the first AMX kernel. **PV kernel**: `weights_times_v_128x4`, the second.
- **Checking agent**: one more agent for each finding, with the order to refute it.

## How the review ran

- Tool: one workflow with 3 reviewer agents and 13 checking agents (run `wf_da81bad8-769`), started 17:48:50 UTC.
- Each reviewer had one question: is the C++ correct, does the build give the same results as build Y, is the
  measurement valid.
- The reviewers read the patch, the three patched source files of the tree `swd-ya`, and the compiled objects
  and programs of build Y and build YA. They ran no program on a test machine.
- The first reviewer ended at 18:16 UTC, the other two at 18:32 UTC. The last checking agent ended at 18:57 UTC,
  11 minutes after the start of the queue aq. Its verdict and the two other late ones (findings 6, 7 and 10) ask
  for no change of the build and of no rule.
- A copy of every agent's full answer is in `build-ya-review-journal.jsonl` beside this file.

## Findings, verdicts of the checking agents, and what was done

| # | Reviewer | Severity | Finding | Checking agent | What was done |
|---|---|---|---|---|---|
| 1 | C++ | minor | Build YA gives each packed query a slot of 8,192 bytes of its own. A batch of N tokens then touches 2N memory pages at every Q offset but 0. Build Y stores the packs side by side (N or N + 1 pages). So a Q switch changed two things | Real. Size est. at most 0.07 % of the kernel time, not measured | Second form of the build, YB: the layout of build Y. Compiled code checked: slot index times 4,096 |
| 2 | C++ | note | The first bytes of the O buffer also hold a 24-byte lookup result that every page visit writes and reads before the first kernel. With O at offset 0 the first cache line of `amx_o` is that line | Real. Build Y has the same sharing. No result changes | Read-out rule in the design note. O at 0 occurs in placement 7 and in the nightly-like placement. Checked again on the object of build YB: same stack slots |
| 3 | C++ | note | Build YA at its default offsets (2,048 for all) does not place the arrays where build Y has them: S 0, O 0, T 3,968, P 2,944 (est.) | Real, with a correction: P is 1,472 (est.) in rinzler, and 2,944 holds for runtron | Part D with P 1,472. No run uses the default: every run sets all five switches |
| 4 | Measurement | minor | The trial pair of build Y against build YA cannot show the cost of the patch: placement, code and thread-local size differ at once | Real | Part D: build YB at the offsets of build Y against build Y, 6 pairs per cell, same environment text on both sides |
| 5 | Measurement | note | A page visit also uses memory that no switch moves: `v_star`, the K and V planes, `m_star` and `s_star`, three stack arrays of 64 bytes at offset 0 | Real, as a limit of the scan | Limit written in the design note and in the report |
| 6 | Measurement | note | Hypothesis: in build Y the allocator gives the packed queries of each worker a random offset, so build Y has no single Q value | Real, and now measured in a nightly build. Register samples of an earlier run (`H__y__p39107`, nightly build y as rinzler, 4 users, AMX on): 30 worker threads had Q at 25 different offsets, all multiples of 64 bytes. I repeated this read-out with the agent's script and got the same counts. Builds YA and YB: the switch value in all 53 threads of 10 runs. Not measured: build Y itself, 16 users | Read on delphi-3b35 at 18:39 UTC: rinzler loads jemalloc 5.2.1 with `config.cache_oblivious: true`. Design note corrected at 19:01 UTC: the hypothesis is a measurement for the nightly build y, and no placement of the scan equals a nightly build for Q |
| 7 | Measurement | note | The patch adds about 60 instructions to a page visit of about 3,700 (est.), the same for every offset. Hypothesis: a slot of the QK kernel shares its low 12 address bits with one row of T | Real. The agent's own count: 32 more instructions in the QK kernel, 14 in the PV kernel, 13 in the calling function, 59 for each page visit of 3,472 to 4,144 instructions (1.4 to 1.7 %). No added instruction depends on an offset value. The shared address bits stay a hypothesis with a bound of about 5 cycles for each kernel call. The agent found a second slot of the same kind: the calling function saves the S pointer on its stack | No change. Part D measures the whole cost. The scan varies the T and the S offset, so a placement that differs by 1.17 % would show the effect |
| 8 | Measurement | note | An offset also moves the 4,096-byte boundary inside its array. One run cannot separate the two effects | Real, with a correction: a common shift of all five offsets does not isolate the boundary | Limit written in the design note: S has a boundary inside in all 41 placements, Q, T and O stand at 0 once each |
| 9 | Measurement | note | The first-use lines count template instances, not threads | Not real for this use: one process loads one model, 0 repeated lines in 9 logs | The read-out now counts a thread once for each array and offset anyway |
| 10 | Same results | minor | The default offset 2,048 is not where build Y has three of the five arrays | Real as a gap of the run plan, not as a defect of the patch. No run uses the default: every run sets all five switches. Offsets of build Y confirmed from its compiled code and by a test program with 5,120 calls: S 0, O 0, T 3,968. P 1,472 (est.) for rinzler | As finding 3: parts D and E |
| 11 | Same results | note | Build Y and build YA are no matched pair for timing: the thread-local segment grew by 20,656 bytes (rinzler), the kernels have more instructions and unaligned move forms | Real. Counts corrected: 29 more instructions in the QK kernel and 14 in the PV kernel for each page visit | Placements are compared inside build YB. Part D compares the builds |
| 12 | Same results | note | First-use lines can repeat per thread, and they are printed while the tile configuration is loaded | Not real for this use: 0 repeated lines, and 7 runs on the AMX machine ended without a fault | None |
| 13 | Same results | note | Limit of the review: no run with real AMX instructions on the review machine | Not an open risk: the same-tokens check ran on the AMX machine | None. The report says that tokens were compared, not logits (per-word scores) |

## What the reviewers checked and found correct

The lists of the three reviewers hold 54 checked points (21, 19 and 14). The main ones:

- The patch file equals the difference of the trees `swd-y` and `swd-ya`. No other file differs.
- Every array stays inside its buffer for every allowed offset (0 to 4,032 in steps of 64). The largest ends: Q
  8,128 of 8,192 bytes (build YA), T 8,128 of 8,192, O 12,224 of 12,288, P 10,112 of 12,288.
- Each switch feeds exactly one pointer. No stack frame and no thread-local layout depends on a switch value. The
  frame of the Muse Glimmer function has 188,416 bytes in build Y and in build YA.
- No branch and no instruction count depends on an offset value. The new branches are the three first-use tests.
- The ordered sequence of vector and tile instructions is equal in both builds for the 16-head kernels, when an
  aligned move counts as its unaligned form.
- One reviewer ran the kernel source of both trees on a software model of the tile instructions: 136 settings,
  equal output bytes, reported addresses equal to the set offsets.
- New slots of the packed queries are zero-filled, so the zero padding for 4-head models holds for every Q offset.

## Limits of the review

- The reviewers read build YA. Build YB differs from it in the layout of the packed queries only. I checked that
  part of build YB myself: the compiled address formula, the stack slots, the same-tokens check and 4 trial runs.
- No reviewer ran a program on an AMX machine. The run-time proof is the same-tokens check on delphi-3b35.
- Equal tokens are shown, not equal logits.
- The QK kernel count differs between two checking agents (29 and 32 more instructions). I did not count it
  myself. Both agree that the added instructions are the same for every offset value.

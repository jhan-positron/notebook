# pr5666-general-20261130: reply to the request for a general placement solution on tron PR 5666

## Short version

jhan commented on tron draft PR 5666 on 2026-11-30 23:10 UTC that the fix is specific to one stack variable, and
asked in the chat to post a response (tron is the inference program under test). The response is posted as
conversation comment 7296135311 (2026-12-01 00:16 UTC). It changes no code: it gives a general design (one rule
and five steps), shows the steps on existing variables with stored measurements, names what is missing, and
proposes four work items.

## Words used here

- **PR 5666**: https://github.com/positron-ai/tron/pull/5666, a draft. It gives the two work arrays of the Muse
  Glimmer attention kernel a constant offset inside a memory page.
- **The comment**: https://github.com/positron-ai/tron/pull/5666#issuecomment-7294790709
- **The reply**: https://github.com/positron-ai/tron/pull/5666#issuecomment-7296135311
- **Fix work**: the tests of 2026-11-28 to 2026-11-30, recorded in `exec/amd-fix-20261128/README.md`.

## What the reply says

- The PR is a specific fix for one kernel. It was not written as the infra.
- General design: the rule "the speed of a kernel must not depend on where its stack data lies", and the steps
  detect (scan of 16 stack positions), locate (move one variable), place (wrapper and table row), guard (unit test),
  re-check (repeat the offset scan after a change of the kernel, the compiler or the CPU model).
- Each step is shown on existing builds and variables with the stored results of the fix work.
- Two missing parts: no rule gives the offset, and the wrapper has a cost in the llama-3.1-8b kernel on the Intel
  CPU.
- Work items: A the cause, B the regular scan, C a placing form that passes for llama-3.1-8b on both CPU models,
  D the move into shared code.
- Recommendation: continue the PR and start A and B in parallel. The reply says that this differs from the
  preference of the comment. The decision is jhan's.

## Checks before posting

| Check | Result |
|---|---|
| Numbers recomputed from the result files (`scans.py`, `pairs.py`) | All numbers of the reply come from these outputs or from the PR description. |
| Independent fact check by a subagent (52 claims) | 49 correct. 3 corrected: a spread of 1.0 us (the record prints 1.1 us), the reference to the test record (a local file in no repository), the definition of "kernel" (`apply_page_range` with `apply_page_tok` inlined). |
| Independent read as the commenter by a subagent | Worked in: the step "re-check" (a variable at a constant slow offset passes the position scan), the limits of the scan (256-byte steps, single runs, T from one incident), the note that the PR also wraps `dot_q`, the llama-3.1-8b row of the first PR commit as the second demonstration, the stated difference between the recommendation and the comment, plain-English fixes, shorter visible text. |
| Render through the GitHub markdown endpoint, screenshot with folded sections closed and open | 3 tables, 3 folded sections, 2 code blocks render as intended. |
| PR state right before posting | 3 conversation comments, 2 reviews, head `31d665ab90`, the comment last edited 2026-11-30 23:31:12 UTC. |
| Read-back after posting | The stored text equals the text sent. |

## Two observations on the PR that the work found (reported to jhan, not changed)

- The PR description defines the kernel as "the compiled function `apply_page_tok`". The compiled function is
  `apply_page_range`, with `apply_page_tok` inlined into it.
- The PR wraps `dot_q` although the controlled test shows no effect of its place (+0.15 us, interval -0.91 to
  +1.20 us). The tested build had both arrays wrapped. A plain `dot_q` would be a new build that needs the listing
  check and a measurement.

## Files

| File | Purpose |
|---|---|
| `reply.md` | The text as posted |
| `post_reply.py` | Checks of the PR state, render, post and read-back. Done. Do not run `--post` again |
| `posted-reply.json` | The id, the link and the time of the posted comment |
| `render.html` | The reply as the GitHub markdown endpoint renders it |
| `scans.py`, `pairs.py` | The read-outs of the stored scans and paired comparisons that the reply cites |
| `stack_pages.py`, `stack_pages_sweep.py`, `stack-pages-20261201.txt` | Added 2026-12-01 01:17 UTC: the page size behind the thread stacks in the stored runs of the fix work (see the section below) |
| `stack_pages_samples.py` | Added 2026-12-01 01:35 UTC: every run with stack pointer samples, mapped to the memory mappings of its engines |
| `ownership-proof/` | Added 2026-12-01 01:35 UTC: proof that a root process (child subreaper) owns every process of a queue, for the handoff of the general placement work (see the last section) |

## The page size behind the thread stacks (added 2026-12-01 01:17 UTC)

Why: jhan asked on the PR on 2026-12-01 00:27 UTC whether huge pages of 2 MB or 1 GB change the result (comment
7296352853). The handoff `muse-glimmer/status/PR5666-general-placement-handoff.md` said at first that no run had
recorded the page size behind the thread stacks. Its reviewer showed that the records hold it (finding R9 of its
review record). No answer is posted on the PR. An answer needs jhan's word.

What the stored records show (`stack-pages-20261201.txt`):

- `l2-run.sh` stores the mapping lists of every engine (`.maps`, `.numa_maps`, and `.smaps` for mappings with
  1 MB or more in memory).
- Run `G__S__p7202` on andoria-11 (build S, Muse Glimmer): 22,460 stack pointer samples lie inside the attention
  kernel (11,308 and 11,152 in the two engines). All of them lie in mappings of 8,192 kB without a file, the
  default size of a thread stack. The kernel reports a page size of 4 kB for these mappings.
- Every engine record of andoria-11 (2,886 records of 921 runs): 196,316 such mappings. 193,879 report 4 kB. The
  other 2,437 hold no page in memory, and the kernel then prints no page size.
- No transparent huge page (2 MB) lies behind them: 3,282 mappings hold 1 MB or more and show 0 kB of such pages,
  and the others hold less than 1 MB.
- andoria-07 (84 records of 42 runs): 8,151 of 8,215 mappings report 4 kB, 64 hold no page, 192 hold 1 MB or more
  with 0 kB of transparent huge pages.

What they do not show: a run with the thread stacks on huge pages. That controlled comparison is open.

Added 2026-12-01 01:35 UTC, after round 2 of the review of the handoff (finding R9): the sweep above selects mappings by size and
rights, so it does not prove that each one is a worker stack. The direct evidence is `stack_pages_samples.py`: a
stack pointer sample of a worker thread points into the stack of that thread. 13 runs of andoria-11 have such
samples (44 sample files; arms F and S in cell G, arms F, M, S, t, x and y in cell L). All 776,472 samples lie in
mappings of 8,192 kB without a file, with a kernel page size of 4 kB, and none of these mappings holds 1 MB or
more in memory. For the other runs the sweep is corroborating only.

## The proof of the root process (`ownership-proof/`, added 2026-12-01 01:35 UTC)

Why: round 2 of the review of the handoff (finding R1) asked for a shutdown that ends only the processes of one
queue, that also finds a process that left the session of the queue, and that leaves other processes of the same
account alone. The run scripts for andoria-b1a3 (`exec/amd-mech-20261130/b1a3/`, by another session) find their
processes by the session of the queue and by the program file. A process that left the session and runs another
file is not found that way.

- `window_exec.py`: a root process that asks the kernel for every orphan below it
  (`prctl(PR_SET_CHILD_SUBREAPER)`), runs a command and ends when no child is left.
- `owned.py`: the descendants of a root. The root is accepted only by its process number and its start time.
- `proof.sh`, output `proof-20261201.txt`: 10 of 10 checks pass on the agent machine (kernel 6.8). A child in a
  session of its own, a child that ignores TERM and a child with an empty environment are found and ended. A
  bystander of the same account stays alive. Not tried on andoria-b1a3 (kernel 5.15).
- A trap that the first version of the test fell into: a search for leftover processes by a text of the command
  line also matches the shell that runs the test. The test now tests the recorded process numbers one by one.


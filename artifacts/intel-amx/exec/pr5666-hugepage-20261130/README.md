# pr5666-hugepage-20261130: does the 4096-byte page size of tron PR 5666 hold when huge pages are used

## Short version

jhan asked on tron draft PR 5666 whether the PR is affected when huge pages (2 MiB or 1 GiB) are used, because
the PR uses 4096 bytes as the memory page size (tron is the inference program under test). The stored AMD runs
answer most of it: the key vectors already lay on 1 GiB pages, and the two work arrays lay on thread stacks with
4096-byte pages. The placement is arithmetic on the address, so it does not depend on the page size. Not measured:
the speed with the work arrays themselves on a huge page.

## Words used here

- **PR 5666**: https://github.com/positron-ai/tron/pull/5666, a draft. It gives the two work arrays of the Muse
  Glimmer attention kernel a constant offset inside a 4096-byte memory page.
- **The comment**: https://github.com/positron-ai/tron/pull/5666#issuecomment-7296352853 (2026-12-01 00:27 UTC).
- **The reply**: https://github.com/positron-ai/tron/pull/5666#issuecomment-7297375527 (posted 2026-12-01 01:19 UTC
  on jhan's request in the chat: "Please respond" with the link of the comment). It changes no code.
- **rinzler**: the production server of tron. One rinzler process is one engine. **runtron**: the command-line
  tool of tron.
- **Attention kernel**: the compiled function `apply_page_range` of one model shape.
- **K row**: the stored key vector of one token. **`s_pages`**: the score array of the kernel, on the stack.
  **`dot_q`**: the copy of the query vectors, on the stack.
- **Offset**: the start address of an array modulo 4096 bytes.
- **Huge page**: a memory page of 2 MiB or 1 GiB. The base page of x86-64 has 4096 bytes.
- **hugetlbfs**: the Linux file system whose files consist of huge pages.
- **THP (transparent huge pages)**: 2 MiB pages that the Linux kernel adds by itself. In the mode `madvise` it
  does so where a program requests it, and in the mode `always` with no request.
- **Mapping**: one line of `/proc/<pid>/maps`: an address range of a process with one kind of memory behind it.
- **Rss**: the field of `/proc/<pid>/smaps` that counts the memory of a mapping that is in RAM. It does not
  count hugetlbfs pages.
- **IBS samples**: records of single executed operations from the profiler `perf` on AMD CPUs. A record holds the
  instruction address and the data address.
- **L1 TLB**: the first cache of address translations of the CPU.
- **Base build (build M), build S**: the builds of the fix work from the base commit `d78690dbf6` and from commit
  `986cdca562` of the PR.
- **Fix work**: the tests of 2026-11-28 to 2026-11-30, recorded in `exec/amd-fix-20261128/README.md`.

## What was done

1. Read the PR diff. The 4096 appears in `page_placed` (alignment, unused bytes in front of the value) and in the
   unit test (`address % 4096`). Both are arithmetic on the address.
2. Read the tron source at the PR head `31d665ab90`:
   - `src/system/huge.cpp`: `hugepage_size` is 1 GiB. tron maps hugetlbfs files for its DMA heap (the memory
     for data that the FPGA cards read and write).
   - `src/pos/driver.cpp`: `pos_startup_host` calls `pos_heap_setup`, and a failed setup fails the start. So
     rinzler and runtron map the 1 GiB pages at every start. The fake library of the unit tests does not.
   - `h/tron/models/kv_cache.hpp`: the KV books take their storage from the DMA heap (`unique_dma`).
   - `h/tron/threading.hpp`: `thread_pool` starts its workers as plain threads, with no stack setting.
   - `src` and `h` hold no `madvise` call. So tron requests no transparent huge pages.
3. Mapped the sampled data addresses of 8 stored runs to the memory maps of the engines
   (`access-page-size.py`). The runs are of the fix work, under the load of the nightly test, Muse Glimmer 30B with
   8 users.
4. Read the THP mode from the machine records, and the system page size on delphi-3b35.
5. Two independent checks of the draft by subagents, see "Checks before posting".

## Results

### Where the sampled accesses of the dotter loop lay (measured)

All 8 runs together. Output: `results/pr5666-hugepage-20261130/access-page-size.txt` and `.json`.

| Access | Samples with a data address | Mapping | Page size |
|---|---|---|---|
| K-row reads | 402,124 | hugetlbfs file `/dev/hugepages/slice-<n>-of-8` | 1 GiB (1,048,576 kB) |
| `dot_q` reads | 789,311 | thread stack: private memory of 8,192 KiB with a 4 KiB guard below it | 4 kB |
| score stores (`s_pages`) | 174,389 | thread stack, as above | 4 kB |

- 179 of 1,366,003 samples carry no data address (61, 104 and 14). No sample lies in another kind of mapping.
- Per run, the stack accesses lie in 133 mappings (one per worker thread that ran the kernel).
- Runs: andoria-11 `G__M__p6900` and `G__M__p6901` (base build, arrays at offset 512 and at offset 3,968),
  andoria-07 the same two, and andoria-11 `G__S__p7201`, `p7203`, `p7205`, `p7206` (build S, three stack
  positions).
- The script checks for each run that the hash of the local rinzler file equals the hash in the run record.
- The samplers ran 8 s or 16 s inside a load of 49 to 72 s (fact check, from the run records).

### No transparent huge page in the stacks (measured)

- The stored `smaps` summary lists every mapping with an Rss of 1 MiB or more, with its `AnonHugePages` value.
  The 8 runs list 440 such mappings (48 to 60 per run, both engines). All have 0 kB.
- No stack mapping of the samples is in that list. So each has an Rss below 1 MiB. A transparent huge page that
  is mapped as one 2 MiB page adds 2,048 kB to Rss, so none of them holds one.
- `numa_maps` of the 8 runs: 6,815 mappings with page size 4 kB and 64 with 1,048,576 kB (4 hugetlbfs files per
  engine). No mapping has 2,048 kB. The stack mappings show 4 kB and no mark `huge`, so they are no hugetlbfs
  memory (which Rss does not count). Mappings with no page in RAM show no size.
- The machine-wide counter `thp_fault_alloc` did not move during any of the 8 loads (andoria-11: 11,287,274
  before and after, andoria-07: 0 before and after).
- Limits: the summary holds `AnonHugePages` only, and it was read once, after the load and before the stop.
- The samples themselves carry no page size: `perf record --data-page-size` failed on both machines ("isn't
  supported by this kernel"), and the run script fell back to the form without it.

### The THP mode of the machines (records)

| Machine | Kernel | THP mode | Source |
|---|---|---|---|
| andoria-11 | 6.8.0-138 | `madvise` | `results/amd-regress-20261127/profile-andoria-11-20261128T0648Z.txt` line 36 |
| andoria-07 | 6.8.0-124 | `madvise` | `results/amd-regress-20261127/profile-andoria-07-20261128T0615Z.txt` line 35 |
| delphi-3b35 | 6.8.0-138 | `madvise` | `results/pr5666-hugepage-20261130/delphi-3b35-page-size-20261201.txt` (read 2026-12-01 01:17 UTC) |
| andoria-b1a3 | 5.15.0-185 | `madvise` | `results/amd-mech-20261130/andoria-b1a3-perf-check-20261201.txt` line 13 (read on the machine 2026-12-01 00:50 UTC by `exec/amd-mech-20261130/b1a3-perf-check.sh`, a script of another session) |

- All four machines have 1 GiB huge pages (`Hugepagesize: 1048576 kB`, or `default_hugepagesz=1G` on the kernel
  command line).
- This session did not log in to an andoria machine. jhan did not name one for this task.
- The nightly packages of tron (`ai-runs/amd-regress-20261127-debs/unpacked`) and the tron source set no THP
  mode.

### The system page size with huge pages in use (read)

delphi-3b35 on 2026-12-01 01:17 UTC: `getconf PAGESIZE` prints 4096 while 48 of 512 huge pages of 1 GiB are in
use (`HugePages_Free: 464`, `HugePages_Rsvd: 0`). File: `results/pr5666-hugepage-20261130/delphi-3b35-page-size-20261201.txt`.
No performance test ran; the load average of the machine was 61.0.

### The address translation of the sampled accesses (measured)

Share of the sampled accesses that found their address translation in the L1 TLB, all 8 runs.

| Access | In the L1 TLB | Of | Elsewhere |
|---|---|---|---|
| K-row reads (1 GiB pages) | 402,030 | 402,124 | 94 |
| `dot_q` reads and score stores (4 kB pages) | 963,689 | 963,700 | 11 |

- Per run, the lowest share of K-row reads is 99.9599 % (andoria-07, offset 512), and the lowest share of the
  two work arrays is 99.9895 %.
- So a huge page under the stacks has almost no translation miss to remove. This does not exclude another
  effect of a huge page, for example on a hardware prefetcher. Insufficient data for that on this CPU: the
  vendor guide (AMD publication 56665 or 57647) was not read.

## What is not measured

- The speed with the work arrays on a huge page. No run had it. Hypothesis: the effect depends on the low 12
  bits of the addresses and not on the page table, so a huge page under the stack changes nothing. The
  measurement that confirms or rejects it: the loop time at each offset on the AMD CPU with the work arrays on
  2 MiB pages. The stand-alone test program of the root-cause plan (`muse-glimmer/status/PR5666-root-cause.md`,
  step 3) varies the page size of the K data already. It has no setting for the page size under the work
  arrays.

## A defect of a shared tool that the fact check found

- The line pattern `LINE` of `exec/amd-fix-20261128/perf-mem-summary.py` needs a value in the BLK field of a
  sample line. `perf script` prints no value there for the cache level "Remote core, same node Any cache hit".
  So every tool that uses the pattern drops these samples without a message.
- Effect here: the first version of `access-page-size.py` lost 497 K-row samples (39 to 96 per run). The script
  now has its own pattern, counts the lines that do not parse, and stops when one of the wanted instructions
  does not parse.
- Effect on step D1 of `exec/amd-mech-20261130` (the tool `mem-leads.py`): the dropped samples are all misses of
  the L1 cache. With all lines, the share of K-row reads that miss L1 is 8.22 % and 9.04 % at offset 512
  (stored: 8.11 % and 8.90 %), and 4.51 % and 4.38 % at offset 3,968 (stored: 4.41 % and 4.27 %). The earlier
  PR comment 7287267187 holds the stored values (8.1 %, 8.9 %, 4.4 %, 4.3 %). The reading does not change.
- Not changed by this session: `perf-mem-summary.py`, `mem-leads.py`, the D1 files and the posted comment.
  Reported to jhan.

## Checks before posting

| Check | Result |
|---|---|
| Independent fact check by a subagent (26 claims of the draft, own recount of all 8 runs from the sample files) | Conclusion confirmed. 2 wrong: the sample totals (the dropped lines above), and the sentence that the mode of andoria-b1a3 is not in the records. 5 imprecise. All worked in. |
| Independent read as the commenter by a subagent | Worked in: the first paragraph answers the constant 4096 first, the code section comes first, the read of the system page size, the mode of all four machines, the sentence on the test program removed (the plan has no such setting), the word list cut from 10 to 6 entries, plain names in place of build labels, units. |
| Rerun of `access-page-size.py` after the fix | Equal to the recount of the fact check: 402,124 K-row samples, 179 of 1,366,003 without a data address. |
| Render through the GitHub markdown endpoint | 1 table, 2 folded sections and 4 headings render as intended (`render.html`). |
| PR state right before posting | 5 conversation comments, 2 reviews, head `31d665ab90`, the comment not edited since 2026-12-01 00:27:18 UTC. |
| Read-back after posting | The stored text equals the text sent (`posted-reply.json`). |

## Files

| File | Purpose |
|---|---|
| `access-page-size.py` | Maps the sampled accesses of the three instruction kinds to mappings and page sizes |
| `reply.md` | The text as posted |
| `post_reply.py` | Checks of the PR state, render, post and read-back. Done. It refuses a second `--post` |
| `posted-reply.json` | The id, the link and the time of the posted comment |
| `render.html` | The reply as the GitHub markdown endpoint renders it |

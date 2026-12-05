# Topic C: the condition of the loss, as the records hold it

**Short version.** The records tie the loss to one item: the offset, inside a 4 KiB memory page, of the 4,096-byte stack array that the softmax step writes. They do not support a cause in the TLB (the CPU's cache of address translations): the data TLB counter and the address samples show no difference between the two offsets, and a move of the array by whole 4 KiB pages keeps the loss. The one stand-alone test program (`attn-kloop`) did not show the loss, and the program that the handoff proposes next is not written.

Prompts served: questions 3 and 4 serve "run perf and target the code reading the K row ... I lean to TLB miss". Questions 5 and 6 serve "A hello-world experiment".

**Words used here**
- tron: the inference program under test. rinzler: its server. Engine: one rinzler process.
- K row: the stored key of one token, 256 bytes (4 cache lines). A KV block holds 64 K rows (16 KiB), then 16 KiB of V data.
- `s_pages`: score array on the worker stack, 16 rows of 256 bytes. `dot_q`: query copies. `e_pages`, `w_scores`: arrays of probe builds that take one role of `s_pages`.
- Offset: address modulo 4,096. Slow 512, fast 2,304 (Muse Glimmer).
- Block: 16 key tokens (one 4 KiB page of K rows). Slow block: 3,072 ticks or more (2,400 ticks = 1 us).
- "differs", "same", "open": verdicts of the record's rule on 4 or 8 run pairs. Exploring: single runs, a lead only.
- b1a3: andoria-b1a3 (AMD EPYC 9654). Cell G: Muse Glimmer, 2 engines, 8 users, prompt 1024. Row: a state row of a record, named by its UTC time.

## 1. Established facts

All on b1a3 in cell G unless named. Letters name tron builds. Sizes are slow offset minus fast offset.

| # | Fact | Size | Build; source |
|---|---|---|---|
| 1 | Loss of tron as it is | +5.40 us per layer (2.4 %), "differs" | E; R1 13:01 |
| 2 | The place of `s_pages` counts, that of `dot_q` does not | +4.60 us (+3.55 to +5.65); `dot_q` +0.15 us (-0.91 to +1.20) | andoria-11, E; R1 lines 42-47 |
| 3 | `TRON_PROBE_EXP_SEPARATE=1`: the array that the softmax step writes (`e_pages`) carries the loss alone | `e_pages` 512 against 1,280, with `s_pages` at 2,304: +5.27 us "differs", blocks +132 to +143 ticks. `s_pages` 512 against 2,304, with `e_pages` at 1,280: +0.66 us "open", blocks +0.4 to +8.8 ticks | D; R1 22:15, 22:53 |
| 4 | An array that only the loop writes: no loss | -1.33 us "same" | Q; R1 14:40 |
| 5 | Scan of one array, 1 run per offset | 0-640: 224.73-227.00 us; 768-3,840: 220.98-224.32 us. andoria-11: 222.87-225.47 against 220.18-221.40 us | T; R1 16:53. E; R7 `s3a-G-both.json` |
| 6 | Scan ES of `e_pages`, 32 offsets, step 128: share of slow blocks | high 10.4-13.5 % (0-640); low 8.1-9.9 % (768-2,048), 8.6-9.0 % (3,456-3,712); middle 9.7-10.7 % (2,176-3,328, 3,840-3,968) | D; R1 23:28 |
| 7 | The range is fixed against the 4 KiB page boundary, not against `s_pages` or `dot_q` | 13.07 against 9.01 %; 13.44 against 8.57 % | Y; R1 12-02 01:49 |
| 8 | Extra reads before or after the array move nothing | 36 against 20 lines read after, same offset: +0.31 us "same" | C; R1 12-02 00:10 |
| 9 | "So the rows add up" | rows 0-7 at 512: +2.00 points; rows 8-15: +3.86; all: +5.31. Row 0 or row 15 alone: nothing | O, Y; R1 12-02 00:27, 01:39 |
| 10 | "the order in time of the rows has no role" | rotated order 13.77 against 13.34 % | Y; R1 12-02 01:39 |
| 11 | Fetching the array's lines before the softmax step halves the difference | +1.96 against +4.24 points | same row |
| 12 | Block timers | +2.0 to +2.1 points of slow blocks in each of the 4 blocks of a page. 13 against 9 of 100 blocks; tron as it is: 10 against 8 | N; R1 21:44; R2 line 227 |
| 13 | The loss is waiting for the last worker | join wait +30.5 %, own time +0.45 %; about 2 % of the visits are about 5,000 ticks longer | E, J; R1 19:08, 20:19 |
| 14 | Place in a call (first / second / third / later visit) | -202 / +364 / -29 / +483 ticks. Softmax step of visit 1: 590-1,030 ticks shorter. Loop of visit 2: 540-990 longer | H; R1 20:06; R2 line 228 |
| 15 | Decode only | prompt-like forwards: -0.27 %, with 10 times as many K tokens | E; R1 19:08 |
| 16 | Users (one engine, prompt 2048) | 1: -0.11 us; 2: +0.79; 4: +4.10; 8: +11.80; 16: +6.14 us | Y; R4 12-03 01:34 |
| 17 | Workers (one engine, 4 users) | 70 workers: +3.67 us "open". 55 workers with 16 huge pages: +8.96 us "differs" | E; R4 21:12, 22:35 |
| 18 | llama-3.1-8b (32 users, prompt 4096; offsets 1,280 against 3,072) | +54.61 us (5.8 %) "differs"; no loss with two arrays; mean visit 3 % faster, join wait 3.3 times as long. andoria-11 scan: slow at 0-128, 1,280-1,536, 2,304-2,560 | P, K, X; R1 19:15, 20:44, 12-02 01:05; R7 `s3a-L-s.json` |
| 19 | K rows in the middle of a 4 KiB page are late | rows 2-14: 6.43 against 2.34 % miss the first-level cache | andoria-11, M; R6 |
| 20 | A prefetch request 8 tokens ahead removes most | the loss falls from +3.92 us to +0.53 us ("same"); in test 10 from +5.23 us to +1.52 us | P, Y; R1 13:32; R4 12-03 01:51 |
| 21 | Intel CPU, AMX off: no block difference | +0.77 ticks per block (-5.70 to +7.24) | delphi-3b35, Y; R4 12-03 00:44 |

## 2. Hypotheses

| Name | Statement | Test | Outcome in the record's words; source |
|---|---|---|---|
| H1 / HA | K rows are fetched late | D1, request P1 | "supported as a lead"; R1 line 107 |
| H1a, H1b, H1c | "The place of the score writes of the loop decides" | builds Q, D | "refuted" as worded; R2 line 238 |
| H2 / HC | false dependence on address bits 11:0 | desk model | "Not supported"; R13 line 94 |
| H3 / HB | K line and score line share a cache set | D1 | "not supported"; R1 line 108 |
| **H4 / HD** | "More misses of the address translation table" (TLB) | D1 | "not supported"; R1 line 110, R3 line 219 |
| H5 / HE | the score writes miss the cache or stall | D1 | "not supported as the main effect"; R1 line 111 |
| H7 | "The first V data waits for the score writes of the first head" | build V | "refuted"; R2 line 239 |
| W1-W3 | "The pending pass, the FPGA cards or the new K and V rows are late" | build Z | "not supported"; R2 line 240 |
| X1; X2, X3 | a late worker; "The shared section counter is slow" | build J | X1 holds (R1 20:19); X2, X3 "refuted" (R2 line 242) |
| Y1, Y2 | "One address class, one user or the newest pages carry it" | build K | "not supported"; R2 line 243 |
| Z1; Z2 | single K pages come by demand; "The first writes to new score lines start it" | build N | Z1 holds (R1 21:44); Z2 "not supported" (R2 line 244) |
| S1 | "The start or the end of the access stream of the softmax step decides" | build C | "refuted"; R2 line 245 |
| no name | "A memory page boundary inside the array is needed" | build O | "refuted"; R2 line 246 |
| M (R1) | "Only the rows of the first and the last head count" | build Y | "refuted"; R2 line 247 |
| M (R4) | a late row costs much only when it comes from memory | test 9 | "does not name the difference between the two systems"; R4 12-03 00:44 |
| L | slow blocks are blocks with late K rows | test 10 | "L in full" fails; "L for the extra blocks only" holds; R4 12-03 01:51 |
| hand-over | the K rows of the next visit lie behind the V data of the visit before | none | "not tested"; R1 12-02 00:10 |

## 3. Counters and samples

**C1, the only counter run on rinzler.** b1a3, build E, cell G, both arrays at 512 against 2,304. `perf stat` counted 4 raw events per run on the worker threads, in user mode, for 16 s (hook `PERFSTAT=29:16`), in 48 runs. Unit: events per million bf16 multiply-add operations (the work on 977 cache lines of K rows), 4 values per side. "Separated": every slow value lies above, or below, every fast value. Sources: R5, R9, R1 18:19.

- Separated, ratio slow / fast (stall events carry the prefix `de_dis_dispatch_token_stalls1.`, `retire_token_stall` the prefix `de_dis_dispatch_token_stalls2.`): `l2_pf_hit_l2.l1_stride` 1.451; `ls_dmnd_fills_from_sys.local_ccx` 1.371 (lines from the third-level cache or a neighbour core); `fp_sch_rsrc_stall` 1.229; `instructions` 1.200; `ls_dispatch.store_dispatch` 1.177; `l2_pf_miss_l2_l3.l1_stride` 1.129; `l2_pf_miss_l2_hit_l3.l1_region` 1.115; `ls_hw_pf_dc_fills.local_ccx` 1.054; `cycles` 1.043; `ls_mab_alloc.load_store_allocations` 1.041; `l2_request_g1.rd_blk_x` 1.038; `l2_request_g1.rd_blk_l` 1.006; `l2_cache_req_stat.dc_hit_in_l2` 0.979; `ls_hw_pf_dc_fills.local_l2` 0.970; `l2_pf_hit_l2.l1_stream` 0.945.
- Not separated: `ls_dispatch.ld_dispatch` 1.136; `ls_misal_loads.ma4k` 1.095; `ls_dmnd_fills_from_sys.dram_io_near` 1.086; `l2_pf_hit_l2.l2_next_line` 1.056; `l2_pf_hit_l2.l2_up_down` 1.053; `l2_pf_hit_l2.l1_region` 1.022; `ex_no_retire.load_not_complete` 1.021; `ls_stlf` 1.019; `fp_reg_file_rsrc_stall` 1.012; `store_queue_rsrc_stall` 1.003; `load_queue_rsrc_stall` 1.003; `l2_pf_miss_l2_hit_l3.l1_stream` 1.002; `l2_pf_miss_l2_l3.l1_stream` 0.992; `ls_dmnd_fills_from_sys.local_l2` 0.991; `ls_bad_status2.stli_other` 0.981; `l2_pf_miss_l2_l3.l2_stream` 0.972; `ls_mab_alloc.hardware_prefetcher_allocations` 0.967; `retire_token_stall` 0.960; `int_phy_reg_file_rsrc_stall` 0.945; `l2_pf_hit_l2.l2_stream` 0.941.
- **Data TLB: yes, one event was counted.** `ls_l1_d_tlb_miss.all` (`cpu/event=0x45,umask=0xff/u`, "L1 DTLB misses for all page sizes"): 34.12, 36.65, 36.55, 33.27 (slow) against 36.73, 38.21, 33.89, 34.88 (fast). Ratio 0.978, not separated (R5 line 30; R9 line 36). The list holds no second-level TLB event, no page-walk event and no instruction TLB event. The prose of R1, R2 and R4 does not discuss this counter.

Other counter runs (X0d, X0e) ran on the test program only, with no TLB event (R1 01:49). Counter block C2 did not run.

**D1, sampled reads.** AMD IBS (instruction-based sampling) with data addresses: `perf record -q -e ibs_op// -F "${PERFMEM_HZ:-2000}" -d -W --data-page-size --sample-cpu -t "$tids" -o "$LOCAL/$RUN.$tag.mem.data" -- sleep "${PERFMEM##*:}"` (R7 `l2-run.sh` line 143; hook `PERFMEM=29:8`, so 8 s of samples from second 29 of the load). Build M, cell G, runs `G__M__p6900` (slow) and `G__M__p6901` (fast), on andoria-11 and andoria-07. Read-out `mem-leads.py`, table R6. Value order: andoria-11 slow, fast; andoria-07 slow, fast.

- Sampled K-row reads: 46,927, 44,978; 39,841, 43,278.
- Miss of the first-level cache: 8.11, 4.41; 8.90, 4.27 %.
- **Yes, the samples name the source of a missing K row.** Second-level cache: 1.69, 1.04; 1.87, 0.98 %. Third-level cache: 1.76, 0.57; 1.96, 0.71 %. Memory: 4.65, 2.79; 5.07, 2.57 %.
- **K-row reads with the address translation in the first-level table: 99.98, 99.97; 99.96, 99.98 %** (R6 line 16). Score stores: 99.99 % or more.

IBS sampling fails on b1a3 (error 22, kernel 5.15; R1 00:53). The Intel machine gives our account no counters (`kernel.perf_event_paranoid` = 4; R12 lines 27, 114). So no Intel counter or sample exists.

## 4. "Same position plus 4,096 bytes"

Measured as scan KS (exploring, 1 run per point; build K). `TRON_PROBE_S_PAGE` (0 to 31) "moves `s_pages` by that many whole memory pages inside a larger buffer" (R1 line 626). Result (R1 21:13, line 1051): "Layer time with `s_pages` at offset 512 minus layer time at 2,304, by page shift: 0: +5.70 us, 1: +4.88, 2: +6.03, 3: +5.39, 4: +6.50, 6: +6.16, 8: +6.32, 12: +4.62, 16: +5.49, 24: +4.26, 31: +3.88." And: "The offset inside the memory page counts ... It speaks against a CPU structure that is indexed by the page number of the score array."

- No record says that a move by 4 KiB, or to another page, lowers the loss. What lowers it is another offset inside the page, for example 512 to 2,304 (1,792 bytes).
- The fix of PR 5666 aligns the stack frame of the kernel to 4,096 bytes. That fixes both arrays at offset 2,304 (R7 line 85). My inference: this may be the origin of the phrase "moving the data by 4KB".
- The K data lies on 1 GiB huge pages, and the stack arrays on 4 KiB pages (R10 lines 696-724). The records show no tron run with shifted K data, and no run with the stacks on huge pages.

## 5. Stand-alone programs

- **`attn-kloop` (step 3): written, run, did not show the loss** (R8). One visit fills `s_pages`, copies 16 queries, and reads 64 K rows in 16 passes with the kernel's 23 instructions. The arrays lie in a private `mmap` frame, not on a thread stack. Each thread visits its own K data (512 MiB by default) in random order, so every visit is cold. `--epilogue` adds a softmax step and a V sum that are "not its exact code". The output is the mean time per visit, with no block times and no join.
- Example (R8 `k1.spec`): `attn-kloop --rows 16 --s-offsets 0:3968:128 --reps 3 --visits 10000 --units 32000 --k-page 1g --epilogue --cpus <71 CPUs>`.
- Runs K1 on b1a3 (R1 12:39), offsets 0-640 against the others: 1 thread +0.01 to +0.63 %; 71 threads with 1 GiB pages -0.49 to +2.12 %. With `--epilogue` every offset lies within -0.19 to +0.17 %. "The check of step 3 holds in no run." With 71 threads the program has offset effects of its own, with other shapes than tron.
- **Step 6 of the handoff** ("Test program with the softmax step and several visits per call", est. half a day): not written (R2 lines 154, 346; R11 line 113).
- `/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/` exists. It was empty at 22:41 UTC on 2026-12-03.
- Others under `/home/jhan/workspace/intel-AMX/exec`, none built for this loss: `pr5666-intel-amd-20261201/stackpos/stackpos.c` (prints array offsets per thread, no timing), `amd-regress-20261127/membw.c` (memory read rate), `gdn-20261120/design-checks/verify-cost/alias_test.c` (4K aliasing, another project), and older attention benchmarks (`benstack-20261021/ksroot-5097/h6/`, `glimmer-20261016/pfbench/`, `perf-model-20260903/src/`).

## 6. My inference: what a small C program needs

Ordered from most likely necessary. Every item is my inference.

1. A softmax-like step between two dot-product loops. It reads and writes an array of 16 rows of 256 bytes on 4 KiB pages. The offset of this array is the setting to scan (facts 3, 4, 9). `attn-kloop` moved the array that the loop writes.
2. K rows that the hardware prefetcher must bring: 256 bytes each, 16 per 4 KiB page, each read 16 times (facts 19, 20, and the stream prefetcher counts of C1).
3. A time stamp around every block of 16 K rows, to count blocks of twice the usual time. The mean visit moves by less than 1 % (facts 12, 13).
4. Several visits per call over KV blocks that follow each other in memory, with a V sum after the softmax step (fact 14). `attn-kloop` visits random units.
5. Warm K data, read again in every round and sized against the caches. No loss shows with 1 or 2 users (fact 16). In tron 91 to 96 % of the sampled K-row reads hit the first-level cache (D1).
6. Short calls with a wait between them. Prompt-like forwards show no loss (fact 15). `attn-kloop` runs without a pause.
7. About 55 to 71 threads on one socket, joined in every round, with the slowest thread as the measure (facts 13, 17).
8. Possibly: K data on 1 GiB pages, and the kernel's other work (about 180 more instructions per K row, two writes per softmax row).
9. Not needed: a thread-local variable. The arrays are stack arrays, and the loss follows the position of the worker stack frames (R14 lines 12-13). The size of the thread-local storage block only shifts these frames (`stackpos.c`, question 5). The program can set the offset directly.

## Not found / uncertain

- No second-level TLB counter and no page-walk counter was run. The records do not split event 0x45 into these parts.
- C1 sums all visits, and the loss sits in about 2 % of the K pages.
- No sample exists from b1a3. No counter or sample exists for the Intel CPU or for AMX on.
- No run with the hardware prefetchers off (needs root). No run with thread stacks on huge pages. No tron run with one worker.
- The CPU structure that keeps the state is not named.
- Not explained: the middle level of scan ES, the three slow ranges of llama-3.1-8b, the smaller loss with 16 users than with 8, and the +1.52 us that stays with the prefetch request.
- Facts 5 to 7 and 9 to 12, scan KS and D1 are exploring.
- Length: 1,986 prose words, plus 453 numbers and 205 identifiers, paths and reference marks.

## References

- R1 `/home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/README.md` (state rows: lines 1009-1069; a row without a date is of 2026-12-01)
- R2 `/home/jhan/workspace/intel-AMX/muse-glimmer/status/12-1-handoff.md`
- R3 `/home/jhan/workspace/intel-AMX/muse-glimmer/status/PR5666-root-cause.md`
- R4 `/home/jhan/workspace/intel-AMX/exec/intel-amd-diff-20261202/README.md` (state rows: lines 695-762; a row without a date is of 2026-12-02)
- R5 `/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3/c1-summary.txt`
- R6 `/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/d1-mem-leads.txt`
- R7 `/home/jhan/workspace/intel-AMX/exec/amd-fix-20261128/README.md`, `l2-run.sh` beside it, and `/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/andoria-11/l2/logs/`
- R8 `/home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/kloop/attn-kloop.cpp`, `/home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/b1a3/specs/k1.spec`, results in `/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3/kloop/`
- R9 `/home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/specs/zen4-event-codes.tsv` and `c1-b1a3.spec` beside it
- R10 `/home/jhan/workspace/intel-AMX/muse-glimmer/status/PR5666-general-placement-handoff.md`
- R11 `/home/jhan/workspace/intel-AMX/muse-glimmer/status/PR5666-intel-amd-difference.md`
- R12 `/home/jhan/workspace/intel-AMX/exec/pr5666-intel-amd-20261201/README.md`
- R13 `/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/step1-desk-model.md`
- R14 `/home/jhan/workspace/intel-AMX/muse-glimmer/status/fix-amd-regression.md`
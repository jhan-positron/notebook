# Step 1 of the root-cause plan: desk model, stored samples and vendor texts

Written 2026-12-01 by the Claude Code session that executes `muse-glimmer/status/PR5666-root-cause.md`. Kind: exploring. It orders the work of the later steps. It names no cause.

## Short version

The stored samples and a model of the loop speak against two of the plan's hypotheses (H1b and H2, a false match between score writes and key-row reads). The extra cache misses of the slow place are spread evenly over all key rows, and the extra time lies in the dot-product instructions that wait for key-row data. So the search narrows to the hardware prefetchers (H1a and H1c), which the counter runs of step 2 and the prefetch probe build can test.

## Words used here

- **tron**: the inference program under test. **Kernel**: its compiled attention function for one model shape.
- **KV page**: 64 stored tokens. **K row**: the key vector of one stored token, 256 bytes, 4 cache lines.
- **`s_pages`**: the score array of the kernel on the stack, one row of 256 bytes per query head: 16 rows for Muse Glimmer 30B, 4 rows for llama-3.1-8b. **Offset**: its start address modulo 4,096 (one memory page).
- **Pass**: the dot product of one query head with one K row, and one score write.
- **Slow place, fast place**: both work arrays at offset 512, and at offset 3,968, in the stored sample runs.
- **L1, L2**: the first and second data cache of a core. **Miss**: a read that does not find its line in L1.
- **Prefetcher**: a part of the CPU that loads lines into a cache before the program reads them.
- **IBS sample**: one record of the AMD sampling unit: instruction, data address, cache level, wait in cycles.
- **Bits 11:0**: the place of an address inside its memory page.

## What was done

1. A list of the reads and writes of one KV page visit, from the listings of both kernels, and four numbers per offset computed from it (`desk-model.py`) [Ref1].
2. The stored samples of the slow and the fast place, split by the place of the K row inside its memory page and by token (data of step D1) [Ref2].
3. The same samples counted per instruction of the kernel (`ip-hist.py`) [Ref3].
4. The vendor texts for this CPU family, read by a research agent, with every quote checked by script against the PDF page [Ref4].

## Results

### 1. Where the K data lies

Every sampled K row starts at a multiple of 256 bytes, in the first 16 KiB of a block of 32 KiB (4 runs, 175,024 samples) [Ref2]. So a K block starts at a page boundary, and the K row of token i lies at bits 11:0 = 256 x (i modulo 16).

### 2. The extra misses do not follow the first K rows of a page

Share of the sampled K-row reads that miss L1, by the place of the K row inside its memory page [Ref2]:

| Place of the K row | andoria-11 slow | andoria-11 fast | andoria-07 slow | andoria-07 fast |
|---|---|---|---|---|
| Row 0 (first of the page) | 17.0 % | 14.1 % | 18.9 % | 15.7 % |
| Row 1 | 13.1 % | 11.5 % | 13.0 % | 9.0 % |
| Rows 2 to 14, lowest and highest | 5.5 % to 7.1 % | 1.7 % to 3.4 % | 5.8 % to 7.9 % | 1.9 % to 3.1 % |
| Row 15 | 8.9 % | 4.6 % | 9.5 % | 4.1 % |

- At the slow place every one of the 16 places has more misses. In the rows 2 to 14 the share is 3.2 to 5.6 points higher at each place.
- The plan said for H1b: "the extra misses follow the first K rows of a page". The data does not show that: the first two rows gain 1.6 to 4.0 points, which is not more than the other rows gain.
- By cache line of the K row (both machines pooled): line 0 misses in 3.5 % of its reads at the slow place and 1.4 % at the fast place, line 3 in 10.5 % and 5.8 %. The later lines of a row miss more at both places. Hypothesis: the prefetcher runs only about two lines ahead of the reads, so a small delay of its requests turns into misses. The count of prefetch fills by source (group g01 and g09 of step 2) can test it.

### 3. The extra time lies in the dot-product block

Share of the kernel samples by part of the kernel [Ref3]:

| Part | andoria-11 slow | andoria-11 fast | andoria-07 slow | andoria-07 fast |
|---|---|---|---|---|
| Dot-product block (23 instructions) | 44.3 % | 42.8 % | 42.3 % | 40.8 % |
| of it: the 4 K-row reads and the sum reduction | 23.0 % | 21.2 % | 21.3 % | 20.4 % |
| Bookkeeping per key token (mask and window tests, stack slots) | 1.69 % | 1.71 % | 1.54 % | 1.56 % |
| The two loops that add the V rows | 38.9 % | 40.0 % | 40.5 % | 41.8 % |

- The dot-product block takes 6.5 % and 6.4 % more time against the rest of the kernel at the slow place (ratios 1.065 and 1.064). Inside the block the samples move to the instructions that need the K data.
- The bookkeeping per key token does not change. So a delay of its loads by score writes is not the mechanism.
- The score store of the ninth pass holds 22 % of all score store samples at the slow place and 17 % at the fast place (both machines pooled). An even spread over the 16 passes would give 6 %. Hypothesis: when the first pass of a token waits for a K line, the CPU dispatches later passes until its queue for floating-point operations is full. The vendor text gives 2 x 32 scheduler entries and 64 entries of a queue in front of them [Ref4]. One pass has 14 floating-point operations (4 dot products, 9 for the sum, 1 for the store), so 128 entries hold 9.1 passes. Group g11 of step 2 counts these stalls.
- The stored runs also show that the V loops take about 40 % of the kernel time. The test program of step 3 has them only as an approximate option.

### 4. The pairing of score writes and K-row reads cannot produce the curves

The vendor text says: "The processor uses linear address bits 11:0 to determine STLF eligiblity" (STLF: forwarding of a written value to a later read) [Ref4]. H1b and H2 rest on reads that match a write in these bits and differ above them. The model counts such pairs per KV page visit [Ref1]:

| Number | Muse Glimmer, 16 rows | llama-3.1-8b, 4 rows |
|---|---|---|
| K-line reads that match one of the last 1, 4 or 16 score writes | 64, 256 and 1,024 at every offset | 16 and 64 at every offset for 1 and 4 writes; 64 to 124 for 16 writes, one range of high values around offset 0 |
| The same, first pass of a token only | 16 and 64 at every offset | 16 at every offset; 16 to 28, one range around offset 0 |
| Stored layer time | slow at 0 to 640, fast at 768 to 3,840 | slow at 0 to 128, 1,280 to 1,536 and 2,304 to 2,560 (fact 8 of the plan) |

- For 16 rows the score rows cover every place of a page. Each K row matches exactly one pass, whatever the offset is. A constant number cannot explain a slow range.
- For 4 rows the model gives one range of high values per 4,096 bytes. The stored curve has three or four.
- This confirms the desk reasoning of the plan (step 1, fifth bullet) by enumeration.

### 5. What the vendor texts give, and what they do not

- Five data prefetchers: L1 Stream, L1 Stride, L1 Region, L2 Stream, L2 Up/Down. Only L1 Stride and L1 Region are tied to single instructions [Ref4, facts A.4 and A.5].
- A prefetch request takes one of 24 entries that also hold the cache misses in flight [Ref4, D.4 and A.8]. So requests of no use and K-row requests share one small resource.
- One register switches each of the five prefetchers off (MSR C000_0108, one bit each, per core) [Ref4, section F].
- Not stated: the number of streams a prefetcher follows, what it does at a page boundary, whether writes train it, and any cost in cycles. So conditions 1 and 2 of the plan ("named", "predicts") cannot be met from the vendor texts alone. Condition 3 (a change that removes the effect) stays reachable.

## The hypotheses after step 1

| Name | State after step 1 | Why | What decides |
|---|---|---|---|
| H1, late prefetch of K rows | Lead, stronger | The extra time is in the K-row waits (result 3), and the misses rise at every K row place (result 2). | P1: the probe build with a prefetch request (controlled). |
| H1a, requests caused by the score writes take the place of K-row requests | Open, first in line | It fits an even loss over all K rows. The 24 shared entries give it a path. | Step 2: prefetches by prefetcher (groups g03, g05, g12), entries taken by prefetches (g04). |
| H1c, the prefetcher follows too few streams | Open | As H1a. The vendor texts give no stream count. | Step 2, and the row counts 4, 8 and 16 of step 4. |
| H1b, a false match delays the first reads of a K row | Not supported | Results 2 and 4. | The K shift of step 4 would test it directly. It moves to the end of the list. |
| H2, a false match alone | Not supported | Result 4, and it never explained the misses. | Store-to-load conflicts in step 2 (group g04). |
| H3, H4, H5 | Not supported, unchanged | Facts 6 and 7 of the plan. | |

One more observation, a lead for Muse Glimmer only: the slow offsets are those with fewer than 3 score rows in the second memory page of the array (0 to 2.5 rows), and the fast ones have 3 to 15 rows there. The llama-3.1-8b curve does not follow this split: its array lies inside one page for the offsets 0 to 3,072, and three slow ranges lie there.

## What follows for the next steps

- Step 2 keeps its 12 event groups. The groups that count prefetches by prefetcher and the entries taken by prefetches are read first.
- Step 4: the K shift (row 2) loses its place as the first switch. The switches that change the write pattern come first: all scores of a token in one cache line (row 4), another distance between the rows (row 5), and 4, 8 or 16 rows (row 7).
- The test program does not show the slow range with one thread (state table of the README, runs X0 to X0e). Its K rows arrive in time: about 4 of 256 K lines per visit come by a demand fill from memory. Hypothesis: the effect needs memory under load, as with 71 worker threads per CPU socket. The runs K1 test that.

## Limits

- The samples come from 4 runs of the base build on andoria-11 and andoria-07. They are leads.
- Sample counts follow time before dispatch, not executed operations. Shares inside the kernel are compared, not totals: the slow runs hold 4.3 % and 7.6 % fewer kernel samples in the same sampling time, which this analysis does not explain.
- The model counts pairs. It has no model of a prefetcher, because the vendor does not publish one.

## References

- [Ref1] `exec/amd-mech-20261130/desk-model.py`, output `exec/results/amd-mech-20261130/step1-desk-model.json`. Stored curves: `exec/results/amd-fix-20261128/andoria-11/l2/logs/s3a-G-both.json` and `s3a-L-s.json`.
- [Ref2] `exec/results/amd-mech-20261130/d1-andoria-11-G__M__p6900.json`, `...p6901.json`, and the same for andoria-07 (keys `k_align`, `k_by_slot`, `k_by_line`, `s_by_row`), made by `exec/amd-mech-20261130/mem-leads.py`.
- [Ref3] `exec/amd-mech-20261130/ip-hist.py`, outputs `exec/results/amd-mech-20261130/step1-ip-hist-andoria-11.txt` and `step1-ip-hist-andoria-07.txt`.
- [Ref4] `exec/results/amd-mech-20261130/vendor-texts.md`: AMD publication 57647 revision 1.00 (Software Optimization Guide for the Zen 4 core), sections 2.11, 2.12 and 2.12.1, and AMD publication 55901 revision 0.53 (Processor Programming Reference), MSR C000_0108. The files are in `~/workspace/ai-runs/amd-mech-20261130-docs/`.

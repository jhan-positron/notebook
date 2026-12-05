# Review of `kvmini4_load2.c`

## Short version

The 128-byte worker records fix the cache-line sharing identified in the previous version. The benchmark times each placement of `W` (the array of attention weights) on a different half of the input. Swapping the placements on alternate rounds would give both settings identical block coverage. [Record layout][layout] · [Allocation][allocate] · [Batch order, line 455][order]

## High priority

### Both offsets always visit different input blocks

Each worker advances 211 blocks per visit. A batch makes 1,024 visits, and four batches return the worker to its starting block. A replay of all 30 measured rounds gave 2,048 distinct blocks per offset and **zero blocks in common**. Any persistent cost difference between the two sets enters the reported offset difference every round. [Block counts][counts] · [Block selection][advance] · [Batch order, line 455][order]

```text
Blocks grouped by their current assignment, 2,048 per column
                       First group           Second group
Current schedule       64-byte offset only   1,088-byte offset only
Alternating schedule   Both offsets          Both offsets
```

| Batch order → | 1 | 2 | 3 | 4 |
|---|---:|---:|---:|---:|
| First block index | 0 | 3,072 | 2,048 | 1,024 |
| Current W offset in every round (bytes) | 64 | 1,088 | 1,088 | 64 |
| W offset to use on alternate rounds (bytes) | 1,088 | 64 | 64 | 1,088 |

The alternate order gives each offset 15 visits to each of the 4,096 blocks per worker. Use the selected setting in `run()`, in the per-thread counters and in the round totals. [Dispatch and accumulation][dispatch]

Archived AMD run 10 measured **+144.78%** for the default pair and **−0.08%** with both offsets at 1,088 bytes. Both cases used 12 lab workers and 24 background readers. The run began with 1-, 5- and 15-minute system load averages of 13.23, 15.37 and 9.18. **Insufficient data** to quantify how much block selection contributed to the default result. Compare it with a run using the alternate order above. [Run conditions][load] · [Default pair][mixed] · [Equal-offset control][control]

## Medium priority

### A wider offset scan can also move W to another page

`place()` chooses the first matching address at or above a window aligned to 64 bytes. In a worker-thread address check, the 64-byte and 1,088-byte settings started on the same page. At 1,600 bytes, the start moved one 4 KiB page lower. The archived AMD scan records the same boundary. Comparing 2,560 with 1,088 bytes therefore also changes the starting page in that layout. Choose one page-aligned base inside the W window and add each offset to it. [Thread-local buffer][pool] · [Address calculation, line 149][place] · [AMD scan record][scan]

### Invalid command-line values can hang a run or report the wrong configuration

- A negative W offset is also the shutdown signal. Workers return before reporting completion, and the coordinator spins forever. [Worker exit][stop] · [Coordinator wait][wait]
- An offset of 65 bytes can fault at the first aligned `vmovaps` store to W (instruction `0x246f` in the archived binary). An offset of 4,160 bytes is silently mapped to 64 bytes and printed as 4,160. Validate both offsets as whole numbers from 0 through 4,032 bytes in steps of 64. [Address calculation, line 149][place] · [Aligned store][storeW] · [Offset parsing, line 421][parse] · [Output label][label]
- A CPU-list token such as `typo` becomes CPU 0 through `atoi`. A descending range contributes no CPUs. If other tokens are valid, the benchmark can finish with the wrong thread layout. Parse both lists and reject malformed tokens and capacity overflow before starting any background readers. [Stream CPU list][streamlist] · [Lab CPU list][lablist]

### The time reads allow work to cross phase boundaries

The three time-stamp counter reads in `batch()` compile to bare `RDTSC` instructions at `0x229b`, `0x241b` and `0x2b08`. The CPU can execute these reads out of order with the work being measured. This limits attribution of small differences to the row loop or the following softmax calculation. The `row loop` column also includes clearing scores and copying queries. Label it `prepare + row loop`. For phase-level comparisons, verify the split with ordered time reads and measure their overhead. [Start and preparation][t0] · [Phase boundary, line 226][t1] · [End][t2] · [AMD instruction manual][tsc]

### The eight-row prefetch also requests value data

Each block stores 64 key rows directly before 64 value rows. With a prefetch distance of eight rows, the last eight iterations request the first eight value rows. The loop issues 224 cache-line requests into keys and 32 into values per visit. A key-only comparison should issue a request only while the target lies inside the key block. Also validate the distance before calculating an address. A distance above 64 rows can reach past the final key/value block. [Block layout][counts] · [Prefetch loop, line 214][prefetch] · [Run 10 invocation][prefetchrun]

### The checksum misses incorrect value outputs and the second offset

Each visit adds the weight sums of only the first and last query heads to the checksum. A build that zeroes every weighted value output would still pass this check. Each batch overwrites the previous checksum, so the printed value covers only the last batch at the first offset. Add an untimed check that runs both offsets on identical blocks and compares the weighted values, weight sums and maxima for every head. [Result stores][values] · [Checksum update, line 321][check] · [Batch order, line 455][order] · [Printed checksum source][lastcheck]

### The standard error describes a different quantity from the displayed percentage

The percentage uses a ratio of two sample means. Its error calculation treats the fast mean as fixed and uses the spread of the paired time differences. In a check with 30 synthetic rounds, fast times alternated between 10 and 20 ticks. Every slow time was exactly twice its paired fast time. The slowdown was 100% in every round. The formula reported 6.19 percentage points of standard error. Report the paired difference and its error in nanoseconds, or recompute the ratio while resampling whole pairs of timings. [Paired differences][diff] · [Error calculation, line 470][error] · [Printed percentage][percent]

## Other reproducibility findings

- **A batch-completion write shares a cache line with the timed row loop.** In the archived binary, `g_done` is at `0xe064` and `g_prefetch` is at `0xe06c`. The row loop reads `g_prefetch` for every key row, even when prefetching is off. A worker finishing early can invalidate that line for workers still in the loop. This write occurs once per finishing worker per batch. Place the completion counter and read-only configuration on separate cache lines to test its timing cost. [Globals][globals] · [Row-loop read][prefetch] · [Completion write][done]
- **The coordinator can take CPU time from a measured worker.** The workers pin themselves to CPUs. The coordinator busy-waits on any CPU allowed by its inherited affinity mask. Run 10’s launcher lets the scheduler choose its CPU. If they share a CPU, a timed visit can include time spent running the coordinator. Pin it to a spare physical core or let it sleep while workers run. [Worker affinity][affinity] · [Coordinator wait][wait] · [Launcher][launcher]
- **The build example selects a different benchmark.** The header builds `kvmini4.c`, and its example omits the required stream CPU list. The usage message names the earlier `kvmini4.load` binary. Use `kvmini4_load2.c -o kvmini4.load2` with the listed compiler flags. Show `./kvmini4.load2 LAB-CPU-LIST -` for a run with no background readers. [Build example][build] · [Usage message][usage]

## Verification

GCC 11.4.0 rebuilt the source with `-O2`, the listed instruction-set flags, `-Wall` and `-Wextra` without diagnostics. The rebuilt executable matched the archived `kvmini4.load2` byte for byte (SHA-256 prefix `6ee0c2ba6d2e4f64`). The worker record measured 128 bytes in size and alignment. Comparing with `kvmini4_load.c` confirmed that the changes were confined to the record layout and allocation. [Previous source][previous] · [Archived binary identity][binaryid]

The review also used disassembly of that executable, a worker-thread address check, and deterministic replays of the block schedule, prefetch addresses and error formula. Hardware timing figures come from archived run 10. [Run 10 record][load]

[layout]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:138
[allocate]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:435
[order]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:455
[counts]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:93
[advance]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:198
[dispatch]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:457
[pool]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:129
[place]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:149
[stop]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:380
[wait]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:390
[storeW]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:234
[parse]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:421
[label]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:475
[streamlist]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:404
[lablist]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:416
[t0]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:201
[t1]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:226
[t2]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:322
[prefetch]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:214
[values]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:308
[check]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:321
[lastcheck]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:467
[diff]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:463
[error]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:470
[percent]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:477
[globals]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:142
[done]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:376
[affinity]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:353
[build]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:69
[usage]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load2.c:401
[load]: /home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello/kvmini4-run10.txt:3
[mixed]: /home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello/kvmini4-run10.txt:30
[control]: /home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello/kvmini4-run10.txt:50
[scan]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/report/update6.md:453
[tsc]: https://www.cs.wm.edu/~smherwig/readings/manuals/amd/sdm/amd64_arch_programmers_manual-vol2-system_programming.pdf#page=486
[prefetchrun]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4-a07-10.sh:50
[launcher]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4-a07-10.sh:39
[previous]: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello/kvmini4_load.c:133
[binaryid]: /home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello/kvmini4-run10.txt:2

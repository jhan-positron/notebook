**Short version**

No: 4096 bytes stays the base page size of x86-64 when huge pages are in use, and the code of this PR never reads the page size of the system. In the runs with sampled memory accesses, the key vectors already lay on tron's 1 GiB pages, and the two work arrays lay on thread stacks with 4096-byte pages. One case is not measured: the speed with the work arrays themselves on a huge page, which no sampled run had.

<details>
<summary>Words used here</summary>

- **Huge page**: a memory page of 2 MiB or 1 GiB. tron takes 1 GiB pages from the system for the data that the FPGA cards read and write. The KV cache (the stored keys and values of the earlier tokens) lies there.
- **Transparent huge pages**: 2 MiB pages that the Linux kernel adds by itself. In the mode `madvise` it does so where a program requests it, and in the mode `always` with no request.
- **Dotter loop**: the loop of the CPU attention code that computes the dot products of the query vectors with the key vectors (the stored keys).
- **`s_pages`, `dot_q`**: the two work arrays of the dotter loop, which this PR places.
- **Offset**: the start address of an array modulo 4096 bytes.
- **Our four machines**: andoria-11 and andoria-07 (the AMD test machines), andoria-b1a3 (the AMD machine of the nightly test) and delphi-3b35 (the Intel test machine).

</details>

### Why the code does not depend on the page size

- `page_placed` (the wrapper type of this PR) is aligned to 4096 bytes, and it holds `offset` unused bytes in front of the value. The test of this PR checks the address modulo 4096 bytes. Both are arithmetic on the address [Ref2].
- 2 MiB and 1 GiB are multiples of 4096 bytes. So every huge page boundary is also a 4096-byte boundary. An array that starts 2304 bytes after a 4096-byte boundary does so on every page size.
- A read of the page size from the system also returns 4096 bytes when huge pages are in use. delphi-3b35 reports 4096 bytes while 48 of its 1 GiB pages are in use [Ref1].

### Where the data of the dotter loop lay

| Data | Memory | Page size | Sampled accesses |
|---|---|---|---|
| Key vectors | tron's huge pages | 1 GiB | 402,124 |
| `dot_q` | stack of a worker thread | 4096 bytes | 789,311 |
| `s_pages` | stack of a worker thread | 4096 bytes | 174,389 |

- Source: 8 earlier runs on the AMD test machines under the load of the nightly test, 4 of the base commit and 4 of commit `986cdca562` of this PR. The profiler `perf` recorded the data address of sampled memory accesses. Each address was looked up in the memory map of its server process [Ref1].
- No sampled access lay on a 2 MiB page. tron's own huge pages have 1 GiB [Ref3]. The memory maps at the end of each run show no transparent huge page in the thread stacks [Ref1].

### The one case that is not measured

- **The speed with the work arrays on a huge page.** That needs thread stacks on huge pages. tron's source requests none for its stacks [Ref3]. The kernel adds none by itself on our four machines, which all have the mode `madvise` of transparent huge pages [Ref1].
- The arrays keep their offset in that case. Insufficient data for the speed. The cause of the slow offsets (the loop is slower at some offsets of `s_pages`) is not known [Ref4]. So no rule says whether offset 2304 bytes stays fast. A measurement of the loop time at each offset, on the AMD CPU with the work arrays on 2 MiB pages, answers it.

<details>
<summary>More from the measurement</summary>

- 179 of 1,366,003 samples have no data address. All others are in the table.
- rinzler (the production server) and runtron (the command-line tool) map tron's 1 GiB pages at every start [Ref3]. So the decode-rate runs of the description had the key vectors on 1 GiB pages too.
- The direct gain of a larger page is a cheaper address translation. In the 8 runs, 963,689 of 963,700 sampled accesses to the two work arrays had their translation in the L1 TLB (the first cache of address translations) [Ref1]. So a huge page has almost no translation miss to remove there. Another effect of a huge page, for example on a hardware prefetcher, is not excluded.

</details>

### References

- [Ref1] `intel-AMX/exec/pr5666-hugepage-20261130/README.md`: the results from the stored samples, the memory maps and the machine records. It is a local file of the PR author, in no repository.
- [Ref2] `page_placed` in `h/tron/models/self_attention.hpp`, and `offset_in_memory_page` in `t/t_amx_dispatch_dtype.cpp`, both of this PR.
- [Ref3] `hugepage_size` in `src/system/huge.cpp`, `pos_startup_host` in `src/pos/driver.cpp`, and `thread_pool` in `h/tron/threading.hpp`.
- [Ref4] The earlier comment on the cause: https://github.com/positron-ai/tron/pull/5666#issuecomment-7287267187

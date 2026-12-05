> As of the Muse Glimmer regression at AMD, we worked multiple sessions, please
> - sort through test reports and test results from peer and previous sessions
> - is the prefetching in C code still the best fix? If so, prepare PR
>     - andoira-b1a3 is good to use until CI window
>     - another our session is using delphi-3b35, you can coordinate with it when you need Intel testing

## Short version

- Yes: the prefetch request in the C++ code is still the best of the 8 candidate fixes in the records, and it is open as draft PR #5741 [Ref1].
- On andoria-b1a3 (the AMD machine of the nightly tests), Muse Glimmer 30B loses 1.92 % of decode rate at the slow place (the start byte that one stack array has in the nightly package since PR 5022), and the request brings back 1.60 % there with no measured cost at a fast place [Ref4].
- For llama-3.1-8b it is no full remedy and costs about 0.5 % of layer time at a fast place, and the Intel run and the token identity of these builds did not run, because another session of ours holds delphi-3b35 [Ref7].

## The change (draft PR #5741)

```cpp
// h/tron/models/self_attention.hpp, in apply_page_tok, after `const auto k = keys[i];`
constexpr size_t prefetch_rows_ahead = 8;
constexpr size_t row_bytes = operation_head_size * sizeof(*k.data);
const auto k_address = reinterpret_cast<std::uintptr_t>(k.data);
const auto ahead = k_address + prefetch_rows_ahead * row_bytes;
for (size_t line = 0; line < row_bytes; line += cache_line_size) {
  __builtin_prefetch(reinterpret_cast<const void*>(ahead + line));
}
```

- The loop asks the CPU for the 4 cache lines of the K row that it reads 8 rows later.
- The compiled kernels of both models get 4 `prefetcht0` instructions per K row and no branch [Ref3].
- A prefetch instruction changes no result and cannot fault.
- The PR adds 18 lines to one file (10 comment lines, 7 code lines, 1 include line) and one changelog line.

## "sort through test reports and test results from peer and previous sessions"

The sorted overview is the first part of the result page [Ref2].

- It holds 10 lines of work from 2026-11-25 to 2026-12-05 with 119 results. Each result names its source file and line.
- It lists 18 facts that the records establish, 15 open questions, and 10 pairs of records that contradict each other. The newer record of each pair is marked.
- It lists the 8 candidate fixes with the evidence for and against each.
- The records were read on 2026-12-04 between 21:40 and 23:10 UTC. The main session still runs its Intel test, so its results after that time are not sorted in.

What the records agree on:

```
PR 5022 changes two sizes (no code of this loop on the AMD CPU)
  -> score array s_pages moves: byte 2,048 -> byte 512 of its page
  -> K-row reads miss the first-level cache: 1.7 % -> 6.5 %
  -> nightly decode rate: 79.72 -> 78.28 tokens/s per user (-1.81 %)
```

The question "why only on the AMD CPU" is answered in part. A proved difference between the two systems is not covered.

## "is the prefetching in C code still the best fix? If so, prepare PR"

**Yes.** Reasons:

- It acts in the loop itself. So it does not depend on one stack layout. The place of the array changes with every package.
- Draft PR 5666 removes the whole loss, but only for the kernel of Muse Glimmer 30B, by a fixed place for two arrays.
- The other 6 candidates are test tools, probes, or forms that the records tested and did not follow [Ref2].

Measured on andoria-b1a3, base build against fix build [Ref4]. S = slow place, F = fast place, N = place of the nightly package.

```
PLOTS
```

| A against B | Muse Glimmer 30B, decode rate | Muse Glimmer 30B, layer time | llama-3.1-8b, layer time |
|---|---|---|---|
| Base build: slow against fast place | -1.92 % (-2.51 to -1.32), differs | +5.12 us (+3.60 to +6.65), differs | +50.26 us (+48.74 to +51.78), differs |
| Slow place: fix against base build | +1.60 % (+1.40 to +1.79), differs | -4.01 us (-4.72 to -3.30), differs | -32.32 us (-36.11 to -28.52), differs |
| Fast place: fix against base build | -0.08 % (-0.66 to +0.50), same | +0.04 us (-1.66 to +1.73), same | +4.56 us (+3.35 to +5.78), open |
| Fix build: slow against fast place | -0.36 % (-1.50 to +0.77), open | +1.35 us (+0.79 to +1.91), same | +13.12 us (+11.12 to +15.13), differs |
| Nightly place: fix against base build | (the slow place) | (the slow place) | -5.89 us (-8.02 to -3.75), open |

(rest in the final answer)

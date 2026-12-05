# Topic B: software attention kernel of tron, probe builds, prefetch draft

**Short version.** One visit of the kernel fills a 4,096-byte score array, copies 4,096 bytes of query data, runs 64 key tokens times 16 passes of one 23-instruction block, and then runs a softmax step per query head. Both arrays are plain locals on the worker stack of tron main, exactly 8,192 bytes apart, in a frame aligned to 64 bytes. A stand-alone copy of this loop exists already (`attn-kloop`), it showed no slow range, and section 9 lists what it lacks.

**Words used here.** tron: the inference program under test. rinzler: its server. AMX, AVX: CPU instruction sets. Kernel: the compiled `apply_page_range` with `apply_page_tok` inlined. K row: stored key vector of one token. kv_mul: query heads per key head. bf16: 16-bit float. Tick: one count of the CPU time-stamp counter. Ready pass: the visits of pages whose K and V data are complete. Pending pass: the visits of pages that wait for the K and V data of the current step. Build M: tron main d78690dbf6. Build A: prefetch draft d75c66968e. Builds Y, Y2: probe builds 8ea3868a3f, 0b94c24945. Cell G: Muse Glimmer 30B, 2 engines, 8 users, prompt 1024, 1,536 generated tokens. Cell H: one engine of cell G, 4 users [R12]. Slow offset: `s_pages` 0 to 640 bytes after a 4 KiB boundary (runs use 512). Fast offset: 2,304 [R17, R20].

## 1. Shapes
- Muse Glimmer 30B: 52 layers, 32 query heads, 2 key heads, head size 128, kv_mul 16. 39 layers are `software_only` with a sliding window of 2,048 tokens. 13 layers are candidates for the FPGA cards [R1].
- K row: 128 bf16 = 256 bytes = 4 cache lines. A KV page holds 64 tokens [R2 line 1881].
- `kv_block`, 32,768 bytes [R2 lines 2458 to 2505]: K plane first (16,384 bytes, row i at byte 256 x i), then V plane (16,384 bytes). Tokens 2j and 2j+1 share 512 bytes at V + 512 x j.
- Alignment in code: 64 bytes [R2 line 2458]. Measured: a block starts at a 4 KiB boundary, so row i lies 256 x (i mod 16) bytes after one [R10 state row 2026-12-02 01:49].
- Blocks of one key head lie 32 KiB apart [R2 lines 1697 to 1746]. From one visited K block to the next, the address rises in 52.9 % of the steps and falls in 46.1 %. The neighbour block follows in 0.4 % [R10 section "Build V"].
- K and V data lie on 1 GiB huge pages: 44 per engine on andoria-b1a3 (AMD machine), 16 on delphi-3b35 (Intel machine) [R10, R11].
- llama-3.1-8b: kv_mul 4. The 4 query vectors stay in registers, with 16 `vdpbf16ps` and 4 score stores per key token [R6].

## 2. Loop nest of one kernel call
```
apply_page_range(section)            // one key head, a run of pages, one worker
 for page in section.pages           // page-major
  for q in [q_begin, q_end)          // one query token per user while generating
   page-level visibility and window checks
   VISIT apply_page_tok(page, kv_head, q):
    a fill s_pages with -inf: 64 stores of 64 bytes, rising addresses
    b build dot_q (out-of-line call): 16 x (4 loads of 64 bytes from the
      query vector, then 4 stores of 64 bytes), rising addresses
    c for i in 0..63                 // key tokens, with checks per token
        for h in 0..15: s_pages[h][i] = dot(dot_q[h], K row i)
    d for h in 0..15                 // softmax step, row = s_pages[h]
        row *= scale                 // reads and writes 4 lines
        m = max(row); if was_valid: m = max(m_star, m)
        row = exp(row - m)           // writes the same 4 lines again
        32 x { 2 scalar reads of row, 8 loads of 64 bytes of V, 8 vdpbf16ps }
        sum(row)                     // reads 4 lines
        update v_star (256 bytes, heap), s_star, m_star
```
- Sources: [R3 lines 1472 to 1694, 1914 to 2012], [R4 lines 173 to 224], [R2 lines 2411 to 2432].
- Step d reads the 16 KiB V plane once per query head, so 16 times per visit.

Step c in build M: 23 instructions, 16 trips per key token [R5]. `rsi` = 256 x h, `rax+rcx` = K row, `rdx` = address of `s_pages[0][i]`:
```
vmovaps zmm0,[rsp+rsi+0x25c0]
vmovaps zmm1,[rsp+rsi+0x2600]
vmovaps zmm2,[rsp+rsi+0x2640]
vpxor xmm3,xmm3,xmm3
vdpbf16ps zmm3,zmm0,[rax+rcx]
vmovaps zmm0,[rsp+rsi+0x2680]
vpxor xmm4,xmm4,xmm4
vdpbf16ps zmm4,zmm1,[rax+rcx+0x40]
vdpbf16ps zmm3,zmm2,[rax+rcx+0x80]
vdpbf16ps zmm4,zmm0,[rax+rcx+0xc0]
vaddps zmm0,zmm3,zmm4
vextractf64x4 ymm1,zmm0,0x1
vaddps ymm0,ymm0,ymm1
vextractf128 xmm1,ymm0,0x1
vaddps xmm0,xmm0,xmm1
vshufpd xmm1,xmm0,xmm0,0x1
vaddps xmm0,xmm0,xmm1
vmovshdup xmm1,xmm0
vaddss xmm0,xmm0,xmm1
vmovss DWORD PTR [rdx+rsi],xmm0
add rsi,0x100
cmp rsi,0x1000
jne <first line>
```
- Per key token: 64 line loads of `dot_q` (all 4,096 bytes), 64 reads of the same 4 K lines, 16 stores of 4 bytes into 16 lines that lie 256 bytes apart.
- Row `dot_q[h]` starts exactly 8,192 bytes above row `s_pages[h]`. So both use the same range of page offsets.
- Visit: one call of `apply_page_tok` [R7 lines 19 to 28]. Job: `run_attention_job` of one worker for the query tokens of one step and one layer.
- Cell G [R10]: about 3.3 visits per call (derived from the recorded shares). A visit takes 24,900 to 25,400 ticks in first place of a call and 13,600 to 14,150 ticks in later places (2.4 GHz ticks). The mean worker has 3.1 visits in the ready pass.

## 3. Per-thread data
- `s_pages` (`tensor<16, 64>` of float): 4,096 bytes, stack. Build M: stack pointer + 1,472 (0x5c0) [R6].
- `dot_q` (16 dotters of 4 x 64 bytes): 4,096 bytes, stack. Build M: stack pointer + 9,664 (0x25c0) [R6].
- `scratch` (`tensor<128>`): 512 bytes, stack, offset not read.
- AMX path: its own `s_pages` (4,096 bytes), `amx_o` (8,192 bytes) and `s_transposed` (4,096 bytes) on the stack, and `thread_local P` (2,048 bytes) [R16 line 198]. The AVX path has no `thread_local` array.
- Heap per worker: `v_stars`, `s_stars`, `m_stars`, `amx_qpack` [R3 lines 266 to 284].
- All are aligned to 64 bytes. Frame of build M: 13,824 bytes, aligned to 64 bytes [R6].
- The memory index says that the thread-local segment size of a build moves the worker stack frames [R21]. Segment of rinzler: 0x4071 bytes (build A), 0x5cf1 bytes (builds Y, Y2), alignment 0x40 [R8].
- Probe builds: frame aligned to 4,096 bytes (Y 188,416 bytes, Y2 204,800 bytes) [R12 state row 2026-12-02 19:45].

## 4. Threading
- `finish_sw_plan` walks key head, then ready or pending, then pages. Each worker gets a share of the pages. A worker's last section grows while the key head stays the same [R9 lines 3218 to 3274].
- Job order [R3 at Y2, lines 1352 to 1454]: `run_sections(pending=false)`, a wait until the K and V data of the new token are ready, `run_sections(pending=true)`, `run_joins`.
- After each section the worker decrements `sections_left[kv_head]`. These atomic counters share one cache line [R3 lines 1168 to 1191, R10].
- `run_joins` polls `sections_left[kv_head]` in a loop with no pause instruction until the count is 0 [R3 lines 1282 to 1350].
- Between tasks a pool worker waits in `thread_pool::queue_t::dequeue` [R13 line 635]. The wait differs by CPU [R14 lines 100 to 195]. A CPU with `monitorx` (AMD): `monitorx`, a check, `mwaitx` with a timer. An Intel CPU with TSX (transactional memory instructions): `xbegin`, a read, `tpause` steps of 140 ticks for up to 2,048 ticks, `xend`. Else: `pause`.
- Timers (`TRON_ATTN_STATS=1`) [R7 lines 30 to 43]: T2 = busy time of one job on one worker. T5 = join wait = time in `run_joins` with no progress, inside T2.
- Workers per engine: 70 and 71 on andoria-b1a3, 55 on delphi-3b35 [R10, R11].

## 5. AMX path
- CMake option `TRON_AMX_DISPATCH` (default OFF, ON in the probe trees). `TRON_AMX_DISABLE=1` turns the path off at run time [R15].
- A dense page has all 64 tokens visible and inside the sliding window [R3 lines 1727 to 1738]. It goes to `apply_dense_amx_page` and returns before the AVX loop.
- Scores [R16]: the 16 query heads are packed once per call and token into a 4,096-byte heap slot. Then 4 steps x (1 Q tile load, 4 K tile loads of 16 rows x 64 bytes at row stride 256 bytes, 4 `tdpbf16ps`), 4 tile stores to `s_transposed`, and a transpose into `s_pages`.
- The same scale, max, exp and sum follow. V part [R16]: the 16 rows go as bf16 into `P`, then 2 halves x 2 slices x (1 P tile load, 4 V tile loads at row stride 512 bytes, 4 products), and 8 tile stores to `amx_o`.
- With AMX on, a dense page does not touch `dot_q`. It writes its own local `s_pages`.
- The AVX loop still runs for the newest incomplete page, for pages partly visible, and for pages partly outside the window.

## 6. Probe switches (builds Y, Y2)
All are read once at start with `std::getenv` [R3 at Y2, lines 47 to 621]. Unset means 0 (off), and 2,048 for an offset.
- Offsets (multiples of 64, 0 to 4,032): `TRON_PROBE_S_OFFSET` (`s_pages`), `TRON_PROBE_Q_OFFSET` (`dot_q`), `TRON_PROBE_W_OFFSET` (`w_scores`, written by the loop), `TRON_PROBE_E_OFFSET`, `TRON_PROBE_E2_OFFSET` (`e_pages`, `e2_pages`).
- `TRON_PROBE_S_PAGE` (0 to 31): moves `s_pages` by whole 4 KiB pages.
- `TRON_PROBE_EXP_SEPARATE=1`: the softmax step writes `e_pages` and only reads `s_pages`. `TRON_PROBE_E_SPLIT` (0 to 16): rows from that row on go to `e2_pages`. `TRON_PROBE_E_PREFIX`, `TRON_PROBE_E_OVERRUN` (0 to 64): lines read before or after `e_pages`. `TRON_PROBE_E_TOUCH=1` (build Y): write prefetch of every line of both arrays before the softmax step.
- `TRON_PROBE_K_PREFETCH` (0 to 16 rows ahead, 4 requests per row), `TRON_PROBE_K_PREFETCH_IN_PAGE` (no request behind the last K row), `TRON_PROBE_V_PREFETCH` (0 to 16), `TRON_PROBE_S_PREFETCH` (0 to 15).
- `TRON_PROBE_W_IS_S` (the loop writes `s_pages` itself, as tron main does), `TRON_PROBE_FILL_S`, `TRON_PROBE_FILL_DOWN`, `TRON_PROBE_DOT_ALSO_S`, `TRON_PROBE_W_LAYOUT` (rows, rows-down, rows-320, token-line, wrong-copy), `TRON_PROBE_W_ROTATE`, `TRON_PROBE_S_ROTATE` (0 to 63).
- `TRON_PROBE_TOKEN_FENCE` (1 `mfence`, 2 `lfence` at every key token), `TRON_PROBE_BARRIER` (1 to 3: `mfence` before the softmax step, before the loop, or both).
- Build Y2 only: `TRON_PROBE_TOKEN_WAIT` (0 to 100,000 ticks at every key token, a loop around `rdtsc`), `TRON_PROBE_VISIT_WAIT` (ticks times the key tokens, once per visit), `TRON_PROBE_X_LINES` (0, 1, 2, 4 or 8 one-byte reads per key token in an extra buffer), `TRON_PROBE_X_PAGES` (1, 2 or 4, default 4).

Placement code [R3 at Y2, lines 61 to 64]:
```cpp
template <size_t size>
struct alignas(4096) page_buffer { std::byte bytes[4096 + size]; };
s_pages_t& s_pages = *new (s_buffer.bytes + attn_probe::s_page_shift * 4096
    + attn_probe::offsets.s_pages) s_pages_t(uninitialized);
```
- One build serves every offset, and the frame is equal for every offset.
- Without `TRON_PROBE_W_IS_S` the loop writes `w_scores`, and a copy loop moves the scores to `s_pages`.
- Result of `TRON_PROBE_S_PAGE` (build K, cell G, one run per point, not repeated): the layer time at offset 512 minus the one at 2,304 is +3.88 to +6.50 us (microseconds) for each of 11 page shifts. So the offset inside the page counts, and the page number does not [R10 state row 2026-12-01 21:13].
- Block timers [R3 at Y2, lines 2716 to 2760, 2948 to 2966]: a block is 16 key tokens (`i >> 4`), one 4 KiB page of K rows. One plain `rdtsc` runs when the block index changes, and one after the loop. Only blocks with all 16 tokens count.

## 7. Draft fix
Whole change, inserted after `const auto k = keys[i];` and before the 16 passes [R17]:
```diff
+          {
+            constexpr size_t k_prefetch_tokens = 8;
+            constexpr size_t cache_line_bytes = 64;
+            const size_t row_bytes = operation_head_size * sizeof(k.data[0]);
+            const char* const ahead =
+                reinterpret_cast<const char*>(&k.data[0]) + k_prefetch_tokens * row_bytes;
+            for (size_t line = 0; line < row_bytes; line += cache_line_bytes) {
+              __builtin_prefetch(ahead + line);
+            }
+          }
```
- Compiled: 4 x `prefetcht0 BYTE PTR [rax+rdx*1+0x800]` (`+0x840`, `+0x880`, `+0x8c0`) per key token, so 8 tokens = 2,048 bytes ahead. Build M has none [R8].
- It sits in the generic `apply_page_tok`, so every model's AVX loop gets it. The llama-3.1-8b kernel has 4 requests too [R8].
- For tokens 56 to 63 the address lies in the first 2,048 bytes of the V plane.
- Build A against build M: the 23-instruction block, the frame and both array offsets are equal [R6].
- On Intel with AMX on, it runs only for the non-dense pages of section 5.

## 8. Compile facts
- Model code [R18]: `/usr/bin/clang++-19 -O2 -g -fno-omit-frame-pointer -msse4.2 -mavx -mbmi2 -mfma -mavx2 -mclflushopt -ftree-vectorize -funroll-loops -O3 -mavx512f -mavx512dq -mavx512bw -mavx512vl -mavx512vbmi2 -mavx512vpopcntdq -mavx512vp2intersect -mavx512bf16 -std=gnu++2b -DNDEBUG`, plus `-fPIC -gdwarf-4 -ffunction-sections -fdata-sections --rtlib=compiler-rt -DTRON_AMX_DISPATCH -DTRON_IGNORE_NAN -DTRON_IGNORE_FTZ`. No `-march`. Ubuntu clang 19.1.7 [R8].
- Instructions per key token: 16 x 23 = 368 in the block. The loop per key token has 207 instructions in the listing, and 25 of them read or write a stack slot [R6]. The executed count of the other 184 was not measured.
- Pace of the block per key token, cell H [R12 section "Test 7"]: Intel 228.2 ticks = 84.52 ns (delphi-3b35, AMX off). AMD 150.8 ticks = 62.83 ns (andoria-b1a3, build Y2).
- Own time of a worker per key token at the fast offset: 343.4 ticks (143.1 ns) on AMD, 563.2 ticks (208.6 ns) on Intel [R10 state row 2026-12-02 05:22].

## 9. Existing stand-alone program
- Source, build script and binary: [R19]. The script uses the first flag group of section 8 plus `-pthread -static-libstdc++ -static-libgcc`. The base loop compiles to the same 23 instructions.
- Options: `--rows`, `--s-offsets`, `--q-offsets`, `--reps`, `--visits`, `--units`, `--k-shift`, `--k-page 4k|2m|1g`, `--frame-page 4k|2m`, `--order`, `--k-prefetch`, `--k-once`, `--q-in-regs`, `--s-stride`, `--s-layout`, `--no-init`, `--epilogue`, `--frame-slots`, `--cpus`, `--seed`, `--selftest`.
- Results on andoria-b1a3 [R10 state rows 2026-12-01 01:40 to 12:39]: 1 thread 3,080 ns per visit. 71 threads with 1 GiB pages 4,830 ns. With the softmax and V part 11,123 ns, flat within -0.19 % to +0.17 %. No run showed offsets 0 to 640 at least 1 % slower.
- One run had a stable curve (`--rows 4`, 71 threads, 1 GiB pages): +1.2 % to +1.9 % at offsets 1,024 to 2,432, and -1.3 % to -2.6 % at 0 to 512.
- It lacks: the checks per token (about 180 instructions, 10 stack writes), the exact softmax and V code, the waits between jobs (`mwaitx` on AMD), the join poll on a shared cache line, and calls of only about 3 visits.

## References
- R1 `/home/jhan/workspace/ai-runs/amd-mech-20261130-build/swd-y2/gen/ingest/staged-plugins/ingested_meta_models_Muse_Glimmer_30B/ingested_meta_models_Muse_Glimmer_30B.hpp`, lines 27 to 95
- Repository `/home/jhan/workspace/tron`, read with `git -C /home/jhan/workspace/tron show <rev>:<path>`. At da12ea94c2 (origin/main): R2 `h/tron/models/kv_cache.hpp`, R3 `h/tron/models/self_attention.hpp`, R4 `h/tron/kernels/dotter.hpp`, R15 `h/tron/kernels/amx_attn_iface.hpp`, R16 `src/tron/kernels/amx_attn.cpp`. At 0b94c24945 (build Y2): R3 again, R7 `h/tron/models/attn_stats.hpp`, R9 `h/tron/models/model.hpp`, R13 `h/tron/threading.hpp`, R14 `src/system/mwaitx.cpp`.
- R5 `/home/jhan/workspace/intel-AMX/exec/pr5666-intel-amd-20261201/evidence/verify-mech/m-rinzler-kernelG.txt` (kernel at 0x193eac0), and my `objdump` of `/home/jhan/workspace/ai-runs/amd-fix-20261128-build/swd-m/gen/rinzler` at 0x1942a10 (query copy)
- R6 `/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/kernel-listing.txt`, `/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/build/kernel-pair-Y-M.txt`, `/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/build/kernel-pair-M-A.txt`
- R8 `/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/build/build-a.txt`, with `build-y.txt`, `build-y2.txt` and `a-prefetch-count.txt` beside it
- R10 `/home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/README.md`
- R11 `/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/intel-amd-engine-facts-20261202.txt`
- R12 `/home/jhan/workspace/intel-AMX/exec/intel-amd-diff-20261202/README.md`
- R17 `/home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/draft-k-prefetch.patch`
- R18 `/home/jhan/workspace/ai-runs/amd-mech-20261130-build/swd-y2/gen/compile_commands.json`
- R19 `/home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/kloop/attn-kloop.cpp`, `/home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/kloop/build.sh`, `/home/jhan/workspace/ai-runs/amd-mech-20261130-build/kloop/attn-kloop`
- R20 `/home/jhan/workspace/intel-AMX/exec/amd-fix-20261128/README.md`, state row 2026-11-29 00:17
- R21 `/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/memory/MEMORY.md`, entry "Stack position effect of the attention kernel"

## Not found / uncertain
- Which thread writes the K rows of a page, and when: not read.
- Whether a run log confirms `mwaitx` on andoria-b1a3 and TSX on delphi-3b35: not read.
- Frame offsets of `scratch`, `amx_o` and the AMX `s_pages`: not read.
- Pace on Intel with AMX on: not in the records I read.
- The loop per key token of builds Y and Y2 as instructions: the kernel-pair tool did not find it.
- Key heads and layers of llama-3.1-8b: not read.
- The 1 GiB backing of the K data and the 4 KiB block start come from the record, not from code.
- Compiled order of the V loop and the row sum in step d: not checked. The source order is V first.
- In R6, "build X" and "build Y" mean rinzler builds of commits 73ab189135 and d78690dbf6, not the probe builds X and Y.
- Length: about 2,650 words by `wc -w` with code blocks and paths, above the asked 2,000.
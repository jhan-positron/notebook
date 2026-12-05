# What "return false" in shape_ok removes from a build, and what stays

Written 2026-12-04 about 07:00 UTC on the machine claude-dev-eros. It is a reading of the tron source at commit
67a380d9c0 and of the build rules. Eight small readings of object files and of the staged builds g, o and l were
added as a cross-check (the files of [R16]). They read symbol tables and relocation entries only. They are marked
"cross-check". No listing of a compiled function was made, and no run.

## The prompt of jhan (2026-12-04 06:41 UTC, verbatim)

> Please do one more text, when reverting block 1, instead of `return model_head_size == HEAD_SIZE_128 &&
> (model_kv_mul == GROUP_HEADS_4 || model_kv_mul == 16);`, just do `return False;`. This basically tell compiler not
> to bring in Muse Glimmer AMX code at all, neither the data associated with it, right? E.g. the 2nd P. So we shall
> see no regression at AMD.
>
> But we will still cannot get rid off the code for AMD because we build one binary for both processors and cpuid
> read is at run time. Anyway, please do the above test to confirm my understanding

## Short version

`return false` in `shape_ok` takes the AMX branch out of the attention function of both models, and with it the
stack objects of that branch. It does not take out the second thread-local buffer `P`: the six kernel functions are
compiled by explicit instantiations that do not use `shape_ok`, and the link line of our builds has no option that
drops unused code or data. So the thread-local block stays 16,497 bytes, and the place rule predicts the score array
at byte 4,032, the place of build g (measured loss there: -1.63 % decode perf). Only the run can confirm that number.

## Words used here

- tron: the inference program under test. rinzler: its production server. Build: one compiled rinzler.
- AMX: the tile-matrix instructions of the Intel CPU. The AMD CPU has none.
- PR 5022: the tron merge commit 67a380d9c0. It lets the AMX code serve the model Muse Glimmer.
- kv_mul: the number of query heads per KV head. Muse Glimmer has 16, llama-3.1-8b has 4. Both have head size 128.
- Gate: the constexpr function `shape_ok` with its user `eligible`. It decides at compile time which model shapes
  get the AMX branch.
- Attention function: the function template `apply_page_range` in `self_attention.hpp`. The compiler makes one
  compiled function per model and per executor (the hardware layout of a model: 3 per model in our builds).
- Frame: the stack memory of one call of a function.
- Kernel functions: `pack_q_group_128x4`, `qk_rowmajor_128x4` and `weights_times_v_128x4`, each compiled for 4 and
  for 16 heads. That gives six compiled functions.
- `P`: the thread-local buffer of 2,048 bytes inside `weights_times_v_128x4`.
- Thread-local block (TLS block): the per-thread variables of a build (program header PT_TLS).
- Explicit instantiation: a source line `template void f<16>(...);`. It tells the compiler to compile the function
  for this argument in this file, whether a caller exists or not.
- Translation unit: one source file with its headers, compiled into one object file.
- lld: the linker of the tron builds. `--gc-sections`: the linker option that drops sections that nothing refers to.
- Build g: PR without the gate line (the gate accepts kv_mul 4 only). Build o: PR with `return false` (the test of
  jhan). Build l: build o without the three explicit instantiations for 16 heads (an extra of the orchestrator).
- Decode perf: generated tokens per second.

## 1. The two patches

- `gate-return-false.patch` changes one statement. `shape_ok` returns `false` for every shape [R4].
- The line that jhan quotes is the test form of the patch `gate-line.patch`. At the PR commit the line reads
  `return model_head_size == HEAD_SIZE_128 && group_heads_ok(model_kv_mul);`. Both forms accept the same shapes
  [R1][R4].
- `no-16-head-instantiations.patch` removes the three explicit instantiations for 16 heads at the end of
  `amx_attn.cpp` [R4].

The gate at the PR commit [R1]:

```cpp
150  constexpr bool group_heads_ok(size_t group_heads) noexcept {
151    return group_heads == GROUP_HEADS_4 || group_heads == GROUP_HEADS_16;
152  }
159  constexpr bool shape_ok(size_t model_head_size, size_t model_kv_mul) noexcept {
160    return model_head_size == HEAD_SIZE_128 && group_heads_ok(model_kv_mul);
161  }
173  template <typename query_scalar_t>
174  constexpr bool eligible(size_t model_head_size, size_t model_kv_mul) noexcept {
175    return shape_ok(model_head_size, model_kv_mul) && query_scalar_ok<query_scalar_t>;
176  }
```

`shape_ok` has one caller in the product code: `eligible`. `eligible` has three users, all in
`self_attention.hpp` (lines 1536, 1743, 1882) [R1][R3]. No file under `src/` names `shape_ok` or `eligible`.

## 2. The shapes of the two models

| Model | Query heads | KV heads | kv_mul | Head size | Largest minibatch (tokens) | Executors |
|---|---|---|---|---|---|---|
| Muse Glimmer 30B | 32 | 2 | 16 | 128 | 1,024 | tp1, tp2, tp4 |
| llama-3.1-8b | 32 | 8 | 4 | 128 | 128 | perm_tp1, perm_tp2, perm_tp4 |

The numbers come from the generated plugin header of Muse Glimmer and from `llama.hpp` [R5]. With the PR as it is,
`eligible` is true for both models. With `return false` it is false for both. So the test of jhan also removes the
AMX branch of llama-3.1-8b. The patch comment says so too [R4].

## 3. Every place where the gate decides (per use)

`TRON(inline)` means `inline __attribute__((always_inline))` [R6]. The functions `apply_page_tok`,
`packed_amx_query` and `apply_dense_amx_page` carry it. So their stack objects live in the frame of
`apply_page_range`.

### 3.1 `amx_eligible` and `amx_on` (self_attention.hpp 1535 to 1538) [R3]

```cpp
1535      constexpr bool amx_eligible =
1536          amx_attn_h128g4::eligible<typename model::activation_scalar>(
1537              geometry.kv.head_size, geometry.kv_mul());
1538      const bool amx_on = amx_eligible && amx_attn_h128g4::available();
```

- PR: `amx_eligible` is true for both models. The function calls `available()` once per call and keeps the result.
- `return false`: `amx_eligible` is false for both models. The C++ rule for `&&` says: "the second operand is not
  evaluated if the first operand is false" [R10]. So `available()` is not called here, and `amx_on` is the constant
  false.

### 3.2 Objects under `#ifdef TRON_AMX_DISPATCH` that the gate does not guard (1543, 1548) [R3]

```cpp
1543      auto& amx_qpack = attn[scratchpad].amx_qpack;
1548      std::bitset<max_minibatch_size> amx_packed;
```

- PR: the bitset has 128 bytes for Muse Glimmer (1,024 bits) and 16 bytes for llama-3.1-8b (128 bits). The
  compiled function of Muse Glimmer fills it with zeros at every call [R7].
- `return false`: the only reader of both objects sits inside the discarded `if constexpr` of 3.4. The source still
  declares them. The optimizer may drop them. Build g shows that it does for Muse Glimmer: its attention function
  has the size, the instruction count and the frame of the commit before the PR [R7].

### 3.3 The run-time `if (amx_on)` blocks (1549 to 1560) [R3]

```cpp
1549      if (amx_on) {
1553        amx_qpack.resize(items.size());
1554        amx_attn_h128g4::begin_region();
1555      }
1558      tron::finally end_amx_region([&] {
1559        if (amx_on) amx_attn_h128g4::end_region();
1560      });
```

- PR: compiled for both models. The calls of `begin_region` and `end_region` stand in the attention function.
- `return false`: these are ordinary `if` statements on a constant false. The language still compiles them. The
  optimizer (the builds use -O3) removes them. Cross-check: the two model object files of build o hold no reference
  to `begin_region` or `end_region` [R16].

### 3.4 `if constexpr (amx_eligible)` in the token loop (1627 to 1635) [R3]

```cpp
1627          const bf16* amx_qp = nullptr;
1629          if constexpr (amx_eligible) {
1630            if (amx_on) {
1631              amx_qp = packed_amx_query<geometry>(
1632                  amx_qpack[batch_job_ix].v, amx_packed, batch_job_ix, kv_head, q);
1633            }
1634          }
```

- PR: the block is compiled. It instantiates `packed_amx_query`, which calls `pack_q_group_128x4<kv_mul>` (line
  1695).
- `return false`: the block is a discarded statement. The C++ rule: "the discarded substatement (if any) is not
  instantiated" [R10]. So `packed_amx_query` is not instantiated for any model, and no reference to
  `pack_q_group_128x4` is made. `amx_qp` stays a null pointer.

### 3.5 `if constexpr (eligible...)` in `apply_page_tok` (1882 to 1895) [R3]

```cpp
1882      if constexpr (amx_attn_h128g4::eligible<typename model::activation_scalar>(
1883                        operation_head_size, operation_kv_mul)) {
1884        if (amx_q_packed != nullptr &&
1885            is_dense_amx_page(page, begin, end, query_visible, *range_hint, q_position,
1886                k_position, sliding_window_size)) {
1887          apply_dense_amx_page<geometry>(
1888              was_valid, page, slot, operation_scale, kv_head, sp, amx_q_packed);
1893          return {range_hint, int(page::page_size), attn_stats::visit_path::amx};
1894        }
1895      }
1897      tensor<operation_kv_mul, page::page_size> s_pages;
```

- PR: compiled for both models. Per query token and page the compiled function of Muse Glimmer tests one byte and
  one pointer [R7].
- `return false`: discarded for both models. `apply_dense_amx_page` is never instantiated. The normal path (line
  1897 and below) is the only path.

### 3.6 The static_assert and the stack objects of `apply_dense_amx_page` (1743 to 1794) [R3]

```cpp
1743      static_assert(amx_attn_h128g4::eligible<typename model::activation_scalar>(
1744                        operation_head_size, operation_kv_mul),
1745          "the dense AMX page path exists only for the AMX shape on bf16 Q");
1758      auto s_pages =
1759          make_array_of<tensor<page::page_size>, operation_kv_mul>(uninitialized);
1764      amx_attn_h128g4::qk_rowmajor_128x4<operation_kv_mul>(
1769      float corr_arr[operation_kv_mul], m_new_arr[operation_kv_mul],
1770          sum_arr[operation_kv_mul];
1791      alignas(64) float amx_o[amx_attn_h128g4::TILE_ROWS_16 * operation_head_size];
1792      amx_attn_h128g4::weights_times_v_128x4<operation_kv_mul>(
```

- PR: the function is instantiated for both models. Its stack objects for 16 heads: `s_pages` 4,096 bytes, the
  three small arrays 3 x 64 bytes, `amx_o` 8,192 bytes. With the 128-byte bitset the sum is 12,608 bytes [R7]. The
  frame of the attention function of Muse Glimmer grows from 9,408 to 13,824 bytes [R7].
- `return false`: the function is never instantiated, so the static_assert is never evaluated and none of these
  stack objects exists. A build with `return false` compiles: the marker of build o says "ok" [R15].

### 3.7 The requires clauses of the kernels [R1][R2]

```cpp
197  template <size_t group_heads>
198    requires(group_heads_ok(group_heads))
199  void pack_q_group_128x4(const bf16* q_group, bf16* packed) noexcept;
```

- The three kernel templates and `transpose_scores` are constrained by `group_heads_ok`, not by `shape_ok`.
- The patch leaves `group_heads_ok` as it is. So `group_heads_ok(4)` and `group_heads_ok(16)` stay true, with the PR
  and with `return false`.

### 3.8 The explicit instantiations (amx_attn.cpp 244 to 254) and `P` (line 198) [R2]

```cpp
198    alignas(64) thread_local uint16_t P[TILE_ROWS_16][PAGE_TOKENS_64] = {};
244  // Keep these instantiations in sync with group_heads_ok() in amx_attn_iface.hpp.
245  template void pack_q_group_128x4<GROUP_HEADS_4>(const bf16*, bf16*) noexcept;
246  template void pack_q_group_128x4<GROUP_HEADS_16>(const bf16*, bf16*) noexcept;
247  template void qk_rowmajor_128x4<GROUP_HEADS_4>(
248      const_k_row_major_plane_view, const bf16*, float*, size_t) noexcept;
249  template void qk_rowmajor_128x4<GROUP_HEADS_16>(
250      const_k_row_major_plane_view, const bf16*, float*, size_t) noexcept;
251  template void weights_times_v_128x4<GROUP_HEADS_4>(
252      const_v_vnni_plane_view, const float*, size_t, float*) noexcept;
253  template void weights_times_v_128x4<GROUP_HEADS_16>(
254      const_v_vnni_plane_view, const float*, size_t, float*) noexcept;
```

- PR and `return false`: the same. The six lines name the constants 4 and 16. They do not name `shape_ok`.
  `shape_ok` takes no part in them.
- Cross-check: the kernel object file of build o holds six kernel functions and two objects `P`, 2,048 bytes each,
  each in its own section `.tbss.<name>` [R16].

### 3.9 Places under `#ifdef TRON_AMX_DISPATCH` outside the gate [R3]

```cpp
476  #ifdef TRON_AMX_DISPATCH
477          facts.amx_compiled = attn_stats::AMX_COMPILED_TRUE;
478          facts.amx_available = amx_attn_h128g4::available();
479  #endif
```

- The constructor of the attention state calls `available()` once, for the statistics header. The gate does not
  guard this call. It stays with `return false`.
- The struct `amx_qpack_slot` (lines 258 to 260) and the vector member `amx_qpack` (line 283) stay too. The vector
  stays empty, because only the block of 3.3 resizes it.
- Cross-check: in build o each model object file refers to exactly one AMX name, `available()`. The reference
  comes from three functions per model, and all three are constructors of the attention state [R16].

## 4. What goes and what stays with `return false`

| Item | PR as it is | With `return false` | Shown by |
|---|---|---|---|
| AMX page code in the attention function of Muse Glimmer | present | gone | rule of 3.4 and 3.5; build g for the same compile-time state [R7]; build o object file [R16] |
| AMX page code in the attention function of llama-3.1-8b | present | gone | rule of 3.4 and 3.5; build o object file; function size 12,962 to 9,528 bytes [R16] |
| Call of `available()` per call of the attention function | 1 call | gone | rule of 3.1; build o object file [R16] |
| Bitset fill, byte store, byte tests, pointer test | present [R7] | gone | build g for Muse Glimmer [R7]; build o: not shown (see section 8) |
| Stack objects of the AMX branch (12,608 bytes for 16 heads) | in the frame | gone | rule of 3.6; frame of build o: not shown (see section 8) |
| Six kernel functions | in the build | stay | 3.8; symbol table of build o [R16] |
| Two buffers `P` (2 x 2,048 bytes) | in the build | stay | 3.8; symbol table of build o: offsets 5,696 and 7,744 [R16] |
| `available()` and `detect_and_request()` | in the build | stay, called from the six state constructors | 3.9 [R16] |
| `begin_region()` and `end_region()` | in the build, called | stay, no caller in the model object files | symbol table of build o [R16] |
| Thread-local block | 16,497 bytes | 16,497 bytes | build record of build o: memory size 0x004071 [R15] |
| Vector member `amx_qpack`, struct `amx_qpack_slot` | present | stay (empty vector) | 3.9 |

Build l (both patches) has three kernel functions, one `P`, and a thread-local block of 14,449 bytes [R15][R16].

## 5. Why the second `P` stays

Two C++ rules decide it.

- An explicit instantiation definition compiles the function in that translation unit. The standard text:
  "A class, function, variable, or member template specialization can be explicitly instantiated from its
  template." A line without `extern` is the definition form [R10].
- Each compiled function of a template has its own static variables. The standard text: "Each function template
  specialization instantiated from a template has its own copy of any static variable." A `thread_local` variable
  of block scope is static by rule [R10].

So line 253 of `amx_attn.cpp` creates the function for 16 heads, and this function owns a second `P`. No caller is
needed. `shape_ok` is not named in that file.

The evidence of an existing build:

- Build g holds no reference to the 16-head function of `weights_times_v_128x4`: 0 calls or jumps, 0 stored
  addresses, 0 relocation entries. It still holds the function (1,269 bytes) and both buffers `P` [R7][R8].
- A toy with the same structure shows the same: two instances, the 16-head one without a caller, thread-local
  block 4,096 bytes (two buffers) [R9].

## 6. The link rules

What the CMake files say [R11]:

- Every file is compiled with `-ffunction-sections` and `-fdata-sections`. Each function and each data object gets
  its own section. That makes a removal per function possible.
- The linker is lld 19 (`-fuse-ld=lld-19`).
- `src/CMakeLists.txt` calls `lto(rinzler)` and `gc_sections(safe rinzler)`. The two macros are meant to add
  `-flto=thin` (link-time optimization) and `-Wl,--gc-sections`.
- No visibility option is set.

What the build tree of build o really does [R12]:

- 0 of 496 compile commands hold `-flto`. 0 hold `-fvisibility`. 347 hold `-ffunction-sections` and
  `-fdata-sections`.
- The build plan `build.ninja` holds `--gc-sections` 0 times and `-flto` 0 times.
- The link line of rinzler: `-fuse-ld=lld-19 -gdwarf-4 -fno-omit-frame-pointer -gz --rtlib=compiler-rt
  --unwindlib=libunwind`.

The reason is the loop form of the two macros. They loop with `foreach(name IN LISTS ARGN)`. Inside a CMake macro
`ARGN` is not a variable, so this loop runs 0 times. The CMake manual says: "Since ARGN, ARGC, ARGV, ARGV0 etc. are
not variables, you will NOT be able to use commands like" this loop [R13]. A toy with CMake 3.22.1 (the version of
the build tree) confirms it: the loop body ran 0 times in the macro, and 2 times in a function [R13].

What this means:

- The linker loads the object file `amx_attn.cpp.o` from the archive `libtron.a`, because the state constructors
  refer to `available()` [R12][R16].
- Without `--gc-sections` lld keeps every section of a loaded object file. So the six kernel functions and both
  buffers `P` stay, with or without a caller. Build g and build o show this [R8][R16].
- Can lld drop an unreferenced thread-local object? Each `P` sits in its own section `.tbss.<name>` [R16], so the
  linker could drop one. With `--gc-sections` the linkers GNU ld 2.38 and gold 1.16 do drop the uncalled function
  and its buffer in a toy: the thread-local block falls from 4,096 to 2,048 bytes [R14]. For lld 19 this is not
  shown here: this machine has no lld.
- The link line of the nightly build (all models) was not read. See section 8.

## 7. One build for both CPUs

- The CPU check is the function `available()` in `amx_attn.cpp` [R2]:

```cpp
83    const char* off = std::getenv("TRON_AMX_DISABLE");
84    if (off != nullptr && std::strcmp(off, "1") == 0) return false;
87    __asm__ volatile("cpuid" : "=a"(a), "=b"(b), "=c"(c), "=d"(d) : "a"(7), "c"(0));
88    if (!((d >> 22) & 1) || !((d >> 24) & 1)) return false;
91    __asm__ volatile("xgetbv" : "=a"(xlo), "=d"(xhi) : "c"(0));
92    if ((xlo & (3u << 17)) != (3u << 17)) return false;
93    return syscall(SYS_arch_prctl, ARCH_REQ_XCOMP_PERM, xfeature_xtiledata) == 0;
106   static const bool ok = detect_and_request();
```

- It reads the variable `TRON_AMX_DISABLE`, then the CPUID feature bits 22 and 24 of leaf 7, then the register XCR0
  (bits 17 and 18: the operating system keeps the tile state), then it asks Linux for the permission. It runs once
  per process, at run time. It reads feature bits, not the vendor name.
- The compile option is `TRON_AMX_DISPATCH`. Its default is OFF. The preset `deb` (the released package) sets it ON
  [R11]. The CI text says: "the released package carries the kernels and selects them at run time only on hosts
  with AMX" [R18].
- One package is built (`make deb`, file `tron_*_amd64.deb`; "amd64" is the Debian name of the 64-bit x86
  architecture, for Intel and AMD CPUs) [R18].
- The CMake files hold no option per CPU vendor: a search for `march=`, `mtune=` and `znver` gives 0 hits there.
  The make file has one hit, a comment: "Every build compiles tron, pos, rinzler and the generated model code with
  the same explicit AVX-512 flag set (no -march=native), whatever the build host supports" [R18].
- With `TRON_AMX_DISPATCH` OFF the kernel file is not compiled and every `#ifdef` block is left out [R11]. That
  would be a second build.

## 8. Not shown here

- The frame of the attention function of Muse Glimmer in build o, and the frame byte of its score array. Its size
  is 10,119 bytes, as in build g [R16]. Check: `kernel-pair.py --a g=<build g> --b o=<build o> --cells "G L"`.
- The stack place of build o on the test machine. The place rule gives byte 4,032 when the frame is 9,408 bytes
  [R17]. Check: `sp-check.py` or the sampler on andoria-07.
- The decode perf of build o on the AMD machine. Check: the A/B run against build C.
- References to the kernel functions in the whole build o. The two model object files were read, not the linked
  build. Check: `v_refs.py` of the earlier check on build o.
- Whether lld 19 drops an unreferenced `.tbss` section with `--gc-sections`. Check: link the toy of [R14] with
  `clang++-19 -fuse-ld=lld-19 -Wl,--gc-sections` on the build machine and read PT_TLS.
- The link line of the nightly build (all models). The macros are the same source, so the same result is expected.
  Check: count `--gc-sections` in `gen-deb/build.ninja` of a package build.
- The test `t_amx_numerics` requires `eligible<bf16>(128, 4)` to be true (lines 170 and 171). With `return false`
  it cannot pass. The test targets were not built for build o (targets: runtron, rinzler) [R15].

## References

- [R1] tron commit 67a380d9c0, `h/tron/kernels/amx_attn_iface.hpp`: lines 150 to 152, 159 to 161, 169 to 176, 181,
  197 to 199, 237 to 242, 251 to 256, 260 to 261. Command: `git -C /home/jhan/workspace/tron show
  67a380d9c0:h/tron/kernels/amx_attn_iface.hpp`. Search: `git -C /home/jhan/workspace/tron grep -n -E
  'shape_ok|group_heads_ok|amx_eligible|amx_attn_h128g4|TRON_AMX_DISPATCH|TRON_AMX_DISABLE' 67a380d9c0`.
- [R2] same commit, `src/tron/kernels/amx_attn.cpp`: lines 80 to 94, 98 to 108, 110 to 122, 124 to 126, 144 to
  146, 183 to 198, 244 to 254.
- [R3] same commit, `h/tron/models/self_attention.hpp`: lines 253 to 261, 275 to 284, 476 to 479, 1528 to 1561,
  1627 to 1635, 1679 to 1700, 1732 to 1794, 1873 to 1897. A copy with these line numbers:
  `/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/gate-off-20261204/source/self_attention.pr.hpp`.
- [R4] `/home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202/patches/gate-return-false.patch`,
  `no-16-head-instantiations.patch`, `gate-line.patch`, `revert-1-gate-line.patch`.
- [R5] `/home/jhan/workspace/ai-runs/pr5022-bisect-20261202-build/swd-r1/gen/src/tron/h/tron/plugins/ingested_meta_models_Muse_Glimmer_30B.hpp`
  lines 32 to 34 and 91. tron commit 67a380d9c0, `h/tron/plugins/llama.hpp` lines 168 to 177, 214 and 1680, and
  `h/tron/models/kv_cache.hpp` lines 201 to 203. Registry
  `/home/jhan/workspace/intel-AMX/exec/pr5022-amxoff-ab-20261126/models.amxoff.yaml` lines 7 to 31.
- [R6] tron commit 67a380d9c0, `h/common/attributes.hpp` lines 24 and 75 to 78.
- [R7] `/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/asm-check-20261203/summary.md`: the
  tables "The attention function of Muse Glimmer", "The compiled functions of the PV kernel, and the thread-local
  buffers" and "Facts from the evidence of the checks".
- [R8] `.../asm-check-20261203/verify-q3-second-p/v4-refs-g.txt` and `v4-refs-all.txt`.
- [R9] `.../asm-check-20261203/q3-second-p/toy/toy-result.txt` (variant B).
- [R10] C++ working draft. [temp.explicit] paragraphs 1 and 2, [temp.fct.spec.general] paragraph 2, [dcl.stc]:
  stored pages in `.../asm-check-20261203/verify-q3-second-p/cxx-draft/`. [stmt.if] paragraph 2 and [expr.log.and]
  paragraph 1: https://eel.is/c++draft/stmt.if and https://eel.is/c++draft/expr.log.and, read 2026-12-04.
- [R11] tron commit 67a380d9c0: `CMakeLists.txt` lines 46, 126 to 145, 584 to 586. `src/CMakeLists.txt` lines 95
  to 112. `src/tron/CMakeLists.txt` lines 222 to 227, 266, 339 to 342, 348 to 361, 406 to 408. `CMakePresets.json`
  lines 18 to 27 and 57 to 70.
- [R12] Build tree `/home/jhan/workspace/ai-runs/pr5022-bisect-20261202-build/swd-r1/gen`: `compile_commands.json`
  (extract: `source/compile-commands-swd-r1.txt`), `build.ninja` lines 3170 to 3178 (extract:
  `source/link-rule-swd-r1.txt`), `CMakeFiles/rules.ninja` lines 301 to 302, `CMakeCache.txt` lines 277, 340, 409
  and 1025. Archive members: `ar t src/tron/libtron.a` and `ar t src/tron/libfull_scheduler_static.a`.
- [R13] `source/cmake-macro-toy/macro-argn.cmake` and `macro-argn.out`. CMake 3.22 manual, command `macro`,
  section "Argument Caveats": https://cmake.org/cmake/help/v3.22/command/macro.html, read 2026-12-04.
- [R14] `source/gc-toy/run-gc-toy.sh` and `gc-toy-result.txt` (g++ 11.4.0, GNU ld 2.38, gold 1.16).
- [R15] `/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/build/build-o.txt` line 17,
  `build-l.txt` line 17, `build-g.txt` line 17, `build-o.done`, `build-l.done`.
- [R16] Cross-check files in `source/`: `kernel-object-build-o.txt`, `kernel-object-build-l.txt`,
  `model-object-glimmer-build-o.txt`, `model-object-llama-build-o.txt`, `available-holders-glimmer-build-o.txt`,
  `available-holders-llama-build-o.txt` (tool `reloc_holders.py`), `build-o-amx-symbols.txt`,
  `attention-function-sizes.txt`.
- [R17] `/home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202/README.md` lines 638 to 650 (places of the
  builds) and 739 to 741 (pairs C to g, C to b, C to n).
- [R18] tron commit 67a380d9c0: `README.ci.md` lines 605 to 611, `GNUmakefile` lines 580 to 584 and 1163 to 1167,
  `.github/workflows/publish-deb.yml` lines 114 to 127, `.github/workflows/cmake-single-platform.yml` lines 353 to
  355.

`source/` stands for `/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/gate-off-20261204/source/`.

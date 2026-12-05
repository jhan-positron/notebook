# Desk read of the builds o and l (gate set to "return false"), before any run

Written 2026-12-04 07:17 UTC on the agent machine (claude-dev-eros). The desk read started at 06:52:07 UTC. No
build ran on a test machine for this file.

## The request of jhan (word for word)

> Please do one more text, when reverting block 1, instead of `return model_head_size == HEAD_SIZE_128 && (model_kv_mul == GROUP_HEADS_4 || model_kv_mul == 16);`, just do `return False;`. This basically tell compiler not to bring in Muse Glimmer AMX code at all, neither the data associated with it, right? E.g. the 2nd P. So we shall see no regression at AMD.
>
> But we will still cannot get rid off the code for AMD because we build one binary for both processors and cpuid read is at run time. Anyway, please do the above test to confirm my understanding

## Short version

- With `return false` in the gate, build o has no AMX code inside the attention function of Muse Glimmer. That function equals the one of the commit before the PR in all 1,771 instructions.
- The second buffer `P` stays in build o, and the thread-local block keeps 16,497 bytes. So the rule of the record puts the score array at byte 4,032 (the place of arm g, which lost 1.63 %), not at byte 1,984 (the place of the reference).
- Build l (the same change, and no explicit instantiation for 16 heads) has one `P`, a block of 14,449 bytes and the place of the reference. No run was made: the loss itself is not measured here.

## Words used here

- **tron**: the inference program under test. **rinzler**: its production server. **Build**: one compiled rinzler.
- **PR 5022**: the tron merge commit `67a380d9c0`. It lets the AMX code serve the model Muse Glimmer.
- **AMX**: the tile-matrix instructions of the Intel CPU. The AMD CPU has none.
- **Gate**: the compile-time function `shape_ok()` in `h/tron/kernels/amx_attn_iface.hpp`. It decides which model
  shapes get the AMX page code. `group_heads_ok()` is its helper, `eligible()` is its user.
- **Attention function**: the compiled function `apply_page_range` of one model shape, the copy that the test runs.
  The record tool `kernel-pair.py` finds it. Cell G is Muse Glimmer (16 query heads per key head). Cell L is
  llama-3.1-8b (4 query heads per key head), the second model of our builds.
- **AMX page code**: the part of the attention function that serves one page of stored keys with the AMX kernels.
- **AMX kernels**: the three functions `pack_q_group_128x4`, `qk_rowmajor_128x4` and `weights_times_v_128x4` in
  `src/tron/kernels/amx_attn.cpp`. PR 5022 made each a template with the head count (4 or 16) as its argument.
- **PV kernel**: `weights_times_v_128x4`. **`P`**: its thread-local buffer of 2,048 bytes. Each compiled function
  of the template has its own `P`. "Second `P`" means the `P` of the 16-head function.
- **Explicit instantiation**: a C++ statement that makes the compiler emit a template function for one argument.
  `amx_attn.cpp` holds six of them at its end (lines 245 to 254 of the PR commit) [Ref13].
- **Thread-local block**: the per-thread variables of a build (program header PT_TLS). Every thread gets one at the
  top of its stack.
- **Frame**: the stack memory of one call of the attention function. **Frame byte N**: the byte N bytes above the
  stack pointer. **`s_pages`**: the score array of one page. **`dot_q`**: the copy of the query vectors.
- **Loop per key token**: the loop of the attention function that `kernel-pair.py` finds behind the dot products.
- **glibc setting**: `GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes>` (512 by default). **Offset**: an
  address modulo 4,096 bytes (one memory page). **Arm**: one build with its environment in a test run.
- **Reference to a function**: a call, a jump, another 32-bit distance to its address, an 8-byte address value in a
  data section, or a relocation entry (a note for the loader to write an address).
- **`.symtab`**: the full symbol table of a build. **rip-relative operand**: an address that an instruction gives
  as a distance from itself.
- **Builds**: C = commit before the PR. D = the PR. g = PR without the gate line (the gate accepts 4 heads only).
  n = build g with one shared buffer. **o = PR with `return false` in `shape_ok`** (the test that jhan asked for).
  **l = build o without the three explicit instantiations for 16 heads** (an extra of the orchestrator).

## 1. State of the two builds

| Build | Marker | Start (UTC) | Compile and link ended (UTC) | Marker written (UTC) | Source change against the PR | Staged as |
|---|---|---|---|---|---|---|
| o | "ok" | 2026-12-04 06:44:33 | 06:49:59, after 326 s | 06:50:03 | 3 lines added, 1 removed, in 1 source file | `swdbuild.o-67a380d9` |
| l | "ok" | 2026-12-04 06:44:33 | 06:49:54, after 321 s | 06:49:59 | 5 lines added, 6 removed, in 2 source files | `swdbuild.l-67a380d9` |

- Both markers existed when the desk read started (06:52:07 UTC). No wait loop was needed [Ref1].
- Both builds come from the build machine sw-dev-01, with clang 19.1.7 and 29 build steps each [Ref1].
- The compiler output of each build holds 28 warnings. All 28 are "unused parameter" for the two parameters of
  `shape_ok` (14 compile steps, 2 warnings each). No line holds the word "error" [Ref2].

## 2. Identity and thread-local block

| Build | What | sha256 of rinzler | Size (bytes) | Thread-local block, PT_TLS memory (bytes) | Rounded up to 64 (bytes) |
|---|---|---|---|---|---|
| C | commit before PR 5022 | `ed403f1ec3e959197910ae8913583d22585131920f8985fac7f3084bdbe1994c` | 155,200,192 | 14,449 | 14,464 |
| D | PR 5022 | `c84f3bacabc40b83b7c65786afb925b35955259774589908c69654e9e1c6810d` | 155,262,368 | 16,497 | 16,512 |
| g | PR without the gate line | `c73d6bac9be825523a9e71d4005cce63243f4e4ad8133b8e39a557ef5bee9e4c` | 155,323,944 | 16,497 | 16,512 |
| n | build g with one shared buffer | `0ebc2e701f1028f722ef47296462886dddf3aa3dc56f85bc5e6433ce8f41541d` | 155,326,944 | 14,449 | 14,464 |
| **o** | PR with `return false` | `e977044844b727c0f4236c4f805ba228612db802f720fdaff2229210c34ed6db` | 155,271,248 | **16,497** | 16,512 |
| **l** | build o without the 16-head instantiations | `5aa7eda895568e5ce6ddf8f5ddd1f402082805293763240673f45ff39e2017ac` | 155,260,792 | **14,449** | 14,464 |

- The sha256, the size and the thread-local size of the builds o and l equal the build records `build-o.txt` and
  `build-l.txt`. Two tool sets gave the same values: Python `hashlib` with the record tool `tls_read.py`, and
  `sha256sum`, `stat` and `readelf -lW` [Ref3] [Ref4].

## 3. Thread-local buffers of the PV kernel, and the lists of thread-local symbols

| Build | Buffers of the PV kernel: name, template argument, offset in the block, size |
|---|---|
| C | `P`, no template, offset 5,696, 2,048 bytes |
| D | `P` of the 4-head function, offset 5,696, 2,048 bytes. `P` of the 16-head function, offset 7,744, 2,048 bytes |
| g | the same two as build D |
| n | `pv_weights_one_buffer`, offset 5,696, 2,048 bytes |
| **o** | **`P` of the 4-head function, offset 5,696, 2,048 bytes. `P` of the 16-head function, offset 7,744, 2,048 bytes** |
| **l** | **`P` of the 4-head function, offset 5,696, 2,048 bytes** |

The whole lists of thread-local symbols, every size, exact names [Ref5]:

| Pair | Symbols | Which symbols differ |
|---|---|---|
| o against g | 93 and 93 | none. Every name, size and offset is equal |
| o against D | 93 and 93 | 1 name: a 16-byte symbol of the Rust library tokio (`CURRENT_PARKER`) ends with another `.llvm.<number>`. Same size, same offset 15,432 |
| l against n | 92 and 92 | 2 names. At offset 5,696 build l holds `P` of the 4-head function, build n holds `pv_weights_one_buffer` (2,048 bytes each). The tokio symbol at offset 13,384 has another number |
| l against C | 92 and 92 | 2 names. At offset 5,696 build l holds `P` of the 4-head template function, build C holds `P` of the plain function (2,048 bytes each). The tokio symbol at offset 13,384 has another number |
| o against l | 93 and 92 | build o has 1 more: `P` of the 16-head function at offset 7,744. The 58 symbols behind it lie 2,048 bytes lower in build l. The 34 symbols in front of it keep their offset |

## 4. The compiled functions of the three AMX kernels, and who refers to them

Size of each compiled function in bytes [Ref3]:

| Build | `pack_q_group_128x4` | `qk_rowmajor_128x4` | `weights_times_v_128x4` | Symbols with the 16-head argument |
|---|---|---|---|---|
| C | 1 function: 3,838 | 1: 1,487 | 1: 706 | 0 |
| D | 2: 3,838 (4 heads), 8,332 (16 heads) | 2: 1,487 (4), 1,271 (16) | 2: 680 (4), 1,269 (16) | 4 (3 functions, 1 buffer) |
| g | the same as D | the same as D | the same as D | 4 |
| n | 2: 3,838 (4), 8,332 (16) | 2: 1,487 (4), 1,271 (16) | 2: 706 (4), 1,367 (16) | 3 (3 functions) |
| **o** | **2: 3,838 (4), 8,332 (16)** | **2: 1,487 (4), 1,271 (16)** | **2: 680 (4), 1,269 (16)** | **4 (3 functions, 1 buffer)** |
| **l** | **1: 3,838 (4)** | **1: 1,487 (4)** | **1: 680 (4)** | **0** |

- Build o keeps all six kernel functions of the PR, with the sizes of build D. Together they have 16,877 bytes
  (6,005 bytes for 4 heads, 10,872 bytes for 16 heads).
- Each of the six kernel functions of build o equals the one of build D in every instruction. The same holds
  against build g, and for the helpers `available`, `begin_region` and `end_region` [Ref17].
- The buffer `P` is a local variable of the PV kernel function (its symbol name starts with `_ZZ`, the mark of a
  variable inside a function). So no other function can name it.
- Build l has no symbol with the 16-head argument. The byte strings `weights_times_v_128x4ILm16E`,
  `qk_rowmajor_128x4ILm16E` and `pack_q_group_128x4ILm16E` occur 0 times in the whole build l [Ref6].
- Build l keeps the three kernel functions for 4 heads (6,005 bytes) and their buffer `P`.

References from other code, counted as the earlier check counted them for build g [Ref7]. Each cell: calls + jumps
+ other 32-bit distances / 8-byte address values in 22 data sections / relocation entries.

| Function | D | g | n | **o** | **l** |
|---|---|---|---|---|---|
| `pack_q_group_128x4<4>` | 3 + 0 + 0 / 0 / 0 | 3 + 0 + 0 / 0 / 0 | 3 + 0 + 0 / 0 / 0 | **0 + 0 + 0 / 0 / 0** | **0 + 0 + 0 / 0 / 0** |
| `pack_q_group_128x4<16>` | 3 + 0 + 0 / 0 / 0 | 0 | 0 | **0 + 0 + 0 / 0 / 0** | no such function |
| `qk_rowmajor_128x4<4>` | 3 + 0 + 0 / 0 / 0 | 3 + 0 + 0 / 0 / 0 | 3 + 0 + 0 / 0 / 0 | **0 + 0 + 0 / 0 / 0** | **0 + 0 + 0 / 0 / 0** |
| `qk_rowmajor_128x4<16>` | 3 + 0 + 0 / 0 / 0 | 0 | 0 | **0 + 0 + 0 / 0 / 0** | no such function |
| `weights_times_v_128x4<4>` | 3 + 0 + 0 / 0 / 0 | 3 + 0 + 0 / 0 / 0 | 3 + 0 + 0 / 0 / 0 | **0 + 0 + 0 / 0 / 0** | **0 + 0 + 0 / 0 / 0** |
| `weights_times_v_128x4<16>` | 3 + 0 + 0 / 0 / 0 | 0 | 0 | **0 + 0 + 0 / 0 / 0** | no such function |
| `available` (the test whether the CPU has AMX) | 12 calls | 9 calls | 9 calls | **6 calls** | **6 calls** |
| `begin_region` | 6 calls | 3 calls | 3 calls | **0** | **0** |
| `end_region` | 6 calls | 3 calls | 3 calls | **0** | **0** (see the note) |

- In build o none of the six kernel functions has a reference. In build g the three 4-head functions had 3 calls
  each, from the three copies of the attention function of llama-3.1-8b.
- The 6 calls of `available` in the builds o and l come from the constructors of `self_attention::state` (3 for
  Muse Glimmer, 3 for llama-3.1-8b). The source line is `facts.amx_available = amx_attn_h128g4::available();`
  (line 478 of `h/tron/models/self_attention.hpp`). It does not stand behind the gate [Ref13].
- Note: the search of 32-bit distances found one value in build l that points to `end_region` and is no call and no
  jump. It lies inside the instruction `tilestored [rax+rdi*1+0x800],tmm2` of the 4-head QK kernel. So it is a
  chance match of the byte search, not a reference [Ref8].

## 5. Symbols of the gate functions

| Build | `group_heads_ok` itself | `shape_ok` itself | `eligible` itself | Symbols with `group_heads_ok` inside another name |
|---|---|---|---|---|
| C | 0 | 0 | 0 | 0 |
| D, g | 0 | 0 | 0 | 8 (6 functions, 2 buffers) |
| n | 0 | 0 | 0 | 6 (6 functions) |
| **o** | **0** | **0** | **0** | **8 (6 functions, 2 buffers)** |
| **l** | **0** | **0** | **0** | **4 (3 functions, 1 buffer)** |

Counts are symbols of `.symtab` plus the dynamic symbol table (0 there in every build) [Ref3].

## 6. The attention function of Muse Glimmer

| Build | Address (modulo 64 / modulo 4,096) | Size (bytes) | Instructions | Frame (bytes) | `s_pages` at frame byte | `dot_q` at frame byte | Loop per key token (instructions) | Calls into `tron::amx_attn_h128g4` |
|---|---|---|---|---|---|---|---|---|
| C | 0x192dd80 (0 / 3,456) | 10,119 | 1,771 | 9,408 | 576 | 5,248 | 204 | 0 |
| D | 0x1931040 (0 / 64) | 13,181 | 2,316 | 13,824 | 1,472 | 9,664 | 207 | 6: `available`, `begin_region`, `pack_q_group_128x4<16>`, `qk_rowmajor_128x4<16>`, `weights_times_v_128x4<16>`, `end_region` |
| g | 0x19355c0 (0 / 1,472) | 10,119 | 1,771 | 9,408 | 576 | 5,248 | 204 | 0 |
| n | 0x19355c0 (0 / 1,472) | 10,119 | 1,771 | 9,408 | 576 | 5,248 | 204 | 0 |
| **o** | 0x1935440 (0 / 1,088) | **10,119** | **1,771** | **9,408** | **576** | **5,248** | **204** | **0** |
| **l** | 0x19353c0 (0 / 960) | **10,119** | **1,771** | **9,408** | **576** | **5,248** | **204** | **0** |

No build has an indirect call in this function. All three copies of the function (one per hardware layout) have
10,119 bytes in the builds o and l [Ref3].

Comparison with `kernel-pair.py` (cell G). Raw output: `exec/results/pr5022-bisect-20261202/build/kernel-pair-<pair>.txt` [Ref9].

| Pair | Result | File |
|---|---|---|
| o against g | equal: 1,771 of 1,771 instructions at all three masking levels. Dot-product block equal (23 instructions). Loop per key token 204 and 204 instructions | `kernel-pair-o-g.txt` |
| o against C | equal: 1,771 of 1,771 instructions at all three masking levels | `kernel-pair-o-C.txt` |
| o against D | different: 1,771 against 2,316 instructions, frame 9,408 against 13,824 bytes, 1,835 differing lines at the loosest level. Dot-product block equal (23 instructions). Loop per key token 204 against 207 instructions | `kernel-pair-o-D.txt` |
| l against n | equal: 1,771 of 1,771 instructions at all three masking levels | `kernel-pair-l-n.txt` |
| l against C | equal: 1,771 of 1,771 instructions at all three masking levels | `kernel-pair-l-C.txt` |
| o against l | equal: 1,771 of 1,771 instructions at all three masking levels | `kernel-pair-o-l.txt` |

## 7. The attention function of llama-3.1-8b (the copy of cell L)

| Build | Address modulo 64 | Size (bytes) | Instructions | Frame (bytes) | `s_pages` at frame byte | Loop per key token (instructions) | Calls into `tron::amx_attn_h128g4` |
|---|---|---|---|---|---|---|---|
| C | 48 | 12,920 | 2,264 | 10,688 | 2,432 | 235 | 6 (the kernels of the commit before the PR) |
| D | 32 | 12,962 | 2,258 | 10,752 | 2,496 | 237 | 6: `available`, `begin_region`, the three kernels for 4 heads, `end_region` |
| g | 16 | 12,962 | 2,258 | 10,752 | 2,496 | 237 | 6, the same as D |
| n | 16 | 12,962 | 2,258 | 10,752 | 2,496 | 237 | 6, the same as D |
| **o** | 0 | **9,528** | **1,692** | **2,432** | **576** | **231** | **0** |
| **l** | 48 | **9,528** | **1,692** | **2,432** | **576** | **231** | **0** |

- With `return false` the llama function loses its AMX page code too. It is 3,434 bytes smaller, and its frame is
  8,320 bytes smaller.
- `kernel-pair.py` for cell L: o against l is equal in all 1,692 instructions. g against D is equal in all 2,258
  instructions. o against g is different (1,504 differing lines at the loosest level) [Ref10].
- So build o differs from build g outside the attention function of Muse Glimmer: in the attention function of
  llama-3.1-8b.

## 8. The whole code

`text-compare.py` of the record [Ref11]:

| Pair | `.text` (code) | `.rodata` (constant data) |
|---|---|---|
| o against g | sizes differ: 36,078,800 and 36,092,240 bytes (build o is 13,440 bytes smaller) | 4,179,893 bytes each, 1,934,692 differ (46.3 %) in 3,158 places |
| l against n | sizes differ: 36,067,920 and 36,092,368 bytes (build l is 24,448 bytes smaller) | 4,179,893 bytes each, 2,386,411 differ (57.1 %) in 2,512 places |
| o against l | sizes differ: 36,078,800 and 36,067,920 bytes (build l is 10,880 bytes smaller) | 4,179,893 bytes each, 2,369,291 differ (56.7 %) in 2,502 places |

The tool gives no count for sections of another size. So every function was compared as instructions, with the
call and jump targets by name and the rip-relative distances cut (my tool `desk-disasm.py`, one objdump run over
the code of each build) [Ref12]:

| Pair | Matched function symbols | Equal in size and in every instruction | Functions that differ | Functions in one build only |
|---|---|---|---|---|
| o against g | 81,333 | 81,330 | 3: the three copies of the attention function of llama-3.1-8b (9,528 against 12,962 bytes) | 5 in g only: helpers of the AMX page code of llama (`tron_abort<...>`, `spdlog::logger::log_<...>`, three `std::vector<...>` functions of 703 bytes) |
| l against n | 81,330 | 81,326 | 4: the three llama copies, and the 4-head PV kernel (680 against 706 bytes, the kernel of build n uses the shared buffer) | 8 in n only: the 5 helpers above and the three 16-head kernels |
| o against l | 81,330 | 74,207 | 7,123: same size and same instruction count. Every differing line differs only in a constant that is 2,048 bytes apart (7,116 function pairs checked line by line, 7,398 lines). These are the offsets of thread-local variables in front of the second `P` | 3 in o only: the three 16-head kernels |

How far the code moved [Ref12]:

| Pair | Start of the attention function of Muse Glimmer | Start of its loop per key token | Address of the loop modulo 64 |
|---|---|---|---|
| o against g | build o is 384 bytes lower (modulo 64: 0, modulo 4,096: 384) | 384 bytes lower (modulo 64: 0, modulo 4,096: 384) | 46 in both |
| l against n | build l is 512 bytes lower (modulo 64: 0, modulo 4,096: 512) | 512 bytes lower (modulo 64: 0, modulo 4,096: 512) | 46 in both |
| o against l | build l is 128 bytes lower (modulo 64: 0, modulo 4,096: 128) | 128 bytes lower (modulo 64: 0, modulo 4,096: 128) | 46 in both |

- The code of build o starts 384 bytes lower than the code of build g. Three sections in front of the code are
  smaller in build o: `.gcc_except_table` by 144 bytes, `.eh_frame_hdr` by 40 bytes, `.eh_frame` by 232 bytes.
  They hold the unwind data of the functions (the data that an exception needs to leave a function) [Ref12].
- All 10,297 function symbols with `Muse_Glimmer` in the name moved by a multiple of 64 bytes, in all three pairs.
- Other functions moved by a distance that is not a multiple of 64 bytes. They lie behind the code that changed
  its size [Ref12]:
  - o against g: 22,633 symbols are 48 bytes off modulo 64 (19,768 Rust functions, 2,688 library functions, 147
    llama functions, 30 other tron functions). 2,304 symbols are 16 bytes off (1,962 other tron functions, 334
    llama functions, 8 library functions).
  - l against n: 5,417 symbols are 16 bytes off (4,592 other tron functions). 2,304 symbols are 32 bytes off
    (1,962 other tron functions).
  - o against l: 30,354 symbols are 48 bytes off (19,768 Rust functions, 6,584 other tron functions, 2,732 library
    functions, 1,270 llama functions).
  - Which of these functions run while Muse Glimmer decodes is not shown.

## 9. Predicted places at the glibc setting 3968

The rule of the record, as `places.py` and `frame-read.py` hold it:
stack pointer offset = (64 − thread-local block rounded up to 64 − (setting − 512) − frame) mod 4,096. Array offset
= (stack pointer offset + frame byte of the array) mod 4,096 [Ref14].

| Arm | Build | Thread-local block (bytes) | Frame (bytes) | Stack pointer offset | `s_pages` offset | `dot_q` offset | The same three offsets as |
|---|---|---|---|---|---|---|---|
| **o** | PR with `return false` | 16,497 | 9,408 | **3,456** | **4,032** | **512** | arms g, T, Q |
| **p** | a second copy of build o | 16,497 | 9,408 | **3,456** | **4,032** | **512** | arms g, T, Q |
| **l** | build o without the 16-head instantiations | 14,449 | 9,408 | **1,408** | **1,984** | **2,560** | arms C, n |

- Arms o and p: (64 − 16,512 − (3,968 − 512) − 9,408) mod 4,096 = −29,312 mod 4,096 = 3,456. `s_pages`: (3,456 +
  576) mod 4,096 = 4,032. `dot_q`: (3,456 + 5,248) mod 4,096 = 512.
- Arm l: (64 − 14,464 − (3,968 − 512) − 9,408) mod 4,096 = −27,264 mod 4,096 = 1,408. `s_pages`: (1,408 + 576) mod
  4,096 = 1,984. `dot_q`: (1,408 + 5,248) mod 4,096 = 2,560.
- The record measured these places for the earlier arms with a sampler run: g, T and Q at 3,456 / 4,032 / 512, C
  and n at 1,408 / 1,984 / 2,560 (file `andoria-07/places.json`) [Ref14].
- The places of the arms o, p and l are predictions. They are not measured. The sampler run of each arm shows them.

## 10. Check of the prediction of the orchestrator

| Point of the prediction | Verdict | The number |
|---|---|---|
| In build o the attention function of Muse Glimmer equals that of build g | confirmed | 1,771 of 1,771 instructions equal at all three masking levels, 10,119 bytes each |
| It has no AMX page code, and its frame has 9,408 bytes | confirmed | 0 calls into `tron::amx_attn_h128g4`, frame 9,408 bytes |
| The second `P` stays in build o | confirmed | `P` of the 16-head function at offset 7,744, 2,048 bytes. The 16-head PV kernel has 1,269 bytes and 0 references |
| The thread-local block of build o stays 16,497 bytes | confirmed | 16,497 bytes |
| The score array of build o stays at byte 4,032 at the glibc setting 3968 | confirmed as a prediction of the rule, not measured | stack pointer offset 3,456, `s_pages` 4,032, `dot_q` 512 |
| The loss of build o is about that of build g (−1.63 %), not zero | not shown at the desk | Same place and same attention function as arm g. The record gives −1.63 % for the pair C to g (interval −1.89 to −1.37) [Ref15]. The counted run of arm o shows the loss |
| In build l the second `P` is gone, the block has 14,449 bytes | confirmed | 14,449 bytes, 0 symbols with the 16-head argument |
| The place of build l is that of the reference (byte 1,984) | confirmed as a prediction of the rule, not measured | stack pointer offset 1,408, `s_pages` 1,984, `dot_q` 2,560 |

## 11. What the desk read says to each part of jhan's understanding

- **"tell compiler not to bring in Muse Glimmer AMX code at all"**: this holds for the attention function. It does
  not hold for the build. The six AMX kernel functions (16,877 bytes) stay in build o, with no reference to any of
  them. The explicit instantiations at the end of `amx_attn.cpp` make the compiler emit them. They do not depend
  on `shape_ok`.
- **"neither the data associated with it ... e.g. the 2nd P"**: this does not hold. The second `P` stays (2,048
  bytes at offset 7,744), and the thread-local block keeps 16,497 bytes.
- **"So we shall see no regression at AMD"**: the desk read predicts the stack place of arm g for build o. The
  record measured −1.63 % at that place. So the desk read predicts a loss of about that size, not zero. Only the
  run can show it. Build l is the build for which the desk read predicts the place of the reference.
- **"we will still cannot get rid off the code for AMD ... cpuid read is at run time"**: no test of this file
  covers this. One fact fits it: in build D the attention function of Muse Glimmer holds the AMX page code and one
  call of `available`, the run-time test of the CPU.

## 12. Surprises (facts that the prediction did not name)

1. **Build o changes llama-3.1-8b too.** Its attention function loses the AMX page code (12,962 to 9,528 bytes,
   frame 10,752 to 2,432 bytes). So no kernel function has a caller in build o, also not the three for 4 heads.
   The patch comment says this. The prediction did not.
2. **Code addresses moved.** The attention function of Muse Glimmer starts 384 bytes lower in build o than in
   build g, and 512 bytes lower in build l than in build n. Both distances are multiples of 64 bytes. Modulo 4,096
   the code address differs. Many functions behind the llama code moved by 16, 32 or 48 bytes modulo 64 (section
   8). The record names such a move as one of three possible causes of a small difference that it could not
   separate (pair D to h, −0.30 % over 8 passes) [Ref18].
3. **One run-time call of the AMX code stays in the builds o and l:** `available()` in the constructors of
   `self_attention::state`, 6 calls. `begin_region` and `end_region` stay as functions without a caller.
4. **Build l still holds AMX kernels:** the three functions for 4 heads (6,005 bytes, no reference) and one `P`.
   Its thread-local block equals that of build C in size and in every offset.
5. **The compiler warned 28 times per build,** every time about an unused parameter of `shape_ok`. Nothing else.
6. **The constant data section has the same size in the builds o, g, l and n, and about half of its bytes
   differ.** The attention function of Muse Glimmer has 77 instructions with a rip-relative operand. None of them
   loads a 64-byte vector. In build o against build g, 59 of the 75 targets in `.rodata` have the same address,
   and 16 moved by 89 to 128 bytes. The data sections behind the code start 13,824 bytes lower in build o than in
   build g (modulo 64: 0, modulo 4,096: 1,536) [Ref16].
7. **A fact that is not new with these builds:** 47 Rust functions of the builds from sw-dev-01 differ from the
   builds C and D (built on delphi-3b35) in a constant. Two sampled functions differ by 38 in a length value.
   Hypothesis, not tested: the length of a source path of the build tree. The check: the strings that these
   constants describe, in both builds [Ref12].

## 13. Not done, not shown

- No run on a test machine. The stack places of the arms o, p and l are not measured, and no decode perf number of
  these builds exists. The sampler run and the counted passes show both.
- The loss of build o is not shown. Section 10 gives the prediction and its source.
- Which of the functions that moved modulo 64 bytes run while Muse Glimmer decodes is not shown. The check: a
  profile of a run, read against the symbol addresses of both builds.
- The debug data of the builds was not read. The agent machine has binutils 2.38, which cannot read the debug data
  of clang 19.
- The byte search for references is no disassembly. A call through a pointer that is computed at run time would
  not be found. The attention functions hold 0 indirect calls (sections 6 and 7).
- `asm-check.py` was not run. Its functions were reused by import.
- That the second `P` of build o is never written during a run is not tested. It follows from two facts of section
  4: only the 16-head PV kernel can name it, and that kernel has no reference. The check: a watchpoint on the
  buffer during a run.

## 14. Commands

All commands ran on the agent machine, one heavy command at a time. `R` = `exec/pr5022-bisect-20261202` (the
record tools). `D` = `exec/results/pr5022-bisect-20261202/gate-off-20261204/desk` (this folder). `B` =
`exec/results/pr5022-bisect-20261202/build`. `ST` = `/home/jhan/workspace/ai-runs/pr5022-bisect-20261202-stage/unpacked`.
`U` = `/home/jhan/workspace/ai-runs/amd-regress-20261127-debs/unpacked`. `<o>` = `ST/swdbuild.o-67a380d9/opt/positron/bin/rinzler`,
and the same form for l, g, n. `<C>` = `U/b35build.a-1a7e0b63/opt/positron/bin/rinzler`. `<D>` = `U/b35build.b-67a380d9/opt/positron/bin/rinzler`.

```
python3 -B D/desk.py D/desk-facts.json o=<o> l=<l> g=<g> n=<n> C=<C> D=<D>
python3 -B D/desk-tables.py D/desk-facts.json > D/desk-tables.txt
sha256sum <o>; stat -c %s <o>; readelf -lW <o>           (and the same for l)   > D/identity-check.txt
python3 -B R/kernel-pair.py --a o=<o> --b g=<g> --cells G > B/kernel-pair-o-g.txt
        (and the pairs o C, o D, l n, l C, o l)
python3 -B R/kernel-pair.py --a o=<o> --b g=<g> --cells L --show 20 > D/kernel-pair-cellL-o-g.txt
        (and the pairs o C, o D, l n, l C, o l, g D)
python3 -B D/desk-compare.py D/desk-facts.json o=<o> g=<g> --json D/symbol-compare-o-g.json > D/symbol-compare-o-g.txt
        (and the pairs o D, l n, l C, o l)
python3 -B R/text-compare.py o=<o> g=<g> > D/text-compare-o-g.txt      (and l n, o l)
python3 -B D/desk-disasm.py read o <o> <scratch>/disasm-o.json          (and l, g, n, C, D; log D/disasm-read.log)
python3 -B D/desk-disasm.py compare <scratch>/disasm-o.json <scratch>/disasm-g.json --show 30 > D/code-compare-o-g.txt
        (and the pairs l n, o l, o D, l C, g D, n g)
python3 -B D/desk-tls-diff.py <scratch>/disasm-o.json <scratch>/disasm-l.json 2048 > D/tls-diff-o-l.txt
python3 -B D/desk-kernel-functions.py <scratch> o:D o:g l:D l:o l:C l:n > D/kernel-functions-compare.txt
python3 -B R/frame-read.py --setting 3968 o=<o> l=<l> g=<g> n=<n> C=<C> D=<D> T=<T> S=<S> > D/frame-read-3968.txt
python3 -B D/desk-places.py exec/results/pr5022-bisect-20261202/andoria-07/places.json --json D/places-gate-off.json > D/places-gate-off.txt
python3 -B D/desk-rip-targets.py o=<o> g=<g> >> D/rip-targets.txt      (and l n, o l, l C)
size -A <o> > D/size-A-o.txt                                            (and l, g, n)
grep -a -o -F "weights_times_v_128x4ILm16E" <l> | wc -l                 (and the other names of section 4)
grep -c 'warning:' B/build-o-ninja.log; grep -o "\[-W[a-z0-9-]*\]" B/build-o-ninja.log | sort | uniq -c   (and l)
git -C /home/jhan/workspace/tron show 67a380d9c0:src/tron/kernels/amx_attn.cpp | sed -n 180,256p
git -C /home/jhan/workspace/tron grep -n -E "amx_attn_h128g4::available\(\)|amx_available" 67a380d9c0 -- h src
```

`<scratch>` is the scratch folder of the agent session. The six files `disasm-<letter>.json` there have 21 MB
each. They are not kept in the record. The command `desk-disasm.py read` writes them again in 14 s per build.

## 15. References

- [Ref1] `exec/results/pr5022-bisect-20261202/build/build-o.done`, `build-l.done`, `build-o.log`, `build-l.log`,
  `chain-r1.log`, `chain-r2.log`, `build-o.diff`, `build-l.diff`.
- [Ref2] `exec/results/pr5022-bisect-20261202/build/build-o-ninja.log` and `build-l-ninja.log` (207 lines each).
- [Ref3] `desk-facts.json` (written by `desk.py`) and `desk-tables.txt` (written by `desk-tables.py`), in this
  folder.
- [Ref4] `identity-check.txt` in this folder. `exec/results/pr5022-bisect-20261202/build/build-o.txt` and
  `build-l.txt`.
- [Ref5] `tls-symbol-diff.txt` and `symbol-compare-<pair>.txt` in this folder.
- [Ref6] The `grep -a -o -F` commands of section 14. Their output is not kept in a file.
- [Ref7] The earlier check: `exec/results/pr5022-bisect-20261202/asm-check-20261203/verify-q3-second-p/v_refs.py`
  and `v4-refs-g.txt`. This read: function `references()` of `desk.py`, table 6 of `desk-tables.txt`.
- [Ref8] `reference-other-hits.txt` in this folder.
- [Ref9] `exec/results/pr5022-bisect-20261202/build/kernel-pair-o-g.txt`, `kernel-pair-o-C.txt`,
  `kernel-pair-o-D.txt`, `kernel-pair-l-n.txt`, `kernel-pair-l-C.txt`, `kernel-pair-o-l.txt`.
- [Ref10] `kernel-pair-cellL-<pair>.txt` in this folder (7 pairs).
- [Ref11] `text-compare-o-g.txt`, `text-compare-l-n.txt`, `text-compare-o-l.txt` in this folder.
- [Ref12] `code-compare-<pair>.txt`, `disasm-read.log`, `tls-diff-o-l.txt`, `symbol-compare-<pair>.txt`,
  `sections-diff.txt`, `shifted-ranges.txt` in this folder.
- [Ref13] tron commit `67a380d9c0`: `src/tron/kernels/amx_attn.cpp` lines 183 to 254 (the PV kernel with `P` at
  line 198, the explicit instantiations at lines 245 to 254), `h/tron/kernels/amx_attn_iface.hpp` lines 150 to 176
  (the gate functions), `h/tron/models/self_attention.hpp` line 478 (the call of `available` in the constructor)
  and lines 1535 to 1538 (the use of `eligible` in the attention function).
- [Ref14] `frame-read-3968.txt`, `places-gate-off.txt`, `places-gate-off.json` in this folder. The rule:
  `exec/pr5022-bisect-20261202/places.py` and `frame-read.py`. The measured places of the earlier arms:
  `exec/results/pr5022-bisect-20261202/andoria-07/places.json`.
- [Ref15] `exec/pr5022-bisect-20261202/README.md`, line 739 (table "Revert runs: passes 501 to 504", row "C to g").
- [Ref16] `text-compare-o-g.txt`, `rodata-diff.txt`, `rip-targets.txt`, `sections-diff.txt` in this folder.
- [Ref17] `kernel-functions-compare.txt` in this folder (written by `desk-kernel-functions.py`).
- [Ref18] `exec/pr5022-bisect-20261202/README.md`, lines 1208 to 1213 and 1318 to 1321 (build h is not a copy of
  the PR build; the cause of the pair D to h is not known).

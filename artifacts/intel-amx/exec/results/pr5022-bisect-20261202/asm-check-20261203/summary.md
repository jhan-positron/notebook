# Check of the compiled builds: the facts, measured again

Written by `exec/pr5022-bisect-20261202/asm-check.py` on 2026-12-04 02:22:39 UTC on the machine claude-dev-eros. Every measured number
equals the verified result of the checks of 2026-12-03 (180 comparisons, 0 differences).

Words: a build = one compiled rinzler (the tron server). Gate functions = `group_heads_ok`, `shape_ok` and
`eligible`, the compile-time condition that decides which model shapes get the AMX code (AMX = the tile-matrix
instructions of the Intel CPU). Attention function = the compiled function `apply_page_range` for the shape of Muse
Glimmer. Frame = the stack memory of one call of it. Thread-local block = the per-thread variables of a build
(program header PT_TLS). `.symtab` = the full symbol table of a build. `.dynsym` = its dynamic symbol table: the names
that the build takes from shared libraries or offers to them. PV kernel = `weights_times_v_128x4`. QK kernel = `qk_rowmajor_128x4`. `P` = the thread-local
buffer of the PV kernel.

## The 12 builds

| Build | What it is | sha256 (first 16 digits) | Size (bytes) | Thread-local block (bytes) |
|---|---|---|---|---|
| C | our build (2 models), commit before PR 5022 (the reference) | `ed403f1ec3e95919` | 155,200,192 | 14,449 |
| D | our build (2 models), PR 5022 | `c84f3bacabc40b83` | 155,262,368 | 16,497 |
| S | test build: commit before the PR + gate line, one-line test form | `891c56b0df0fb469` | 155,342,768 | 14,449 |
| T | test build: commit before the PR + plain second buffer | `075a6d8693856d46` | 155,295,616 | 16,497 |
| U | test build: commit before the PR + both changes | `3fef38c9aaa1e966` | 155,342,896 | 16,497 |
| j | test build: commit before the PR + gate line in the code form of the PR | `891c56b0df0fb469` | 155,342,768 | 14,449 |
| g | revert build: PR without the gate line | `c73d6bac9be82552` | 155,323,944 | 16,497 |
| b | revert build: PR with one buffer P | `c43cafaec1012c27` | 155,365,584 | 14,449 |
| n | revert build: PR without the gate line, with one buffer P | `0ebc2e701f1028f7` | 155,326,944 | 14,449 |
| h | revert build: PR without block 3 (transpose loop in the source file) | `34819ee90b104c95` | 155,359,688 | 16,497 |
| f | revert build: PR without block 4 (zero fill put back) | `b8e49fd6e7ee024c` | 155,357,184 | 16,497 |
| m | revert build: PR without block 5 (copy put back) | `4774f9f9f840d5d5` | 155,357,840 | 16,497 |

## Symbols of the gate functions

Columns 2 to 4: symbols whose name starts with the name of the function itself, in `.symtab` + `.dynsym`. Columns 5
and 6: symbols of `.symtab` that hold `group_heads_ok` only inside the constraint (the requires clause) of another
name.

| Build | `group_heads_ok` itself | `shape_ok` itself | `eligible` itself | In a constraint: functions | In a constraint: thread-local objects | Entries of `.symtab` | Entries of `.dynsym` |
|---|---|---|---|---|---|---|---|
| C | 0 + 0 | 0 + 0 | 0 + 0 | 0 | 0 | 139,020 | 876 |
| D | 0 + 0 | 0 + 0 | 0 + 0 | 6 | 2 | 139,027 | 876 |
| S | 0 + 0 | 0 + 0 | 0 + 0 | 0 | 0 | 139,023 | 876 |
| T | 0 + 0 | 0 + 0 | 0 + 0 | 0 | 0 | 139,021 | 876 |
| U | 0 + 0 | 0 + 0 | 0 + 0 | 0 | 0 | 139,024 | 876 |
| j | 0 + 0 | 0 + 0 | 0 + 0 | 0 | 0 | 139,023 | 876 |
| g | 0 + 0 | 0 + 0 | 0 + 0 | 6 | 2 | 139,024 | 876 |
| b | 0 + 0 | 0 + 0 | 0 + 0 | 6 | 0 | 139,026 | 876 |
| n | 0 + 0 | 0 + 0 | 0 + 0 | 6 | 0 | 139,023 | 876 |
| h | 0 + 0 | 0 + 0 | 0 + 0 | 6 | 2 | 139,027 | 876 |
| f | 0 + 0 | 0 + 0 | 0 + 0 | 6 | 2 | 139,027 | 876 |
| m | 0 + 0 | 0 + 0 | 0 + 0 | 6 | 2 | 139,027 | 876 |

## The attention function of Muse Glimmer (found and read with the code of `kernel-pair.py`)

Frame byte = bytes from the stack pointer. `s_pages` = the score array of the normal path. `dot_q` = the copies of the
query vectors. The loop per key token is a count of the compiled loop, not of executed instructions.

| Build | Size (bytes) | Instructions | Frame (bytes) | `s_pages` at frame byte | `dot_q` at frame byte | Loop per key token (instructions) | Direct calls | Calls into `tron::amx_attn_h128g4` | Names of these calls |
|---|---|---|---|---|---|---|---|---|---|
| C | 10,119 | 1,771 | 9,408 | 576 | 5,248 | 204 | 36 | 0 | none |
| D | 13,181 | 2,316 | 13,824 | 1,472 | 9,664 | 207 | 55 | 6 | `available`, `begin_region`, `pack_q_group_128x4<16>`, `qk_rowmajor_128x4<16>`, `weights_times_v_128x4<16>`, `end_region` |
| S | 13,239 | 2,328 | 13,824 | 1,472 | 9,664 | 208 | 56 | 6 | `available`, `begin_region`, `pack_q_group_128x4`, `qk_rowmajor_128x4`, `weights_times_v_128x4`, `end_region` |
| T | 10,119 | 1,771 | 9,408 | 576 | 5,248 | 204 | 36 | 0 | none |
| U | 13,239 | 2,328 | 13,824 | 1,472 | 9,664 | 208 | 56 | 6 | `available`, `begin_region`, `pack_q_group_128x4`, `qk_rowmajor_128x4`, `weights_times_v_128x4`, `end_region` |
| j | 13,239 | 2,328 | 13,824 | 1,472 | 9,664 | 208 | 56 | 6 | `available`, `begin_region`, `pack_q_group_128x4`, `qk_rowmajor_128x4`, `weights_times_v_128x4`, `end_region` |
| g | 10,119 | 1,771 | 9,408 | 576 | 5,248 | 204 | 36 | 0 | none |
| b | 13,181 | 2,316 | 13,824 | 1,472 | 9,664 | 207 | 55 | 6 | `available`, `begin_region`, `pack_q_group_128x4<16>`, `qk_rowmajor_128x4<16>`, `weights_times_v_128x4<16>`, `end_region` |
| n | 10,119 | 1,771 | 9,408 | 576 | 5,248 | 204 | 36 | 0 | none |
| h | 13,181 | 2,316 | 13,824 | 1,472 | 9,664 | 207 | 55 | 6 | `available`, `begin_region`, `pack_q_group_128x4<16>`, `qk_rowmajor_128x4<16>`, `weights_times_v_128x4<16>`, `end_region` |
| f | 13,207 | 2,320 | 13,824 | 1,472 | 9,664 | 208 | 56 | 6 | `available`, `begin_region`, `pack_q_group_128x4<16>`, `qk_rowmajor_128x4<16>`, `weights_times_v_128x4<16>`, `end_region` |
| m | 13,213 | 2,324 | 13,824 | 1,472 | 9,664 | 207 | 55 | 6 | `available`, `begin_region`, `pack_q_group_128x4<16>`, `qk_rowmajor_128x4<16>`, `weights_times_v_128x4<16>`, `end_region` |

No build has an indirect call in the attention function.

## The compiled functions of the PV kernel, and the thread-local buffers

| Build | Compiled functions of `weights_times_v_128x4` | Size of each (bytes), with the template argument | Buffers: name, offset in the thread-local block, size (bytes) |
|---|---|---|---|
| C | 1 | 706 (no template) | `P` at 5,696, 2,048 |
| D | 2 | 680 (4 heads), 1,269 (16 heads) | `P` of the 4-head function at 5,696, 2,048; `P` of the 16-head function at 7,744, 2,048 |
| S | 1 | 706 (no template) | `P` at 5,696, 2,048 |
| T | 1 | 713 (no template) | `P` at 5,696, 2,048; `P_second` at 7,744, 2,048 |
| U | 1 | 713 (no template) | `P` at 5,696, 2,048; `P_second` at 7,744, 2,048 |
| j | 1 | 706 (no template) | `P` at 5,696, 2,048 |
| g | 2 | 680 (4 heads), 1,269 (16 heads) | `P` of the 4-head function at 5,696, 2,048; `P` of the 16-head function at 7,744, 2,048 |
| b | 2 | 706 (4 heads), 1,367 (16 heads) | `pv_weights_one_buffer` at 5,696, 2,048 |
| n | 2 | 706 (4 heads), 1,367 (16 heads) | `pv_weights_one_buffer` at 5,696, 2,048 |
| h | 2 | 680 (4 heads), 1,269 (16 heads) | `P` of the 4-head function at 5,696, 2,048; `P` of the 16-head function at 7,744, 2,048 |
| f | 2 | 680 (4 heads), 1,269 (16 heads) | `P` of the 4-head function at 5,696, 2,048; `P` of the 16-head function at 7,744, 2,048 |
| m | 2 | 680 (4 heads), 1,269 (16 heads) | `P` of the 4-head function at 5,696, 2,048; `P` of the 16-head function at 7,744, 2,048 |

## The compiled functions of the QK kernel

| Build | Compiled functions of `qk_rowmajor_128x4` | Size of each (bytes), with the template argument |
|---|---|---|
| C | 1 | 1,487 (no template) |
| D | 2 | 1,487 (4 heads), 1,271 (16 heads) |
| S | 1 | 1,487 (no template) |
| T | 1 | 1,487 (no template) |
| U | 1 | 1,487 (no template) |
| j | 1 | 1,487 (no template) |
| g | 2 | 1,487 (4 heads), 1,271 (16 heads) |
| b | 2 | 1,487 (4 heads), 1,271 (16 heads) |
| n | 2 | 1,487 (4 heads), 1,271 (16 heads) |
| h | 2 | 1,487 (4 heads), 1,487 (16 heads) |
| f | 2 | 1,487 (4 heads), 1,271 (16 heads) |
| m | 2 | 1,487 (4 heads), 1,271 (16 heads) |

## Build S against build j, byte for byte

- sha256 of build S: `891c56b0df0fb46918a507b2f88d66e5c93ae1ee2cef8c758fb0626d6bf106e0`
- sha256 of build j: `891c56b0df0fb46918a507b2f88d66e5c93ae1ee2cef8c758fb0626d6bf106e0`
- Size: 155,342,768 bytes each. Bytes compared: 155,342,768. Differing bytes: none.
- Result: the two builds are equal byte for byte.

## Facts from the evidence of the checks (not measured again by this script)

The script checked that every evidence file holds the text that carries the value. The paths are folders of
`exec/results/pr5022-bisect-20261202/asm-check-20261203` unless they start with a slash.

| Value | Unit | Sentence that the fact supports | Evidence files |
|---|---|---|---|
| 1 | call of available() per call of the attention function | With the gate line the attention function of Muse Glimmer calls available() (the test whether the CPU has AMX) once per call, on every CPU. Note: This script counts the same call in every build (summary.json, key attention_function.calls_into_amx_namespace of each build). | `critic/c4_frame_guard_blob.txt` |
| 128 | bytes per call of the attention function (2 stores of 64 bytes) | With the gate line the attention function fills the 128-byte bitset amx_packed with zeros at every call, on every CPU. Note: The listing part of build C in the same file shows no such store. | `verify-q1-gate-asm/v6-guard-extra.txt`, `q1-gate-asm/src-67a380d9c0-self_attention.hpp.txt` |
| 1 | byte store per call of the attention function | The attention function stores the result of available() in one byte of its frame. | `verify-q1-gate-asm/v6-guard-extra.txt` |
| 1 | byte compare per call of the attention function | At its exit the attention function tests the stored byte once more, in front of the call of end_region. | `verify-q1-gate-asm/v6-guard-extra.txt` |
| 1 | byte compare per query token and page | Per query token and page the attention function tests the stored byte once. Note: That this instruction runs once per query token and page is the reading of the verifier of the check q1-gate-asm (workflow-result.json). | `verify-q1-gate-asm/v6-guard-D.txt` |
| 1 | pointer test per query token and page | Per query token and page the attention function tests once whether the pointer to the packed query is null. Note: That this instruction runs once per query token and page is the reading of the verifier of the check q1-gate-asm (workflow-result.json). | `verify-q1-gate-asm/v6-guard-D.txt` |
| S: 208; C: 204 | instructions of the compiled loop per key token | The compiled loop per key token has 208 instructions in build S against 204 in build C. These are counts of the compiled loop, not of executed instructions. Note: This script measures the same count in every build (summary.json, key attention_function.loop_per_key_token_instructions of each build). | `q1-gate-asm/s3-kernel-pair-C-S.txt`, `verify-q1-gate-asm/v3-token-loop-C-S.txt` |
| 12,608 | bytes | The stack objects that the compiler adds when the gate line accepts the shape have 12,608 bytes: 4,096 + 8,192 + 3 x 64 + 128. Note: The sum stands in workflow-result.json only (correction of the verifier of the check q1-gate-asm). The other files show the parts: the source lines of the four kinds of object, the 4,096-byte fill of the AMX score array in build S, and the two 64-byte stores of the bitset. | `q1-gate-asm/src-67a380d9c0-self_attention.hpp.txt`, `verify-q1-gate-asm/v5-memset-S.txt`, `verify-q1-gate-asm/v6-guard-extra.txt`, `workflow-result.json` |
| score array s_pages: gate refuses 16 heads 576, gate accepts 16 heads 1,472; query-vector copies dot_q: gate refuses 16 heads 5,248, gate accepts 16 heads 9,664 | frame byte (bytes from the stack pointer) | The gate line moves the score array of the normal path from frame byte 576 to 1,472, and the query-vector copies from frame byte 5,248 to 9,664. Note: This script measures the same frame bytes in every build (summary.json, keys s_pages_frame_byte and dot_q_frame_byte of each build). | `/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/andoria-07/places.json`, `q1-gate-asm/s5-frame-layout.txt` |
| AMX output array amx_o: 1,472; AMX score array s_pages: 9,664 | frame byte (bytes from the stack pointer) | The compiler gives the AMX arrays the frame bytes of the arrays of the normal path: amx_o lies at frame byte 1,472, and the AMX score array at frame byte 9,664. | `q1-gate-asm/s5-frame-layout.txt` |
| D: 147; h: 0 | rows of the debug line table that name the file | The debug line data of build D names amx_attn_transpose.hpp in 147 rows. The debug line data of build h names it in 0 rows, so the header is not compiled into build h. | `q2-block3/s4_line_rows_D.txt`, `q2-block3/s4_line_rows_h.txt`, `verify-q2-block3/v4_dwarf_lines_D.txt`, `verify-q2-block3/v4_dwarf_lines_h.txt` |
| 29,178 | function symbols | 29,178 functions of build h start at addresses that differ by 16 bytes modulo 64 from those of the PR build. They are the functions behind the 16-head QK kernel, which is 216 bytes larger in build h. Note: This script measures the two sizes of the 16-head QK kernel again (1,271 bytes in build D, 1,487 bytes in build h). | `q2-block3/s5_symbol_compare_D_h.txt`, `verify-q2-block3/v5_symbol_shift_D_h.txt` |
| 340 | of 340 attention statistics files of the block search | All 340 attention statistics files of the block search on andoria-07 say amx_available false. | `critic/c7_amx_flag_counts.txt` |
| 0 | AMX visits in the 36 statistics files of the sampler runs | The 36 statistics files of the sampler runs count 0 AMX visits. The 304 files of the counted passes hold no visit counts (statistics off). | `critic/c7_amx_flag_counts.txt` |
| 0 | references (calls, jumps, stored addresses, relocation entries) | Build g holds no reference to the 16-head PV kernel, and it still holds both buffers P. So the explicit instantiation for 16 heads creates the second P without any caller. Note: This script measures again that build g holds the 16-head PV kernel (1,269 bytes) and both buffers P. | `verify-q3-second-p/v4-refs-all.txt` |

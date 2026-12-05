| File of the PR | Lines added | Lines removed | Kind |
|---|---|---|---|
| `README.ci.md` | 14 | 7 | document |
| `changelog.d/5022.changed.md` | 1 | 0 | document |
| `config/test-benchmarks.json` | 2 | 2 | list of the benchmark tests |
| `h/tron/kernels/amx_attn_iface.hpp` | 89 | 71 | product code |
| `h/tron/kernels/amx_attn_transpose.hpp` | 94 | 0 | product code (new file) |
| `h/tron/models/self_attention.hpp` | 28 | 27 | product code |
| `src/tron/CMakeLists.txt` | 9 | 5 | build file of the product |
| `src/tron/kernels/amx_attn.cpp` | 33 | 55 | product code |
| `t/CMakeLists.txt` | 11 | 3 | build file of the tests |
| `t/t_amx_dispatch_dtype.cpp` | 150 | 41 | test |
| `t/t_amx_numerics.cpp` | 173 | 57 | test |
| `t/t_llama_unit.cpp` | 4 | 2 | test |

| Product file | Code lines added | Code lines removed | Comment or blank lines added | Comment or blank lines removed |
|---|---|---|---|---|
| `h/tron/kernels/amx_attn_iface.hpp` | 17 | 4 | 72 | 67 |
| `src/tron/kernels/amx_attn.cpp` | 22 | 35 | 11 | 20 |
| `h/tron/kernels/amx_attn_transpose.hpp` | 67 | 0 | 27 | 0 |
| `h/tron/models/self_attention.hpp` | 14 | 12 | 14 | 15 |
| `src/tron/CMakeLists.txt` | 0 | 0 | 9 | 5 |
| all 5 product files | 120 | 51 | 133 | 107 |

| Block | Code lines added | Code lines removed | Changed code lines: file, lines of the PR (lines of the commit before) | What the lines do |
|---|---|---|---|---|
| 1 gate line | 7 | 1 | `amx_attn_iface.hpp` 136-138 | new constant `GROUP_HEADS_16` with its compile-time check |
|  |  |  | `amx_attn_iface.hpp` 150-152 | new function `group_heads_ok`: true for 4 and for 16 heads |
|  |  |  | `amx_attn_iface.hpp` 160 (before: 150) | `shape_ok` uses `group_heads_ok` in place of `== GROUP_HEADS_4` (the gate line itself). The compiler evaluates both forms, and neither leaves a call in a build. |
| 2 kernels as templates | 37 | 13 | `amx_attn_iface.hpp` 142-143 | two type names for the K plane and the V plane, used by the kernel declarations |
|  |  |  | `amx_attn_iface.hpp` 197-198 | `pack_q_group_128x4` is declared as a template |
|  |  |  | `amx_attn_iface.hpp` 237-239 (before: 222) | `qk_rowmajor_128x4` is declared as a template |
|  |  |  | `amx_attn_iface.hpp` 251-253 (before: 234-235) | `weights_times_v_128x4` is declared as a template |
|  |  |  | `amx_attn.cpp` 124-125 | `pack_q_group_128x4` is defined as a template |
|  |  |  | `amx_attn.cpp` 130 (before: 135) | its loop runs over `group_heads` in place of 4 |
|  |  |  | `amx_attn.cpp` 144-146 (before: 149) | `qk_rowmajor_128x4` is defined as a template |
|  |  |  | `amx_attn.cpp` 183-185 (before: 218-219) | `weights_times_v_128x4` is defined as a template. Its buffer `P` (line 198, unchanged) is a thread_local inside the function, so it now exists once per head count |
|  |  |  | `amx_attn.cpp` 199 (before: 233) | its loop runs over `group_heads` in place of 4 |
|  |  |  | `amx_attn.cpp` 245-254 | the three kernels are compiled for 4 and for 16 heads (6 explicit instantiations). The statement at the lines 253 to 254 creates the 16-head PV kernel, and with it the second buffer `P`. |
|  |  |  | `self_attention.hpp` 1693-1696 (before: 1697-1698) | the call of `pack_q_group_128x4` passes the head count |
|  |  |  | `self_attention.hpp` 1764-1766 (before: 1764-1765) | the call of `qk_rowmajor_128x4` passes the head count |
|  |  |  | `self_attention.hpp` 1792 (before: 1791) | the call of `weights_times_v_128x4` passes the head count |
| 3 transpose in a header | 69 | 30 | `amx_attn.cpp` 14 | include of the new header |
|  |  |  | `amx_attn.cpp` (before: 58-59, removed) | constant `TILE_FP32S` with its check leaves the file (it moved to the new header) |
|  |  |  | `amx_attn.cpp` 180 (before: 186-215) | the transpose loop is replaced by one call of `transpose_scores<group_heads>` |
|  |  |  | `amx_attn_transpose.hpp` 1-94 | new file: `transpose_scores<group_heads>` and its helper `store_transposed_rows<lane>` |
| 4 no zero fill | 2 | 1 | `self_attention.hpp` 1758-1759 (before: 1757) | `s_pages` of the AMX branch becomes an array of rows without the zero fill |
| 5 view in place of a copy | 5 | 6 | `self_attention.hpp` (before: 7, removed) | `#include <cstring>` is removed |
|  |  |  | `self_attention.hpp` 1799-1801 (before: 1798-1800) | a view `row` on the kernel output replaces the copy `scratch` |
|  |  |  | `self_attention.hpp` 1804 (before: 1803) | first use of the view |
|  |  |  | `self_attention.hpp` 1807 (before: 1806) | second use of the view |

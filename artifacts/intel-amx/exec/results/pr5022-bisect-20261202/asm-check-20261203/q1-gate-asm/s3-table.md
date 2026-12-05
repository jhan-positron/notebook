| build | address | size (bytes) | instructions | frame (sub rsp, bytes) | frame alignment (bytes) | direct calls | calls into tron::amx_attn_h128g4 | AMX instructions in the function | calls or jumps to apply_dense_amx_page / is_dense_amx_page | calls to group_heads_ok / shape_ok / eligible | AMX branch in the function | record numbers (instructions, frame) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C | 0x192dd80 | 10119 | 1771 | 9408 | 64 | 36 | 0 | 0 | 0 | 0 | no | 1771, 9408: equal |
| S | 0x19377c0 | 13239 | 2328 | 13824 | 64 | 56 | 6 | 0 | 0 | 0 | yes (inlined) | 2328, 13824: equal |
| T | 0x1935500 | 10119 | 1771 | 9408 | 64 | 36 | 0 | 0 | 0 | 0 | no | 1771, 9408: equal |
| U | 0x19377c0 | 13239 | 2328 | 13824 | 64 | 56 | 6 | 0 | 0 | 0 | yes (inlined) | 2328, 13824: equal |
| D | 0x1931040 | 13181 | 2316 | 13824 | 64 | 55 | 6 | 0 | 0 | 0 | yes (inlined) | 2316, 13824: equal |
| g | 0x19355c0 | 10119 | 1771 | 9408 | 64 | 36 | 0 | 0 | 0 | 0 | no | 1771, 9408: equal |
| n | 0x19355c0 | 10119 | 1771 | 9408 | 64 | 36 | 0 | 0 | 0 | 0 | no | 1771, 9408: equal |
| b | 0x1937800 | 13181 | 2316 | 13824 | 64 | 55 | 6 | 0 | 0 | 0 | yes (inlined) | 2316, 13824: equal |
| h | 0x1937800 | 13181 | 2316 | 13824 | 64 | 55 | 6 | 0 | 0 | 0 | yes (inlined) | 2316, 13824: equal |
| f | 0x1937840 | 13207 | 2320 | 13824 | 64 | 56 | 6 | 0 | 0 | 0 | yes (inlined) | 2320, 13824: equal |
| m | 0x1937840 | 13213 | 2324 | 13824 | 64 | 55 | 6 | 0 | 0 | 0 | yes (inlined) | 2324, 13824: equal |

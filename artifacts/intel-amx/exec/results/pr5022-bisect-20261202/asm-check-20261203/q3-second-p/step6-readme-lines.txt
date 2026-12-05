# step 6: the lines of the record README.md that say why the size of the thread-local block matters (grep -n, read 2026-12-03T23:15:45Z)
12:- The second buffer alone gives −1.21 % (about 45 % of the loss). The gate line alone gives none. The other three
42:- TLS block: thread-local storage, a memory block that every thread gets at the top of its stack. Its size is a
43:  property of the build (program header PT_TLS).
56:- Second thread-local buffer: the buffer `P` (2,048 bytes) in `weights_times_v_128x4`
57:  (`src/tron/kernels/amx_attn.cpp`). PR 5022 made the function a template for 4 and 16 heads, so the buffer exists
95:- The second buffer is not a changed line. The line of the buffer `P` (line 198 of `amx_attn.cpp`) is unchanged. The
96:  function around it became a template (block 2), so the buffer exists once per head count.
162:Rule for the stack pointer inside the kernel (rinzler, Muse Glimmer, glibc 2.35, measured in the earlier work):
163:stack pointer offset = (64 − TLS rounded up to 64 − (setting − 512) − frame) modulo 4,096.
164:Array offset = (stack pointer offset + frame byte) modulo 4,096.
253:| C | commit before PR 5022 | 1,408 (measured 22:32 UTC) | 1,984 | 2,560 |
255:| T | plus a second thread-local buffer | 3,456 | 4,032 | 512 |
872:- **The second buffer alone gives −1.21 % over 8 passes** (pair C to T, interval −1.45 to −0.97). That is 44.6 % of
878:- **Neither change acts through instructions that run.** The second buffer changes no instruction of the attention
881:  The second buffer makes the TLS block 2,048 bytes larger.

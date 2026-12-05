Thu Dec  3 11:23:04 PM UTC 2026
1135 /home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202/README.md
== README lines 1,12
1	# Block search of tron PR 5022 on the AMD CPU (third front), record
2	
3	## Short version
4	
5	jhan asked on 2026-12-02 for the smallest set of code changes of tron PR 5022 that reproduces the decode perf loss
6	of Muse Glimmer on the AMD CPU. The runs on andoria-07 show that the whole loss (−2.7 %) needs two changes together,
7	the gate line (1 code line) and a second thread-local buffer (2 code lines), and that both act by moving the stack
8	data. This work does not answer why the loss shows on the AMD CPU and not on the Intel CPU.
9	
10	More detail:
11	
12	- The second buffer alone gives −1.21 % (about 45 % of the loss). The gate line alone gives none. The other three
== README lines 40,44
40	  tokens. Engine: one rinzler process with its own cards. Pass: every arm runs once. Arm: one build with its
41	  environment.
42	- TLS block: thread-local storage, a memory block that every thread gets at the top of its stack. Its size is a
43	  property of the build (program header PT_TLS).
44	- Attention kernel: the compiled function `apply_page_range` of one model shape. Frame: the stack memory of one
== README lines 54,60
54	  shapes get the AMX branch compiled into their attention kernel. PR 5022 made it accept kv_mul 16 (the shape of
55	  Muse Glimmer; kv_mul = query heads per KV head).
56	- Second thread-local buffer: the buffer `P` (2,048 bytes) in `weights_times_v_128x4`
57	  (`src/tron/kernels/amx_attn.cpp`). PR 5022 made the function a template for 4 and 16 heads, so the buffer exists
58	  twice.
59	
60	## Rules of this work (from jhan, 2026-12-02)
== README lines 160,166
160	| nightly build (all models), Nov 26 | 19,921 | 13,824 (from the stored listing of commit `d78690dbf6`) | 1,472 | 9,664 |
161	
162	Rule for the stack pointer inside the kernel (rinzler, Muse Glimmer, glibc 2.35, measured in the earlier work):
163	stack pointer offset = (64 − TLS rounded up to 64 − (setting − 512) − frame) modulo 4,096.
164	Array offset = (stack pointer offset + frame byte) modulo 4,096.
165	
166	## End-point check
== README lines 248,258
248	
249	### Predicted places of the search arms (written 2026-12-02 22:48 UTC, before the runs; all at the glibc setting 3,968)
250	
251	| Arm | Build | Stack pointer offset | `s_pages` offset | `dot_q` offset |
252	|---|---|---|---|---|
253	| C | commit before PR 5022 | 1,408 (measured 22:32 UTC) | 1,984 | 2,560 |
254	| S | plus the gate line | 1,088 | 2,560 | 2,560 |
255	| T | plus a second thread-local buffer | 3,456 | 4,032 | 512 |
256	| U | plus both | 3,136 | 512 | 512 |
257	| D | PR 5022 | 3,136 (measured 22:37 UTC) | 512 | 512 |
258	| E | PR 5022, second copy of the build of arm D (same-build control) | 3,136 | 512 | 512 |
== README lines 622,643
622	| Arm | Build | glibc setting | TLS block (bytes) | Kernel frame (bytes) | Stack pointer offset | `s_pages` offset | `dot_q` offset | Sampler run |
623	|---|---|---|---|---|---|---|---|---|
624	| x | nightly build (all models), Nov 25 | 512 | 17,809 | 9,408 | 1,472 | 2,048 | 2,624 | `G__x__p9001` |
625	| y | nightly build (all models), Nov 26 | 512 | 19,921 | 13,824 | 3,136 | 512 | 512 | `G__y__p9001` |
626	| C | our build (2 models), commit before PR 5022 | 3,968 | 14,449 | 9,408 | 1,408 | 1,984 | 2,560 | `G__C__p9001` |
627	| S | commit before PR 5022 + gate line | 3,968 | 14,449 | 13,824 | 1,088 | 2,560 | 2,560 | `G__S__p9101` |
628	| T | commit before PR 5022 + second thread-local buffer | 3,968 | 16,497 | 9,408 | 3,456 | 4,032 | 512 | `G__T__p9102` |
629	| U | commit before PR 5022 + both changes | 3,968 | 16,497 | 13,824 | 3,136 | 512 | 512 | `G__U__p9103` |
630	| D | our build (2 models), PR 5022 | 3,968 | 16,497 | 13,824 | 3,136 | 512 | 512 | `G__D__p9001` |
631	| V | commit before PR 5022, stack moved to the slow place | 1,344 | 14,449 | 9,408 | 4,032 | 512 | 1,088 | `G__V__p9201` |
632	| K | commit before PR 5022 + gate line, stack moved to the slow place | 1,920 | 14,449 | 13,824 | 3,136 | 512 | 512 | `G__K__p9203` |
633	| W | PR 5022, stack moved to the fast place | 2,496 | 16,497 | 13,824 | 512 | 1,984 | 1,984 | `G__W__p9202` |
634	| Z | commit before PR 5022 + both changes, stack moved to the fast place | 2,496 | 16,497 | 13,824 | 512 | 1,984 | 1,984 | `G__Z__p9204` |
635	| Q | commit before PR 5022, stack moved to the place of the second-buffer build | 1,920 | 14,449 | 9,408 | 3,456 | 4,032 | 512 | `G__Q__p9301` |
636	| g | revert build: PR without the gate line | 3,968 | 16,497 | 9,408 | 3,456 | 4,032 | 512 | `G__g__p9401` |
637	| b | revert build: PR with one buffer `P` | 3,968 | 14,449 | 13,824 | 1,088 | 2,560 | 2,560 | `G__b__p9402` |
638	| n | revert build: PR without the gate line, with one buffer `P` | 3,968 | 14,449 | 9,408 | 1,408 | 1,984 | 2,560 | `G__n__p9403` |
639	| h | revert build: PR with the transpose loop in the source file | 3,968 | 16,497 | 13,824 | 3,136 | 512 | 512 | `G__h__p9404` |
640	| f | revert build: PR with the zero fill | 3,968 | 16,497 | 13,824 | 3,136 | 512 | 512 | `G__f__p9405` |
641	| m | revert build: PR with the copy | 3,968 | 16,497 | 13,824 | 3,136 | 512 | 512 | `G__m__p9406` |
642	
643	### End-point check: passes 101 to 104 (file `analysis-endpoint.json`)
== README lines 868,884
868	- **The other three code changes add no loss that the test can show.** They are the transpose in a header, the
869	  removed zero fill, and the view in place of a copy. The pair U to D holds all three together. No build of the
870	  first direction holds one of them alone. The revert runs took each one out of the PR alone (below).
871	- **The gate line alone gives no loss of the nightly size:** −0.20 % (pair C to S, interval −0.46 to +0.05).
872	- **The second buffer alone gives −1.21 % over 8 passes** (pair C to T, interval −1.45 to −0.97). That is 44.6 % of
873	  the loss of the PR over the same passes. By the rule it is a "loss", because the whole interval is below −0.85 %.
874	  Caution: the interval ends 0.12 % from the limit, and two copies of one build differed by 0.24 % in the passes
875	  301 to 304. So the size (about 1.2 %) is the firm part of this result. The word "loss" depends on 0.12 %.
876	- **So the answer has two readings.** For the whole loss: the gate line plus the second buffer, 3 code lines. For a
877	  loss that passes the rule: the second buffer alone, 2 code lines, with less than half of the size.
878	- **Neither change acts through instructions that run.** The second buffer changes no instruction of the attention
879	  kernel (1,771 instructions, equal in the builds of the arms C and T). The gate line adds a branch that never runs
880	  on the AMD CPU. Both change the place of the stack data. The gate line makes the kernel frame 4,416 bytes larger.
881	  The second buffer makes the TLS block 2,048 bytes larger.
882	
883	What the fixed-place runs add (an extra that jhan did not ask for):
884	

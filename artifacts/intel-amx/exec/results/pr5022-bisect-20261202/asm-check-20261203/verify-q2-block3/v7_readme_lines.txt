Thu Dec  3 11:40:56 PM UTC 2026
1135 /home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202/README.md
272: | U to D (both changes against the whole PR) | inside ±0.85 %, "stable" | hypothesis: at one stack place the other blocks of the PR add nothing; the AVX loop of the two kernels differs by one instruction |
278: - U to D not "stable": another block of the PR also counts. The next builds then add block 4 (no zero fill) and
279:   block 5 (view in place of a copy) to build U, one at a time.
400: | revert build: PR with the transpose loop in the source file | h | the PR | taken out | in | in | taken out | in | in | 501 to 504 and 505 to 508 | C to h, D to h |
412: - **Tested only together:** the template code of block 2 and the blocks 3, 4 and 5. The pair U to D holds them all:
414: - **Never tested alone:** block 3, block 4, block 5, and block 2 as the PR wrote it.
444: | h | `revert-3-transpose.patch` | block 3 taken out: the transpose loop of the commit before the PR stands in `amx_attn.cpp` again. The new header stays in the tree, unused |
455: - Build h: the transpose loop of before the PR writes the score rows 0 to 3 only. A model with 16 query heads per KV
456:   head needs 16 rows.
591: - In both cases a block carries a part of the loss only when its revert build is faster than every copy of the PR
592:   build in the same passes, with the whole interval above 0.
856: - Arm h (block 3 taken out): lower ends of the intervals against the copies D, r, E, s: −0.57, −0.48, −0.36, −0.90 %. The rule is not met.
944: - **Not taken out:** block 2 as a whole. Build b keeps the template code of block 2 and shares one buffer `P`. No
945:   other set of two or more blocks was taken out together.
983:   passes 301 to 304). Third, the kernel of build h is equal to the kernel of the PR build in all 2,316 instructions,
984:   and arm h still differs from arm D by −0.30 % over 8 passes, with the whole interval below 0. One fact speaks for
1039: - Each revert build ran as one copy. So the runs do not separate the level of that copy from an effect of the build,
## grep movers / 21:48 / small sets
418:time. My plan of 2026-12-02 21:48 UTC said "small sets added to the commit before the PR", after jhan's answer that
## every README line with 'block 3'
412:- **Tested only together:** the template code of block 2 and the blocks 3, 4 and 5. The pair U to D holds them all:
414:- **Never tested alone:** block 3, block 4, block 5, and block 2 as the PR wrote it.
444:| h | `revert-3-transpose.patch` | block 3 taken out: the transpose loop of the commit before the PR stands in `amx_attn.cpp` again. The new header stays in the tree, unused |
489:- With both taken out, the kernel and the TLS size are those of the commit before the PR. The blocks 3, 4 and 5 and the
492:- Block 3 taken out changes no instruction of the kernel and not the TLS size.
525:| C to h (block 3 taken out) | "loss", like C to D | kernel and place of arm D |
552:| h, m | PR with block 3 taken out, PR with block 5 taken out | an extra of mine: they run in the same passes as the fresh copies. The first look closed their pairs with D ("stable") |
764:| C to h (block 3 taken out) | "loss", like C to D | −2.96 % (−3.20 to −2.73), "loss" | yes |
856:- Arm h (block 3 taken out): lower ends of the intervals against the copies D, r, E, s: −0.57, −0.48, −0.36, −0.90 %. The rule is not met.
922:- **The blocks 3, 4 and 5, each taken out alone, leave the loss.** Against the reference: −2.96 % (block 3, pair C
934:  block 4 gives −0.07 % (interval −0.53 to +0.39) (pair E to f, "stable"). The builds without block 3 and without
972:- **None of the blocks 3, 4 and 5 gives a part of the loss back.** The reading rule was written before the runs: a
993:- **The builds without block 3 and without block 5 (arms h and m)** lie at the slower copies of the PR build.
1104:| 2026-12-03 04:13 | `block-map.py`: every changed code line of the PR sorted into the blocks | 12 files, 608 lines added, 270 removed. 5 product files with 120 added and 51 removed code lines. Block 1: +7 −1. Block 2: +37 −13. Block 3: +69 −30. Block 4: +2 −1. Block 5: +5 −6. No changed code line lies outside a block. Output `code/blocks.json`, `code/blocks.md` |
1117:| 2026-12-03 05:57 | counted queue of the revert runs ended at 05:57:47 ("ok", 0 repeated attempts): 36 counted runs, passes 501 to 504, arms C D E g b n h f m. Arm orders: 501 b n C f D h g m E; 502 m g n C E D h b f; 503 m f n h E D C b g; 504 D C h b g m E f n | read at 05:58:27 with `analyze.py ... 501-504 --level L2 --pairs C:D,D:E,C:g,C:b,C:n,C:h,C:f,C:m,D:g,D:b,D:n,D:h,D:f,D:m --two-sided D:E,C:n,D:h,D:f,
1131:| 2026-12-03 07:35 | generator `gen_page.py`: one sentence of the second look reworded ("Whole intervals below 0: 1 of 4" in place of "1 of the 4 whole intervals are below 0"), and one more check: the page stops when a revert build of the blocks 3, 4 and 5 is faster than one copy of the PR build with the whole interval above 0 | no number changed. Print check of the page at 07:35: 40 printed pages, part 1 on 2 p

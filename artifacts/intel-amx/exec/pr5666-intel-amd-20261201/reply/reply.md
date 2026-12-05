**Short version**

No: one program file puts the two work arrays of this PR at the same offset inside a 4096-byte memory page on the AMD CPU and on the Intel CPU, and this is now measured on both. On the Intel CPU that offset is not a faster one: the Intel CPU shows no effect of the offset that is slow on the AMD CPU. With one file of a test build and the model Muse Glimmer 30B on the same code path (AMX off), both arrays at offset 512 against offset 2304 make the layer time 2.4 % longer on the AMD CPU (97.5 % interval +1.6 % to +3.3 %), and on the Intel CPU the difference is -0.1 % (-0.9 % to +0.7 %).

<details>
<summary>Words used here</summary>

- **AMD CPU, Intel CPU**: AMD EPYC 9654 and Intel Xeon 6962P, the CPU models of the test machines.
- **Kernel**: the compiled attention function of one model shape. The dotter loop is part of it.
- **Dotter loop**: the loop of the CPU attention code that computes the dot products of the query vectors with the key vectors (the stored keys).
- **`s_pages`, `dot_q`**: the two work arrays of the dotter loop, which this PR places. `s_pages` holds the scores, and `dot_q` holds the copies of the query vectors. Both lie on the stack of a worker thread.
- **Offset**: the start address of an array modulo 4096 bytes (one memory page). All offsets here are in bytes.
- **Premium location**: a fast offset, in the word of the comment that this reply answers.
- **Program file**: the "binary" of that comment. Here it is one built file of rinzler (the production server), with libtron linked into it. Two machines that run one file run the same bytes.
- **Nightly file**: the rinzler file of a nightly package. The file of 2026-11-26 is the first one with PR #5022 (the PR that added the AMX code for this model), and the nightly decode rate on the AMD CPU is lower since that file.
- **Test build E**: a build that reads the offsets of both arrays from the environment at start. It was never merged.
- **AMX on, AMX off**: AMX is the matrix instruction set of Intel CPUs. The AMD CPU does not have it. AMX off is a run with `TRON_AMX_DISABLE=1`. The Intel CPU then runs the dotter loop for every key token (a stored token whose key vector the loop reads), as the AMD CPU does. With AMX on, the Intel CPU runs the AMX code for full KV pages (blocks of 64 stored tokens).
- **glibc setting**: a setting of glibc (the C library): `GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes>`, 512 bytes by default. More bytes move the stack frames of all threads down by the difference. So in a file without the placement of this PR, both arrays get another offset without a new build.
- **Layer time**: the time of one layer in which the CPU computes the attention, from tron's own timer, in microseconds (us).
- **Decode rate**: generated tokens per second per user. A pass of a decode rate comparison runs every side once, and it gives one paired difference.
- **Pair, interval, verdict**: a comparison has 4 pairs of runs, side A and side B. It gets 4 more pairs once when it is open after 4. A difference is side A minus side B in percent of side B. The interval is the 97.5 % interval of the paired differences. "Same": the whole interval is between -1.17 % and +1.17 %. "Differs": the whole interval is outside that range. "Open": every other case. The limit of 1.17 % is the limit of the AMD tests (2.6 us, half of the nightly loss as time per layer) divided by their layer time (221.8 us). The rule was fixed before the Intel runs.

</details>

### What moved the arrays: the build, not the CPU

- PR #5022 made the thread-local storage block of the program and the stack frame of the kernel larger. The C library puts that block at the top of every thread stack. So the frame of the kernel below it moved to another offset in its memory page, and the two arrays moved with it.
- The description says "Only the place of the data differs". That sentence compares the program with and without PR #5022. It does not compare the two CPUs.
- The place follows from arithmetic on sizes in the program file and in the libraries that it loads, and on the glibc setting. No term of this arithmetic depends on the CPU [Ref2]. So two machines with the same libraries and the same glibc setting give one program file the same offsets, whatever their CPU.

Measured offsets in bytes, one file on both CPUs:

| Program file | `s_pages`, `dot_q` on the AMD CPU | `s_pages`, `dot_q` on the Intel CPU |
|---|---|---|
| Nightly file of 2026-11-25 (before PR #5022) | 2048, 2624 | 2048, 2624 |
| Nightly file of 2026-11-26 (with PR #5022) | 512, 512 | 512, 512 |
| The same file with the glibc setting 1152 (640 bytes above the default) | 3968, 3968 | 3968, 3968 |
| Our own rinzler build of the base commit `d78690dbf6` (build M of the description) | 3968, 3968 | 3968, 3968 |
| Our own rinzler build of commit `986cdca562` of this PR (build S of the description) | 2304, 2304 | 2304, 2304 |

- The AMD values are data addresses that the profiler `perf` sampled in the worker threads under load, on the AMD test machines [Ref3].
- The Intel test machine gives our account no access to `perf`. So a tool read the registers of the worker threads inside the dotter loop, in separate runs that are not timed. Both start addresses follow from the registers and from the program listing. Each value comes from 280 to 311 readings of 50 or 51 worker threads, and no reading shows another value [Ref1].

### Is the Intel offset a faster one?

No. On the Intel CPU the layer time is the same at the offset that is slow on the AMD CPU and at a fast one.

| One file, two offsets | AMD CPU | Intel CPU |
|---|---|---|
| Test build E, both arrays at 512 against both at 2304 (Intel CPU: AMX off) | layer time +5.40 us, which is +2.44 % (+1.58 % to +3.29 %), 8 pairs: differs | layer time -0.13 % (-0.90 % to +0.65 %), 4 pairs: same |
| Nightly file of 2026-11-26, its own offset 512 against offset 3968 (glibc setting 1152), AMX off | decode rate at 3968 against 512: +3.22 % (+2.90 % to +3.54 %), 4 passes | layer time at 512 against 3968: -0.05 % (-0.51 % to +0.40 %), 8 pairs: same |
| The same comparison with AMX on | does not apply (the AMD CPU has no AMX) | layer time +0.22 % (-0.35 % to +0.79 %), 4 pairs: same |

The values in parentheses are 97.5 % intervals. In the first row the two intervals do not overlap: the Intel interval ends at +0.65 %, and the AMD interval starts at +1.58 %. So this result does not depend on the limit of the rule. The AMD values are from the fix work and from the work on the cause [Ref3] [Ref4]. The Intel values are from the runs of 2026-12-01 [Ref1], and that record also holds the AMD value of the first row in percent.

- So the word "premium" applies to the AMD CPU and to this kernel. For the Muse Glimmer 30B kernel, offsets 768 to 3840 of `s_pages` are fast there and offsets 0 to 640 are slow, in scans with one run per offset [Ref3] [Ref4]. The Intel machine does not get a better place. It gets the same place, and its layer time there is the same as at the offsets 2304 and 3968.
- One other layout on the Intel CPU had two slow runs. With `s_pages` 256 bytes behind `dot_q` (offsets 2560 and 2304, AMX off), 2 of 9 runs were slower, by 6.5 % and by 2.0 %. The comparison by the rule is "same" after 8 pairs: +0.39 % (-0.28 % to +1.06 %). The cause of the two slow runs is not known. No file of the first table has this layout [Ref1].

### Why two compatible CPUs can differ here

- Compatible means that an instruction gives the same result on both CPUs. The time of an instruction is not part of that.
- How long a read waits for its data depends on parts that each CPU model builds in its own way: the caches, the prefetchers (the parts that load data before the program reads it), and the logic that orders a read behind earlier writes. Both vendors document that the low 12 bits of a data address enter that logic, and these bits are the offset [Ref5]. Neither text names a slow range of offsets.
- By 2026-12-01 the mechanism inside the AMD CPU is not identified.

<details>
<summary>More from the measurements</summary>

- **One commit, two builds.** The nightly file of 2026-11-26 and our own build of the base commit come from one commit. Their thread-local storage blocks have 19,921 and 16,497 bytes. So their arrays lie at offset 512 and at offset 3968, and each file has one place on both CPUs.
- **Scans.** Scans with one run per offset agree with the tables. The AMD scan and the Intel scan used two different test builds. On the AMD CPU (20 offsets) the layer time at the offsets 0 to 640 is 0.9 % to 1.9 % longer than the median of the offsets 768 to 3840 [Ref4]. On the Intel CPU (16 offsets, with the command-line tool) the mean layer time of the offsets 0, 256 and 512 differs by -0.01 % from the mean of 12 of the 13 other offsets [Ref1]. The 13th offset is 2560: its run was 6.5 % slower, and it is one of the two slow runs above.
- **The layout with the two slow runs.** With AMX on, the comparison at this layout is "same" too: 0.00 % (-0.38 % to +0.38 %), 8 pairs. The same distance of the two arrays at the offsets 768 and 512 is "same": +0.22 % (-0.10 % to +0.54 %), 4 pairs [Ref1].
- **AMX on.** In production the Intel CPU uses the two arrays far less. With AMX on, the dotter loop worked on 4.8 % of the key tokens of the CPU in the decode steps of the nightly file, and the AMX code worked on the rest [Ref1].
- **Vendor texts.** Intel names a penalty of five cycles when a read follows a write with the same low address bits ("4K aliasing"). AMD gives a rule for its store-to-load forwarding without a cost [Ref5].
- **Prefetch request on the AMD CPU.** A second test build adds a prefetch request to the loop. It makes the two offsets "same" by the rule: +0.53 us per layer with the request (97.5 % interval -0.39 to +1.46 us), against +3.92 us without it (+3.00 to +4.83 us) [Ref4]. The request asks for the key vector that the loop reads 8 tokens later, and near the end of a KV page it also reaches the first value data.

</details>

<details>
<summary>Limits</summary>

- **Load.** The Intel test machine gives us 4 FPGA cards. So the Intel runs have one engine (one server process with its 4 cards) with 4 users. This is one engine of the AMD load (2 engines, 8 users), and no AMD comparison of the two offsets ran with one engine. Before every run the other CPU socket of that machine was 42.4 % to 42.7 % busy with the work of other users, and our socket was at most 0.34 % busy [Ref1].
- **Machines.** All three AMD machines have the EPYC 9654. The addresses of the nightly files and the 4 passes of the decode rate come from the AMD test machine andoria-07. There the file of 2026-11-26 is 3.41 % slower than the file of 2026-11-25. The description gives 1.80 % for the other AMD test machine, andoria-11. The addresses of our own builds come from andoria-11, and those of build M also from andoria-07. The 8 pairs, the scan of 20 offsets and the prefetch test ran on the AMD machine of the nightly test (andoria-b1a3). The 4.7 us of the description is the comparison of the first row on andoria-11, with 4 pairs. All Intel results come from one machine (delphi-3b35). No address is measured on the two machines of the nightly test.
- **Two tools for the addresses.** The AMD values come from sampled data addresses, and the Intel values from register readings. Both give the start address of the same two arrays. The tool of the Intel readings passed its 28 tests. For the two nightly files, the stack pointer that it reads equals the stack pointer that `perf` sampled on the AMD test machine (1472 and 3136 modulo 4096).
- **llama-3.1-8b.** The runs of 2026-12-01 tested Muse Glimmer 30B. For llama-3.1-8b the Intel data are the scans of 2026-11-28. In them the decode rate changes by at most 0.6 % over 8 glibc settings, with one run per setting [Ref3]. The description reports one loss on the Intel CPU for a placed llama-3.1-8b kernel: -0.59 % with AMX on. The reply of 2026-12-01 00:16 UTC on this PR ties it to the page-aligned stack frame of that form, not to the offset of the arrays.
- **Wait mode.** The Intel test machine has TSX (a CPU feature that tron uses while a worker thread waits) switched off. So its worker threads wait in tron's fallback mode. Both sides of every comparison ran in this mode.

</details>

### References

- [Ref1] `intel-AMX/exec/pr5666-intel-amd-20261201/README.md`: the runs of 2026-12-01 on the Intel test machine (design, rule, load, every result). It is a local file of the PR author, in no repository.
- [Ref2] The same file, rows of 2026-12-01 20:22, 20:58, 22:07, 22:20 and 22:51 UTC on the thread stack placement. A search of the C library source for a term that depends on the CPU found none. The arithmetic from that source reproduces 19 of 19 stored positions of the AMD machines. It gave the two positions of the command-line tool on the Intel machine before they were measured. One test program prints the same offsets on an AMD machine of another model (Ryzen 9 9950X) and on the Intel machine.
- [Ref3] `intel-AMX/exec/results/amd-fix-20261128/array-address-check.txt` (the sampled addresses of the nightly files), `intel-AMX/exec/amd-fix-20261128/README.md` (the sampled addresses of our own builds, the offset scans on the AMD test machine andoria-11 in the row of 2026-11-29 00:15 UTC, and the Intel scans of 2026-11-28), and `intel-AMX/exec/results/amd-regress-20261127/andoria-07/analysis-L2-fix.txt` (the 4 passes of the decode rate). Local files of the PR author, in no repository.
- [Ref4] `intel-AMX/exec/amd-mech-20261130/README.md`: the work on the cause on the AMD machine of the nightly test, rows of 2026-12-01 13:01 UTC (the 8 pairs), 13:32 UTC (the prefetch request) and 16:53 UTC (the scan). A local file of the PR author, in no repository.
- [Ref5] Intel 64 and IA-32 Architectures Optimization Reference Manual, volume 1 (document 248966-051US), section 15.8 "4K Aliasing". Software Optimization Guide for the AMD Zen4 Microarchitecture (publication 57647, revision 1.00), section 2.12 "Load-Store Unit".

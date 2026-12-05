**Short version**

No: one program file puts the two arrays at the same offset on the Intel CPU and on the AMD CPU, and this is now measured on both (the nightly file of 2026-11-26 has both arrays at offset 512 on the AMD test machine and on the Intel test machine). The Intel offset is not a faster one. The Intel CPU does not react to the offset: with one file and the same two offsets, the layer time is 2.4 % longer at offset 512 on the AMD CPU, and on the Intel CPU the difference is -0.1 % (97.5 % interval -0.9 % to +0.7 %).

<details>
<summary>Words used here</summary>

- **AMD CPU, Intel CPU**: AMD EPYC 9654 and Intel Xeon 6962P, the CPU models of the test machines.
- **`s_pages`, `dot_q`**: the two work arrays of the dotter loop, which this PR places. `s_pages` holds the scores, and `dot_q` holds the copies of the query vectors. Both lie on the stack of a worker thread.
- **Dotter loop**: the loop of the CPU attention code that computes the dot products of the query vectors with the key vectors (the stored keys).
- **Offset**: the start address of an array modulo 4096 bytes.
- **Premium location**: a fast offset, in the word of the comment above.
- **Program file**: one built file of rinzler (the production server). Two machines that run one file run the same bytes.
- **Nightly file**: the rinzler file of a nightly package. The file of 2026-11-26 is the first one with PR #5022, and it is the file that lost speed on the AMD CPU.
- **Test build E**: a build that reads the offsets of both arrays at start. It was never merged.
- **AMX off**: a run with `TRON_AMX_DISABLE=1`. The Intel CPU then runs the dotter loop for every key token, as the AMD CPU does. With AMX on, the Intel CPU runs the AMX code for full pages of 64 stored tokens.
- **glibc setting**: `GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes>`. More bytes move the stack frames of all threads down. So both arrays get another offset without a new build.
- **Layer time**: tron's own timer for one layer in which the CPU computes the attention, in microseconds (us).
- **Pair, interval, verdict**: a comparison has 4 or 8 pairs of runs, side A and side B. The interval is the 97.5 % interval of the paired differences. "Same": the whole interval is inside +-1.17 % of the layer time. "Differs": it is outside. "Open": every other case. The limit is the 2.6 us of the AMD tests (half of the nightly loss) over their layer time of 221.8 us. The rule was fixed before the runs.

</details>

### What moved the arrays: the build, not the CPU

- PR #5022 made the thread-local storage block of the program and the stack frame of the kernel larger. The C library puts that block at the top of every thread stack. So the kernel frame below it moved inside its memory page, and the two arrays moved with it.
- The description says "Only the place of the data differs". That sentence compares the program with and without PR #5022. It does not compare the two CPUs.
- The place is arithmetic on sizes in the program file and in the C library. No term of it reads the CPU [Ref2]. So every machine that runs the nightly file gets the same offsets.
- Measured, one file on both CPUs:

| Program file | `s_pages`, `dot_q` on the AMD CPU | `s_pages`, `dot_q` on the Intel CPU |
|---|---|---|
| Nightly file of 2026-11-25 (before PR #5022) | 2048, 2624 | 2048, 2624 |
| Nightly file of 2026-11-26 (with PR #5022) | 512, 512 | 512, 512 |
| The same file with the glibc setting 1152 | 3968, 3968 | 3968, 3968 |
| Our server build of the base commit `d78690dbf6` | 3968, 3968 | 3968, 3968 |
| Our server build of commit `986cdca562` of this PR | 2304, 2304 | 2304, 2304 |

- AMD CPU: data addresses that the profiler `perf` sampled in the worker threads under load, on the AMD test machines [Ref3].
- Intel CPU: the Intel test machine gives our account no profiler access. So a small tool read the registers of the worker threads inside the dotter loop, where they hold both addresses. Each value comes from 280 to 311 readings of 50 or 51 worker threads, and no reading shows another value [Ref1].

### Is the Intel offset a faster one?

No. The Intel CPU has the same layer time at the offset that is slow on the AMD CPU.

| One file, two offsets | AMD CPU | Intel CPU |
|---|---|---|
| Test build E, both arrays at 512 against both at 2304, AMX off | layer time +2.44 % (+1.58 % to +3.29 %), 8 pairs: differs | layer time -0.13 % (-0.90 % to +0.65 %), 4 pairs: same |
| Nightly file of 2026-11-26, at its own offset 512 against offset 3968 (glibc setting 1152) | decode rate 3.22 % higher at 3968 (+2.90 % to +3.54 %), 4 counted passes | layer time at 512: -0.05 % (-0.51 % to +0.40 %) with AMX off, 8 pairs, and +0.22 % (-0.35 % to +0.79 %) with AMX on, 4 pairs: both same |

- So "premium" describes the AMD CPU. Offsets 768 to 3840 of `s_pages` are fast there, and offsets 0 to 640 are slow. On the Intel CPU these offsets do not differ. The Intel machine does not get a better place. It gets the same place, and its layer time does not depend on it.
- A scan with single runs gives the same picture. With `s_pages` at 16 offsets from 0 to 3840, the AMD CPU is 0.9 % to 1.9 % slower at the offsets 0 to 640. On the Intel CPU the offsets 0 to 512 differ by -0.01 % from the other offsets [Ref1].
- In production the Intel CPU also uses the two arrays far less. With AMX on, the dotter loop worked on 4.8 % of the key tokens in these runs, and the AMX code on the rest [Ref1].

### Why two compatible CPUs can differ here

- Compatible means that both CPUs run the same instructions and compute the same result. The builds write identical tokens on both CPUs [Verification in the description].
- The time of an instruction is not part of that. How long a read waits for its data depends on the caches and the prefetchers of the CPU model. Both vendors document timing that depends on the low 12 bits of data addresses, each with its own rules [Ref5]. Neither text explains the slow offsets of the AMD CPU.
- On the AMD CPU a prefetch request for the key vectors in the loop removes the difference between the two offsets (controlled test of 2026-12-01: +0.53 us with the request, +3.92 us without it) [Ref4]. The mechanism is not identified yet, and that investigation continues.

<details>
<summary>Limits and open points</summary>

- **Load.** The Intel test machine gives us 4 FPGA cards. So the Intel runs have one engine with 4 users. This is one engine of the AMD load (2 engines, 8 users). Other users kept the second CPU socket of that machine 42 % busy during all runs, and our socket was idle before every run [Ref1].
- **Two tools for the addresses.** The AMD values come from sampled data addresses, and the Intel values from register readings. Both give the start address of the same two arrays.
- **Machines.** The addresses are measured on the test machines with the nightly files, not on the two machines of the nightly test.
- **llama-3.1-8b.** This round tested Muse Glimmer 30B only. For llama-3.1-8b the Intel data are the scans of 2026-11-28: the decode rate changes by at most 0.6 % over 8 stack positions, single runs [Ref3].
[[OPEN_INTEL]]

</details>

### References

- [Ref1] `intel-AMX/exec/pr5666-intel-amd-20261201/README.md`: the runs of 2026-12-01 on the Intel test machine (design, rule, load, every result). It is a local file of the PR author, in no repository.
- [Ref2] The same file, rows on the thread stack placement: the arithmetic from the C library source reproduces 19 of 19 stored positions of the AMD machines, and one test program prints the same offsets on an AMD machine and on the Intel machine.
- [Ref3] `intel-AMX/exec/amd-fix-20261128/README.md` and `intel-AMX/exec/amd-regress-20261127/README.md`: the sampled addresses and the counted passes on the AMD test machines, and the Intel scans of 2026-11-28. Local files of the PR author.
- [Ref4] `intel-AMX/exec/amd-mech-20261130/README.md`: the work on the cause, rows of 2026-12-01 13:01 UTC (the 8 pairs on the AMD CPU) and 13:32 UTC (the prefetch request). A local file of the PR author.
- [Ref5] Intel 64 and IA-32 Architectures Optimization Reference Manual, volume 1, section 15.8 "4K Aliasing". Software Optimization Guide for the AMD Zen4 Microarchitecture (publication 57647), section 2.12 "Load-Store Unit".

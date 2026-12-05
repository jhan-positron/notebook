**Short version**

No: with one program file, the two work arrays of this PR lie at the same offset inside a 4096-byte memory page on the AMD CPU and on the Intel CPU, and this is now measured on both. On the Intel CPU that offset is not a faster one. With one file, the time of one attention layer on the AMD CPU is 2.4 % longer at offset 512 than at offset 2304, and on the Intel CPU the difference is -0.1 % (97.5 % interval -0.9 % to +0.7 %).

<details>
<summary>Words used here</summary>

- **AMD CPU, Intel CPU**: AMD EPYC 9654 and Intel Xeon 6962P, the CPU models of the test machines.
- **Kernel**: the compiled attention function of one model shape. The dotter loop is part of it.
- **`s_pages`, `dot_q`**: the two work arrays of the dotter loop, which this PR places. `s_pages` holds the scores, and `dot_q` holds the copies of the query vectors. Both lie on the stack of a worker thread.
- **Dotter loop**: the loop of the CPU attention code that computes the dot products of the query vectors with the key vectors (the stored keys).
- **Offset**: the start address of an array modulo 4096 bytes (one memory page). All offsets here are in bytes.
- **Premium location**: a fast offset, in the word of the comment above.
- **Program file**: one built file of rinzler (the production server). The comment above calls it a binary, and libtron is linked statically into it. Two machines that run one file run the same bytes.
- **Nightly file**: the rinzler file of a nightly package. The file of 2026-11-26 is the first one with PR #5022 (the PR that added the AMX code), and the nightly decode rate on the AMD CPU is lower since that file.
- **Test build E**: a build that reads the offsets of both arrays from the environment at start. It was never merged.
- **AMX on, AMX off**: AMX is the matrix instruction set of Intel CPUs. The AMD CPU does not have it. AMX off is a run with `TRON_AMX_DISABLE=1`. The Intel CPU then runs the dotter loop for every key token (a stored token whose key vector the loop reads), as the AMD CPU does. With AMX on, the Intel CPU runs the AMX code for full KV pages (blocks of 64 stored tokens).
- **glibc setting**: a setting of glibc (the C library): `GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes>`, 512 bytes by default. More bytes move the stack frames of all threads down by the difference. So both arrays get another offset without a new build.
- **Layer time**: the time of one layer in which the CPU computes the attention, from tron's own timer, in microseconds (us).
- **Decode rate**: generated tokens per second per user.
- **Prefetcher, prefetch request**: a prefetcher is a part of the CPU that loads data into the cache before the program reads it. A prefetch request is an instruction of the program that asks the CPU for this.
- **Pair**: one run of side A and one run of side B. A comparison has 4 or 8 pairs. A difference is side A minus side B in percent of side B. Side A is the offset that a table row names first.
- **Interval**: the 97.5 % interval of the paired differences. It is the mean plus and minus 2.09 standard deviations for 4 pairs, and the mean plus and minus 1.00 standard deviations for 8 pairs.
- **Verdict**: "Same": the whole interval is between -1.17 % and +1.17 % of the layer time. "Differs": the whole interval is outside that range. "Open": every other case. The limit of 1.17 % is 2.6 us divided by 221.8 us. 2.6 us is the limit of the AMD tests (half of the loss of the nightly test, as time per layer), and 221.8 us is their layer time. The rule was fixed before the runs.

</details>

### What moved the arrays: the build, not the CPU

- PR #5022 made the thread-local storage block of the program and the stack frame of the kernel larger. The C library puts that block at the top of every thread stack. So the kernel frame below it moved to another offset in its memory page, and the two arrays moved with it.
- The description says "Only the place of the data differs". That sentence compares the program with and without PR #5022. It does not compare the two CPUs.
- The place follows from arithmetic on sizes in the program file and in the libraries that it loads. No term of this arithmetic depends on the CPU [Ref2]. So two machines that run the nightly file with the same libraries and the same environment settings get the same offsets.

Measured offsets in bytes, one file on both CPUs:

| Program file | Offsets of `s_pages`, `dot_q` on the AMD CPU | Offsets of `s_pages`, `dot_q` on the Intel CPU |
|---|---|---|
| Nightly file of 2026-11-25 (before PR #5022) | 2048, 2624 | 2048, 2624 |
| Nightly file of 2026-11-26 (with PR #5022) | 512, 512 | 512, 512 |
| The same file with the glibc setting 1152 bytes (640 bytes above the default) | 3968, 3968 | 3968, 3968 |
| Our server build of the base commit `d78690dbf6` | 3968, 3968 | 3968, 3968 |
| Our server build of commit `986cdca562` of this PR | 2304, 2304 | 2304, 2304 |

- The AMD values are data addresses that the profiler `perf` sampled in the worker threads under load, on the AMD test machines [Ref3].
- The Intel test machine gives our account no access to `perf`. So a tool read the registers of the worker threads inside the dotter loop, where the registers hold both addresses. Each value comes from 280 to 311 readings of 50 or 51 worker threads, and no reading shows another value [Ref1].

### Is the Intel offset a faster one?

No. On the Intel CPU the layer time is the same at the offset that is slow on the AMD CPU and at a fast one.

| One file, two offsets | AMD CPU | Intel CPU |
|---|---|---|
| Test build E, both arrays at 512 against both at 2304, AMX off | layer time +2.44 % (+1.58 % to +3.29 %), 8 pairs: differs | layer time -0.13 % (-0.90 % to +0.65 %), 4 pairs: same |
| Nightly file of 2026-11-26, at its own offset 512 against offset 3968 (glibc setting 1152), AMX off | decode rate 3.22 % higher at 3968 (+2.90 % to +3.54 %), 4 passes (each pass gives one pair) | layer time -0.05 % (-0.51 % to +0.40 %), 8 pairs: same |
| The same comparison with AMX on | does not apply (the AMD CPU has no AMX) | layer time +0.22 % (-0.35 % to +0.79 %), 4 pairs: same |

The values in parentheses are the 97.5 % intervals. A positive layer time difference means that the first offset is slower. The AMD column is from the fix work and from the work on the cause [Ref3] [Ref4]. The Intel column is from the runs of 2026-12-01 [Ref1].

- So the word "premium" applies to the AMD CPU. Offsets 768 to 3840 of `s_pages` are fast there, and offsets 0 to 640 are slow. On the Intel CPU the layer time is the same at offset 512 as at the offsets 2304 and 3968 (table above). The Intel machine does not get a better place. It gets the same place, and its layer time does not depend on it.
- A scan with one run per offset agrees. On the AMD CPU the layer time at the `s_pages` offsets 0 to 640 is 0.9 % to 1.9 % longer than the median of the offsets 768 to 3840. On the Intel CPU the mean of the offsets 0 to 512 differs by -0.01 % from the mean of 12 other offsets [Ref1]. The offset 2560 is not in that mean, and the open points below cover it.
- In production the Intel CPU also uses the two arrays far less. In the runs of the nightly file with AMX on, the dotter loop worked on 4.8 % of the key tokens, and the AMX code worked on the rest [Ref1].

### Why two compatible CPUs can differ here

- Compatible means that both CPUs run the same instructions and compute the same result. On each CPU the base build and the build of this PR write identical tokens [Ref6].
- The time of an instruction is not part of that. How long a read waits for its data depends on the caches and the prefetchers of the CPU model. Both vendors document timing that depends on the low 12 bits of data addresses, each with its own rules [Ref5]. These 12 bits are the offset. Neither text explains the slow offsets of the AMD CPU.
- On the AMD CPU a prefetch request for the key vectors in the loop removes the difference between the offsets 512 and 2304 [Ref4]. Without the request the layer time at offset 512 was 3.92 us longer (1.8 % of the layer time, 4 pairs: differs). With the request it was 0.53 us longer (0.2 %, 4 pairs: same). The mechanism is not identified yet, and that investigation continues.

<details>
<summary>Limits and open points</summary>

- **Load.** The Intel test machine gives us 4 FPGA cards. So the Intel runs have one engine (one running program with 4 cards) with 4 users. This is one engine of the AMD load (2 engines, 8 users). Before every run, other users kept the other CPU socket of that machine 42 % busy, and our socket was at most 0.34 % busy [Ref1].
- **Two tools for the addresses.** The AMD values come from sampled data addresses, and the Intel values from register readings. Both give the start address of the same two arrays.
- **Machines.** The addresses are measured on the test machines with the nightly files, not on the two machines of the nightly test.
- **llama-3.1-8b.** The runs of 2026-12-01 tested Muse Glimmer 30B. For llama-3.1-8b the Intel data are the scans of 2026-11-28. In them the decode rate changes by at most 0.6 % over 8 glibc settings, with one run per setting [Ref3].
[[OPEN_INTEL]]

</details>

### References

- [Ref1] `intel-AMX/exec/pr5666-intel-amd-20261201/README.md`: the runs of 2026-12-01 on the Intel test machine (design, rule, load, every result). It is a local file of the PR author, in no repository.
- [Ref2] The same file, rows of 2026-12-01 20:22 and 20:58 UTC on the thread stack placement. The arithmetic from the C library source reproduces 19 of 19 stored positions of the AMD machines. One test program prints the same offsets on an AMD machine of another model (Ryzen 9 9950X) and on the Intel machine.
- [Ref3] `intel-AMX/exec/amd-fix-20261128/README.md` and `intel-AMX/exec/amd-regress-20261127/README.md`: the sampled addresses and the decode rate comparisons on the AMD test machines, and the Intel scans of 2026-11-28. Local files of the PR author.
- [Ref4] `intel-AMX/exec/amd-mech-20261130/README.md`: the work on the cause, rows of 2026-12-01 13:01 UTC (the 8 pairs on the AMD CPU) and 13:32 UTC (the prefetch request). A local file of the PR author.
- [Ref5] Intel 64 and IA-32 Architectures Optimization Reference Manual, volume 1 (document 248966-051US), section 15.8 "4K Aliasing". Software Optimization Guide for the AMD Zen4 Microarchitecture (publication 57647, revision 1.00), section 2.12 "Load-Store Unit".
- [Ref6] The description of this PR, section "Token identity".

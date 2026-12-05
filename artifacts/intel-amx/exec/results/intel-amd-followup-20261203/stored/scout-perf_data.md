# Topic D: stored counter and sample data, and tooling for a capture at the K-row reads

Serves jhan's prompt: "If not done yet, we need to run perf and target the code reading the K row. ... I lean to TLB miss is the primary culprit."

## Short version

- Done on AMD, not on Intel: the per-sample lists of a capture at the K-row reads are on the filer for 2 AMD machines (build M, slow array offset 512 against fast offset 3,968), and counter access is closed on the Intel machine delphi-3b35.
- New table from these lists: the K-row reads miss the first-level cache about twice as often at the slow offset (8.1 to 8.9 % against 4.3 to 4.4 %), but 99.96 to 99.98 % of them hit the first-level data TLB (the table that translates addresses) at both offsets.
- So the stored data do not support a data-TLB miss at the K-row read, and the fields that would show a wait of another kind were not stored.

## 1. Inventory of stored captures

Base folder: `/home/jhan/workspace/intel-AMX/exec/results/`. Offsets are those of `s_pages`/`dot_q` (the two work arrays on the worker stack), from `amd-fix-20261128/array-address-check.txt`. IBS = instruction-based sampling of AMD CPUs.

| Folder | Kind | Files | Bytes | Date | Build, offsets |
|---|---|---|---|---|---|
| `amd-fix-20261128/andoria-07/l2/logs` | `G__M__p6900.*.mem.gz`, `G__M__p6901.*.mem.gz`: IBS sample lists (`perf script` text), input of D1 | 4 | 71,839,893 | 2026-11-29 | M: 512/512 (p6900, slow), 3,968/3,968 (p6901, fast) |
| `amd-fix-20261128/andoria-11/l2/logs` | `*.mem.gz` | 42 | 724,324,878 | 2026-11-28, 29 | the same M pair (D1), E at 704/3,136, builds F and S, llama cell |
| `amd-regress-20261127/andoria-07/l2/logs` | `*.mem.gz` | 14 | 280,340,906 | 2026-11-28 | nightly builds x 2,048/2,624 and y 512/512, own builds X 1,344/1,920 and Y 3,968/3,968 |
| same | `*.perfstat`: counter totals, generic events only | 52 | 15,166 | 2026-11-28 | x, y, X, Y |
| `amd-mech-20261130/andoria-b1a3/l2/logs` | `*.perfstat` of C1 | 98 | 30,398 | 2026-12-01 | E: 512/512 against 2,304/2,304 |

- Without data address: `*.perf.ips.gz` (cycle and instruction samples, 96 files, 981,116,353 bytes, in `amd-regress-20261127` and `amd-fix-20261128`) and `*.sp.gz` (stack pointer samples, 142 files, 31,030,602 bytes, in these two and in `pr5022-bisect-20261202`). Also 2 `perf c2c` reports (runs `G__x__p71`, `G__y__p71`).
- Intel: no sample or counter file for this question. `pr5666-intel-amd-20261201/` holds only array positions from the ptrace sampler.
- Raw samples: no `perf.data` file is on this filer. The hook deletes it after the text dump (`/home/jhan/workspace/intel-AMX/exec/amd-fix-20261128/l2-run.sh` line 155). The text lists hold one line per sample, so new tables can be computed. Copies on the test machines were not checked (no ssh).

## 2. Fields per sample, and the table by cache level and TLB level

- Fields (line 152 of that `l2-run.sh`): thread name, thread id, CPU, data address, `data_src` with its decode (OP, LVL = cache level, SNP, TLB level, LCK, BLK), weight, instruction address, program and file offset.
- Not stored: time stamp, period, data page size, physical address, `ins_lat`, raw IBS registers. The page-size form failed on both machines: "Asking for the data page size isn't supported by this kernel" (`amd-fix-20261128/andoria-07/l2/G__M__p6900.txt` lines 19, 20).
- `which perf` on this machine (`claude-agentsrv`): not found. It is not needed, because the lists are text.
- The table can be computed now. Script: `/tmp/claude-0/-home-jhan-workspace-intel-AMX-muse-glimmer/62013e3d-656a-4524-adf5-03b755751b4e/scratchpad/krow_tlb_table.py` (output `krow_tlb_table.json` beside it). It keeps pool worker threads and the 4 K-row reads of build M: `vdpbf16ps` with a memory operand `[rax+rcx*1+…]` at 0x19404b5, 0x19404cb, 0x19404d3, 0x19404db (file offset = address - 0x1000). The sample counts equal those of D1.

| Run | K-row loads | Cache L1 hit, TLB L1 hit | Cache miss, TLB L1 hit (from L2 / L3 / memory) | TLB L2 hit | TLB L2 miss (page walk) | Mean weight |
|---|---|---|---|---|---|---|
| andoria-07, slow 512 | 39,841 | 36,292 (91.09 %) | 3,534 (8.87 %): 747 / 770 / 2,017 | 13 (0.033 %) | 2 (0.005 %) | 24.37 cycles |
| andoria-07, fast 3,968 | 43,278 | 41,431 (95.73 %) | 1,838 (4.25 %): 425 / 300 / 1,113 | 9 (0.021 %) | 0 | 17.70 cycles |
| andoria-11, slow 512 | 46,927 | 43,122 (91.89 %) | 3,795 (8.09 %): 794 / 819 / 2,182 | 10 (0.021 %) | 0 | 20.72 cycles |
| andoria-11, fast 3,968 | 44,978 | 42,995 (95.59 %) | 1,971 (4.38 %): 467 / 248 / 1,256 | 12 (0.027 %) | 0 | 20.33 cycles |

- Reading: the extra cache misses at the slow offset come with a first-level TLB hit. The other accesses of the loop also hit it: `dot_q` loads in 77,853 of 77,855 samples (andoria-07 slow) and in every sample of the other 3 runs, score stores in every sample but 1.
- D1 (`amd-mech-20261130/d1-mem-leads.txt`): the extra misses lie in K rows 2 to 14 of a 4 KiB block (6.43 % against 2.34 % on andoria-11, 7.26 % against 2.49 % on andoria-07). K rows 0 and 1 miss often at both offsets (15.26 % against 12.99 %, 16.38 % against 12.80 %).
- Instruction histogram (`amd-mech-20261130/step1-ip-hist-<host>.txt`, equal windows of 8 s): the dot-product block has 381,694 samples slow against 385,132 fast (andoria-11) and 347,953 against 363,356 (andoria-07). The rest of the kernel has 464,931 against 499,705 and 462,353 against 513,739. Insufficient data for the time per K row: the lists hold no count of the work done in the window. C1 gives a normalised number: cycles per bf16 operation are 4.3 % higher at the slow offset (section 4).
- Counter totals (andoria-07, `amd-regress-20261127/andoria-07/l2/logs/perfstat-G-set2.json`, per decode step, mean of 4 runs): `dTLB-load-misses` 2,874 for nightly build y (slow) against 2,984 for build Y (fast). `cache-misses` 1,884,210 against 1,553,335.
- Limits. (1) Exploring data: one run pair per machine. (2) The TLB field describes the sampled load only. (3) Weight is 0 for every L1-hit sample, so a wait that is not a cache miss is not visible. (4) K rows lie in 1 GiB huge pages ("heap_v2: pool expanded by 44 hugepages (44 GiB)", `G__M__p6900.txt` line 34). The two stack arrays lie on 4 KiB pages.

## 3. Exact commands

**D1 capture** = hook PERFMEM, `/home/jhan/workspace/intel-AMX/exec/amd-fix-20261128/l2-run.sh` lines 131 to 157. The form that ran (thread selection, then lines 145 and 152):

```
tids=$(ps -L -o tid=,comm= -p "$pid" | awk -v re="${PERF_THREADS:-worker\$}" '$2 ~ re {print $1}' | paste -sd,)
perf record -q -e ibs_op// -F "${PERFMEM_HZ:-2000}" -d -W --sample-cpu -t "$tids" -o "$LOCAL/$RUN.$tag.mem.data" -- sleep "${PERFMEM##*:}"
perf script -i "$LOCAL/$RUN.$tag.mem.data" -F comm,tid,cpu,ip,dso,dsoff,addr,weight,data_src 2>&1 | gzip -1 >"$RES/logs/$RUN.$tag.mem.gz"
```

- Line 143 is the same `perf record` with `--data-page-size`. It failed, and the hook retried.
- Effect: start 29 s after the load start, 8 s long, 2,000 samples per second and thread, counting CPU cycles, 71 and 72 worker threads per engine.
- Started by `specs/s5-pos-G.spec` lines 6 and 7 in that folder: `6900|G|M|2|GLIBC_TUNABLES=glibc.rtld.optional_static_tls=3968|PERFMEM=29:8|…` and `6901|G|M|2||PERFMEM=29:8|…`. Queue command: `bash "$S/queue-extra.sh" "$S" "$S/specs/s5-pos-G.spec" s5-pos-G` (`chain-g-repeat.sh` line 28).
- Read-out, in `/home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/`: `mem-leads.py --l2 DIR --run G__M__p6900 --binary <rinzler program> --s <offset of s_pages> [--json FILE]` and `ip-hist.py --l2 DIR --binary <rinzler program> --slow RUN --fast RUN [--top 40] [--json FILE]`.

**C1 counter runs** = hook PERFSTAT, `b1a3/l2-run.sh` lines 195 to 206 in that folder (same text and same thread selection in every copy of the script):

```
sleep "${PERFSTAT%%:*}"
perf stat -x, -e "${PERFSTAT_EVENTS:-cycles:u,instructions:u,branches:u,branch-misses:u,L1-icache-load-misses:u}" -t "$tids" \
  -o "$RES/logs/$RUN.$tag.perfstat" -- sleep "${PERFSTAT##*:}" &
```

- Run list: `specs/c1-b1a3.spec` (48 runs, 9101 to 9148), made by `spec-to-raw.py` from `specs/c1.spec`. Line 26: `9117|G|E|3|TRON_PROBE_S_OFFSET=512 TRON_PROBE_Q_OFFSET=512|PERFSTAT=29:16 PERFSTAT_EVENTS=cpu/event=0x03,umask=0x10,name=fp_ret_sse_avx_ops.bfloat_mac_flops/u,cpu/event=0x35,name=ls_stlf/u,cpu/event=0x45,umask=0xff,name=ls_l1_d_tlb_miss.all/u,cpu/event=0x47,umask=0x02,name=ls_misal_loads.ma4k/u|c1 g06 A r1: …`
- Scheme: 12 groups, each the work counter plus 3 events. 4 runs per group in the order A B B A, 3 rounds per run. Side A = both offsets 512, side B = both 2,304. Build E (probe build with settable offsets), window of 16 s from 29 s, user mode, per worker thread.
- Queue: `queue-extra.sh <S> <S>/specs/c1-b1a3.spec c1`, started by the driver `b1a3/window1.sh`. It ran on andoria-b1a3 from 2026-12-01 16:53:18 to 18:18:59 UTC.
- Read-out: `python3 counter-summary.py --l2 <results>/andoria-b1a3/l2 --spec specs/c1-b1a3.spec --json <results>/andoria-b1a3/c1-summary.json`.

## 4. The 35 Zen 4 events and their C1 results

Codes: `/home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/specs/zen4-event-codes.tsv` (from Linux v6.8). All 35 were counted in C1, plus `cycles` and `instructions`. Results: `amd-mech-20261130/andoria-b1a3/c1-summary.txt` in the base folder. Unit: events per million bf16 multiply-add operations. Each entry gives the ratio slow/fast. "sep" = the 4 values of one side do not overlap the 4 values of the other side.

- **TLB (the only TLB event): `ls_l1_d_tlb_miss.all` (0x45/0xff). 34.12 36.65 36.55 33.27 against 36.73 38.21 33.89 34.88. Ratio 0.978, not separated.**
- Load-store, store against load: `ls_stlf` (0x35, store-to-load forwards) 1.019. `ls_bad_status2.stli_other` (0x24/0x02, store-to-load conflicts) 0.981. `ls_misal_loads.ma4k` (0x47/0x02, loads that cross a 4 KiB page) 1.095. None separated.
- Load-store, other: `ls_dispatch.ld_dispatch` 1.136. `ls_dispatch.store_dispatch` 1.177 sep. `ls_mab_alloc.load_store_allocations` 1.041 sep. `ls_mab_alloc.hardware_prefetcher_allocations` 0.967.
- Cache fills: `ls_dmnd_fills_from_sys.local_ccx` 1.371 sep, `.dram_io_near` 1.086, `.local_l2` 0.991. `ls_hw_pf_dc_fills.local_ccx` 1.054 sep, `.local_l2` 0.970 sep.
- Prefetch requests: `l2_pf_hit_l2.l1_stride` 1.451 sep, `.l1_stream` 0.945 sep, `.l1_region` 1.022, `.l2_stream` 0.941, `.l2_next_line` 1.056, `.l2_up_down` 1.053. `l2_pf_miss_l2_hit_l3.l1_region` 1.115 sep, `.l1_stream` 1.002. `l2_pf_miss_l2_l3.l1_stride` 1.129 sep, `.l1_stream` 0.992, `.l2_stream` 0.972.
- L2 requests: `l2_request_g1.rd_blk_l` 1.006 sep, `.rd_blk_x` 1.038 sep. `l2_cache_req_stat.dc_hit_in_l2` 0.979 sep.
- Dispatch stalls: `de_dis_dispatch_token_stalls1.fp_sch_rsrc_stall` 1.229 sep, `.fp_reg_file_rsrc_stall` 1.012, `.int_phy_reg_file_rsrc_stall` 0.945, `.load_queue_rsrc_stall` 1.003, `.store_queue_rsrc_stall` 1.003. `de_dis_dispatch_token_stalls2.retire_token_stall` 0.960.
- Other: `ex_no_retire.load_not_complete` 1.021. `fp_ret_sse_avx_ops.bfloat_mac_flops` is the work counter (ratio 0.9866). `cycles` 1.043 sep. `instructions` 1.200 sep.

Not counted in any stored run: second-level TLB hits, page walks by page size, instruction-TLB events. The stored event list of andoria-07 has the names (`amd-regress-20261127/andoria-07/perf-list.txt` lines 996 to 1019): `ls_l1_d_tlb_miss.all_l2_miss`, `.tlb_reload_4k_l2_hit`, `.tlb_reload_4k_l2_miss`, and the same pairs for `2m`, `1g`, `coalesced_page`. Their codes are not in the records.

## 5. Proposed recipe for the new capture

**(a) AMD, kernel 6.8 (andoria-07 or andoria-11).** Per-thread IBS works there (D1). Both machines are shared, and the choice needs jhan's word.

- From the records: a run-list line with `PERFMEM=29:8` through `queue-extra.sh`, as D1. Build E takes the offsets from the environment, as in C1. K-row reads of build E: 0x1940d0c, 0x1940d1f, 0x1940d27, 0x1940d2f (program `/home/jhan/workspace/ai-runs/amd-fix-20261128-stage/unpacked/swdbuild.e-311138e0/opt/positron/bin/rinzler`). `mem-leads.py`, `k-token-table.py` and my script hold addresses of build M and need a small edit for build E.
- Proposed, not from the records. Try each in a capture of 1 s first.
  1. `perf record -q -e ibs_op// -F 2000 -d -W -R --sample-cpu -t "$tids" -o <data> -- sleep 8`. `-R` keeps the raw IBS registers, and `perf script -D -i <data>` prints them per sample: TagToRetCtr and CompToRetCtr (cycles to retirement, for every operation, also for L1 hits), DcL1TlbMiss, DcL2TlbMiss, DcL1TlbHit2M, DcL1TlbHit1G, DcPhyAddrValid, DcMissNoMabAlloc, DcMissLat, TlbRefillLat. This gives the wait of every K-row read, the page size of the TLB entry and the cycles of a TLB refill. Keep the `perf.data` file.
  2. A second text dump with `perf script -F comm,tid,cpu,time,period,ip,dso,dsoff,addr,weight,ins_lat,data_src`. The first dump keeps the old field list, because the existing tools parse only that list.
  3. A second capture with `-e ibs_op/cnt_ctl=1/`, which counts operations, so waiting does not shift the sample shares. Check `/sys/bus/event_source/devices/ibs_op/format/` first.
  4. Counter runs in the scheme of C1 with second-level TLB events by name: `PERFSTAT=29:16 PERFSTAT_EVENTS=cpu/event=0x03,umask=0x10,name=fp_ret_sse_avx_ops.bfloat_mac_flops/u,ls_l1_d_tlb_miss.all_l2_miss:u,ls_l1_d_tlb_miss.tlb_reload_4k_l2_hit:u,ls_l1_d_tlb_miss.tlb_reload_4k_l2_miss:u`.
- Recorded cost: the hooks "add about 3 us per layer to the timers of the same run" (`/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/memory/amd-regress-execution.md` line 34). So a capture run is not counted in results.

**(b) AMD, kernel 5.15 (andoria-b1a3).**

- From the records: per-thread IBS fails there. `perf record -q -e ibs_op// -c 100000 -d -o "$d/ibs.data" -- true` returned error 22 (`/home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/b1a3-perf-check.sh`, result `amd-mech-20261130/andoria-b1a3-perf-check-raw-20261201.txt` in the base folder). Only the method of C1 works: raw codes, the work counter plus 3 events per run.
- Proposed, not from the records: add the second-level TLB events to the tsv and to a run list through `spec-to-raw.py`. My recollection of the Linux table for event 0x45: unit mask 0x01 = 4k second-level hit, 0x08 = 1G hit, 0x10 = 4k miss, 0x80 = 1G miss, 0xf0 = all misses. Verify first, for example with `perf stat -vv -e ls_l1_d_tlb_miss.all_l2_miss true` on a kernel 6.8 machine.
- This route gives totals per thread, not per instruction. Machine rules: only when jhan names the machine, lease file read-only, all processes ended by 02:15 UTC, no kernel setting changed.

**(c) Intel Xeon 6962P.**

- From the records: on delphi-3b35 `kernel.perf_event_paranoid` is 4 and sudo asks for a password, so perf is closed (`/home/jhan/workspace/intel-AMX/exec/pr5666-intel-amd-20261201/README.md` line 114, `/home/jhan/workspace/intel-AMX/exec/3b35-inspect-20261112/cpu-firmware-delphi-3b35-tools.txt` line 6). The plan lists the counter test as test 5, not run (`/home/jhan/workspace/intel-AMX/muse-glimmer/status/PR5666-intel-amd-difference.md` lines 51, 112). Step 0 is an admin who opens the access. A request to an admin needs jhan's word.
- From the records: the same builds ran on delphi-3b35 (build E sha256 `fbd8a277d9bb7059`, build M `b2f272b7a728b502`, that README line 96), so the instruction addresses above hold there. The run must carry `TRON_AMX_DISABLE=1`. With AMX on, this loop works on only 4.82 % of the key tokens (README line 135). Scripts: `/home/jhan/workspace/intel-AMX/exec/intel-amd-diff-20261202/i3b35/`, with the same PERFSTAT hook.
- From the records (delphi-3bda, same CPU model, other workloads): `cpu/event=0xd1,umask=0x08,name=l1_miss/`, `cpu/event=0xd1,umask=0x10,name=l2_miss/`, `cpu/event=0xd1,umask=0x20,name=l3_miss/`, `cpu/event=0x12,umask=0x0e,name=dtlb_ld_walk/` (`/home/jhan/workspace/intel-AMX/exec/perf-model-20260903/run-perf-model.sh` line 315). The symbolic name `mem_load_retired.l1_miss` gave "Bad event name" there.
- Proposed, not from the records:
  1. Counters: `PERFSTAT=29:16 PERFSTAT_EVENTS=cycles:u,instructions:u,cpu/event=0xd1,umask=0x08,name=l1_miss/u,cpu/event=0xd1,umask=0x10,name=l2_miss/u,cpu/event=0x12,umask=0x0e,name=dtlb_ld_walk/u`, at the slow and at the fast offset.
  2. Load sampling. The PERFMEM hook is fixed to `-e ibs_op//`, so it needs a variable for the event: `perf record -q -e cpu/mem-loads,ldlat=<N>/P -d -W --sample-cpu -t "$tids" -o <data> -- sleep 8`, then `perf script -F comm,tid,cpu,ip,dso,dsoff,addr,weight,ins_lat,data_src`. Basis: the stored event list of delphi-3b35 has `mem-loads` and no `mem-loads-aux` (`/home/jhan/workspace/intel-AMX/exec/3b35-inspect-20261112/critic-delphi-3b35-probe.txt` line 160). The stored Intel manual shows `perf mem record -a --ldlat 128 sleep 1` (`/home/jhan/workspace/ai-runs/intel-prefetch-docs-20261202/text/248966-051-optman-v1.txt` lines 7939 to 7951). N must be low, or the L1 hits are dropped.
  3. Event names for blocked loads and the second-level TLB, from my recollection (verify with `perf list`): `ld_blocks.address_alias`, `ld_blocks.store_forward`, `dtlb_load_misses.stlb_hit`, `mem_inst_retired.stlb_miss_loads`.
- Without counter access only the ptrace sampler works there (`/home/jhan/workspace/intel-AMX/exec/pr5666-intel-amd-20261201/sampler/spsample.c`). It gives register values, and no cache or TLB data.

## Not found / uncertain

- No raw `perf.data` on the filer. Copies on the test machines: not checked.
- No Intel capture of any kind for this question. Opening counter access on delphi-3b35 is jhan's decision.
- Why `--data-page-size` fails on kernel 6.8: not recorded. Why IBS returns error 22 on kernel 5.15: not recorded. Hypothesis: IBS is a per-CPU event source there. Check: a per-CPU capture by an account with that right.
- Weight as "cycles of cache-miss wait" is the reading of the stored scripts. Hypothesis: the stored TLB field does not test the valid bit of the IBS register. Check: the raw dump of step (a) 1.
- Codes of the second-level TLB events: not in the records. Intel event names beyond the recorded raw codes: not verified. No `perf list` of delphi-3b35 is stored.
- Whether `ibs_op` on these machines offers `cnt_ctl`: not recorded. perf version of andoria-07: not recorded (andoria-11: 6.8.12).
- `queue-andoria-07c.sh` and `queue-andoria-07d.sh` name Zen events, but no stored counter file holds them.
- D1 and the new table are exploring data: one run pair per machine. C1 has 2 runs per side and group.
---
name: andoria-07-perf-ibs-recipe
description: "perf counters and IBS load samples work as jhan on andoria-07 (no sudo); valid AMD event names for perf 6.8.12, scripts, traps (pgrep self-match, NFS lag of done markers, record times from the clock)"
metadata:
  node_type: memory
  type: reference
  originSessionId: 62013e3d-656a-4524-adf5-03b755751b4e
  modified: 2026-12-04T01:35:01.240Z
---

Found 2026-12-03/04 on andoria-07 (2 x EPYC 9654, perf 6.8.12, no sudo). See [[andoria-test-machines-facts]] for the machine rules and [[kvhello-kvmini-amd-offset-repro]] for the program measured.

- Counters: `perf stat -x, -e <events with :u>` on the program, groups of at most 5 events plus the work counter `ls_dispatch.store_dispatch:u`. Script `exec/intel-amd-followup-20261203/hello/perf-kv.sh` (9 groups, 2 passes), read-out `perf_kv_report.py DIR TAG LEVEL REF_OFFSET`.
- Valid event names: `l2_cache_req_stat.ls_rd_blk_c`, `l2_cache_req_stat.dc_hit_in_l2`, `ls_hw_pf_dc_fills.*`, `ls_dmnd_fills_from_sys.*`, `ls_any_fills_from_sys.*`, `ls_alloc_mab_count`, `ls_mab_alloc.*`, `l2_request_g1.*`, `l2_pf_hit_l2.*`, `l2_pf_miss_l2_hit_l3.*`, `l2_pf_miss_l2_l3.*` (each with `l1_stream`, `l1_stride`, `l1_region`, `l2_stream`), `ls_l1_d_tlb_miss.*`, `ex_no_retire.load_not_complete`, `de_dis_dispatch_token_stalls1.*`, `ls_bad_status2.stli_other`, `ls_stlf`. NOT valid: `l2_cache_misses_from_l1_dc_miss`.
- IBS samples: `perf record -e ibs_op// -c <period> -R` then `perf script -D` and a parser of the raw IBS registers (`ibs-kv.sh`, `ibs_parse.py`, read-out `ibs_kv_report.py LABEL=FILE.tsv.gz ...`). Period 2,000,000 gives about 150,000 K-row load samples in 80 s with 24 threads.
- For tron engines the fork amd-capture wrote `exec/intel-amd-followup-20261203/a07/` (queue-extra.sh, preflight.sh, run lists as run `specs/kcapw.spec`, kcap_readout.py, kcap_verdict.py, kcap_timesplit.py, kcap_tlbcheck.py, ibs_parse2.py) and the record `amd-capture.md` (results of the capture of 2026-12-04 in its section 12).
- Group size with the work counter `fp_ret_sse_avx_ops.bfloat_mac_flops:u` on engine threads (measured by `preflight.sh`, 2026-12-04, `nmi_watchdog` 1): work counter + 3 events is counted 100 % of the time; + 4 events 79 to 80 %; + 5 events 66 to 83 %. Larger groups give scaled counts (estimates). Run the preflight before a new event list.
- Sample lists of a window started at a fixed time after the load start compare unequal context lengths between a slow and a fast run (5 to 8 % on 2026-12-04). Miss shares per access are safe; "cycles per token" is not. Start a window at a fixed token, or count the work in the same window.
- AMD prefetcher switch: MSR C000_0108 bits 0 L1Stream, 1 L1Stride, 2 L1Region, 3 L2Stream, 5 UpDown (stored vendor text `exec/results/amd-mech-20261130/vendor-texts.md` section F.2). Needs root; never on andoria-b1a3.

Traps:
- `pgrep -f <pattern>` matches its own shell command line when the pattern is in it; use `pgrep -x <name>` or filter `ps` output.
- A done marker written on the test machine can appear on the agent machine 1 to 3 minutes late (NFS). The data files are readable earlier; check the per-scan `.done` files or the log end instead of waiting for the chain marker.
- Record times only from `date -u`; `exec/intel-amd-followup-20261203/add-row.py "<what>" "<detail>"` appends a README state row with the clock time. Three hand-typed times were wrong on 2026-12-03.
- An estimate of run time from another thread count was off by a factor of 6 (12 s per scan with 24 threads, not 70 s): read the first scan's facts file before planning a chain.
- `perf script -D` of a capture taken with `-d` prints a line ` . data_src: 0x...` before the normal sample line. A parser that takes the first dotted line for the sample line compares nothing (found by the preflight on 2026-12-04; `ibs_parse2.py` skips lines that start with a dot).
- `perf record` on threads ends about 5 s after its last sample. Take the last sample, not the end of the process, as the end of a window.
- The sample lists hold file offsets (address minus 0x1000 for rinzler of build E), not addresses.

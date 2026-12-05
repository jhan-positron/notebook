# Topic A: the Intel test queues on delphi-3b35, and what two new queues need

## Short version

The Intel queues ran rinzler by hand from a local script copy on delphi-3b35, started by one detached `queue-extra.sh` command and watched only through the shared results folder. Every probe-build run on Intel had AMX switched off. So the K prefetch request with AMX on, and the fix build against its base, are both not measured on Intel.

**Words used here**
- tron: the inference program under test. rinzler: its production server. runtron: its command-line tool.
- AMX: the tile-matrix instructions of the Intel CPU. `TRON_AMX_DISABLE=1` switches them off. The Intel CPU then runs the dotter loop (the dot-product loop that the AMD CPU runs).
- K row: the stored key vector of one token. The request: `TRON_PROBE_K_PREFETCH=8` (the loop asks for the K row that it reads 8 key tokens later).
- Cell: one model with one load. Arm: one build with its environment. Pass: the run number inside a run name.
- Pilot run: a run with tron's timers (`TRON_ATTN_STATS=1`, 1 round). Counted pass: a run without timers.
- Layer time: mean time of one software-attention layer, in us (microseconds). Block: 16 key tokens, timed in ticks (2.7 GHz on this machine).
- Side A / side B: the array that the softmax step writes lies at offset 512 / 2,304. A0, B0, A8, B8: the side without / with the request.
- Build Y: probe build with block timers and all switches. Build A: the draft K prefetch fix on tron main `da12ea94c2`. Nightly build x / y: package of 2026-11-25 (before the AMX code) / 2026-11-26 (with it).

**Paths**
- `E` = `/home/jhan/workspace/intel-AMX/exec/intel-amd-diff-20261202`
- `R` = `/home/jhan/workspace/intel-AMX/exec/results/intel-amd-diff-20261202`
- `P1` = `/home/jhan/workspace/intel-AMX/exec/pr5666-intel-amd-20261201`
- `F` = `/home/jhan/workspace/intel-AMX/exec/amd-fix-20261128`
- `LOC` = `/var/tmp/jhan/intel-amd-diff-20261202` (local disk of delphi-3b35)

## 1. Runbook

- Script source: `E/i3b35/`. Local copies: `LOC/scripts-01`, `scripts-02`, `scripts-03`. `scripts-03` (2026-12-02 23:42 UTC) is the newest and holds cells T, K, X and arms Y, Y2 [R1 rows 19:02, 23:51].
- Staging, verbatim (`O=R`, `T=$(date -u +%H%M)`) [R12]:

```
timeout 120 ssh -o BatchMode=yes -o ConnectTimeout=15 delphi-3b35 "D=/var/tmp/jhan/intel-amd-diff-20261202; I=/home/jhan/workspace/intel-AMX/exec/intel-amd-diff-20261202/i3b35; date -u +'%FT%TZ on delphi-3b35: stage the script copy scripts-03'; echo \"queue or engine processes of ours: \$(pgrep -u jhan -f '[q]ueue-extra|[r]inzler' | wc -l)\"; [ -e \$D/scripts-03 ] && { echo 'scripts-03 exists already'; exit 9; }; cp -r \$I \$D/scripts-03 && diff -rq \$I \$D/scripts-03 && echo 'COPY-IDENTICAL to the shared folder'; bad=0; for f in \$D/scripts-03/*.sh; do bash -n \$f || bad=1; done; echo \"syntax errors: \$bad\"; echo '--- difference to scripts-02:'; diff -r \$D/scripts-02 \$D/scripts-03; echo '--- free huge pages of 1 GiB per NUMA node:'; cat /sys/devices/system/node/node*/hugepages/hugepages-1048576kB/free_hugepages | tr '\n' ' '; echo; ls -la /dev/hugepages/ | tail -n +2 | cut -c1-120" 2>&1 | tee $O/delphi-3b35/stage-scripts-03-$T.txt
```

- Start of queue k10i, verbatim (here `$D` = `R/delphi-3b35`) [R12]:

```
timeout 60 ssh -o BatchMode=yes -o ConnectTimeout=15 delphi-3b35 "S=/var/tmp/jhan/intel-amd-diff-20261202/scripts-03; P=/home/jhan/workspace/intel-AMX/exec/intel-amd-diff-20261202/i3b35/specs/k10-intel.spec; X=\$S/queue-ext; X=\${X}ra.sh; date -u +'%T UTC before the start, on delphi-3b35, queue k10i from scripts-03'; n=\$(grep -vc '^#' \$P); echo \"run lines of the run list as this machine reads it: \$n\"; [ \"\$n\" = 38 ] || { echo 'NOT STARTED: the run list does not have 38 run lines here'; exit 9; }; q=\$(pgrep -u jhan -fc '[q]ueue-ext[r]a'); e=\$(pgrep -u jhan -fc '[b]in/rinzl'); echo \"queue processes of ours: \$q, engine processes of ours: \$e\"; [ \"\$q\" = 0 ] && [ \"\$e\" = 0 ] || { echo 'NOT STARTED: a queue or an engine of ours runs'; exit 9; }; (setsid nohup bash \$X \$S \$P k10i >/dev/null 2>&1 </dev/null &); sleep 2; date -u +'%FT%TZ after the start command'; pgrep -u jhan -fa '[q]ueue-ext[r]a' | cut -c1-200" 2>&1 | tee $D/queue-k10i-start.txt | cut -c1-220; date -u +'%FT%TZ'
```

- A new queue changes three items of that command: `P=` (spec path), the count `38`, the name `k10i`.
- Before the start, the session stored a load snapshot: `bash /home/jhan/workspace/intel-AMX/exec/3b35-inspect-20261112/load-snapshot.sh` over ssh, into `R/delphi-3b35/load-snapshot-<time>.txt` [R12].
- Before the real queue, a smoke queue of 1 run (`E/i3b35/specs/smoke-k10-intel.spec`, pass 69991) ran. Its check [R12]:
  `python3 -B E/smoke-check.py T__Y__p69991 --engines "1,2" --users 4 --hugepages 16 --workers 55 --sha a0b197549f9e764e --layout TP4 --probe --env "$env" --l2 R/delphi-3b35/l2`, then `python3 -B E/k10-readout.py intel --logline T__Y__p69991 T__Y__p63991`.
- End markers in `R/delphi-3b35/`: `queue-<name>.done` holds `done`, `failed chains: N`, `prepare failed`, `no spec file …` or `no arms file …` [R2]. `chain-extra-<name>.done` holds `ok (failed attempts that were repeated: 0)`. Each good run leaves `l2/<cell>__<arm>__p<pass>.ok` [R3][R4][R11].
- Watcher: `bash E/watch-queue-i3b35.sh k10i 38 69001 70016 1700`, under the Monitor tool with `timeout_ms` 1800000, restarted at its 1,700 s limit [R12]. Arguments: `<queue name> <total runs> <first pass> <last pass> [<seconds>]`. It reads only the shared folder. It prints a line for the pattern `rc=[1-9]|RUN-(FAILED|VOID|STOPPED|REFUSED|ABORTED)|refused|void|dropped|another chain|attempt 2|stopped:` and a progress line every 600 s. It ends when `ls "$R" | grep -qx "queue-$NAME.done"` matches. It has no watchdog. Its count is too high when earlier runs lie inside the pass range [R10][R12].
- Read-out: `python3 -B E/k10-readout.py intel 8 "T X" --json R/test10-intel-readout-$T.json > R/test10-intel-readout-$T.txt` [R12].
- Run time, computed from `l2-chain.log` (216 runs, 0 problem lines) [R19]: cell H 56.1 s mean (53 to 68 s), cell T 57.0 s, cell X 110.5 s (109 to 112 s), cell K 74 s (1 run). Gap between runs 3.7 s. Queue k10i: 38 runs in 52 min 14 s (00:45:03 to 01:37:17 UTC) [R1 rows 00:45, 01:39].

## 2. Spec format

`<pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>` [R2 l.15]. One line is one chain with fresh engines. Lines run in file order. The run name is `<cell>__<arm>__p<pass>` [R2][R3].

Cells [R3 l.33-39]. The Muse Glimmer cells run 1 engine on `--instance 1,2` (4 cards) with 16 huge pages of 1 GiB, port 13900, `AFFINITY` 87-95, load client on CPUs 72-74 [R4][R6][R11 `l2/T__Y__p69001.txt`].

| Cell | Model | Users | Prompt | Generated tokens |
|---|---|---|---|---|
| G | Muse Glimmer 30B, 4 cards | 8 | 1024 | 1,536 |
| H | same | 4 | 1024 | 1,536 |
| T | same | 4 | 2048 | 1,024 |
| K | same | 8 | 2048 | 1,024 |
| X | same | 16 | 2048 | 1,024 |
| L | llama-3.1-8b, 2 cards (`INST_TP2="2,4 3,4"`) | 32 | 4096 | 1,536 |
| C | same | 8 | 1024 | 1,536 |

Two real lines of `E/i3b35/specs/k10-intel.spec` (equal to `R/delphi-3b35/queue-extra-k10i.spec`):

```
69001|T|Y|1|TRON_ATTN_STATS=1 TRON_PROBE_W_IS_S=1 TRON_PROBE_W_OFFSET=1280 TRON_PROBE_Q_OFFSET=2304 TRON_PROBE_W_LAYOUT=rows TRON_PROBE_W_ROTATE=0 TRON_PROBE_S_ROTATE=0 TRON_PROBE_BARRIER=0 TRON_PROBE_S_PAGE=0 TRON_PROBE_S_PREFETCH=0 TRON_PROBE_FILL_DOWN=0 TRON_PROBE_TOKEN_FENCE=0 TRON_PROBE_EXP_SEPARATE=0 TRON_PROBE_S_OFFSET=2304 TRON_PROBE_E_OFFSET=2048 TRON_PROBE_E_PREFIX=0 TRON_PROBE_E_OVERRUN=0 TRON_PROBE_E_SPLIT=0 TRON_PROBE_E2_OFFSET=2048 TRON_PROBE_E_TOUCH=0 TRON_PROBE_K_PREFETCH=8 TRON_AMX_DISABLE=1||cell T (users: 4) pair 1 setting B8
69002|T|Y|1|TRON_ATTN_STATS=1 TRON_PROBE_W_IS_S=1 TRON_PROBE_W_OFFSET=1280 TRON_PROBE_Q_OFFSET=2304 TRON_PROBE_W_LAYOUT=rows TRON_PROBE_W_ROTATE=0 TRON_PROBE_S_ROTATE=0 TRON_PROBE_BARRIER=0 TRON_PROBE_S_PAGE=0 TRON_PROBE_S_PREFETCH=0 TRON_PROBE_FILL_DOWN=0 TRON_PROBE_TOKEN_FENCE=0 TRON_PROBE_EXP_SEPARATE=0 TRON_PROBE_S_OFFSET=2304 TRON_PROBE_E_OFFSET=2048 TRON_PROBE_E_PREFIX=0 TRON_PROBE_E_OVERRUN=0 TRON_PROBE_E_SPLIT=0 TRON_PROBE_E2_OFFSET=2048 TRON_PROBE_E_TOUCH=0 TRON_AMX_DISABLE=1||cell T (users: 4) pair 1 setting B0
```

- Side A is the same string with `TRON_PROBE_S_OFFSET=512` (verbatim in `E/i3b35/specs/users-intel.spec` l.6).
- Reference line: `69901|H|x|1|TRON_ATTN_STATS=1||reference point 1, nightly file x` (same for `y`).

## 3. AMX

- No run script sets `TRON_AMX_DISABLE`. Only the spec makers write it into the environment field: `make-k10-spec.py` l.44, `make-test2-spec.py` l.62, `make-users-spec.py` l.41, `make-y2-spec.py` l.66, `make-scan-spec.py` l.66 [R8]. It reaches rinzler through `ENVX` on the `env -i` start line [R4 l.75][R5].
- Run lines with AMX off, per Intel spec [R19]: test2 32 of 38, test2b 32 of 40, test3 48 of 54, users 32 of 38, k10 32 of 38. The other lines are the reference runs of nightly builds x and y in cell H.
- `K_PREFETCH` occurs under `exec/results/*/delphi-3b35` only in the k10i and k10smoke specs and the queue log. All 17 such lines carry `TRON_AMX_DISABLE=1` [R19]. So no Intel run has the request with AMX on.
- A8 against A0 (the request at the slow offset) did not run on Intel. It was conditional (base 71000) [R1 l.659].

Intel runs with AMX on (none has the request):

| Test | Tool and build | What differed | Runs | Result |
|---|---|---|---|---|
| Reference runs of every queue | rinzler, nightly build y, cell H | nothing | 3 per queue | 225.06 to 227.33 us. AMX worked on 95.18 % of the CPU key tokens [R1][R11] |
| A2 | runtron, build E, 4 users | arrays at 512 against 2,304 | 8 (4 pairs) | 217.903 against 218.062 us, -0.073 % (-0.746 to +0.601 %), "same". Decode rate 81.407 against 81.349 tokens per second per user [R13] |
| B3 | runtron, build E | `s_pages` 2,560 against 2,304 | 16 (8 pairs) | -0.002 % (-0.383 to +0.379 %), "same" [R13] |
| LQ 31201 | rinzler, nightly build y, cell H | `GLIBC_TUNABLES=glibc.rtld.optional_static_tls=1152` (arrays 512 against 3,968) | 8 (4 pairs) | 226.19 against 225.69 us, +0.223 % (-0.347 to +0.793 %), "same" [R13] |
| gscan | runtron, build M, 8 users | 8 glibc settings | 8 | 58.141 to 58.372 tokens per second, span 0.40 % [R14] |
| S7 | runtron, counted passes | base m against builds f, s | 4 passes | Muse Glimmer +0.05 % (-0.43 to +0.54 %) and -0.16 % (-0.54 to +0.22 %) [R14] |

Files: `exec/results/pr5666-intel-amd-20261201/delphi-3b35/{A2-look1,B3-look2,LQ-31201}.json`, `exec/results/amd-fix-20261128/delphi-3b35/gscan-m.json`.

## 4. Arms and builds

Arm table of `E/i3b35/settings-delphi-3b35.sh` [R6]:

| Arm | `L2_VER_<arm>` | `L2_SHA_<arm>` | What |
|---|---|---|---|
| x | `2026.11.25-73ab1891` | `fd70ecfa81dc80a8` | nightly build before the AMX code |
| y | `2026.11.26-d78690db` | `83fc3961befa17d9` | nightly build with the AMX code |
| M | `swdbuild.m-d78690db` | `b2f272b7a728b502` | own build of the nightly commit |
| E | `swdbuild.e-311138e0` | `fbd8a277d9bb7059` | probe build with offset switches |
| S | `swdbuild.s-986cdca5` | `197563b6ffaf52c0` | build s of the fix work |
| Y | `swdbuild.y-8ea3868a` | `a0b197549f9e764e` | block timers plus all switches |
| Y2 | `swdbuild.y2-0b94c249` | `e1f1d51e6634157d` | Y plus waits and extra reads |

- Not in the Intel table: P (`swdbuild.p-68cb84ce`, `7cc6705c8416414a`: build E plus the request switch, no block timers) and A (`swdbuild.a-d75c6696`, commit `d75c66968e`, rinzler sha256 starts `9491789a023603a1`) [R15]. Build A is staged. No base build of `da12ea94c2` exists [R16].
- Build source on the shared folder: `/home/jhan/workspace/ai-runs/amd-fix-20261128-stage/unpacked/<VERSION>/opt/positron` (nightly packages: `/home/jhan/workspace/ai-runs/amd-regress-20261127-debs/unpacked/`) [R5].
- Arm tree on the machine: `/var/tmp/jhan/l2-arm-<arm>/tron-<VERSION>`. `l2-prepare-arms.sh` copies it, reads it once and checks the sha256 (mismatch: marker `prepare failed`). `l2-run.sh` checks the running program again (RUN-ABORTED) [R4][R5][R11].
- A new arm needs two lines (`L2_VER_`, `L2_SHA_`). Route 1: add them to the settings file and stage a new script copy, as done for arm Y [R1 row 19:00]. Route 2: an arms file as 4th argument of `queue-extra.sh`. It may also hold `L2_ENV_<arm>` or `L2_ENV_<arm>_<cell>` [R2 l.17-18, 38-45]. No queue of this work used route 2 [R11 `queue-extra.log`].
- Build and stage in one command: `ssh jhan@sw-dev-01 'podman exec -d claude-dev env TAG=<tag> REF=<commit> bash <build-swdev.sh>'` [R14]. Build A took 648 s [R15].

## 5. Read-outs

| Script | Computes | Verdict words | Limits |
|---|---|---|---|
| `E/test2-readout.py` | per run: layer time, join wait, AMX share, block histogram, mean block | "differs, side A is higher / lower", "same", "open" | layer time 1.17 %. Reference span above 1.17 % marks a noisy queue. Hard-coded: cell H, arm Y, passes 51000 / 52000 |
| `E/test1-readout.py` | AMD pairs | "differs, side A is slower / faster", "same", "open" | 2.6 us |
| `E/users-readout.py` | block difference in ticks, by users | "a block difference shows" / "no block difference shows". "higher / lower with more users", "not decided" | AMD 2.6 us, Intel 1.17 % |
| `E/k10-readout.py` | D0 = A0 - B0, D8 = A8 - B8, RB = B8 - B0, RA = A8 - A0 for mean block, share of slow blocks, layer time, join wait | "lower / higher with the request", "not decided" | hard-coded: arm Y (l.81), bases (l.37), references 69901-69903 (l.205), title "AMX off" (l.203) |
| `E/y2-readout.py` | test 7 | | `--limit-block 37.0` ticks (AMD), `--limit-layer 2.6` us |
| `P1/l2/l2-pairs.py` | layer time in percent for two arms, plus the decode rate | "differs", "same", "open" | `--T 1.17`. 4 or 8 pairs only (l.31) |
| `F/analyze.py --level L2` | decode rate of counted rinzler passes | "loss", "no loss of the nightly size", "open" | D/2, D = 1.7 % for Muse Glimmer. Cells G, L, C only (l.129-132) |

- Interval = mean ± f × sd of the pair differences. f = 2.09 for 4 pairs (exact 2.0883), 1.00 for 8 (1.0045), 0.6225 for 16, 1.29 for 6, 1.56 for 5, 3.58 for 3 [R9][R1 l.37, l.663].
- 1.17 % = 2.6 us over 221.82 us [R13 `l2-pairs.py` header].
- Slow block limit: 1.5 × the upper edge of the middle class of side B. That gave 5,888 ticks on Intel and 3,072 on AMD [R1 row 19:45].
- Decode rate of a rinzler run: `l2/<run>.json`, field `summary.tps` (mean rate over generated tokens 896 to 1,024), also `summary.tps_all_tokens` and `summary.ttft` [R7][R11]. The same rate is in `l2/<run>.txt`, line `L2-LOAD COMPLETE: … mean X TPS in the capture interval`. `l2-pairs.py` reads that line (l.47-53). `analyze.py` reads the JSON (l.137-150).
- No read-out of `E` reads a decode rate [R19].
- Computed in this step from the stored test 10 files, runs with timers, 8 pairs each [R19]: with the request, cell T +0.412 % (+0.130 to +0.694 %), cell X +0.623 % (+0.059 to +1.186 %).

## 6. Guards, cleanup, traps

- Per run [R4][R7]: host name check. An existing `.ok` skips the run ("already done", l.55). `load-snapshot.py` refuses with RUN-REFUSED (exit 3). With the settings of this machine (`FOREIGN_PROC_LIMIT=1000000`, `BUSY_LIMIT=100`, `LOAD_ALLOW_USERS=1`) only "cards open" can refuse. A second snapshot after the run can void it (exit 5).
- Chain [R3]: a refused or void run waits 120 s, up to 120 tries. A failed run is repeated once. Two failures drop the cell. A failed chain does not stop the queue [R2].
- Cleanup, verbatim [R12]:

```
timeout 100 ssh -o BatchMode=yes -o ConnectTimeout=15 delphi-3b35 'date -u +"%FT%TZ on $(hostname)"; q=$(ps -u jhan -o args | grep -c "[q]ueue-extra.sh"); e=$(pgrep -u jhan -c -x rinzler); m=$(mount | grep -c "/var/tmp/jhan"); echo "queue processes of ours: $q, engine processes of ours: $e, statistics mounts of ours: $m"; if [ "$q" -ne 0 ] || [ "$e" -ne 0 ] || [ "$m" -ne 0 ]; then echo "NOT CLEANED: something of ours still runs"; else for f in /dev/hugepages/slice-*-of-8; do [ -e "$f" ] && [ -O "$f" ] && ! fuser -s "$f" 2>/dev/null && rm -f "$f" && echo "removed the huge page file $f (ours, not mapped)"; done; fi; echo "=== huge page files now"; stat -c "%n %s %U %G %a %y" /dev/hugepages/*; grep -H . /sys/devices/system/node/node*/hugepages/hugepages-1048576kB/free_hugepages; echo "=== load snapshot"; bash ~/workspace/intel-AMX/exec/3b35-inspect-20261112/load-snapshot.sh' > "$O/cleanup-and-load-$T.txt" 2>&1
```

- Last recorded state (2026-12-03 01:38 UTC): our 4 huge page files removed, the 4 files of account disagg left, free 1 GiB pages 208 of 256 on node 0 and 256 of 256 on node 1. The other socket was 42.4 % busy [R11]. Arm trees, run files and script copies stay on the machine [R1 row 21:22].

Traps:
1. A start check with `pgrep -f` matched its own ssh command line. Two start commands refused. The working form splits the script name [R1 row 00:44][R12].
2. NFS: a test for one new marker said "missing" for 103 s. List the folder [R1 row 19:06].
3. No `taskset` and no extra environment on the start command. An earlier `env CPU=96` was inherited by later runs [R1 row 19:02][R13].
4. No side command on engine CPUs and no ssh to the machine while a queue runs [R18].
5. `l2-load.py` fails with "no capture interval" below 1,024 generated tokens [R1 row 23:20].
6. A used pass number is skipped silently. Highest used pass: 70016. 71000 is reserved [R19].
7. The prepare step must use `L2_PREP_CPU=96`. CPU 0 belongs to the other users [R2].
8. perf is closed (`kernel.perf_event_paranoid` = 4, no sudo). The perf hooks of `l2-run.sh` cannot work. Array offsets are read with the ptrace sampler through the hook `WRAP=<…>/spwrap.sh`. It lives in `P1/l2/`, not in the i3b35 copy [R13][R18].
9. `smoke-check.py --probe` fails on an AMX-on run (l.119 demands an AMX share of 0.0) [R10].
10. Report the load of the shared machine in every performance report [R18].

## 7. Proposal

### (i) AMX on: offsets and the request, 4 and 16 users (jhan: "this is a worthy test")

- Design: build Y, cells T and X, the four settings A0, B0, A8, B8 in each round, no `TRON_AMX_DISABLE`. One binary keeps the offsets equal between request on and off, as the handoff demands [R16].
- No change in `i3b35/*.sh` or the settings file. `scripts-03` holds cells T, X and arm Y.
- Lines that must change:
  - `E/make-k10-spec.py`: l.44 (`extra` must be empty), l.82-84 (the Intel list holds only B8/B0 per cell), l.35 (bases), l.60 (text "AMX off"), l.78 and l.91 (smoke and reference passes).
  - `E/smoke-check.py` l.119.
  - `E/k10-readout.py` l.37, l.203, l.205, l.207-211.
- New pass bases (unused): 72000 (T, side B), 73000 (T, side A), 74000 (X, side B), 75000 (X, side A), references 72901-72903, smoke 72991.
- Spec lines. `<B>` = the environment of line 69002 above without ` TRON_AMX_DISABLE=1`. `<A>` = `<B>` with `TRON_PROBE_S_OFFSET=512`.

```
72001|T|Y|1|<B> TRON_PROBE_K_PREFETCH=8||AMX on, cell T (users: 4) round 1 setting B8
72002|T|Y|1|<B>||AMX on, cell T (users: 4) round 1 setting B0
73001|T|Y|1|<A> TRON_PROBE_K_PREFETCH=8||AMX on, cell T (users: 4) round 1 setting A8
73002|T|Y|1|<A>||AMX on, cell T (users: 4) round 1 setting A0
74001|X|Y|1|<B> TRON_PROBE_K_PREFETCH=8||AMX on, cell X (users: 16) round 1 setting B8
72901|H|y|1|TRON_ATTN_STATS=1||reference point 1, nightly file y
```

- Start: the k10i command with the new spec path, count and name.
- Decode rate: `python3 -B P1/l2/l2-pairs.py --l2 R/delphi-3b35/l2 --cell T --first 72001 --arm-a Y --arm-b Y --T 1.17 --pairs 8`. Pair i is pass first+2i against first+2i+1. Or read `summary.tps` directly.
- Time, est. from the measured run times: 8 rounds = 70 runs, about 99 min. 4 rounds = 38 runs, about 53 min (factor 2.09).

**What the block timers of build Y can show with AMX on.** The records do not say. Reading of the source [R17]: a dense page returns through `apply_dense_amx_page` at l.2541, before the probe offsets (l.2545-2565), the block timers (l.2649-2693) and the request (l.2696-2711). That AMX path has its own arrays (`s_pages` l.2406, `amx_o` l.2439), no probe switch, no timer, no request.
- So with AMX on, the offset switch, the block timers and the request act only on the dotter-loop share. That share was 4.82 % of the CPU key tokens in rinzler cell H (nightly build y) and 3.4 % in runtron [R13][R11].
- The timers can show whether the request changes those blocks. They cannot show anything about K row reads of the AMX kernel.
- Layer time and decode rate cover both paths.
- The arrays of the AMX path move only with the glibc setting (as in LQ 31201) or with build G (`TRON_PROBE_AS_OFFSET`, `TRON_PROBE_AO_OFFSET`). Build G is not in the staged folder [R14].

### (ii) Base build against the fix build, AMX on and off (jhan: "measure this prefetch fix on Intel")

- Build first: `REF=da12ea94c2` with `/home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/build-swdev.sh` (the copy that made build A). A two-character tag such as `a0` fits the pattern `???build.*` of `l2-start.sh`.
- The handoff says the address arithmetic of the draft must be corrected. The corrected code is a new build [R16 point 10].
- The handoff demands the array offsets of both builds before any A/B test [R16]. On this machine that is a position run with the `WRAP` hook.
- Arms (settings file plus copy `scripts-04`, or an arms file):

```
L2_VER_A=swdbuild.a-d75c6696
L2_SHA_A=9491789a023603a1
L2_VER_A0=swdbuild.a0-<8 hex of the commit>
L2_SHA_A0=<first 16 hex of the sha256 of its bin/rinzler>
```

- Pilot pairs (layer time, plus decode rate with timers):

```
76001|T|A|1|TRON_ATTN_STATS=1||AMX on, cell T pair 1, fix build
76002|T|A0|1|TRON_ATTN_STATS=1||AMX on, cell T pair 1, base build
77001|T|A|1|TRON_ATTN_STATS=1 TRON_AMX_DISABLE=1||AMX off, cell T pair 1, fix build
77002|T|A0|1|TRON_ATTN_STATS=1 TRON_AMX_DISABLE=1||AMX off, cell T pair 1, base build
```

  Read: `l2-pairs.py --l2 R/delphi-3b35/l2 --cell T --first 76001 --arm-a A --arm-b A0 --T 1.17 --pairs 8` (same with 77001, and with cell X on other bases).
- Counted passes (decode rate as the nightly reads it): lines `78001|G|A|4|||…` and `78001|G|A0|4|||…` (AMX off: environment `TRON_AMX_DISABLE=1`, other passes). Read: `python3 -B F/analyze.py R/delphi-3b35 78001-78004 --level L2 --pairs A0:A`. For cells T or X, `analyze.py` l.129-132 must get those cells.
- runtron alternative: `(setsid nohup env BUILDS="a0 a" AMX=on PASSES="1 2 3 4" bash <local copy>/queue-3b35-s7.sh …)`, read by `rt-pairs.py … --amx on --pair a0:a`. Lines to change: `stage-runtron.sh` l.14 (`BUILD=`, the tree of build A is `/home/jhan/workspace/ai-runs/amd-mech-20261130-build/swd-a`) and `queue-3b35-s7.sh` l.29 (`RES=`) [R14].
- Time, est.: 8 pilot pairs × 2 AMX modes in cells T and X = 64 runs, about 93 min.

## Not found / uncertain

- The staging, start and cleanup commands come from the session transcript, not from the README.
- The present state of delphi-3b35 was not checked (no ssh). Whether `scripts-03` and the arm trees still exist is inferred from the cleanup command, which removes only huge page files.
- No probe-build run with AMX on exists in rinzler. Whether build Y runs cleanly there is not tested. The AMX share in cells T and X is not measured.
- The statement on the block timers with AMX on is my reading of the source, not a record.
- Whether build A has a switch for its request: not read. Whether `TRON_ATTN_STATS=1` works on a build of `da12ea94c2`: not tested (it works on nightly builds x and y).
- The `L2_SHA_` format (first 16 hex digits of the rinzler sha256) is inferred from the existing lines.
- The arms-file route is untested in this script copy.
- Run time of a counted pass with 4 rounds: not found. The time estimates come from AMX-off pilot runs.
- Cell K run time rests on 1 run. Huge pages and ports of the 2-card cells L and C: not read.
- `--refs` of `l2-pairs.py`, `rt-one.sh` and the full `rt-pairs.py`: not read. The units of `LIMITS` in `test2-readout.py`: not re-read.
- Whether the arm tree path length matters on the Intel CPU: not found.

## References

- [R1] `E/README.md` (state rows by UTC time, lines as given)
- [R2] `E/i3b35/queue-extra.sh`
- [R3] `E/i3b35/l2-chain.sh`
- [R4] `E/i3b35/l2-run.sh`
- [R5] `E/i3b35/l2-start.sh`, `l2-stop.sh`, `l2-prepare-arms.sh`
- [R6] `E/i3b35/settings-delphi-3b35.sh`
- [R7] `E/i3b35/load-snapshot.py`, `E/i3b35/l2-load.py`
- [R8] `E/make-k10-spec.py`, `make-test2-spec.py`, `make-users-spec.py`, `make-y2-spec.py`, `make-scan-spec.py`
- [R9] `E/test1-readout.py`, `test2-readout.py`, `users-readout.py`, `k10-readout.py`, `y2-readout.py`, `sw-own-join.py`
- [R10] `E/smoke-check.py`, `E/watch-queue-i3b35.sh`
- [R11] `R/delphi-3b35/`: `l2-chain.log`, `queue-extra.log`, `queue-*.done`, `queue-extra-k10i.spec`, `cleanup-and-load-20261203-0138.txt`, `filepages-l2-*.txt`, `l2/T__Y__p69001.txt`, `l2/T__Y__p69001.json`, `l2/logs/H__y__p69903.1-2.attnstats`. Also `R/test10-intel-readout-20261203-0138.txt`
- [R12] session transcript `/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/b715106f-0b95-4772-a24b-624ae8b0a043.jsonl`
- [R13] `P1/README.md`, `P1/l2/l2-pairs.py`, `P1/l2/specs/lq.spec` (l.8-9), `P1/l2/spwrap.sh`
- [R14] `F/README.md`, `F/queue-3b35-s7.sh`, `F/rt-pairs.py`, `F/analyze.py`, `F/build-swdev.sh`, `F/stage-runtron.sh`
- [R15] `/home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/b1a3/settings-andoria-b1a3.sh`, `/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/build/build-a.txt`
- [R16] `/home/jhan/workspace/intel-AMX/muse-glimmer/status/12-1-handoff.md`, sections 4 and 5 (l.262-344)
- [R17] `/home/jhan/workspace/ai-runs/amd-mech-20261130-build/swd-y/h/tron/models/self_attention.hpp`, l.2358-2711
- [R18] memory notes `timed-runs-keep-side-commands-off.md`, `intel-amd-difference-plan.md`, `ptrace-sampler-without-perf.md` under `/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/memory/`, and `/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX/memory/delphi-3b35-default-server.md`
- [R19] computed in this step from the stored files named beside the number. Not in the record.
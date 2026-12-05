# TOPIC E: tron builds on sw-dev-01 (read only, state of 2026-12-03 22:45 UTC)

**Short version.** The draft fix is already compiled (build A, staged as `swdbuild.a-d75c6696`), and its patch file equals its commit. Its base commit `da12ea94c2` has no build, so one build of est. 11 minutes on sw-dev-01 gives a comparable pair, and a build needs no go from jhan. No staged build holds runtron, and build A never ran on a test machine.

**Shorthands.** `X` = `/home/jhan/workspace/intel-AMX/exec`. `R` = `X/results`. `AI` = `/home/jhan/workspace/ai-runs`. `STG` = `AI/amd-fix-20261128-stage/unpacked`. `MEM` = `/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/memory`. `HO` = `/home/jhan/workspace/intel-AMX/muse-glimmer/status/12-1-handoff.md`. `BS-fix`, `BS-mech`, `BS-bis` = the file `build-swdev.sh` in `X/amd-fix-20261128`, `X/amd-mech-20261130`, `X/pr5022-bisect-20261202`. `[file:N]` = line N.

**Words.** tron = the inference program under test. rinzler = its production server. runtron = its command-line tool. Build = a compiled tron program. Probe build = a build with test switches (`TRON_PROBE_*`). Kernel = the compiled attention function `apply_page_range`. Frame = the stack memory of one call. TLS = thread-local storage. Arm = one build under test in the run scripts. K rows = stored key rows. AMX = an instruction set of the Intel CPU.

## 1. Build recipe

**Reach the container.**
- Detached, verbatim header line: `ssh jhan@sw-dev-01 'podman exec -d claude-dev env TAG=m REF=d78690dbf6 bash <this file>'` [BS-mech:12, BS-fix:7, BS-bis:20].
- Foreground: `ssh jhan@sw-dev-01 'podman exec claude-dev bash <this file> q'` [X/amd-mech-20261130/q-unit-test.sh:15].
- Container `claude-dev`: podman, host name `claude-sw-dev-01`, Ubuntu 22.04, root inside, shared `/home/jhan` [MEM/sw-dev-01-tron-build-container.md:15]. Never build on the host: it has glibc 2.39, and the test machines have 2.35 [same:14]. The script stops on another host name [BS-mech:54].

**Three script copies.**

| Script | Inputs (default) | Trees | Stage | Record |
|---|---|---|---|---|
| BS-fix | `TAG`, `REF`, `JOBS` (8), `TARGETS` ("runtron rinzler"), `CLEAN_TREE` (1) [26-27] | `AI/amd-fix-20261128-build/swd-<TAG>` [30] | `STG` [31] | `R/amd-fix-20261128/build` [29] |
| BS-mech | the same [31-32] | `AI/amd-mech-20261130-build/swd-<TAG>` [37] | `STG` [38] | `R/amd-mech-20261130/build` [34] |
| BS-bis | `TAG`, `REF`, `JOBS`, `TARGETS`, `PATCHES` (none), `TREE` (TAG) [39-40] | `AI/pr5022-bisect-20261202-build/swd-<TREE>` [45] | `AI/pr5022-bisect-20261202-stage/unpacked` [46] | `R/pr5022-bisect-20261202/build` [42] |

- `REF` is a commit or a branch of `/home/jhan/workspace/tron`. The tree comes from `git worktree add --detach` [BS-mech:64].
- BS-fix and BS-mech stop when the tree differs from `REF` [BS-mech:75-77]. A source change needs a local commit there.
- BS-bis applies the files in `PATCHES` (separated by blanks) with `git apply`, without a commit. It stops unless the tree equals `REF` plus the patches [BS-bis:84-94].
- `X/pr5022-bisect-20261202/build-revert-chain.sh` has the PR 5022 commit fixed as `REF` [line 16].

**Steps of every copy** (lines of BS-mech).
- Lock per tag [55-56]. Registry of 2 models (Muse Glimmer 30B, llama-3.1-8b) from `X/pr5022-amxoff-ab-20261126/models.amxoff.yaml` [43, 68]. Seed trace (a stored model trace that the build needs), `uv` 0.9.5 (a Python package tool) and the compiler cache from `AI/amd-fix-20261128-build/` [45, 46, 80]. Priority `nice -n10` [51].
- `make TOKENIZER_PYTHON_VERSION=3.12.7 ingest-deps`, then the same with `gen/tokenize_py` [83, 85].
- `cmake --preset native -DBUILD_INGEST_MODELS=ON -DTRON_AMX_DISPATCH=ON -DDEV_MODEL_CONFIG=$WT/models.amxoff.yaml -DCMAKE_C_COMPILER=clang-19 -DCMAKE_CXX_COMPILER=clang++-19 ...` [BS-mech:47; R/amd-mech-20261130/build/build-a.txt:3].
- `cmake --build gen --target $TARGETS -j$JOBS` [89].
- Tool chain in the record: clang 19.1.7, C++ library of GCC 12, `ld.lld-19`, build type RelWithDebInfo [build-a.txt:4-6].

**Parallelism and time.**
- The account has 8 CPUs on sw-dev-01 [MEM/sw-dev-01-tron-build-container.md:16]. Default `JOBS=8`. Two builds at the same time ran with `JOBS=4` each [build-revert-chain.sh:30].
- 23 of the 28 records at 8 jobs took 583 to 728 s (median 635 s, build A 648 s). The other 5 took 17 to 576 s [line "built ... in N s" of every `build-<TAG>.txt` in the three record folders].
- At 4 jobs: 768 to 801 s for two builds at once (4 records). A second build in an existing tree took 12 and 18 s, or 312 and 314 s [R/pr5022-bisect-20261202/build/build-{h,n,m,f}.txt].
- One tree takes 13 GB [BS-mech:21].

**Outputs.**
- Tree: `swd-<TAG>/gen/rinzler`, `gen/runtron`, and `gen/t_llama_unit` when it is in `TARGETS`.
- Stage, only when rinzler was built: `<stage>/swdbuild.<TAG>-<commit8>/opt/positron/` with 4 files: `bin/rinzler`, `bin/libversion.so`, `lib/libfuse3.so.3.17.4`, `config/resource-map.yaml` [BS-mech:109; build-a.txt:12-16].
- Record: `build-<TAG>.txt` (commit, configure line, sha256 of every target, staged name, TLS size), `build-<TAG>.log`, `build-<TAG>-ninja.log`, marker `build-<TAG>.done` with "ok" or "failed: ..." [BS-mech:52].
- Precedent for a small test program: `X/amd-mech-20261130/kloop/build.sh` compiles in the container with the tron flags. Output: `AI/amd-mech-20261130-build/kloop/attn-kloop`.

## 2. Inventory

Staged names lie in `STG`. Trees are `AI/amd-mech-20261130-build/swd-<letter>`, and for M and E `AI/amd-fix-20261128-build/swd-<letter>`. sha256 = first 16 digits of rinzler.

| Build | Commit | What it is | sha256 | Staged name | TLS (bytes) |
|---|---|---|---|---|---|
| A | `d75c66968e` (branch `jhan-k-prefetch-draft`, parent `da12ea94c2`) | draft fix: prefetch request for K rows, 8 key tokens ahead | `9491789a023603a1` | `swdbuild.a-d75c6696` | 16,497 |
| M | `d78690dbf6` | plain tron main of 2026-11-28 | `b2f272b7a728b502` | `swdbuild.m-d78690db` | 16,497 |
| E | `311138e0c6` | probe: `TRON_PROBE_S_OFFSET`, `TRON_PROBE_Q_OFFSET`, no block timers | `fbd8a277d9bb7059` | `swdbuild.e-311138e0` | 16,497 |
| P | `68cb84ce30` | E plus `TRON_PROBE_K_PREFETCH` (0 to 16 rows, 0 = off) | `7cc6705c8416414a` | `swdbuild.p-68cb84ce` | 16,497 |
| X | `7522b143f5` | probe with the timer `seq_phase_cycles` | `289c29a93231fb4a` | `swdbuild.x-7522b143` | 23,793 |
| Y | `8ea3868a3f` | block timers, `TRON_PROBE_K_PREFETCH`, `TRON_PROBE_E_TOUCH`; build of the Intel tests | `a0b197549f9e764e` | `swdbuild.y-8ea3868a` | 23,793 |
| Y2 | `0b94c24945` | Y plus wait switches and extra-read switches | `e1f1d51e6634157d` | `swdbuild.y2-0b94c249` | 23,793 |

- Sources: `R/amd-mech-20261130/build/build-{a,p,x,y,y2}.txt`, `R/amd-fix-20261128/build/build-{m,e}.txt`, `X/amd-mech-20261130/b1a3/settings-andoria-b1a3.sh`, `X/intel-amd-diff-20261202/i3b35/settings-delphi-3b35.sh:26-47`.
- The probe builds are a chain of local commits on `d78690dbf6`: E, P, Q, R, T, U, V, W, Z, H, J, K, L, N, D, C, O, X, Y, Y2. Each holds the switches of the builds before it. None was pushed. All are staged in `STG`.
- Plain tron main: build M is the only one from sw-dev-01. `AI/amd-regress-20261127-debs/unpacked` holds builds made on delphi-3b35 (`b35build.y-d78690db`, `cb026744b5d50b74`; `b35build.x-73ab1891`, `8e060b34a55aad4e`) and nightly builds with all models (`2026.11.25-73ab1891`, `fd70ecfa81dc80a8`; `2026.11.26-d78690db`, `83fc3961befa17d9`) [i3b35 settings:26-29].
- **No build of `da12ea94c2` exists** [HO:304]. Checked in this run: no staged name and no work tree holds `da12ea94`. `origin/main` of the local repo is `da12ea94c2` (last fetch 2026-12-02 02:42 UTC).
- Draft fix:
  - `X/amd-mech-20261130/draft-k-prefetch.patch` equals `git diff da12ea94c2 d75c66968e` (compared in this run). So build A is "base plus patch". The change is 18 added lines in `h/tron/models/self_attention.hpp`.
  - Built 2026-12-02 02:44:42 to 02:55:33 UTC, targets `runtron rinzler t_llama_unit` [build-a.txt:7; HO:300].
  - Unit test: 265,750 assertions in 83 test cases passed [R/amd-mech-20261130/build/a-unit-test.txt]. Each kernel holds 4 `prefetcht0` instructions [same folder, a-prefetch-count.txt].
  - The only listing check compares with build M, which is 23 commits older [HO:303; same folder, kernel-pair-M-A.txt]. The llama-3.1-8b kernel frame is 10,688 bytes in A and 10,752 bytes in M. The Muse Glimmer frame is 13,824 bytes in both.
  - No run on a test machine used build A [HO:309]. No settings, arms or spec file names it (grep in this run).
  - The address arithmetic of the draft needs a correction before a PR [HO:328]. The corrected code will be a new build.
- **runtron.** No staged build holds it. It exists only in the trees as `swd-<TAG>/gen/runtron` (build A: `decfd545763fcac1`, build M: `d96519d5d6d6a06e`). Its TLS block is 10,384 bytes against 16,497 bytes of rinzler in build M [MEM/tron-attention-stack-position-effect.md:37].
- Checked in this run: the staged rinzler of a, m, e, p, x, y, y2 has the recorded sha256.

## 3. From the stage to a test machine

- Shared home: andoria-b1a3 [MEM/andoria-b1a3-access-facts.md:40], andoria-07 and andoria-11 [MEM/andoria-test-machines-facts.md:13]. For delphi-3b35 a run record shows a copy from the shared stage to `/var/tmp/jhan/l2-arm-Y/tron-swdbuild.y-8ea3868a/bin/rinzler` with the expected sha256 [R/intel-amd-diff-20261202/delphi-3b35/filepages-l2-20261203T0045Z.txt].
- Copy script: `l2-prepare-arms.sh`, in `X/intel-amd-diff-20261202/i3b35/` (Intel), `X/amd-mech-20261130/b1a3/`, `X/amd-fix-20261128/` and `X/pr5022-bisect-20261202/`. It runs on the test machine. Per arm it calls `ROOT=$BINROOT/l2-arm-$arm VERSION=$ver PREPARE_ONLY=1 taskset -c "$CPU" bash l2-start.sh` [i3b35 copy:31]. Then it compares 16 sha256 digits with `L2_SHA_<arm>` [34-35].
- `l2-start.sh` looks in `AI/amd-regress-20261127-debs/unpacked/$VERSION/opt/positron` and in `STG/$VERSION/opt/positron` [i3b35 copy:28-31]. Only the bisect copy also looks in the bisect stage. So a build for the Intel scripts must lie in `STG`.
- Files in `/var/tmp/jhan/l2-arm-<arm>/tron-<VERSION>/`: `bin/rinzler`, `bin/libversion.so`, `bin/libfuse3.so.4`, `config/resource-map.yaml` [37-39]. For a name of the form `???build.*` it adds two links for the library path of our builds [40-45].
- An arm is `L2_VER_<arm>=<staged name>` plus `L2_SHA_<arm>=<16 digits>`, in the settings file [i3b35/settings-delphi-3b35.sh:32-47] or in an arms file for `queue-extra.sh`, which also takes `L2_ENV_<arm>` [i3b35/queue-extra.sh:17-21]. Settings: `BINROOT=/var/tmp/jhan`, `INST_TP4="1,2"`, `L2_PREP_CPU=96` [12, 15, 56].
- AMX off is set per run: the list makers add `TRON_AMX_DISABLE=1` for the Intel machine [X/intel-amd-diff-20261202/make-k10-spec.py:44]. An AMX-on run leaves it out.
- runtron: `X/amd-fix-20261128/stage-runtron.sh <tag>` runs on the test machine. It copies 4 files from `AI/amd-fix-20261128-build/swd-<tag>` to `/var/tmp/jhan/swd-amxfix-<tag>` [14-23]. Its folders are fixed, so a tree in `amd-mech-20261130-build` needs a changed copy.

## 4. Rules and traps

- **A build needs no go.** jhan, 2026-12-02: "As for 1, why do you need my word to build?" The note covers builds, desk reads and script copies, and it does not cover runs on a test machine [MEM/builds-need-no-go.md:11-22].
- Build machine: `/home/jhan/.codex/AGENTS.md:27` names sw-dev-01. `/home/jhan/.claude/CLAUDE.md` has no rule [MEM/tron-build-machine-rule.md:10-11].
- Agent machine: `nproc` printed 6. It has no clang-19, no ccache and no podman (checked in this run). So no tron build runs there. The desk tools of section 5 run there.
- sw-dev-01: about 32 GB of local disk are free for all users, so trees go to the shared folder [MEM/sw-dev-01-tron-build-container.md:16].
- Traps:
  - Never edit a build script while a copy of it runs [build-revert-chain.sh:11].
  - After a failed configure, remove `gen/CMakeCache.txt` and `gen/CMakeFiles` [MEM/sw-dev-01-tron-build-container.md:24].
  - A commit in the tron repo fails on the agent machine without `--no-verify` [MEM/tron-commit-hook-on-agentsrv.md]. The `PATCHES` route needs no commit.
  - Never run `git worktree prune` [/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX/memory/delphi-3b35-default-server.md:68-69].
  - Keep the staged names of both sides equally long. A one-letter tag gives 19 characters, like a nightly version. The path length is a start condition of the process [X/amd-fix-20261128/stage-runtron.sh:8-9].
  - The runs read the settings file again after the arms file, so an arm letter of the settings file wins [i3b35/queue-extra.sh:37-45; MEM/pr5022-block-bisect-front.md:91-93]. The Intel settings use x, y, M, E, S, Y, Y2.
  - A second build in one tree overwrites `gen/runtron` of the first (one `gen` folder per tree).
  - The container has no FUSE mount (FUSE = a file system served by a program). `t_llama_unit` needs the filter `'~"attn-stats FUSE leaves*"'` [q-unit-test.sh:11-13].
  - Before a small A/B difference is read, compare TLS size and kernel frame size of both builds [MEM/tron-attention-stack-position-effect.md:21]. On the AMD CPU, copies of one build differ by up to 0.9 % [same:52].
  - The shared folder is on NFS (a network file system). A new file can look missing for minutes [MEM/intel-amd-difference-plan.md:84-85].
  - With AMX on, a full page of Muse Glimmer does not run the loop that the draft changes [MEM/tron-attention-stack-position-effect.md:41]. So an AMX-on run executes the new code only on pages that are not full (my reading of two records, not measured).

## 5. Command sequence (not executed)

**Route 1: build the base only, and use build A as the fix.**
```
ssh jhan@sw-dev-01 'podman exec -d claude-dev env TAG=b REF=da12ea94c2 TARGETS="runtron rinzler t_llama_unit" bash /home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/build-swdev.sh'
```
- Tag `b` is free in `STG`, in `AI/amd-mech-20261130-build` and in `R/amd-mech-20261130/build` (checked in this run). A `swdbuild.b-67a380d9` exists in the bisect stage only.
- End signal: `R/amd-mech-20261130/build/build-b.done` holds "ok". Est. 11 minutes.
- Result: `STG/swdbuild.b-da12ea94/opt/positron/bin/rinzler` and the tree `AI/amd-mech-20261130-build/swd-b`.
- Same inputs as build A, checked in this run: the registry copy in the tree of build A equals the registry file of today (sha256 `236809046032dcb6`). The compiler line of the newest build record (2026-12-03 04:28 UTC) equals the one of build A.

**Route 2: both sides new, through `PATCHES`** (needed once the draft is corrected). Copy BS-bis to the new work folder and change 5 lines: 42 (`RES`), 45 (`BUILD`), 46 (`STAGE`, set it to `STG`), 63 (lock name), 90 (index name). Then:
```
ssh jhan@sw-dev-01 'podman exec -d claude-dev env TAG=<base letter> REF=da12ea94c2 JOBS=4 TARGETS="runtron rinzler t_llama_unit" bash <copy>/build-swdev.sh'
ssh jhan@sw-dev-01 'podman exec -d claude-dev env TAG=<fix letter> REF=da12ea94c2 JOBS=4 TARGETS="runtron rinzler t_llama_unit" PATCHES=/home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/draft-k-prefetch.patch bash <copy>/build-swdev.sh'
```
- Both staged names end in `-da12ea94` and differ by the letter. Est. 13 minutes each at 4 jobs.
- `X/intel-amd-followup-20261203` exists since 22:39 UTC today. It holds one empty folder `hello`.

**Desk check on the agent machine** (one command; est. 10 s per tool):
```
X=/home/jhan/workspace/intel-AMX/exec; STG=/home/jhan/workspace/ai-runs/amd-fix-20261128-stage/unpacked
BASE=$STG/swdbuild.b-da12ea94/opt/positron/bin/rinzler; FIX=$STG/swdbuild.a-d75c6696/opt/positron/bin/rinzler
python3 -B $X/amd-fix-20261128/kernel-pair.py --a base=$BASE --b fix=$FIX --cells "G L" > <results folder>/kernel-pair-base-fix.txt
python3 -B $X/amd-mech-20261130/prefetch-count.py swdbuild.b-da12ea94 swdbuild.a-d75c6696
python3 -B $X/pr5022-bisect-20261202/frame-read.py base=$BASE fix=$FIX
python3 -B $X/pr5022-bisect-20261202/text-compare.py base=$BASE fix=$FIX
```
- Usage lines: kernel-pair.py:27, prefetch-count.py:13-14 (names of `STG`), frame-read.py:21, text-compare.py:14. Cell G is Muse Glimmer and cell L is llama-3.1-8b [kernel-pair.py:9].
- Read the lines that start with "CHECK" [kernel-pair.py:25]. Expected from the source change, not measured: equal dot-product blocks, 0 against 4 `prefetcht0` per kernel, TLS 16,497 bytes on both sides.
- Read the frame sizes and the frame bytes of `s_pages` (score array) and `dot_q` (query copy). When they differ, the A/B test must measure the array offsets of both sides [X/amd-mech-20261130/README.md:1062].

**Unit test of a build without probe switches.** `q-unit-test.sh` fits probe builds only: it expects the layout `wrong-copy` to fail [line 58]. Run the test program in the container from `<tree>/gen`, in a small script: `nice -n10 timeout 900 ./t_llama_unit '~"attn-stats FUSE leaves*"'` (the form of q-unit-test.sh:36 without the probe variables).

**Arms file for the Intel scripts.**
```
L2_VER_<base arm>=swdbuild.b-da12ea94
L2_SHA_<base arm>=<16 digits of bin/rinzler from build-b.txt>
L2_VER_<fix arm>=swdbuild.a-d75c6696
L2_SHA_<fix arm>=9491789a023603a1
```
- The reviewed handoff already lists this step: correct the draft, build `da12ea94c2` without and with the change, then the A/B test on the Intel CPU with AMX on and off, "2 builds of 11 min, 1 h runs", no word of jhan needed [HO:344].

## Not found / uncertain

- The command lines that started the builds P, Y, Y2 and A, and the command that made `a-unit-test.txt`: not in the records.
- Whether tron main moved past `da12ea94c2`: not known (no fetch in this run).
- Whether a build through `PATCHES` gives the rinzler bytes of build A: not tested.
- Whether the packages of the container changed since build A: not checked (no ssh in this run).
- Frame sizes and array frame bytes of a `da12ea94c2` base build: not known before the build. The 64-byte difference of the llama-3.1-8b frame is against build M, another commit.
- Which of the 28 build records at 8 jobs started from a new tree: not read.
- A direct statement that delphi-3b35 has the shared home: not found. A run record shows it.
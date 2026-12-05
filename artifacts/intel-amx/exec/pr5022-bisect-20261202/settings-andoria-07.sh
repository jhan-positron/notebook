# pr5022-bisect-20261202: copied from exec/amd-fix-20261128 on 2026-12-02 for the block search of tron PR 5022.
# Changed: the results folder is exec/results/pr5022-bisect-20261202, the local folder on the test machine is
# /var/tmp/jhan/pr5022-bisect-20261202. The text of the fix work follows; "amd-fix-20261128" in it names the source.
# amd-fix-20261128 (copied from exec/amd-regress-20261127 on 2026-11-28; the arms of the builds of this work are
# added near the end): settings of one AMD test machine (step 1e of status/debug-amd-regression.md).
# The test scripts of this folder source this file. They hold no machine value of their own.
# Words: tron = the inference program under test. runtron = its command-line tool. Engine = one runtron process
# with its own FPGA cards. Slice = one card with its share of the CPU cores (tron's resource map has 8 slices on
# this machine type). tp4 = a model on 4 cards, tp2 = a model on 2 cards. Arm = one build under test.
# "--instance k,n" = the k-th of n equal parts of the machine: tron derives the cards, the CPU cores, the NUMA node
# (the memory of one CPU socket) and the huge page files from it.

HOST=andoria-07
# Local folder of the builds. The tree of arm <t> is $BINROOT/b35-amxoff-<t>, the path that it has on the build
# machine delphi-3b35. Equal paths keep the start conditions of the process equal on every machine.
BINROOT=/var/tmp/jhan
# Shared folder (network file system) that holds the four builds and their sha256 lists.
STAGE=/home/jhan/workspace/ai-runs/amd-regress-20261127-bin
# The cards that the test may use: all 8 (PCI addresses). Cards 01 to 61 are on NUMA node 0, cards 81 to e1 on node 1.
CARDS="0000:01:00.0 0000:21:00.0 0000:41:00.0 0000:61:00.0 0000:81:00.0 0000:a1:00.0 0000:c1:00.0 0000:e1:00.0"
# Engines per layout. The nightly machine runs the same split: 2 engines of 4 cards, or 4 engines of 2 cards.
INST_TP4="0,2 1,2"
INST_TP2="0,4 1,4 2,4 3,4"
# One engine of 2 cards per CPU socket (cell L2). Two such engines on one socket share the memory of that socket.
INST_TP2_SPLIT="0,4 2,4"
# The single engine of the two settings of the Intel test (second half of the cards, as on delphi-3b35).
INST_ONE_TP4="1,2"
# Huge pages of 1 GB per card. The account's limit of locked memory on this machine is 47,402,128 kB (soft and hard),
# so tron caps one process at 45 huge pages. 11 per card gives 44 for an engine of 4 cards and 22 for an engine of
# 2 cards. A count that 4 does not divide stops tron at start (seen with 64: capped to 45, assertion 44 != 45).
# On delphi-3b35 the heaviest cell had 64 pages for 4 cards. That is not possible here without root.
HP_PER_SLICE=11
# Weights folder that tron reads (compiled-in default). The scripts only check that the two models are there.
WEIGHTS=/opt/positron/weights/huggingface/_promoted
# Load limits of a run. A run is refused when another user's process is above FOREIGN_PROC_LIMIT (percent of one
# CPU, 5 s sample), or when all CPUs together are above BUSY_LIMIT (percent of all CPUs), or when a card is open.
FOREIGN_PROC_LIMIT=50
BUSY_LIMIT=0.5
# Expected sha256 of the runtron file of each arm (from exec/results/pr5022-amxoff-ab-20261126/build-<t>.txt).
# Arm z is the file of build x under a second name: the same-build control.
SHA_x=6d6c51742370de5b00e32d170c11a47735083ada18bce028f2b844b4964913a5
SHA_a=161a015a726312921516da17c40fa472d53210099902fa4b8fa3ad89d66150c3
SHA_b=86a5772a1620e8a7682ea53ac6e8e563e6eacdfa93b05c941132652416968637
SHA_y=f896dcceeea7861f0b3320d6d494dc527eadc5c9e3cf8ad73f24f54ff6d3f657
SHA_z=$SHA_x
# Arms of the page-cache test (d2-prepare.sh): more copies of the tree of build x.
SHA_w=$SHA_x
SHA_v=$SHA_x
SHA_u=$SHA_x

# ---- Level L2: the rinzler executables of the nightly packages, started by hand (l2-start.sh, l2-run.sh) ----
# Arms of level L2 and their package versions. x = last nightly package with normal rates, y = first nightly package
# with low rates, z = a second copy of package x (the same-build control), u and v = the packages of the two later
# nights, built from the commit of package y.
L2_VER_x=2026.11.25-73ab1891
L2_VER_y=2026.11.26-d78690db
L2_VER_z=2026.11.25-73ab1891
L2_VER_u=2026.11.27-d78690db
L2_VER_v=2026.11.28-d78690db
# sha256 of the file opt/positron/bin/rinzler of each package (from the unpacked packages, 2026-11-28).
L2_SHA_x=fd70ecfa81dc80a8
L2_SHA_y=83fc3961befa17d9
L2_SHA_z=$L2_SHA_x
L2_SHA_u=9d34d012ff0d168b
L2_SHA_v=d58e2129a4dac607
# Arms of our own builds at level L2: rinzler built from the trees of the four runtron builds (build-rinzler-3b35.sh,
# 2026-11-28). X, A, B, Y = the commits of the builds x, a, b, y. The version names have the length of a nightly
# version, so all tree paths stay equally long. sha256 from exec/results/amd-regress-20261127/build-rinzler/.
L2_VER_X=b35build.x-73ab1891
L2_VER_A=b35build.a-1a7e0b63
L2_VER_B=b35build.b-67a380d9
L2_VER_Y=b35build.y-d78690db
L2_SHA_X=8e060b34a55aad4e
L2_SHA_A=ed403f1ec3e95919
L2_SHA_B=c84f3bacabc40b83
L2_SHA_Y=cb026744b5d50b74
# Inner commits of the range (build-inner-3b35.sh, 2026-11-28): P = commit 1c70aca3af (x plus PR 4466),
# R = commit bda9fb8ada (b plus PR 5430).
L2_VER_P=b35build.p-1c70aca3
L2_VER_R=b35build.r-bda9fb8a
L2_SHA_P=ee939662d09f51c9
L2_SHA_R=7a973a8daa29af12
# Builds of this work (amd-fix-20261128), made on sw-dev-01 with build-swdev.sh and staged under
# ~/workspace/ai-runs/amd-fix-20261128-stage/unpacked/. M = the base build (commit d78690dbf6, the tip of tron
# main on 2026-11-28; its kernels equal those of build Y). sha256 from exec/results/amd-fix-20261128/build/.
L2_VER_M=swdbuild.m-d78690db
L2_SHA_M=b2f272b7a728b502
# E = the experimental build (local commit 311138e0c6 on commit d78690dbf6, never merged): the two work arrays of
# the attention kernel start at offsets that are read at start (TRON_PROBE_S_OFFSET, TRON_PROBE_Q_OFFSET).
L2_VER_E=swdbuild.e-311138e0
L2_SHA_E=fbd8a277d9bb7059
# F = the fixed build (local commit 3a2ab20de8 on commit d78690dbf6): the two work arrays start at a constant
# offset inside a memory page (2304 for kv_mul 16, 3008 for kv_mul 4).
L2_VER_F=swdbuild.f-3a2ab20d
L2_SHA_F=74400a41b2e205d0
# Build S (2026-11-29): form 1 of decision 2 of the plan, the wrapper for kv_mul 16 only (local branch
# jhan-attn-work-array-placement-kv16, commit 986cdca562).
L2_VER_S=swdbuild.s-986cdca5
L2_SHA_S=197563b6ffaf52c0
# Build I (2026-11-29, experimental, never merged): the two work arrays start at their constant offsets without a
# page-aligned frame (local branch jhan-attn-probe-i, commit 1c1ecfb577).
L2_VER_I=swdbuild.i-1c1ecfb5
L2_SHA_I=96ee21190450e70d
# First port of the engines. The engines listen on 127.0.0.1 only.
L2_PORT_BASE=13000
# CPUs for the threads that tron does not pin itself, per engine, in the order of INST_TP4 and INST_TP2: the
# "rinzler cores" of the cards of the engine in tron's resource map (server type genoa96) and their SMT partners.
# est.: the service of the platform starts the server under taskset with a list that the platform service writes.
# That list is not readable for the account, so this choice is a guess.
L2_AFF_TP4="31,47,79,95,223,239,271,287 127,143,175,190,319,335,367,382"
L2_AFF_TP2="31,47,223,239 79,95,271,287 127,143,319,335 175,190,367,382"
# CPUs of the load client: the "platform cores" of the resource map. No engine thread runs there.
L2_CLIENT_CPUS="0,192,191,383"

# ---- pr5022-bisect-20261202: the arms of the block search of tron PR 5022 ----
# Words: nightly build (all models) = the rinzler of a nightly tron package. Our build (2 models) = a rinzler that we
# built with the registry of Muse Glimmer 30B and llama-3.1-8b. glibc setting =
# GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes> (512 by default). The value 3968 moves every thread stack
# of one of our builds (2 models) down by 3,456 bytes. That is the difference of the TLS blocks (thread-local
# storage, a memory block that every thread gets at the top of its stack) of a nightly build (all models) and of
# our build (2 models) at commit d78690dbf6.
# C = our build (2 models) of commit 1a7e0b637e, the commit before PR 5022 (the build of arm A), at the setting 3968.
# D = our build (2 models) of commit 67a380d9c0, the merge of PR 5022 (the build of arm B), at the setting 3968.
# The setting itself is in the arms file (L2_ENV_<arm>_G), so the arm letter always means "with the setting".
L2_VER_C=$L2_VER_A; L2_SHA_C=$L2_SHA_A
L2_VER_D=$L2_VER_B; L2_SHA_D=$L2_SHA_B
# The arms of the search (added 2026-12-02 23:00 UTC, before the first search run). They must stand HERE and not
# only in the arms file: l2-chain.sh, l2-run.sh and l2-prepare-arms.sh read this settings file again after the
# queue has read the arms file, so a letter that this file sets further up (S and E, the builds of the fix work)
# would win over the arms file. The last assignment of a letter in this file wins.
# E = a second copy of the build of arm D (the same-build control).
# S = the commit before PR 5022 plus the gate line (patches/gate-line.patch).
# T = the commit before PR 5022 plus a second thread-local buffer (patches/second-tls-buffer.patch).
# U = the commit before PR 5022 plus both patches.
# sha256 from exec/results/pr5022-bisect-20261202/build/build-<s|t|u>.txt.
L2_VER_E=$L2_VER_D; L2_SHA_E=$L2_SHA_D
L2_VER_S=swdbuild.s-1a7e0b63; L2_SHA_S=891c56b0df0fb469
L2_VER_T=swdbuild.t-1a7e0b63; L2_SHA_T=075a6d8693856d46
L2_VER_U=swdbuild.u-1a7e0b63; L2_SHA_U=3fef38c9aaa1e966
# The arms of the fixed-place runs (added 2026-12-02 23:02 UTC; an extra of mine, see the README). Each one is a
# build of the search with another glibc setting (the setting itself is in arms/fixed.arms):
# V = the build of arm C (commit before PR 5022), moved so that its score array starts at 512.
# K = the build of arm S (plus the gate line), moved so that its score array starts at 512.
# W = the build of arm D (PR 5022), moved so that its score array starts at 1,984.
# Z = the build of arm U (plus both changes), moved so that its score array starts at 1,984.
L2_VER_V=$L2_VER_C; L2_SHA_V=$L2_SHA_C
L2_VER_K=$L2_VER_S; L2_SHA_K=$L2_SHA_S
L2_VER_W=$L2_VER_D; L2_SHA_W=$L2_SHA_D
L2_VER_Z=$L2_VER_U; L2_SHA_Z=$L2_SHA_U
# The arm of the same-build check (added 2026-12-03 00:32 UTC; an extra of mine, see the README):
# Q = the build of arm C (commit before PR 5022), moved to the stack place of arm T (the build with the second
# thread-local buffer). The setting itself is in arms/same-build.arms.
L2_VER_Q=$L2_VER_C; L2_SHA_Q=$L2_SHA_C
# The arms of the revert runs (added 2026-12-03 04:30 UTC, before their first run; the task text of jhan describes this
# test, see the README). Each one is our build (2 models) of the PR commit 67a380d9c0 with code changes of the PR
# taken out by patches/revert-*.patch. The setting itself is in arms/revert.arms.
# g = PR without the gate line. b = PR with one buffer P (the second buffer taken out). n = both of these.
# h = PR with the transpose loop in the source file. f = PR with the zero fill of s_pages. m = PR with the copy
# after the PV kernel. sha256 from exec/results/pr5022-bisect-20261202/build/build-<letter>.txt.
# Arm b is NOT the build of arm B (b35build.b-67a380d9, the PR build of arm D).
L2_VER_g=swdbuild.g-67a380d9; L2_SHA_g=c73d6bac9be82552
L2_VER_b=swdbuild.b-67a380d9; L2_SHA_b=c43cafaec1012c27
L2_VER_n=swdbuild.n-67a380d9; L2_SHA_n=0ebc2e701f1028f7
L2_VER_h=swdbuild.h-67a380d9; L2_SHA_h=34819ee90b104c95
L2_VER_f=swdbuild.f-67a380d9; L2_SHA_f=b8e49fd6e7ee024c
L2_VER_m=swdbuild.m-67a380d9; L2_SHA_m=4774f9f9f840d5d5
# The arms of the check of the same-build control (added 2026-12-03 06:09 UTC, before their first run; an extra of
# mine, see the README, section "Second look of the revert runs"):
# r = a third copy of the build of arm D (PR 5022). Its arm tree is written by hand before the queue, by a process
#     on a CPU of NUMA node 1 (CPU=191 for l2-prepare-arms.sh), so the kernel keeps its file pages on node 1.
# s = a fourth copy of the build of arm D. The queue writes its arm tree on CPU 0, so its file pages are on node 0.
# The setting itself is in arms/revert-second.arms.
L2_VER_r=$L2_VER_D; L2_SHA_r=$L2_SHA_D
L2_VER_s=$L2_VER_D; L2_SHA_s=$L2_SHA_D
# The arms of the test of jhan of 2026-12-04 (added 2026-12-04 16:04 UTC, before their first run; see the README,
# section "Test of jhan of 2026-12-04"). The setting itself is in arms/gate-off.arms.
# o = our build (2 models) of the PR commit 67a380d9c0 with "return false" in shape_ok
#     (patches/gate-return-false.patch). p = a second copy of the build of arm o.
# l = (lower-case L) the build of arm o without the three explicit instantiations for 16 heads
#     (patches/no-16-head-instantiations.patch). An extra of mine.
# sha256 from exec/results/pr5022-bisect-20261202/build/build-<o|l>.txt. The line of p must stand after the line of o.
# These two builds must not run a llama cell: their llama kernel has no AMX branch, so its frame is another one.
L2_VER_o=swdbuild.o-67a380d9; L2_SHA_o=e977044844b727c0
L2_VER_p=$L2_VER_o; L2_SHA_p=$L2_SHA_o
L2_VER_l=swdbuild.l-67a380d9; L2_SHA_l=5aa7eda895568e5c

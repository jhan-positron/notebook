# amd-mech-20261130: settings of andoria-b1a3, the AMD machine of the nightly tests (2 x AMD EPYC 9654, 8 FPGA
# cards). The test scripts of this folder source this file. They hold no machine value of their own.
# Made on 2026-12-01 from settings-andoria-11.sh of exec/amd-fix-20261128. Every value below that differs from
# andoria-11 was read on the machine on 2026-12-01 between 00:35 and 01:01 UTC (records: andoria-b1a3-facts-20261201.txt
# and the row "Machine facts for the run scripts" of the README of exec/amd-mech-20261130).
# Words: tron = the inference program under test. rinzler = its production server. Engine = one rinzler process
# with its own FPGA cards. Nightly engines = the systemd units rinzler@0 and rinzler@1 of the nightly test. Slice =
# one card with its share of the CPU cores. tp4 = a model on 4 cards, tp2 = a model on 2 cards. Arm = one rinzler
# file under test. "--instance k,n" = the k-th of n equal parts of the machine.
# Rules of this machine: guard-b1a3.sh (lease, nightly engines, stop time).

HOST=andoria-b1a3
# Local folder for the copies of the files under test and of the scripts. It did not exist before this work.
BINROOT=/var/tmp/jhan
# The cards (PCI addresses). Cards 01 to 61 are on NUMA node 0, cards 81 to e1 on node 1 (as on andoria-11).
CARDS="0000:01:00.0 0000:21:00.0 0000:41:00.0 0000:61:00.0 0000:81:00.0 0000:a1:00.0 0000:c1:00.0 0000:e1:00.0"
# Engines per layout: 2 engines of 4 cards, or 4 engines of 2 cards. The nightly test uses the same split.
INST_TP4="0,2 1,2"
INST_TP2="0,4 1,4 2,4 3,4"
# Huge pages of 1 GB per card. The limit of locked memory of the account is 49,476,480 kB, so tron caps one
# process at 47 huge pages. 11 per card gives 44 for an engine of 4 cards, as on andoria-11.
HP_PER_SLICE=11
# Weights folder that tron reads (compiled-in default). Both models are there (read 2026-12-01).
WEIGHTS=/opt/positron/weights/huggingface/_promoted
# Load limits of a run, as on andoria-11: a run is refused when a process of another account is above
# FOREIGN_PROC_LIMIT (percent of one CPU, 5 s sample), when all CPUs together are above BUSY_LIMIT (percent of all
# CPUs), or when a card is open.
FOREIGN_PROC_LIMIT=50
BUSY_LIMIT=0.5
# The owner of the nightly tests logs in on some days, and his idle login must not refuse a run. The two load
# limits above still refuse a run when another account uses the CPUs. Every run record lists the logged-in accounts.
export LOAD_ALLOW_USERS=1

# ---- The arms: rinzler files of the nightly packages and of our builds (versions and sha256 as on andoria-11) ----
L2_VER_x=2026.11.25-73ab1891
L2_VER_y=2026.11.26-d78690db
L2_SHA_x=fd70ecfa81dc80a8
L2_SHA_y=83fc3961befa17d9
# M = the base build (commit d78690dbf6). E = the probe build (local commit 311138e0c6, never merged): the two work
# arrays of the attention kernel start at offsets that are read at start (TRON_PROBE_S_OFFSET, TRON_PROBE_Q_OFFSET).
# F = both kernels placed. S = the kernels of PR 5666 (commit 986cdca562).
L2_VER_M=swdbuild.m-d78690db
L2_SHA_M=b2f272b7a728b502
L2_VER_E=swdbuild.e-311138e0
L2_SHA_E=fbd8a277d9bb7059
L2_VER_F=swdbuild.f-3a2ab20d
L2_SHA_F=74400a41b2e205d0
L2_VER_S=swdbuild.s-986cdca5
L2_SHA_S=197563b6ffaf52c0
# P = the probe build of the root-cause work (local commit 68cb84ce30 on the commit of build E, never merged): build E
# plus an optional prefetch request for the K row that the dot-product loop reads TRON_PROBE_K_PREFETCH tokens later
# (0 to 16, 0 = off). Built 2026-12-01 on sw-dev-01 (record: exec/results/amd-mech-20261130/build/build-p.txt).
L2_VER_P=swdbuild.p-68cb84ce
L2_SHA_P=7cc6705c8416414a
# Q = the second probe build of the root-cause work (local commits 9b16f4a88a and 543818f6e3 on the commit of build
# P, never merged): the dot-product loop writes its scores to an array of its own, w_scores, and the kernel copies
# them to s_pages after the loop. TRON_PROBE_W_OFFSET sets the offset of w_scores inside a memory page, and
# TRON_PROBE_W_LAYOUT sets its layout (rows, rows-down, rows-320, token-line). Built 2026-12-01 on sw-dev-01
# (record: exec/results/amd-mech-20261130/build/build-q.txt, functional test q-unit-test.txt in the same folder).
L2_VER_Q=swdbuild.q-543818f6
L2_SHA_Q=db26e97cbe09112b
# R = build Q plus TRON_PROBE_W_ROTATE (local commit 764c4bd632, never merged): the 16 passes of one key token work
# on the query heads in a rotated order, and every score keeps its place. The kernel of llama-3.1-8b is the one of
# build Q. Built 2026-12-01 on sw-dev-01 (record: exec/results/amd-mech-20261130/build/build-r.txt, functional test
# r-unit-test.txt and listing check kernel-pair-Q-R.txt in the same folder).
L2_VER_R=swdbuild.r-764c4bd6
L2_SHA_R=6c314a536b7ef24b
# T = build R plus two switches (local commit 2aedc1a468, never merged): TRON_PROBE_W_IS_S makes the loop write
# s_pages itself, as in the builds E and P, and TRON_PROBE_FILL_S adds the fill of build E on s_pages before the
# loop. Built 2026-12-01 on sw-dev-01 (record: exec/results/amd-mech-20261130/build/build-t.txt, functional test
# t-unit-test.txt and listing check kernel-pair-R-T.txt in the same folder).
L2_VER_T=swdbuild.t-2aedc1a4
L2_SHA_T=33e0aea30ed164dc
# U = build T plus TRON_PROBE_S_ROTATE (local commit a17aa47e78, never merged): the softmax step works on the query
# heads in a rotated order. V = build U plus two settings that take the prefetch requests of build P apart (local
# commit ccd72958c2, never merged): TRON_PROBE_K_PREFETCH_IN_PAGE (requests for K rows only) and
# TRON_PROBE_V_PREFETCH (requests for the first V data only). Both built 2026-12-01 on sw-dev-01 (records:
# exec/results/amd-mech-20261130/build/build-u.txt and build-v.txt, functional tests u-unit-test.txt and
# v-unit-test.txt, listing check kernel-pair-T-V.txt).
L2_VER_U=swdbuild.u-a17aa47e
L2_SHA_U=d3075f50ba3968b5
L2_VER_V=swdbuild.v-ccd72958
L2_SHA_V=269408113dd9ecff
# W = build V plus a memory fence (TRON_PROBE_BARRIER) and a second score write to s_pages (TRON_PROBE_DOT_ALSO_S)
# (local commit 9dad09842b, never merged). Built 2026-12-01 on sw-dev-01 (record: exec/results/amd-mech-20261130/
# build/build-w.txt, functional test w-unit-test.txt, listing check kernel-pair-V-W.txt).
L2_VER_W=swdbuild.w-9dad0984
L2_SHA_W=11f7e6c3fe6c0303
# Z = build W plus stage timers in the attention statistics (local commit 45c0a71058, never merged): five TSC timers
# per attention job and worker (entry, ready pass, wait for the new K/V rows, pending pass, join), the TSC cycles
# inside apply_page_tok per pass, and the part of the join wait that began while results of other workers were
# missing. Statistics only: the dot-product block and the fills of the kernel equal those of build W. Built
# 2026-12-01 on sw-dev-01 (record: exec/results/amd-mech-20261130/build/build-z.txt, functional test
# z-unit-test.txt, listing check kernel-pair-W-Z.txt). The letter S was not free: arm S is a build of the fix work.
L2_VER_Z=swdbuild.z-45c0a710
L2_SHA_Z=6e7433f4ab52b925
# H = build Z plus probe histograms of the page visits (local commit 1be0e1a758, never merged): per pass the TSC
# cycles of three phases of apply_page_tok, the visit cycles by the number of K tokens of the visit, and the visit
# cycles by the place of the visit in its call. New statistics leaf <class>_probe. Statistics only: the dot-product
# block equals that of build Z. Built 2026-12-01 on sw-dev-01 (record: exec/results/amd-mech-20261130/build/
# build-h.txt, functional test h-unit-test.txt, listing check kernel-pair-Z-H.txt).
L2_VER_H=swdbuild.h-1be0e1a7
L2_SHA_H=9a2b14f1259b5acb
# J = build H plus the profile of the worker that completes a KV head of an attention job, the timing of every
# decrement of the section counter, and the visit durations in classes of 2,048 TSC cycles (local commit 6d7872e2aa,
# never merged). New statistics leaf <class>_probe2. Statistics only. Built 2026-12-01 on sw-dev-01 (record:
# exec/results/amd-mech-20261130/build/build-j.txt, functional test j-unit-test.txt, listing check
# kernel-pair-H-J.txt).
L2_VER_J=swdbuild.j-6d7872e2
L2_SHA_J=6f50d4695af56a62
# K = build J plus visit classes in the statistics (quarter of the K row address, user, age of the page; leaves
# <class>_probe3 and <class>_probe4) and the switch TRON_PROBE_S_PAGE (0 to 31: s_pages moved by whole memory pages
# inside a larger buffer; the stack frame of the kernel grows by 31 memory pages) (local commit 193427b3b7, never
# merged). Built 2026-12-01 on sw-dev-01 (record: exec/results/amd-mech-20261130/build/build-k.txt, functional test
# k-unit-test.txt, listing check kernel-pair-J-K.txt).
L2_VER_K=swdbuild.k-193427b3
L2_SHA_K=5c34fcfb5a407977
# L = build K plus the time of each block of 16 key tokens of the dot-product loop (one memory page of K rows per
# block): count, TSC cycles and a histogram of the block durations, leaves <class>_probe5 and <class>_probe6 (local
# commit 7ba4c71072, never merged). The kernel gets one compare per key token and two TSC reads per block. Built
# 2026-12-01 on sw-dev-01 (record: exec/results/amd-mech-20261130/build/build-l.txt, functional test
# l-unit-test.txt, listing check kernel-pair-K-L.txt).
L2_VER_L=swdbuild.l-7ba4c710
L2_SHA_L=f85718ac66698186
# N = build L plus two switches (local commit fee058f19c, never merged): TRON_PROBE_S_PREFETCH = n (1 to 15) asks
# for the score lines that the loop starts to write at the key tokens 16, 32 and 48, n key tokens early, with a
# prefetch for writing; TRON_PROBE_FILL_DOWN = 1 runs the fill of the score rows from the last query head down.
# Built 2026-12-01 on sw-dev-01 (record: exec/results/amd-mech-20261130/build/build-n.txt, functional tests
# n-unit-test.txt and n-switch-test.txt, listing check kernel-pair-L-N.txt).
L2_VER_N=swdbuild.n-fee058f1
L2_SHA_N=6e994cb26603b2be
# D = build N plus two switches (local commit 52d8989d6a, never merged): TRON_PROBE_EXP_SEPARATE = 1 lets the softmax
# step write an array of its own (e_pages, placed by TRON_PROBE_E_OFFSET) and only read s_pages;
# TRON_PROBE_TOKEN_FENCE = 1 or 2 puts an mfence or an lfence at the start of every key token of the dot-product
# loop. Built 2026-12-01 on sw-dev-01 (record: exec/results/amd-mech-20261130/build/build-d.txt, functional tests
# d-unit-test.txt and d-switch-test.txt, listing check kernel-pair-N-D.txt).
L2_VER_D=swdbuild.d-52d8989d
L2_SHA_D=c173edd1e0b331fb
# C = build D plus two switches (local commit 96777d92ed, never merged): TRON_PROBE_E_PREFIX = k reads one byte of
# each of the k cache lines directly before e_pages, before the softmax step of a page visit; TRON_PROBE_E_OVERRUN = k
# reads the k cache lines directly after e_pages, after the softmax step. Both need TRON_PROBE_EXP_SEPARATE=1. The
# buffer of e_pages has one memory page more on each side. Built 2026-12-01 on sw-dev-01 (record:
# exec/results/amd-mech-20261130/build/build-c.txt, functional tests c-unit-test.txt and c-switch-test.txt, listing
# check kernel-pair-D-C.txt).
L2_VER_C=swdbuild.c-96777d92
L2_SHA_C=06f394c17d0e59ff
# O = build C plus one switch (local commit fb825675c3, never merged): TRON_PROBE_E_SPLIT = k sends the rows of the
# query heads from k on to a second array of the softmax step (e2_pages, placed by TRON_PROBE_E2_OFFSET). It needs
# TRON_PROBE_EXP_SEPARATE=1. Built 2026-12-01 on sw-dev-01 (record: exec/results/amd-mech-20261130/build/build-o.txt,
# functional tests o-unit-test.txt and o-switch-test.txt, listing check kernel-pair-C-O.txt).
L2_VER_O=swdbuild.o-fb825675
L2_SHA_O=9ac5d26379724492
# X = build O plus one timer (local commit 7522b143f5, never merged, statistics only): the probe leaf gets
# seq_phase_cycles, the cycles of the three phases of a page visit by the place of the visit in its call. Built
# 2026-12-02 on sw-dev-01 (record: exec/results/amd-mech-20261130/build/build-x.txt, functional test x-unit-test.txt,
# listing check kernel-pair-O-X.txt). The listing of the Muse Glimmer kernel differs from build O inside the
# dot-product block (84 against 75 instructions, register moves and one stack slot). The llama-3.1-8b block is equal.
L2_VER_X=swdbuild.x-7522b143
L2_SHA_X=289c29a93231fb4a
# Y = build X plus one switch (local commit 8ea3868a3f, never merged): TRON_PROBE_E_TOUCH = 1 asks for every cache
# line of the softmax arrays with a prefetch request (prefetcht0) before the softmax step of a page visit. It needs
# TRON_PROBE_EXP_SEPARATE=1. Built 2026-12-02 on sw-dev-01 (record: exec/results/amd-mech-20261130/build/build-y.txt,
# functional test y-unit-test.txt, listing check kernel-pair-X-Y.txt). The dot-product block of the Muse Glimmer
# kernel has 75 instructions again, as in the builds D, C and O.
L2_VER_Y=swdbuild.y-8ea3868a
L2_SHA_Y=a0b197549f9e764e
# B = the program file of build E (the same sha256) with a changed resource map, staged 2026-12-02 for test 1b of
# the plan muse-glimmer/status/PR5666-intel-amd-difference.md. The map gives each of the 4 card slices of the engine
# 0,2 14 CPUs in place of 17, 18, 18 and 18: "1,3,16-21,24-29", "6-7,32-37,40-45", "50-51,64-69,72-77" and
# "54-55,80-85,88-93". The engine then has 55 worker threads, the count of the Intel runs. The lines of the other
# engine are unchanged. The tree path has the length of the paths of the other arms.
L2_VER_B=w55build.e-311138e0
L2_SHA_B=fbd8a277d9bb7059
# Y2 = build Y plus three switches for the tests 3 and 7 of the plan muse-glimmer/status/PR5666-intel-amd-difference.md
# (local commit 0b94c24945 on branch jhan-attn-probe-y2, never merged): TRON_PROBE_TOKEN_WAIT = n waits n ticks of
# the CPU clock at every key token of the dot-product loop, TRON_PROBE_VISIT_WAIT = n waits once per page visit for
# n ticks times its key tokens, and TRON_PROBE_X_LINES = n with TRON_PROBE_X_PAGES = p reads n extra cache lines
# at every key token inside p memory pages. Built 2026-12-02 on sw-dev-01 (record:
# exec/results/amd-mech-20261130/build/build-y2.txt, functional test y2-unit-test.txt, switch test
# y2-switch-test.txt, listing check kernel-pair-Y-Y2.txt). Design: exec/intel-amd-diff-20261202/README.md.
L2_VER_Y2=swdbuild.y2-0b94c249
L2_SHA_Y2=e1f1d51e6634157d
# First port of our engines. They listen on 127.0.0.1 only. The nightly engines use 13000 to 13020, and the
# services of the machine forward the ports 80, 3000 and 3001 to them. Our engines stay outside that range, so no
# request from another host can reach an engine of ours.
L2_PORT_BASE=13100
# CPUs for the threads that tron does not pin itself, per engine. On this machine the list is read from the
# nightly engines (Cpus_allowed_list of the processes rinzler@0 and rinzler@1 on 2026-12-01 00:54 UTC):
# 31,47,79,95 and 127,143,175,190. The file for andoria-11 held a guess with the SMT partners added.
L2_AFF_TP4="31,47,79,95 127,143,175,190"
# The split of the same CPUs for 4 engines of 2 cards. No nightly engine of that layout was up to read it. The list
# follows the resource map of the package (config/resource-map.yaml, server type genoa96): rinzler_cores has one CPU
# per card, in the order of the cards (31, 47, 79, 95, 127, 143, 175, 190), and an engine gets the CPUs of its cards.
# The two lists of the layout with 2 engines, read from the nightly engines, follow the same rule.
L2_AFF_TP2="31,47 79,95 127,143 175,190"
# CPUs of the load client and of the watchdog: the "platform cores" of the resource map. No engine thread runs there.
L2_CLIENT_CPUS="0,192,191,383"

# ---- Arms of the K-row prefetch work (exec/kprefetch-pr-20261204, added 2026-12-04) ----
# b = the base build: tron main cef015a563 (2026-12-04), no change. f = the fix build: the same commit plus
# exec/kprefetch-pr-20261204/k-row-prefetch.patch (a prefetch request for the K row that the dot-product loop of the
# attention kernel reads 8 tokens later). Both built 2026-12-04 on sw-dev-01 in one work tree, so their source paths
# are equal (records: exec/results/kprefetch-pr-20261204/build/build-u.txt and build-k.txt).
L2_VER_b=swdbuild.u-cef015a5
L2_SHA_b=0aca27054d4bfd2f
L2_VER_f=swdbuild.k-cef015a5
L2_SHA_f=0e600ef2f67d1b3f
# c = a second copy of the base build, g = a second copy of the fix build (the same files, copied again to a tree of
# their own). On andoria-07 two copies of one build differed by up to 0.9 % in decode rate at the slow place (record
# exec/pr5022-bisect-20261202/README.md), so the comparisons of this work measure that difference too.
L2_VER_c=$L2_VER_b; L2_SHA_c=$L2_SHA_b
L2_VER_g=$L2_VER_f; L2_SHA_g=$L2_SHA_f

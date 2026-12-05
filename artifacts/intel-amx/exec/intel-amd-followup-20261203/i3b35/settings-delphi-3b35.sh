# intel-amd-followup-20261203: copy of exec/intel-amd-diff-20261202/i3b35/settings-delphi-3b35.sh of 2026-12-03 for the
# follow-up tests (exec/intel-amd-followup-20261203/intel-queue.md). Added: the arms B and F at the end. The text of the
# earlier copy follows.
# intel-amd-diff-20261202: copy of exec/pr5666-intel-amd-20261201/l2/settings-delphi-3b35.sh of 2026-12-02 for test 2 of
# the plan muse-glimmer/status/PR5666-intel-amd-difference.md. Added: arm Y. The text of the earlier copy follows.
# pr5666-intel-amd-20261201: settings of delphi-3b35 (the Intel test machine) for runs of rinzler by hand (level L2).
# The machine part is the file exec/amd-regress-20261127/settings-delphi-3b35.sh, which the function test of
# 2026-11-28 used on this machine. Added here: the arms M, E and S of the fix work (exec/amd-fix-20261128).
# Words: tron = the inference program under test. rinzler = its production server. Arm = one rinzler file under
# test. Engine = one rinzler process with its own FPGA cards. Instance "k,n" = the k-th of n equal parts of the
# machine. The machine is shared: we own the second half of the cards (instance 1,2) and the CPU socket of those
# cards. Other accounts work on the first half, so the load limits are wide and a logged-in account does not stop
# a run.
HOST=delphi-3b35
BINROOT=/var/tmp/jhan
STAGE=/home/jhan/workspace/ai-runs/amd-regress-20261127-bin
CARDS="0000:90:00.0 0000:93:00.0 0000:b9:00.0 0000:bc:00.0"
INST_TP4="1,2"
INST_TP2="2,4 3,4"
INST_TP2_SPLIT="2,4"
INST_ONE_TP4="1,2"
HP_PER_SLICE=4
WEIGHTS=/opt/positron/weights/huggingface/_promoted
FOREIGN_PROC_LIMIT=1000000
BUSY_LIMIT=100
export LOAD_ALLOW_USERS=1
# Nightly packages: x = 2026-11-25 (the last one before tron PR 5022), y = 2026-11-26 (the first one with it, the
# file that lost speed on the AMD CPU). sha256 of opt/positron/bin/rinzler of each package.
L2_VER_x=2026.11.25-73ab1891
L2_VER_y=2026.11.26-d78690db
L2_SHA_x=fd70ecfa81dc80a8
L2_SHA_y=83fc3961befa17d9
# Builds of the fix work, made on sw-dev-01 and staged in ~/workspace/ai-runs/amd-fix-20261128-stage/unpacked:
# M = tron main d78690dbf6, E = the test build with the offsets from the environment, S = the first form of the PR.
L2_VER_M=swdbuild.m-d78690db
L2_SHA_M=b2f272b7a728b502
L2_VER_E=swdbuild.e-311138e0
L2_SHA_E=fbd8a277d9bb7059
L2_VER_S=swdbuild.s-986cdca5
L2_SHA_S=197563b6ffaf52c0
# Added 2026-12-02: Y = probe build Y of the root-cause work (exec/amd-mech-20261130), the newest probe build, with
# the block timers and the place timers. The version and the sha256 are those of b1a3/settings-andoria-b1a3.sh.
L2_VER_Y=swdbuild.y-8ea3868a
L2_SHA_Y=a0b197549f9e764e
# Added 2026-12-02: Y2 = build Y plus three switches for the tests 3 and 7 of the plan (local commit 0b94c24945 on
# branch jhan-attn-probe-y2, never merged): TRON_PROBE_TOKEN_WAIT, TRON_PROBE_VISIT_WAIT, TRON_PROBE_X_LINES with
# TRON_PROBE_X_PAGES. Design: exec/intel-amd-diff-20261202/README.md, section "Build Y2". Build record:
# exec/results/amd-mech-20261130/build/build-y2.txt.
L2_VER_Y2=swdbuild.y2-0b94c249
L2_SHA_Y2=e1f1d51e6634157d
# First port of the engines. The engines listen on 127.0.0.1 only.
L2_PORT_BASE=13900
# CPUs for the threads that tron does not pin itself: cores of our socket that tron gives to no engine thread.
L2_AFF_TP4="87-95"
L2_AFF_TP2="87-90 91-95"
# CPUs of the load client: three more free cores of our socket.
L2_CLIENT_CPUS="72-74"
# CPU for the file check before a run: one of our CPUs (the first half of the machine belongs to other users).
L2_PREP_CPU=96
# Added 2026-12-03 (intel-amd-followup-20261203): the two builds of the prefetch fix comparison.
# B = build b, tron main da12ea94c2 without the change (built 2026-12-03 23:22 UTC, record
# exec/results/amd-mech-20261130/build/build-b.txt). F = build A, the same commit plus the prefetch request for the K
# rows (local commit d75c66968e on branch jhan-k-prefetch-draft, record build-a.txt in the same folder). Both staged
# names have 19 characters, so both arm trees have paths of the same length.
L2_VER_B=swdbuild.b-da12ea94
L2_SHA_B=28488d229c210fda
L2_VER_F=swdbuild.a-d75c6696
L2_SHA_F=9491789a023603a1
# Added 2026-12-04 (intel-amd-followup-20261203, part 3 of intel-queue.md): YA = test build YA. It is probe build Y
# (commit 8ea3868a3f) plus the patch build-ya.patch of this folder's parent (not committed), which gives each of the
# five work arrays of the AMX code a switch for its offset: TRON_PROBE_AMX_Q_OFFSET, _T_, _S_, _P_ and _O_OFFSET.
# Build record: exec/results/amd-mech-20261130/build/build-ya.txt (built 2026-12-04 17:57 UTC).
L2_VER_YA=swdbuild.ya-8ea3868a
L2_SHA_YA=ec08a67dc7b18156
# Added 2026-12-04 18:33 UTC: YB = the second form of that test build (patch build-yb.patch, not committed). The
# packed queries lie side by side as in build Y (one pack per memory page slot). In the first form (YA) every pack
# had a slot of 8,192 bytes of its own. The queues aq and aq2 use YB. Build record:
# exec/results/amd-mech-20261130/build/build-yb.txt (built 2026-12-04 18:31 UTC).
L2_VER_YB=swdbuild.yb-8ea3868a
L2_SHA_YB=5f2af43037274685

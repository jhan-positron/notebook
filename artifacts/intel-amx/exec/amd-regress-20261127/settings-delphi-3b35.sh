# amd-regress-20261127: settings of delphi-3b35 (the Intel test machine) for a function test of the level L2 scripts.
# The machine is shared: we own the second half of the cards (instance 1,2) and the CPU socket of those cards.
# Other accounts work on the first half, so the load limits are wide and a logged-in account does not stop a run.
# Words: see settings-andoria-11.sh.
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
# First port of the engines. The engines listen on 127.0.0.1 only.
L2_PORT_BASE=13900
# CPUs for the threads that tron does not pin itself: cores of our socket that tron gives to no engine thread.
L2_AFF_TP4="87-95"
L2_AFF_TP2="87-90 91-95"
# CPUs of the load client: three more free cores of our socket.
L2_CLIENT_CPUS="72-74"
# CPU for the file check before a run: one of our CPUs (the first half of the machine belongs to other users).
L2_PREP_CPU=96

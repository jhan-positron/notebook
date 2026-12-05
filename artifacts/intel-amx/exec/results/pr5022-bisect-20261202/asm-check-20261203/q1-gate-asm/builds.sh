# q1-gate-asm: the 11 builds (letter = the name of the build in the record), sourced by the other scripts
A=/home/jhan/workspace/ai-runs/amd-regress-20261127-debs/unpacked
B=/home/jhan/workspace/ai-runs/pr5022-bisect-20261202-stage/unpacked
declare -A BUILD
BUILD[C]=$A/b35build.a-1a7e0b63/opt/positron/bin/rinzler
BUILD[D]=$A/b35build.b-67a380d9/opt/positron/bin/rinzler
BUILD[S]=$B/swdbuild.s-1a7e0b63/opt/positron/bin/rinzler
BUILD[T]=$B/swdbuild.t-1a7e0b63/opt/positron/bin/rinzler
BUILD[U]=$B/swdbuild.u-1a7e0b63/opt/positron/bin/rinzler
BUILD[g]=$B/swdbuild.g-67a380d9/opt/positron/bin/rinzler
BUILD[b]=$B/swdbuild.b-67a380d9/opt/positron/bin/rinzler
BUILD[n]=$B/swdbuild.n-67a380d9/opt/positron/bin/rinzler
BUILD[h]=$B/swdbuild.h-67a380d9/opt/positron/bin/rinzler
BUILD[f]=$B/swdbuild.f-67a380d9/opt/positron/bin/rinzler
BUILD[m]=$B/swdbuild.m-67a380d9/opt/positron/bin/rinzler
ORDER="C D S T U g b n h f m"

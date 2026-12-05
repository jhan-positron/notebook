# paths of the 12 builds (sourced by the review commands)
B=/home/jhan/workspace/ai-runs
declare -A P
P[C]=$B/amd-regress-20261127-debs/unpacked/b35build.a-1a7e0b63/opt/positron/bin/rinzler
P[D]=$B/amd-regress-20261127-debs/unpacked/b35build.b-67a380d9/opt/positron/bin/rinzler
P[S]=$B/pr5022-bisect-20261202-stage/unpacked/swdbuild.s-1a7e0b63/opt/positron/bin/rinzler
P[T]=$B/pr5022-bisect-20261202-stage/unpacked/swdbuild.t-1a7e0b63/opt/positron/bin/rinzler
P[U]=$B/pr5022-bisect-20261202-stage/unpacked/swdbuild.u-1a7e0b63/opt/positron/bin/rinzler
P[j]=$B/pr5022-bisect-20261202-stage/unpacked/swdbuild.j-1a7e0b63/opt/positron/bin/rinzler
for t in g b n h f m; do P[$t]=$B/pr5022-bisect-20261202-stage/unpacked/swdbuild.$t-67a380d9/opt/positron/bin/rinzler; done
ORDER="C D S T U j g b n h f m"

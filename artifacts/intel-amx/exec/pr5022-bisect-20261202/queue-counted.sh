#!/usr/bin/env bash
# pr5022-bisect-20261202: copied from exec/amd-fix-20261128 on 2026-12-02 for the block search of tron PR 5022.
# Changed: the results folder is exec/results/pr5022-bisect-20261202, the local folder on the test machine is
# /var/tmp/jhan/pr5022-bisect-20261202. The text of the fix work follows; "amd-fix-20261128" in it names the source.
# amd-fix-20261128, step S5 item 3 of muse-glimmer/status/fix-amd-regression.md: the counted acceptance passes.
# Words: tron = the inference program under test. rinzler = its production server. Arm = one rinzler file under
# test with its environment. Cell = one model with one load: G = Muse Glimmer, 2 engines, 8 users; L =
# llama-3.1-8b, 4 engines, 32 users, prompt 4096; C = llama-3.1-8b, 4 engines, 8 users (control). Pass = every cell
# runs once on every arm. glibc setting = GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes> (512 by default).
# Arms of the plan: x and y (the nightly files of Nov 25 and Nov 26), M (the base build at the default setting),
# N (the base build at the fast setting of the cell), O (the base build at the slow setting of the cell), F (the
# fixed build at the default setting), J (the fixed build at the fast setting), K (the fixed build at the slow
# setting). The fast and the slow setting of a cell come from the scan of build M (S5 item 1).
# The arms file (argument 3) is a bash file. It sets for each of the arms N, O, J, K: L2_VER_<arm>, L2_SHA_<arm>,
# and the environment per cell L2_ENV_<arm>_G, L2_ENV_<arm>_L, L2_ENV_<arm>_C. It is copied to the results folder.
# What runs: counted passes, 4 rounds per run, a random arm order per cell and pass, fresh engines for every run,
# no measurement tool. The files of all arms are copied to the local disk before the first run.
# Read-out: analyze.py --level L2 with the pairs of the checks A1 to A7 (see the README).
# The queue runs detached on the test machine, from a local copy of this folder (argument 1), and takes the queue
# lock.
# Usage: (setsid nohup bash <local copy>/queue-counted.sh <local copy> "<passes>" <arms file> "<arms>" ["<cells>"] >/dev/null 2>&1 </dev/null &)
set -u
S=${1:?the local copy of the script folder}; PASSES=${2:?passes, e.g. "5101 5102 5103 5104"}; ARMSFILE=${3:?arms file}
ARMS=${4:?arms, e.g. "x y M N O F J K"}; CELLS=${5:-"G L C"}
. "$S/settings-$(hostname).sh"
R=/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/$HOST
L=$BINROOT/pr5022-bisect-20261202
mkdir -p "$R" "$L"
TAG=counted-$(tr ' ' '\n' <<<"$PASSES" | head -1)
[ -r "$ARMSFILE" ] || { echo "no arms file $ARMSFILE" >"$R/queue-$TAG.done"; exit 1; }
exec {QUEUE_FD}>"$L/queue.lock"
flock "$QUEUE_FD"
# Bracket in the pattern: pgrep must not match itself.
while pgrep -u "$(id -u)" -f "[l]2-chain.sh|[l]2-run.sh" >/dev/null; do sleep 5; done
echo $$ >"$L/queue.pid"
export SETTINGS=$S/settings-$HOST.sh
# Every variable of the arms file goes to the environment of the chain and of its runs.
set -a
# shellcheck disable=SC1090
. "$ARMSFILE"
set +a
cp "$ARMSFILE" "$R/queue-$TAG.arms" 2>/dev/null
echo "queue-counted started $(date -u +%FT%TZ) pid $$ passes [$PASSES] arms [$ARMS] cells [$CELLS] arms file $ARMSFILE" >>"$R/queue-counted.log"
( exec {QUEUE_FD}>&-; ARMS="$ARMS" bash "$S/l2-prepare-arms.sh" ) >>"$R/queue-counted.log" 2>&1 || { echo "prepare failed" >"$R/queue-$TAG.done"; rm -f "$L/queue.pid"; exit 1; }
( exec {QUEUE_FD}>&-; ROUNDS=4 CELLS="$CELLS" ARMS="$ARMS" PASSES="$PASSES" TAG=$TAG REFUSE_TRIES=120 bash "$S/l2-chain.sh" )
echo "queue-counted ended $(date -u +%FT%TZ): $(cat "$R/chain-$TAG.done" 2>/dev/null)" >>"$R/queue-counted.log"
cat "$R/chain-$TAG.done" >"$R/queue-$TAG.done" 2>/dev/null || echo "no chain marker" >"$R/queue-$TAG.done"
rm -f "$L/queue.pid"

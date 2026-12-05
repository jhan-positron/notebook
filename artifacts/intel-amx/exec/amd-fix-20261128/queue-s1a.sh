#!/usr/bin/env bash
# amd-fix-20261128, step S1a of muse-glimmer/status/fix-amd-regression.md: where the stack frames of the workers
# lie in cell L for the two nightly files, at the default glibc setting.
# Words: tron = the inference program under test. rinzler = its production server. Nightly file x, y = the rinzler
# file of the nightly package of Nov 25 (normal rates) and of Nov 26 (low rates). Cell L = llama-3.1-8b on 2 cards,
# 4 engines, 32 users in total, prompt 4096. Attention kernel = the compiled function that computes attention on
# the CPU. Position = the stack pointer inside the attention kernel, modulo 4096. Pilot run = a run with tron's own
# attention timers (TRON_ATTN_STATS=1); it is not counted as a rate. Stack pointer sampler = the profiler perf,
# which stores the stack pointer of the worker threads at a low rate (hook PERFSP of l2-run.sh).
# What runs: pass 600, arms x and y, 2 rounds each, with the attention timers and the stack pointer sampler.
# The sampled position of file x was never measured in this cell (the plan predicts 384). The position of file y
# was 2304 on 2026-11-28. Step S1b computes its glibc settings from the two sampled values.
# The queue runs detached on the test machine, from a local copy of this folder (argument 1), and waits until no
# chain and no run of this account is active.
# Usage: (setsid nohup bash <local copy>/queue-s1a.sh <local copy> >/dev/null 2>&1 </dev/null &)
set -u
S=${1:?the local copy of the script folder}
. "$S/settings-$(hostname).sh"
R=/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/$HOST
L=$BINROOT/amd-fix-20261128
mkdir -p "$R" "$L"
# Bracket in the pattern: pgrep must not match itself.
while pgrep -u "$(id -u)" -f "[l]2-chain.sh|[l]2-run.sh" >/dev/null; do sleep 5; done
echo $$ >"$L/queue.pid"
export SETTINGS=$S/settings-$HOST.sh
ENVX="TRON_ATTN_STATS=1" CELLS=L ARMS="x y" ROUNDS=2 PERFSP=40:4 PASSES="600" TAG=s1a REFUSE_TRIES=120 bash "$S/l2-chain.sh"
cat "$R/chain-s1a.done" >"$R/queue-s1a.done" 2>/dev/null || echo "no chain marker" >"$R/queue-s1a.done"
rm -f "$L/queue.pid"

#!/usr/bin/env bash
# pr5666-intel-amd-20261201: the wrap program of a position run. l2-run.sh calls it as
#   spwrap.sh -o <table> -- <rinzler> <arguments>
# It starts the stack pointer sampler spsample (same folder), which starts rinzler as its child.
# -r: only threads that run are read, so a thread that sleeps in a system call is left alone.
# First sample 18 s after the start (the engine needs about 15 s until its port answers), then 160 samples, 250 ms
# apart (40 s: the prompt pass and the decode steps of one round with 4 users).
exec "$(dirname "$(readlink -f "$0")")/spsample" -r -d 18 -i 250 -n 160 -m "$@"

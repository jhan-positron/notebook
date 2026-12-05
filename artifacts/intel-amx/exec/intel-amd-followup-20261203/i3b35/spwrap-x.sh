#!/usr/bin/env bash
# intel-amd-followup-20261203: the wrap program of a position run with 16 users (cell X). l2-run.sh calls it as
#   spwrap-x.sh -o <table> -- <rinzler> <arguments>
# It starts the register sampler spsample (same folder), which starts rinzler as its child.
# -r: only threads that run are read, so a thread that sleeps in a system call is left alone.
# First sample 40 s after the start, then 200 samples, 250 ms apart (50 s). Reason: with 16 users and prompt 2048 the
# first token comes about 31 s after the start of the load, and the server needs about 15 s until its port answers.
# So the decode steps begin about 46 s after the start. spwrap.sh (18 s, 160 samples) is the form for 4 users.
exec "$(dirname "$(readlink -f "$0")")/spsample" -r -d 40 -i 250 -n 200 -m "$@"

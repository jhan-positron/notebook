#!/usr/bin/env bash
# amd-regress-20261127: the stack position test on andoria-11, after the second block (queue-andoria-11b.sh).
# It waits until no chain and no run of this account is active and then runs the test of queue-andoria-07j.sh on
# this second machine, in cell L (llama-3.1-8b, 32 users) and in cell G (Muse Glimmer):
#   pass 201: y and Y with the default (512 spare bytes in the thread-local storage block)
#   pass 202: y with 1152 spare bytes = the slow nightly file at the stack position of our build of the same commit
#   pass 203: Y with 3968 spare bytes = our build at the stack position of the slow nightly file
#   pass 204: y with 4608 spare bytes = its own position, one page lower (control of the setting)
# Every run is a pilot run with tron's own attention timers (TRON_ATTN_STATS=1) and a low-rate sample of the stack
# pointer of the workers (PERFSP), 2 rounds. The shift between the files comes from their thread-local storage
# sizes alone (640 bytes between y and Y), so the same spare bytes fit both models.
# Words: level L2 = the rinzler file started by hand with the load of the nightly test. Pilot run = a run that is
# not counted as a rate. It runs from the third copy of the scripts (scripts-l2c), detached.
set -u
R=/home/jhan/workspace/intel-AMX/exec/results/amd-regress-20261127/andoria-11
S=/var/tmp/jhan/amd-regress-20261127/scripts-l2c
echo $$ >/var/tmp/jhan/amd-regress-20261127/queue.pid
# Bracket in the pattern: pgrep must not match itself.
while pgrep -u "$(id -u)" -f "[l]2-chain.sh|[l]2-run.sh|/[c]hain.sh|[r]un-cell.sh|[q]ueue-andoria-11b.sh" >/dev/null; do sleep 5; done
sleep 5
export SETTINGS=$S/settings-andoria-11.sh
T="GLIBC_TUNABLES=glibc.rtld.optional_static_tls"
one() {  # one <pass> <arms> <spare bytes or "default">
  local envx="TRON_ATTN_STATS=1"; [ "$3" = default ] || envx="$envx $T=$3"
  ENVX="$envx" CELLS="L G" ARMS="$2" ROUNDS=2 PERFSP=40:4 PASSES="$1" TAG="l2tls$1" bash "$S/l2-chain.sh"
}
one 201 "y Y" default
one 202 "y" 1152
one 203 "Y" 3968
one 204 "y" 4608
echo done >"$R/queue-andoria-11c.done"

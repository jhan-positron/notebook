#!/bin/bash
# seq-a07-2.sh - on andoria-07: wait for the end of counter chain 1, then run the IBS chain, then kvhello chain 3.
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
R=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07
until [ -e /var/tmp/jhan/intel-amd-followup-20261203/perf-chain-1.local-done ] || ! pgrep -u "$(id -u)" -f "[p]erf-chain-a07-1.sh" >/dev/null; do sleep 2; done
echo "seq: counter chain 1 is over $(date -u +%FT%TZ)" >> $L/seq-2.log
bash $L/ibs-chain-a07-1.sh >> $L/seq-2.log 2>&1
echo "seq: IBS chain is over $(date -u +%FT%TZ)" >> $L/seq-2.log
OUT=$R/hello bash $L/chain-list.sh $L/list-a07-h3.txt h3 >> $L/seq-2.log 2>&1
echo "seq end $(date -u +%FT%TZ)" > $R/seq-2.done

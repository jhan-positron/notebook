#!/usr/bin/env bash
# intel-amd-followup-20261203, part 3 (intel-queue.md): check the 4 runs of the smoke queue "aqsmoke" on delphi-3b35
# from the stored files. It runs on the agent machine and reads the shared results folder only.
# Words: test build YB = probe build Y plus one offset switch for each of the five work arrays of the AMX code.
# (The first form of this build, arm YA, had the trial runs 95991 to 95994. Their check is smoke-aq-check-form1.txt.)
# Usage: smoke-aq-check.sh <first 16 digits of the sha256 of the rinzler file of build YB>
set -u
SHA=${1:?sha256 (16 digits) of the rinzler file of build YB}
X=/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203
RD=/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35
env_of() { grep "^$1|" "$X/i3b35/specs/smoke-aq.spec" | cut -d'|' -f5; }
common="--l2 $RD/l2 --engines 1,2 --hugepages 16 --workers 55 --layout TP4 --amx on"
python3 -B "$X/smoke-check-fq.py" T__Y__p94981  $common --users 4  --sha a0b197549f9e764e --blocks --env "$(env_of 94981)"
python3 -B "$X/smoke-check-fq.py" T__YB__p94982 $common --users 4  --sha "$SHA" --blocks --env "$(env_of 94982)"
python3 -B "$X/smoke-check-fq.py" T__YB__p94983 $common --users 4  --sha "$SHA" --blocks --env "$(env_of 94983)"
python3 -B "$X/smoke-check-fq.py" X__YB__p94984 $common --users 16 --sha "$SHA" --blocks --env "$(env_of 94984)"
echo "=== one block per run, with the array addresses that build YB reported"
python3 -B "$X/aq-readout.py" --runs T__Y__p94981 T__YB__p94982 T__YB__p94983 X__YB__p94984
echo "=== start lines of the probe switches in the engine logs"
grep -H -m1 "amx_probe: q_pack offset" "$RD"/l2/logs/*__YB__p9498[234].*.log | sed 's|.*/logs/||' | cut -c1-230
grep -H -m1 "attn_probe: s_pages offset" "$RD"/l2/logs/*__p9498[1234].*.log | sed 's|.*/logs/||' | cut -c1-230
echo "=== the lines of one worker thread of run T__YB__p94982 (the start line, then the first thread that reported)"
f=$(ls "$RD"/l2/logs/T__YB__p94982.*.log 2>/dev/null | head -1)
if [ -n "$f" ]; then
  grep -m1 "amx_probe: q_pack offset" "$f" | sed 's/^.*amx_probe:/amx_probe:/'
  tid=$(grep -m1 "amx_probe: tid" "$f" | sed -E 's/.*tid ([0-9]+) .*/\1/')
  grep "amx_probe: tid $tid " "$f" | sed 's/^.*amx_probe:/amx_probe:/'
fi

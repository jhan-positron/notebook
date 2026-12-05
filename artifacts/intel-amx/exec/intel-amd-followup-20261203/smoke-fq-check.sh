#!/usr/bin/env bash
# intel-amd-followup-20261203: check the 6 runs of the smoke queue "fqsmoke" on delphi-3b35 from the stored files
# (intel-queue.md, section "Smoke list"). It runs on the agent machine and reads the shared results folder only.
set -u
X=/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203
RD=/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35
P1=/home/jhan/workspace/intel-AMX/exec/pr5666-intel-amd-20261201
STG=/home/jhan/workspace/ai-runs/amd-fix-20261128-stage/unpacked
STATS="TRON_ATTN_STATS=1"
PROBE=$(grep '^80993|' "$X/i3b35/specs/smoke-fq.spec" | cut -d'|' -f5)
common="--l2 $RD/l2 --engines 1,2 --users 4 --hugepages 16 --workers 55 --layout TP4"
python3 -B "$X/smoke-check-fq.py" T__B__p80991 $common --sha 28488d229c210fda --amx on  --env "$STATS"
python3 -B "$X/smoke-check-fq.py" T__F__p80991 $common --sha 9491789a023603a1 --amx on  --env "$STATS"
python3 -B "$X/smoke-check-fq.py" T__F__p80992 $common --sha 9491789a023603a1 --amx off --env "$STATS TRON_AMX_DISABLE=1"
python3 -B "$X/smoke-check-fq.py" T__Y__p80993 $common --sha a0b197549f9e764e --amx on  --blocks --env "$PROBE"
python3 -B "$X/smoke-check-fq.py" T__B__p80994 $common --sha 28488d229c210fda --amx off --env "$STATS TRON_AMX_DISABLE=1"
python3 -B "$X/smoke-check-fq.py" T__F__p80994 $common --sha 9491789a023603a1 --amx off --env "$STATS TRON_AMX_DISABLE=1"
echo "=== one line per run"
python3 -B "$X/fq-readout.py" --runs T__B__p80991 T__F__p80991 T__F__p80992 T__Y__p80993 T__B__p80994 T__F__p80994
echo "=== engine log line of the request"
grep -H "attn_probe: K prefetch" "$RD"/l2/logs/T__Y__p80993.*.log | cut -c1-200
echo "=== positions of the two work arrays (the sampler runs 80994)"
python3 -B "$P1/p-positions.py" --tsv "$RD/l2/sp/T__B__p80994.tsv" --maps "$RD/l2/sp/T__B__p80994.maps.0" \
  --binary-maps /var/tmp/jhan/l2-arm-B/tron-swdbuild.b-da12ea94/bin/rinzler --binary-local "$STG/swdbuild.b-da12ea94/opt/positron/bin/rinzler" \
  --kernel 0x1403010:13181 --json "$RD/l2/sp/T__B__p80994.positions.json"
# The loop finder of p-positions.py does not know the loop form of the fix build. fq-positions.py runs the same tool
# with the loop given by hand (values from the listing, see its head comment).
python3 -B "$X/fq-positions.py" --loop 0x1404a20:0x1404ab4 --q-reg rsp --q-add 0x25c0 --index-reg r15 \
  --tsv "$RD/l2/sp/T__F__p80994.tsv" --maps "$RD/l2/sp/T__F__p80994.maps.0" \
  --binary-maps /var/tmp/jhan/l2-arm-F/tron-swdbuild.a-d75c6696/bin/rinzler --binary-local "$STG/swdbuild.a-d75c6696/opt/positron/bin/rinzler" \
  --kernel 0x1403030:13195 --json "$RD/l2/sp/T__F__p80994.positions.json"

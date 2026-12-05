#!/usr/bin/env bash
# icap-stage.sh - stage the scripts of the Intel capture on delphi-3b35 and print the state of the machine.
# It runs ON delphi-3b35, after the queue fq has ended:
#   ssh delphi-3b35 'bash /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/icap/icap-stage.sh icap-01'
# It copies this folder to /var/tmp/jhan/intel-amd-followup-20261203/<copy name> (part A, tron) and the kvhello
# files to /var/tmp/jhan/intel-amd-followup-20261203/hello-cap (part B). It starts no measurement.
# Words: tron = the inference program under test, rinzler = its production server, engine = one rinzler process.
# kvhello = the small test program of ../hello that imitates tron's attention kernel.
set -u
COPY=${1:?name of the local copy, for example icap-01}
D=/var/tmp/jhan/intel-amd-followup-20261203
X=/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203
R=/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35
KV_SHA=5bf0fd1d0a6611bd      # kvhello of the Intel ladder of 2026-12-03 22:47 UTC
E_VER=swdbuild.e-311138e0; E_SHA=fbd8a277d9bb7059   # build E
date -u +"%FT%TZ on $(hostname): stage the capture scripts as $COPY"
[ -e "$R/queue-fq.done" ] || { echo "NOT STAGED: the end marker $R/queue-fq.done does not exist"; exit 9; }
q=$(ps -u jhan -o args= | grep -c "[q]ueue-extra.sh"); e=$(ps -u jhan -o args= | grep -c "[b]in/rinzler")
echo "queue processes of ours: $q, engine processes of ours: $e"
[ "$q" = 0 ] && [ "$e" = 0 ] || { echo "NOT STAGED: a queue or an engine of ours runs"; exit 9; }
[ -e "$D/$COPY" ] && { echo "$COPY exists already"; exit 9; }
mkdir -p "$D" "$R/tron-cap" "$R/hello-cap" && cp -r "$X/icap" "$D/$COPY" && diff -rq "$X/icap" "$D/$COPY" && echo "COPY-IDENTICAL to the shared folder: $D/$COPY"
H=$D/hello-cap; mkdir -p "$H"
bad=0
# The kvhello build of the first Intel ladder (levels 0 to 3). The main session may build a newer kvhello under the
# same name, so the copy takes the first of the two names that still has the expected sha256.
KV_SRC=; for f in kvhello kvhello.chain3; do [ "$(sha256sum "$X/hello/$f" 2>/dev/null | cut -c1-16)" = "$KV_SHA" ] && { KV_SRC=$X/hello/$f; break; }; done
echo "kvhello build taken from: ${KV_SRC:-NONE (no file with sha256 $KV_SHA)}"
[ -n "$KV_SRC" ] && cp "$KV_SRC" "$H/kvhello" && cmp -s "$KV_SRC" "$H/kvhello" || bad=1
# The binary of chain 4 (levels 4 to 6) for chain-3b35-cap2.sh, under its own name.
H4_SHA=$(cut -c1-16 "$X/hello/kvhello.h4.sha256" 2>/dev/null)
cp "$X/hello/kvhello.h4" "$H/kvhello.h4" && chmod +x "$H/kvhello.h4" && [ -n "$H4_SHA" ] && [ "$(sha256sum "$H/kvhello.h4" | cut -c1-16)" = "$H4_SHA" ] || bad=1
echo "kvhello build of chain 4: sha256 $(sha256sum "$H/kvhello.h4" 2>/dev/null | cut -c1-16) (recorded $H4_SHA)"
for f in perf-kv-intel.sh mem-kv-intel.sh chain-3b35-cap.sh chain-3b35-cap2.sh; do cp "$X/hello/$f" "$H/$f" && cmp -s "$X/hello/$f" "$H/$f" || bad=1; done
for f in icap-events.sh events-gnr.txt pebs_parse.py; do cp "$X/icap/$f" "$H/$f" && cmp -s "$X/icap/$f" "$H/$f" || bad=1; done
[ -e "$H/kvhello" ] && chmod +x "$H/kvhello"
echo "kvhello copy: files that differ from the shared folder: $bad; sha256 $(sha256sum "$H/kvhello" 2>/dev/null | cut -c1-16) (expected $KV_SHA)"
[ "$(sha256sum "$H/kvhello" 2>/dev/null | cut -c1-16)" = "$KV_SHA" ] || bad=1
syn=0; for f in "$D/$COPY"/*.sh "$H"/*.sh; do bash -n "$f" || syn=1; done
python3 -B -c "import ast,sys; [ast.parse(open(f).read()) for f in sys.argv[1:]]" "$D/$COPY"/*.py "$H"/*.py || syn=1
echo "syntax errors: $syn"
echo "run lines: icap.spec $(grep -vc '^#' "$D/$COPY/specs/icap.spec"), icap-smoke.spec $(grep -vc '^#' "$D/$COPY/specs/icap-smoke.spec")"
echo "--- build E:"
src=/home/jhan/workspace/ai-runs/amd-fix-20261128-stage/unpacked/$E_VER/opt/positron/bin/rinzler
loc=/var/tmp/jhan/l2-arm-E/tron-$E_VER/bin/rinzler
echo "staged file $src: sha256 $(sha256sum "$src" 2>/dev/null | cut -c1-16) (expected $E_SHA)"
echo "local file  $loc: sha256 $(sha256sum "$loc" 2>/dev/null | cut -c1-16) (the prepare step of the queue copies it when it is missing)"
echo "--- free huge pages of 1 GiB per NUMA node:"; cat /sys/devices/system/node/node*/hugepages/hugepages-1048576kB/free_hugepages | tr '\n' ' '; echo
ls -la /dev/hugepages/ | tail -n +2 | cut -c1-120
echo "--- free space of the local disk:"; df -h /var/tmp | tail -1
[ "$bad" = 0 ] && [ "$syn" = 0 ] && echo "STAGE-OK $COPY" || { echo "STAGE-FAILED"; exit 1; }

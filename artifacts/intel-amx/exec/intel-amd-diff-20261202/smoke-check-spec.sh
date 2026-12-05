#!/usr/bin/env bash
# intel-amd-diff-20261202: run smoke-check.py for every run of one run list, with the environment that the list
# asks for. It reads only stored files of the shared results folder.
# Words: run list = a file in the format of queue-extra.sh, one run per line:
#   <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>
# Usage: smoke-check-spec.sh <run list> <options of smoke-check.py for every run>
# Example (delphi-3b35, build Y2):
#   smoke-check-spec.sh i3b35/specs/smoke-test3-intel.spec --l2 <run folder> --engines "1,2" --users 4 \
#       --hugepages 16 --workers 55 --sha e1f1d51e6634157d --layout TP4 --probe
# Last line: SMOKE-CHECK-SPEC: all runs passed, or SMOKE-CHECK-SPEC: <n> runs failed.
set -u
HERE=$(dirname "$(readlink -f "$0")")
SPEC=${1:?run list}; shift
bad=0; n=0
while IFS='|' read -r pass cell arm rounds envx hooks label; do
  [[ "$pass" =~ ^[0-9]+$ ]] || continue
  n=$((n + 1))
  echo "=== ${cell}__${arm}__p${pass}: $label"
  python3 -B "$HERE/smoke-check.py" "${cell}__${arm}__p${pass}" "$@" --env "$envx" || bad=$((bad + 1))
done <"$SPEC"
if [ "$bad" -eq 0 ]; then echo "SMOKE-CHECK-SPEC: all $n runs passed"; else echo "SMOKE-CHECK-SPEC: $bad of $n runs failed"; fi

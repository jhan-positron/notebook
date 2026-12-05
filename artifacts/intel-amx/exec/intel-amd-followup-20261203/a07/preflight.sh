#!/usr/bin/env bash
# intel-amd-followup-20261203/a07: preflight of the measurement tools on the test machine, before the first engine
# starts (record: exec/intel-amd-followup-20261203/amd-capture.md).
# Why: the capture hooks of l2-run.sh use perf in forms that were not run on this machine before (counter groups on
# given threads, IBS samples of given threads with the sample time, the dump with a field list). A fault in one of
# them would cost a whole run of about 3 minutes with two engines. This script tests every form in about 10 s on a
# small busy process of our own.
# Words: IBS = instruction-based sampling of AMD CPUs (the CPU picks one operation and reports registers about it).
# It uses no engine, no FPGA card and no huge page. Every process of it runs on the CPUs of the load client
# (L2_CLIENT_CPUS of the settings file: no engine thread runs there).
# What it tests, with the event lists and the sample counts of the first run line of the spec file:
#   1. the two counter groups on one thread: every event gives a count, and every event was counted all the time
#      (a group that the spec declares as scaled needs a count per event and 40 % of the time or more),
#   2. IBS samples of one thread, counted in operations (cnt_ctl=1) and in clock cycles (cnt_ctl=0),
#   3. both dump forms of perf script through ibs_parse2.py: sample count, bit layout check, file offset check.
# Output: text on stdout. The last line is PREFLIGHT-OK or PREFLIGHT-FAILED <reasons>. The small files stay in
# <local folder>/preflight-<UTC time>/, the two capture files are removed.
# Usage: bash preflight.sh [<spec file>]     (SETTINGS=<settings file> replaces settings-<host name>.sh)
set -u
HERE=$(dirname "$(readlink -f "$0")")
# shellcheck disable=SC1090
. "${SETTINGS:-$HERE/settings-$(hostname).sh}" || exit 1
SPEC=${1:-$HERE/specs/kcap.spec}
T=$BINROOT/intel-amd-followup-20261203/preflight-$(date -u +%H%M%S)
mkdir -p "$T" || exit 1
hooks=$(grep -v '^#' "$SPEC" | grep . | head -1 | cut -d'|' -f6)
get() { tr ' ' '\n' <<<"$hooks" | awk -v k="$1" 'index($0, k "=") == 1 {print substr($0, length(k) + 2)}'; }
EV1=$(get KSTAT1_EVENTS); EV2=$(get KSTAT2_EVENTS); POP=$(get KIBS_PERIOD_OP); PCYC=$(get KIBS_PERIOD_CYC)
# KSTAT_SCALED_GROUPS=<group numbers> in the hooks: the spec declares these groups as scaled. Such a group holds more
# events than the CPU has free counters. perf then counts the events in turns and scales the counts (estimates).
SCALED=$(get KSTAT_SCALED_GROUPS)
echo "### preflight on $(hostname) at $(date -u +%FT%TZ), spec $SPEC, files in $T"
echo "counter group 1: $EV1"; echo "counter group 2: $EV2"; echo "count between two samples: operations ${POP:-1000000}, cycles ${PCYC:-1000000}"
why=""
[ -n "$EV1" ] && [ -n "$EV2" ] || why="$why; the spec gives no event list"
# The busy target: one thread that counts for at most 40 s. It is ended at the end of this script.
taskset -c "$L2_CLIENT_CPUS" python3 -c 'import time
t = time.time()
x = 0
while time.time() - t < 40:
    x += 1' &
tp=$!
sleep 0.5
for g in 1 2; do
  if [ $g -eq 1 ]; then ev=$EV1; else ev=$EV2; fi
  [ -n "$ev" ] || continue
  taskset -c "$L2_CLIENT_CPUS" perf stat -x, -e "$ev" -t "$tp" -o "$T/stat$g.txt" -- sleep 1 2>"$T/stat$g.err"
  need=$(tr ',' '\n' <<<"$ev" | grep -c .)
  got=$(grep -c '^[0-9][0-9]*,' "$T/stat$g.txt" 2>/dev/null); got=${got:-0}
  full=$(awk -F, '/^[0-9][0-9]*,/ && $5 + 0 >= 99.9' "$T/stat$g.txt" 2>/dev/null | grep -c .)
  echo "counter group $g: $got counts for $need events; $full events were counted all the time"
  grep -v '^ *$\|^#' "$T/stat$g.txt" 2>/dev/null | sed 's/^/    /'
  [ -s "$T/stat$g.err" ] && echo "    messages of perf stat: $(head -c 400 "$T/stat$g.err" | tr '\n' ' ')"
  case ",$SCALED," in
    *",$g,"*)   # declared as scaled: every event needs a count and at least 40 % of the time
      low=$(awk -F, '/^[0-9][0-9]*,/ && $5 + 0 < 40' "$T/stat$g.txt" 2>/dev/null | grep -c .)
      echo "    the spec declares group $g as scaled: its counts are estimates; $low events were counted less than 40 % of the time"
      [ "$got" -eq "$need" ] && [ "$low" -eq 0 ] || why="$why; counter group $g" ;;
    *) [ "$got" -eq "$need" ] && [ "$full" -eq "$need" ] || why="$why; counter group $g" ;;
  esac
done
for k in ibsop ibscyc; do
  if [ $k = ibsop ]; then ctl=1; per=${POP:-1000000}; else ctl=0; per=${PCYC:-1000000}; fi
  # The first text mapping of the target stands in for the mapping of the rinzler program.
  grep -m1 ' r-xp ' "/proc/$tp/maps" >"$T/$k.map" 2>/dev/null
  taskset -c "$L2_CLIENT_CPUS" perf record -q -e "ibs_op/cnt_ctl=$ctl/" -c "$per" -R -d -T --sample-cpu -t "$tp" -o "$T/$k.data" -- sleep 2 2>"$T/$k.err"
  echo "$k: capture file $(stat -c %s "$T/$k.data" 2>/dev/null || echo 0) bytes after 2 s; messages of perf record: $(head -c 300 "$T/$k.err" 2>/dev/null | tr '\n' ' ')"
  for form in fields plain; do
    if [ $form = fields ]; then
      perf script -D -F comm,tid,cpu,ip,dso,dsoff,addr -i "$T/$k.data" 2>"$T/$k.$form.err" | python3 -B "$HERE/ibs_parse2.py" --map "$T/$k.map" 2>"$T/$k.$form.parse" | gzip -1 >"$T/$k.$form.tsv.gz"
    else
      perf script -D -i "$T/$k.data" 2>"$T/$k.$form.err" | python3 -B "$HERE/ibs_parse2.py" --map "$T/$k.map" 2>"$T/$k.$form.parse" | gzip -1 >"$T/$k.$form.tsv.gz"
    fi
    n=$(awk '/^samples /{print $2}' "$T/$k.$form.parse" 2>/dev/null | head -1); n=${n:-0}
    echo "$k, dump form '$form': $n samples; $(tr '\n' ' ' 2>/dev/null <"$T/$k.$form.parse" | cut -c1-1000)"
    [ -s "$T/$k.$form.err" ] && echo "    messages of perf script: $(head -c 300 "$T/$k.$form.err" | tr '\n' ' ')"
    if [ "$n" -lt 1000 ]; then
      why="$why; $k dump form '$form' gives $n samples"
    else
      grep -q 'differences none' "$T/$k.$form.parse" || why="$why; $k dump form '$form': bit layout differences"
      grep -q 'different 0$' "$T/$k.$form.parse" || why="$why; $k dump form '$form': file offsets differ"
    fi
  done
  # The first sample of the dump as text, for the record of the dump format (the lines of the hexadecimal dump are left out).
  echo "    first sample of the dump with the field list:"
  perf script -D -F comm,tid,cpu,ip,dso,dsoff,addr -i "$T/$k.data" 2>/dev/null | grep -v '^\.' | awk '/^ibs_op_ctl:/{n++} n==2{exit} n==1' | cut -c1-230 | sed 's/^/      /'
  rm -f "$T/$k.data"
done
kill "$tp" 2>/dev/null; wait 2>/dev/null
if [ -z "$why" ]; then echo "PREFLIGHT-OK $(date -u +%FT%TZ)"; else echo "PREFLIGHT-FAILED ${why#; } $(date -u +%FT%TZ)"; exit 1; fi

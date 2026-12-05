#!/usr/bin/env bash
# icap-preflight.sh - the checks at start time of the Intel capture, and one short trial of every perf form.
# It runs ON delphi-3b35 after icap-stage.sh:
#   ssh delphi-3b35 'bash /var/tmp/jhan/intel-amd-followup-20261203/icap-01/icap-preflight.sh icap-01'
# Step 1 reads kernel.perf_event_paranoid once. Above 1 the script runs no perf command, prints the command that
# jhan must run, and ends with exit code 4.
# The trials run kvhello (the small test program of ../hello) with 4 threads on our CPUs 96-99 and 4 KiB pages, for
# about 1 s each. perf itself runs on our CPUs 72-74. No engine of tron is started here.
# Trials: T1 the four counter groups on a started program, T2 the load samples with latency (mem-loads),
# T3 the precise samples of three load events, T4 the same three tools attached to running threads for 3 s, as
# the hooks of l2-run.sh attach them to the worker threads of an engine.
# Output: text on stdout, the last line is PREFLIGHT-OK or PREFLIGHT-FAILED. The lists and counter files of the
# trials go to <results>/tron-cap/preflight-<time>/ for a look at the desk.
# Words: PEBS = precise event-based sampling of Intel CPUs. Counter group = the events counted in one window.
set -u
COPY=${1:?name of the local copy, for example icap-01}
D=/var/tmp/jhan/intel-amd-followup-20261203; S=$D/$COPY; H=$D/hello-cap
R=/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35
PERFBIN=${ICAP_PERF_BIN:-perf}
PC=72-74; KC=96-99; SIDE=72-74,216-218
FIELDS1=comm,tid,cpu,period,event,ip,dso,dsoff,addr,weight,ins_lat,data_src
FIELDS2=comm,tid,cpu,period,event,ip,dso,dsoff,addr,weight,data_src
stamp=$(date -u +%Y%m%d-%H%M%S)
date -u +"%FT%TZ on $(hostname): preflight of the Intel capture, script copy $COPY"
[ -e "$R/queue-fq.done" ] || { echo "PREFLIGHT-FAILED: the end marker $R/queue-fq.done does not exist"; exit 9; }
q=$(ps -u jhan -o args= | grep -c "[q]ueue-extra.sh"); e=$(ps -u jhan -o args= | grep -c "[b]in/rinzler")
k=$(pgrep -u jhan -x -c kvhello); p=$(pgrep -u jhan -x -c perf)
echo "processes of ours: queue $q, engine $e, kvhello $k, perf $p"
[ "$q" = 0 ] && [ "$e" = 0 ] && [ "$k" = 0 ] && [ "$p" = 0 ] || { echo "PREFLIGHT-FAILED: a process of ours runs"; exit 9; }
# ---- step 1: counter access (read once)
par=$(cat /proc/sys/kernel/perf_event_paranoid)
echo "kernel.perf_event_paranoid = $par"
if [ "$par" -gt 1 ]; then
  echo "CAPTURE-NOT-POSSIBLE: kernel.perf_event_paranoid is $par (above 1). No perf command was run."
  echo "Command for jhan on delphi-3b35: sudo sysctl -w kernel.perf_event_paranoid=1"
  echo "After the capture, back to the old value: sudo sysctl -w kernel.perf_event_paranoid=4"
  echo "PREFLIGHT-FAILED: counter access is closed"
  exit 4
fi
# ---- step 2: the perf program and read-only facts
echo "perf: $(command -v "$PERFBIN" || echo none)"
if ! "$PERFBIN" --version >/dev/null 2>&1; then
  echo "perf does not run: $("$PERFBIN" --version 2>&1 | head -2 | tr '\n' ' ')"
  echo "other perf files on this machine: $(ls /usr/lib/linux-tools*/perf /usr/lib/linux-tools/*/perf 2>/dev/null | tr '\n' ' ')"
  echo "PREFLIGHT-FAILED: perf does not run (pass another file with ICAP_PERF_BIN)"; exit 5
fi
echo "version: $("$PERFBIN" --version 2>&1 | head -1); kernel $(uname -r)"
echo "CPU event source: $(cat /sys/devices/cpu/caps/pmu_name 2>/dev/null); mem-loads = $(cat /sys/devices/cpu/events/mem-loads 2>/dev/null); format: $(ls /sys/devices/cpu/format 2>/dev/null | tr '\n' ' ')"
for s in kernel/perf_event_max_sample_rate kernel/perf_event_mlock_kb kernel/perf_cpu_time_max_percent kernel/nmi_watchdog kernel/yama/ptrace_scope; do
  echo "  ${s//\//.} = $(cat /proc/sys/$s 2>/dev/null)"
done
echo "  locked memory limit of this shell (kB): $(ulimit -l); CPUs online: $(nproc --all)"
echo "  free space in $D: $(df -h "$D" | tail -1 | awk '{print $4}')"
# The data caches of one of our CPUs, from sysfs (read-only). The report compares them with the AMD CPU: lines
# with the same offset inside a 4 KiB page share one set of the first-level cache when one way holds 4,096 bytes.
echo "caches of CPU 96 (sysfs):"
for i in /sys/devices/system/cpu/cpu96/cache/index*; do
  [ -r "$i/level" ] || continue
  echo "  level $(cat "$i/level") $(cat "$i/type"): size $(cat "$i/size"), ways $(cat "$i/ways_of_associativity"), sets $(cat "$i/number_of_sets"), line $(cat "$i/coherency_line_size") bytes, shared by the CPUs $(cat "$i/shared_cpu_list")"
done 2>/dev/null
echo "  CPU: $(grep -m1 'model name' /proc/cpuinfo | sed 's/.*: //'); microcode $(grep -m1 microcode /proc/cpuinfo | sed 's/.*: //')"
# ---- step 3: the trials
. "$S/icap-events.sh"
T=$D/icap-trial-$stamp; mkdir -p "$T"
OUT=$R/tron-cap/preflight-$stamp; mkdir -p "$OUT"
fails=""
note() { echo "$1"; }
fail() { echo "TRIAL-FAILED $1"; fails="$fails [$1]"; }
visits() { awk '/^R /{v += $9} END {print v + 0}' "$1"; }
dump() { # $1 = capture file, $2 = list file, $3 = least number of samples
  taskset -c "$SIDE" "$PERFBIN" script -i "$1" -F "$FIELDS1" 2>"$1.script.err" | gzip -1 >"$2"; form=1
  if [ "$(zcat "$2" 2>/dev/null | head -50 | wc -l)" -lt 50 ]; then
    taskset -c "$SIDE" "$PERFBIN" script -i "$1" -F "$FIELDS2" 2>"$1.script.err" | gzip -1 >"$2"; form=2
  fi
  echo "   field list $form; messages of perf script: $(head -c 300 "$1.script.err" | tr '\n' ' ')"
  echo "   first lines of the list:"; zcat "$2" 2>/dev/null | head -3 | cut -c1-330 | sed 's/^/   | /'
  taskset -c "$SIDE" python3 -B "$S/pebs_parse.py" --check "$2" --min "$3" 2>&1 | sed 's/^/   /' | tee "$2.parse" | grep -v "example:"
  grep -q "PARSE-OK" "$2.parse"
}
echo "== T1: the four counter groups on a started program (kvhello level 2, and level 1 for group g1)"
for g in g1 g2 g3 g4 g1L1; do
  lev=2; grp=$g; [ "$g" = g1L1 ] && { lev=1; grp=g1; }
  taskset -c "$PC" "$PERFBIN" stat -x, -e "$(icap_group "$grp")" -o "$T/t1-$g.stat" -- "$H/kvhello" -L "$lev" -t 4 -c "$KC" -m 4k -b 256 -n 256 -r 600 -s 2304 >"$T/t1-$g.txt" 2>"$T/t1-$g.err"; rc=$?
  got=$(grep -c '^[0-9][0-9]*,' "$T/t1-$g.stat" 2>/dev/null); need=$(icap_group_count "$grp")
  part=$(awk -F, '/^[0-9]+,/ && $5 + 0 < 99.9 {n++} END {print n + 0}' "$T/t1-$g.stat" 2>/dev/null)
  v=$(visits "$T/t1-$g.txt")
  echo " group $grp level $lev: exit $rc, counts ${got:-0} of $need, counted less than 99.9 % of the time: ${part:-0}, visits $v"
  awk -F, -v v="$v" '/^[0-9]+,/ {printf "    %-16s %15d  %10.3f per visit  (%s %%)\n", $3, $1, (v > 0 ? $1 / v : 0), $5} !/^[0-9]+,/ && !/^#/ && NF > 2 {print "    NOT COUNTED: " $0}' "$T/t1-$g.stat" 2>/dev/null
  [ "$rc" = 0 ] && [ "${got:-0}" = "$need" ] && [ "${part:-0}" = 0 ] && [ "$v" -gt 0 ] || { fail "T1 group $grp level $lev: $(head -c 300 "$T/t1-$g.err" | tr '\n' ' ')"; }
  cp "$T/t1-$g.stat" "$T/t1-$g.txt" "$OUT/" 2>/dev/null
done
echo "== T2: load samples with latency on a started program"
taskset -c "$PC" "$PERFBIN" record -q -N -m 32 -e "$(icap_sample memld)" -F 1000 -d -W --sample-cpu -o "$T/t2.data" -- "$H/kvhello" -L 2 -t 4 -c "$KC" -m 4k -b 256 -n 256 -r 600 -s 2304 >"$T/t2.txt" 2>"$T/t2.err"; rc=$?
echo " event $(icap_sample memld): exit $rc, capture file $(stat -c %s "$T/t2.data" 2>/dev/null || echo 0) bytes; messages: $(head -c 300 "$T/t2.err" | tr '\n' ' ')"
if [ "$rc" = 0 ] && dump "$T/t2.data" "$T/t2.txt.gz" 500; then note " T2 ok"; else
  fail "T2 mem-loads"
  echo " other forms of the event (each 1 s), to choose a new line for events-gnr.txt:"
  for alt in "cpu/event=0xcd,umask=0x1,ldlat=3,name=memld/upp" "cpu/mem-loads,ldlat=3/upp" "cpu/mem-loads,ldlat=4,name=memld/upp" "cpu/mem-loads,ldlat=3,name=memld/up" "cpu/mem-loads,ldlat=3,name=memld/uP"; do
    taskset -c "$PC" "$PERFBIN" record -q -N -m 32 -e "$alt" -F 1000 -d -W --sample-cpu -o "$T/t2alt.data" -- "$H/kvhello" -L 2 -t 4 -c "$KC" -m 4k -b 256 -n 256 -r 600 -s 2304 >/dev/null 2>"$T/t2alt.err"
    echo "   $alt: exit $?, samples $(taskset -c "$SIDE" "$PERFBIN" script -i "$T/t2alt.data" -F ip 2>/dev/null | wc -l); $(head -c 200 "$T/t2alt.err" | tr '\n' ' ')"
  done
fi
cp "$T/t2.txt" "$T/t2.txt.gz" "$T/t2.txt.gz.parse" "$OUT/" 2>/dev/null
echo "== T3: precise samples of three load events on a started program"
taskset -c "$PC" "$PERFBIN" record -q -N -m 32 -e "$(icap_samples all_loads l1_miss stlb_hit_loads)" -d -W --sample-cpu -o "$T/t3.data" -- "$H/kvhello" -L 2 -t 4 -c "$KC" -m 4k -b 256 -n 256 -r 600 -s 2304 >"$T/t3.txt" 2>"$T/t3.err"; rc=$?
echo " exit $rc, capture file $(stat -c %s "$T/t3.data" 2>/dev/null || echo 0) bytes; messages: $(head -c 300 "$T/t3.err" | tr '\n' ' ')"
if [ "$rc" = 0 ] && dump "$T/t3.data" "$T/t3.txt.gz" 50; then note " T3 ok"; else fail "T3 precise load events"; fi
cp "$T/t3.txt" "$T/t3.txt.gz" "$T/t3.txt.gz.parse" "$OUT/" 2>/dev/null
echo "== T4: the three tools of the sample window attached to running threads for 3 s, then one counter group for 1 s"
taskset -c "$PC" "$H/kvhello" -L 2 -t 4 -c "$KC" -m 4k -b 256 -n 256 -r 8000 -s 2304 >"$T/t4.txt" 2>"$T/t4.err" &
kp=$!
sleep 1.5
tids=$(ps -L -o tid= -p "$kp" | awk -v p="$kp" '$1 != p {print $1}' | paste -sd,)
echo " kvhello pid $kp, threads $(tr ',' '\n' <<<"$tids" | grep -c .)"
if [ -n "$tids" ]; then
  taskset -c "$PC" "$PERFBIN" record -q -N -e "$(icap_sample memld)" -F 1000 -d -W --sample-cpu -t "$tids" -o "$T/t4.kmem.data" -- sleep 3 2>"$T/t4.kmem.err" &
  p1=$!
  taskset -c "$PC" "$PERFBIN" record -q -N -m 64 -e "$(icap_samples all_loads l1_miss stlb_hit_loads)" -d -W --sample-cpu -t "$tids" -o "$T/t4.kld.data" -- sleep 3 2>"$T/t4.kld.err" &
  p2=$!
  taskset -c "$PC" "$PERFBIN" stat -x, -e "$(icap_group g4)" -t "$tids" -o "$T/t4.kstat4" -- sleep 3 2>"$T/t4.kstat4.err" &
  p3=$!
  wait "$p1" "$p2" "$p3"
  taskset -c "$PC" "$PERFBIN" stat -x, -e "$(icap_group g1)" -t "$tids" -o "$T/t4.kstat1" -- sleep 1 2>"$T/t4.kstat1.err"
fi
wait "$kp"; echo " kvhello ended with exit $?"
for k in kmem kld; do
  echo " $k: capture file $(stat -c %s "$T/t4.$k.data" 2>/dev/null || echo 0) bytes; messages: $(head -c 300 "$T/t4.$k.err" 2>/dev/null | tr '\n' ' ')"
  if dump "$T/t4.$k.data" "$T/t4.$k.txt.gz" 200; then note " T4 $k ok"; else fail "T4 $k"; fi
  cp "$T/t4.$k.txt.gz" "$T/t4.$k.txt.gz.parse" "$OUT/" 2>/dev/null
done
for k in kstat4:g4 kstat1:g1; do
  f=$T/t4.${k%%:*}; need=$(icap_group_count "${k##*:}")
  got=$(grep -c '^[0-9][0-9]*,' "$f" 2>/dev/null)
  part=$(awk -F, '/^[0-9]+,/ && $5 + 0 < 99.9 {n++} END {print n + 0}' "$f" 2>/dev/null)
  echo " ${k%%:*}: counts ${got:-0} of $need, counted less than 99.9 % of the time: ${part:-0}; $(awk -F, '/^[0-9]+,/ {printf "%s=%d ", $3, $1}' "$f" 2>/dev/null)"
  [ "${got:-0}" = "$need" ] && [ "${part:-0}" = 0 ] || fail "T4 ${k%%:*}: $(head -c 200 "$f.err" 2>/dev/null | tr '\n' ' ')"
  cp "$f" "$OUT/" 2>/dev/null
done
# the count of all loads against the samples of the same window (the period comes from events-gnr.txt)
n=$(zcat "$T/t4.kld.txt.gz" 2>/dev/null | grep -c " all_loads[:a-z]*: "); c=$(awk -F, '$3 ~ /all_loads/ {print $1}' "$T/t4.kstat4" 2>/dev/null)
per=$(icap_period all_loads)
echo " all loads in the 3 s: counted ${c:-0}, samples $n x ${per:-0} = $((n * ${per:-0}))"
cp "$T/t4.txt" "$OUT/" 2>/dev/null
echo "kernel.perf_event_max_sample_rate after the trials = $(cat /proc/sys/kernel/perf_event_max_sample_rate)"
left=$(ls "$T"/*.data 2>/dev/null | wc -l)
rm -f "$T"/*.data
echo "trial files: $OUT (shared), $T (local, $left capture files removed)"
date -u +"%FT%TZ end of the preflight"
if [ -z "$fails" ]; then echo "PREFLIGHT-OK"; else echo "PREFLIGHT-FAILED:$fails"; exit 1; fi

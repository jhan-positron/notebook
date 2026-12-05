#!/bin/bash
# kvmini4-3b35-cap.sh - CPU counters and load samples on the lab threads of kvmini4.load6 UNDER THE COPY LOAD, on
# delphi-3b35 (Intel Xeon 6962P). Written 2026-12-04 for the Intel capture (record ../intel-capture.md, section 14).
# Why: the Intel CPU shows the place effect of W only while other cores copy memory (run 11, kvmini4-3b35-11.sh:
# W at 2,560 against 1,088 gives +1.82 % of the visit time with the query row source qsrc at 1,088, and -0.26 %
# with qsrc at 2,816). The prepared capture chains (kvhello chain cap2, tron cell H) run without a copy load, so
# they capture a state without the effect. This script captures the state with it.
# Words: kvmini4.load6 = the small test program of this folder: 12 "lab threads" repeat the visit of tron's
#   attention kernel (tron = the inference program under test), and "stream threads" on other cores copy memory.
#   W = the 4,096-byte array that the softmax step writes. qsrc = the 4 KiB source of the 16 query rows.
#   Place = the offset of an array inside its 4 KiB page. Visit = the work on one block of 64 K rows (1,024 K-row
#   reads). PEBS = precise event-based sampling of Intel CPUs. fp512 = the work counter (retired 512-bit packed
#   single-precision arithmetic instructions): a fixed number per visit.
# Method: the stock program runs a pair of W places in one process and changes the place every 1,024 visits. A
#   counter cannot be split by place inside such a process. So every measured process here runs ONE place on both
#   sides (W 2560 against 2560, or W 1088 against 1088), and the two places are compared between processes.
#   Timing runs without perf check that this comparison gives the difference of the stock pair.
#   perf is attached to the 12 lab threads alone (-t) for WIN seconds. It starts DELAY seconds after every lab
#   thread has pinned itself. Why the delay: a lab thread first fills its K and V rows (set-up work without visits),
#   and the main thread ends the lab threads right after the last visit. So a window that starts after the set-up
#   holds visits alone. The window misses the first part of the run, so the read-out divides every count by the
#   work counter of the same window. The trial run "prof" shows where the set-up ends (counts per 100 ms).
#   Pair runs (names p-...): processes with the same settings differ in their visit time by up to 1.75 % in the
#   stored run 11, as much as the effect itself. So the comparison between processes is weak. A pair run is the
#   stock pair (W changes every 1,024 visits) under perf record with a fixed count between two samples. The dump
#   also writes a list with the time stamp of every sample (<name>.time.txt.gz). The read-out finds the W place of
#   every moment from the sampled loads from W (their data address names the place), so it can split the samples
#   of ONE process by W place. perf starts at once in a pair run (no delay): the read-out uses whole blocks only.
# Parts (argument 1):
#   trial  12 runs: the stock pair, one calibration run, one time profile (the three base events per 100 ms and
#          lab thread, from the moment the lab threads exist), one run with each counter group (g1, g2, g3), one
#          with each sample form of a one-place process (mem, ld), and one pair run with each of the four sample
#          forms. For a look at the desk before the real runs (kvmini4_cap_trial_check.py). The look gives the
#          value of CAP_DELAY and the counts between two samples (CAP_P_...) for the part "all".
#   trial2 4 runs with the settings chosen from the part trial (one counter group and the form mem in a
#          one-place process, the forms mem and ld in a pair run), for a second look before the part all.
#   trial3 2 runs (the forms mem and ld in a one-place process): does perf record end with exit code 0 when
#          its window ends before the lab threads end?
#   all    cal     2 runs   perf stat on a process without stream threads (all threads): fp512 and loads per visit
#          timing  10 runs  without perf: the stock pair per qsrc place, then one place per process (slow, fast,
#                           fast, slow) per qsrc place
#          count   24 runs  per qsrc place: 3 counter groups x 2 passes x 2 W places, one line per lab thread
#          sample  16 runs  per qsrc place: W slow, fast, fast, slow, each with the two sample forms
#          pair    16 runs  per qsrc place: the stock pair with the four sample forms (mem, ld, lb, lc), 2 runs each
#   est. 7 minutes for "all" (68 runs of about 3.5 s, 32 dumps). Pages of 1 GiB in use at one time: 2 (anonymous).
# Start it pinned to our side CPUs:  nohup setsid taskset -c 72-74 bash <this file> all
# The script does not run when a queue, an engine, a kvhello, kvmini, membw, spsample or perf process of ours
# runs, when kernel.perf_event_paranoid is above 1, or when its end marker exists.
# Outputs: <results>/delphi-3b35/hello-cap3/ (program outputs, counter files, thread lists, sample lists, and
#   kvcap-<part>.log with one line per run)
# End markers: <results>/delphi-3b35/hello-cap3/kvcap-<part>.done
set -u
PART=${1:?trial or all}
X=${CAP_X:-$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203}
L=${CAP_L:-/var/tmp/jhan/intel-amd-followup-20261203/hello/cap3}
OUT=${CAP_OUT:-$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35/hello-cap3}
PERFBIN=${PERFBIN:-perf}
PC=${CAP_PC:-72-74}; SIDE=${CAP_SIDE:-72-74,216-218}        # CPUs of perf, and of the dump after a run
LABLO=${CAP_LABLO:-96}; LABHI=${CAP_LABHI:-107}; NLAB=$((LABHI - LABLO + 1)); LAB=$LABLO-$LABHI
PROG=kvmini4.load6; WANT_SHA=${CAP_SHA:-65c1085115e2c52b}
MODE=${CAP_MODE:-cploop}                                    # copy code of the stream threads
SLOW=${CAP_SLOW:-2560}; FAST=${CAP_FAST:-1088}              # W places
QS=${CAP_QS:-"1088 2816"}                                   # qsrc places: with the effect, without it (run 11)
WIN=${CAP_WIN:-3}                                           # seconds of a perf window
DELAY=${CAP_DELAY:-0}                                       # seconds between "all lab threads exist" and perf
HZ=${CAP_HZ:-4000}                                          # load samples with latency per second and thread
P_ALL=${CAP_P_ALL:-200003}; P_L1=${CAP_P_L1:-20011}         # counts between two precise samples
P_FB=${CAP_P_FB:-20011}; P_L2=${CAP_P_L2:-20011}; P_L3=${CAP_P_L3:-2003}        # form lb: fill-buffer hits, L2 misses, L3 misses
P_STLB=${CAP_P_STLB:-2003}; P_WALK=${CAP_P_WALK:-211}; P_ALIAS=${CAP_P_ALIAS:-2003}   # form lc: DTLB misses, page walks, blocked loads
HZP=${CAP_HZ_PAIR:-8000}                                    # load samples with latency per second and thread in a pair run
WINP=${CAP_WIN_PAIR:-4}                                     # seconds of the perf window of a pair run: longer than the run, so perf ends when the lab threads end
C_MEM=${CAP_C_MEM:-0}; C_PMEM=${CAP_C_PMEM:-0}              # form mem: count between two samples in a one-place run and in a pair run (0 = HZ or HZP samples per second)
FIELDS1=comm,tid,cpu,period,event,ip,dso,dsoff,addr,weight,ins_lat,data_src
FIELDS2=comm,tid,cpu,period,event,ip,dso,dsoff,addr,weight,data_src
case $PART in trial|trial2|trial3|all) ;; *) echo "unknown part $PART"; exit 9 ;; esac
mkdir -p "$L/tmp" "$OUT"
TMP=$L/tmp
say() { echo "$(date -u +%FT%TZ) $*" >> "$OUT/kvcap-$PART.log"; }

# ---- start checks
q=$(ps -u "$(id -un)" -o args= | grep -c "[q]ueue-extra.sh\|[i]cap-seq.sh\|[c]hain-3b35-cap\|[l]2-chain.sh\|[l]2-run.sh\|[b]in/rinzler")
k=$(pgrep -u "$(id -un)" -x -c 'kvhello(\..*)?|kvmini4?(\..*)?|perf|membw(\..*)?|spsample')
par=$(cat /proc/sys/kernel/perf_event_paranoid 2>/dev/null || echo 99)
if [ "$q" -ne 0 ] || [ "$k" -ne 0 ] || [ "$par" -gt "${CAP_PARANOID_MAX:-1}" ] || [ -e "$OUT/kvcap-$PART.done" ]; then
  echo "$(date -u +%FT%TZ) kvcap $PART not run: queue, chain or engine processes of ours $q; kvhello, kvmini, membw, spsample or perf processes of ours $k; kernel.perf_event_paranoid $par; end marker $([ -e "$OUT/kvcap-$PART.done" ] && echo exists || echo 'not present')" | tee "$OUT/kvcap-$PART.not-run"
  exit 3
fi
for f in "$X/hello/$PROG" "$X/icap/icap-events.sh" "$X/icap/events-gnr.txt" "$X/icap/pebs_parse.py"; do
  cp "$f" "$L/" && cmp -s "$f" "$L/$(basename "$f")" || { echo "$(date -u +%FT%TZ) kvcap $PART not run: the copy of $f failed" | tee "$OUT/kvcap-$PART.not-run"; exit 3; }
done
chmod +x "$L/$PROG"
got=$(sha256sum "$L/$PROG" | cut -c1-16)
[ "$got" = "$WANT_SHA" ] || { echo "$(date -u +%FT%TZ) kvcap $PART not run: $PROG has sha256 $got, expected $WANT_SHA" | tee "$OUT/kvcap-$PART.not-run"; exit 3; }
. "$L/icap-events.sh"
sib() { # sib <first> <last>: the second hardware threads of the cores first..last, as a comma list
  local out="" c s
  for c in $(seq "$1" "$2"); do
    s=$(tr ',-' '  ' < /sys/devices/system/cpu/cpu$c/topology/thread_siblings_list | awk -v c="$c" '{for(i=1;i<=NF;i++) if($i!=c) print $i}')
    out="$out${out:+,}$s"
  done
  echo "$out"
}
if [ -n "${CAP_STREAM:-}" ]; then S72=$CAP_STREAM; else
  S72=108-143,$(sib 108 143)
  for c in $(echo "$S72" | tr ',' ' '); do # every stream CPU must be one of ours
    for x in $(seq ${c%-*} ${c#*-}); do
      if ! { [ "$x" -ge 96 ] && [ "$x" -le 143 ]; } && ! { [ "$x" -ge 240 ] && [ "$x" -le 287 ]; }; then
        echo "$(date -u +%FT%TZ) kvcap $PART not run: stream CPU $x is not one of our CPUs 96-143 and 240-287" | tee "$OUT/kvcap-$PART.not-run"; exit 3
      fi
    done
  done
fi
LDEV=$(icap_samples all_loads l1_miss stlb_hit_loads | sed -e "s/period=1000003/period=$P_ALL/" -e "s/period=100003/period=$P_L1/")
ALLEV=$(icap_sample all_loads | sed -e "s/period=1000003/period=$P_ALL/")
LBEV="$ALLEV,cpu/event=0xd1,umask=0x40,name=fb_hit,period=$P_FB/upp,cpu/event=0xd1,umask=0x10,name=l2_miss,period=$P_L2/upp,cpu/event=0xd1,umask=0x20,name=l3_miss,period=$P_L3/upp"
LCEV="$ALLEV,cpu/event=0x12,umask=0x20,name=stlb_hit,period=$P_STLB/u,cpu/event=0x12,umask=0x0e,name=walk_done,period=$P_WALK/u,cpu/event=0x03,umask=0x04,name=addr_alias,period=$P_ALIAS/u"
case $LDEV in *"period=$P_ALL/"*"period=$P_L1/"*) ;; *) echo "$(date -u +%FT%TZ) kvcap $PART not run: the periods were not set in [$LDEV]" | tee "$OUT/kvcap-$PART.not-run"; exit 3 ;; esac

# ---- helpers
lab_tids() { # "tid cpu" of every thread of process $1 that is pinned to exactly one lab CPU
  awk -v lo="$LABLO" -v hi="$LABHI" 'FNR == 1 {split(FILENAME, a, "/"); tid = a[5]}
    /^Cpus_allowed_list:/ {if ($2 ~ /^[0-9]+$/ && $2 + 0 >= lo && $2 + 0 <= hi) print tid, $2}' /proc/"$1"/task/*/status 2>/dev/null
}
dump() { # $1 = capture file, $2 = list file (.txt.gz), $3 = "time" for a pair run; the capture file is removed when the list parses
  taskset -c "$SIDE" "$PERFBIN" script -i "$1" -F "$FIELDS1" 2> "$1.script.err" | gzip -1 > "$2"
  if [ "$(zcat "$2" 2>/dev/null | head -1000 | wc -l)" -lt 1000 ]; then
    taskset -c "$SIDE" "$PERFBIN" script -i "$1" -F "$FIELDS2" 2> "$1.script.err" | gzip -1 > "$2"
  fi
  if [ "${3:-}" = time ]; then # pair runs: one line per sample with its time stamp, in the order of the list above
    taskset -c "$SIDE" "$PERFBIN" script -i "$1" -F tid,time,period,event,addr 2> "$1.time.err" | gzip -1 > "${2%.txt.gz}.time.txt.gz"
    taskset -c "$SIDE" "$PERFBIN" report -i "$1" --stats 2> /dev/null | grep -iE 'throttle|lost|sample' | tr '\n' ';' > "${2%.txt.gz}.stats"
  fi
  taskset -c "$SIDE" python3 -B "$L/pebs_parse.py" --check "$2" --min 1000 > "${2%.txt.gz}.parse" 2>&1
  if grep -q '^PARSE-OK' "${2%.txt.gz}.parse"; then rm -f "$1" "$1.script.err"; return 0; fi
  return 1
}
facts() { # one text with the result lines of a program output
  awk '/^kvmini4:/ {split($0, a, ","); printf "%s;", a[2]} /^W at offset/ {printf " W %s visit %s ns;", $4, $NF}
       /^difference of the visit time/ {printf " difference %s ns = %s %%;", $6, $9} /^stream rate over/ {printf " stream %s GB/s per thread;", $7}' "$1" 2>/dev/null
}
# run <name> <qsrc place> <W place of side 1> <W place of side 2> <tool>
#   tool: none | cal | prof | stat:<group> | mem | ld | lb | lc.
#   Files: <OUT>/<name>.txt .err [.stat .tids .perf.err .txt.gz .parse .time.txt.gz .stats]
run() {
  local name=$1 qp=$2 w1=$3 w2=$4 tool=$5 base=$OUT/$1 pid tids="" n=0 i t0 t1 t2 t3 rc prc="-" state="" list hz tm="" win cm memrate
  t0=$(date -u +%s.%N)
  if [ "$tool" = cal ]; then # perf starts the program: no stream threads, all threads counted
    KV_QSRC=$qp KV_EXTRA=0 KV_STREAM=$MODE taskset -c "$PC" "$PERFBIN" stat -x, -e "$(icap_group g4)" -o "$base.stat" -- "$L/$PROG" "$LAB" - "$w1" "$w2" > "$base.txt" 2> "$base.err"; rc=$?
    t1=$t0; t2=$(date -u +%s.%N); t3=$t2
  else
    KV_QSRC=$qp KV_EXTRA=0 KV_STREAM=$MODE "$L/$PROG" "$LAB" "$S72" "$w1" "$w2" > "$base.txt" 2> "$base.err" &
    pid=$!
    t1=$t0
    if [ "$tool" != none ]; then
      for i in $(seq 1 500); do # wait until every lab thread exists and has pinned itself (its first step)
        tids=$(lab_tids "$pid"); n=$(grep -c . <<<"$tids")
        [ "$n" -ge "$NLAB" ] && break
        kill -0 "$pid" 2>/dev/null || break
        sleep 0.02
      done
      t1=$(date -u +%s.%N)
      echo "$tids" > "$base.tids"
      if [ "$n" -eq "$NLAB" ]; then
        list=$(awk '{print $1}' <<<"$tids" | paste -sd,)
        case $name in p-*|trial-p*) hz=$HZP; win=$WINP; cm=$C_PMEM ;; *) hz=$HZ; win=$WIN; cm=$C_MEM; [ "$DELAY" = 0 ] || [ "$tool" = prof ] || sleep "$DELAY" ;; esac
        [ "$cm" = 0 ] && memrate="-F $hz" || memrate="-c $cm"
        case $tool in
          prof) taskset -c "$PC" "$PERFBIN" stat -I 100 -x, --per-thread -e "$(icap_group -)" -t "$list" -o "$base.stat" -- sleep 3.5 2> "$base.perf.err"; prc=$? ;;
          stat:*) taskset -c "$PC" "$PERFBIN" stat -x, --per-thread -e "$(icap_group "${tool#stat:}")" -t "$list" -o "$base.stat" -- sleep "$WIN" 2> "$base.perf.err"; prc=$? ;;
          mem) taskset -c "$PC" "$PERFBIN" record -q -N -m 32 -e "$(icap_sample memld)" $memrate -d -W --sample-cpu -t "$list" -o "$TMP/$name.data" -- sleep "$win" 2> "$base.perf.err"; prc=$? ;;
          lb) taskset -c "$PC" "$PERFBIN" record -q -N -m 64 -e "$LBEV" -d -W --sample-cpu -t "$list" -o "$TMP/$name.data" -- sleep "$win" 2> "$base.perf.err"; prc=$? ;;
          lc) taskset -c "$PC" "$PERFBIN" record -q -N -m 64 -e "$LCEV" -d -W --sample-cpu -t "$list" -o "$TMP/$name.data" -- sleep "$win" 2> "$base.perf.err"; prc=$? ;;
          ld) taskset -c "$PC" "$PERFBIN" record -q -N -m 64 -e "$LDEV" -d -W --sample-cpu -t "$list" -o "$TMP/$name.data" -- sleep "$win" 2> "$base.perf.err"; prc=$? ;;
        esac
      else
        state="PROBLEM: $n lab threads found, not $NLAB; no perf window;"
      fi
    fi
    t2=$(date -u +%s.%N)
    wait "$pid"; rc=$?
    t3=$(date -u +%s.%N)
  fi
  [ "$rc" = 0 ] || state="$state PROBLEM: program exit $rc;"
  grep -q "no 1 GiB pages" "$base.err" 2>/dev/null && state="$state PROBLEM: no 1 GiB pages;"
  case $tool in
    mem|ld|lb|lc)
      if [ "$prc" != "-" ]; then
        size=$(stat -c %s "$TMP/$name.data" 2>/dev/null || echo 0)
        case $name in p-*|trial-p*) tm=time ;; esac
        if dump "$TMP/$name.data" "$base.txt.gz" "$tm"; then state="$state list ok ($size bytes captured);"; else state="$state PROBLEM: LIST-FAILED, capture file kept: $TMP/$name.data;"; fi
        state="$state $(head -1 "$base.parse" 2>/dev/null);"
      fi ;;
    prof)
      state="$state profile lines $(grep -c ',' "$base.stat" 2>/dev/null), not counted $(grep -c '<not' "$base.stat" 2>/dev/null);" ;;
    stat:*|cal)
      state="$state counter lines $(grep -c ',' "$base.stat" 2>/dev/null), not counted $(grep -c '<not' "$base.stat" 2>/dev/null), counted less than 99.9 % of the time $(awk -F, '{p = (NF >= 6 && $1 ~ /-[0-9]+$/) ? $6 : $5} p ~ /^[0-9.]+$/ && p + 0 < 99.9 {n++} END {print n + 0}' "$base.stat" 2>/dev/null);" ;;
  esac
  say "$name qsrc $qp W $w1/$w2 tool $tool: program exit $rc, perf exit $prc, lab threads $n found $(awk -v a="$t0" -v b="$t1" 'BEGIN {printf "%.2f", b - a}') s after the start, perf ended at $(awk -v a="$t0" -v b="$t2" 'BEGIN {printf "%.2f", b - a}') s, program ended at $(awk -v a="$t0" -v b="$t3" 'BEGIN {printf "%.2f", b - a}') s;$state$(facts "$base.txt") perf said: $(head -c 200 "$base.perf.err" 2>/dev/null | tr '\n' ' ')"
}

# ---- the runs
{
  echo "start $(date -u +%FT%TZ) host $(hostname) kernel $(uname -r) part $PART, this script on the CPUs $(taskset -cp $$ | sed 's/.*: //')"
  echo "program $PROG sha256 $got; perf: $(command -v "$PERFBIN") $("$PERFBIN" --version 2>&1 | head -1)"
  echo "kernel.perf_event_paranoid $par; kernel.perf_event_max_sample_rate $(cat /proc/sys/kernel/perf_event_max_sample_rate 2>/dev/null)"
  echo "lab CPUs $LAB ($NLAB threads); stream CPUs $S72; stream mode $MODE; W places slow $SLOW, fast $FAST; qsrc places $QS"
  echo "perf window $WIN s, started $DELAY s after all lab threads exist; load samples with latency: $(icap_sample memld) at $HZ per second and thread; precise samples: $LDEV"
  echo "pair runs: load samples with latency at $HZP per second and thread; form lb: $LBEV; form lc: $LCEV"
  echo "perf window of a pair run $WINP s; form mem: count between two samples $C_MEM in a one-place run and $C_PMEM in a pair run (0 = samples per second as named above)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg); free pages of 1 GiB per memory node: $(cat /sys/devices/system/node/node*/hugepages/hugepages-1048576kB/free_hugepages 2>/dev/null | tr '\n' ' ')"
} >> "$OUT/kvcap-$PART.facts" 2>&1
say "part $PART started"
if [ "$PART" = trial ]; then
  q1=${QS%% *}
  run trial-pair "$q1" "$SLOW" "$FAST" none
  run trial-cal "$q1" "$FAST" "$FAST" cal
  run trial-prof "$q1" "$SLOW" "$SLOW" prof
  run trial-g1 "$q1" "$SLOW" "$SLOW" stat:g1
  run trial-g2 "$q1" "$SLOW" "$SLOW" stat:g2
  run trial-g3 "$q1" "$SLOW" "$SLOW" stat:g3
  run trial-mem "$q1" "$SLOW" "$SLOW" mem
  run trial-ld "$q1" "$SLOW" "$SLOW" ld
  run trial-pmem "$q1" "$SLOW" "$FAST" mem
  run trial-pld "$q1" "$SLOW" "$FAST" ld
  run trial-plb "$q1" "$SLOW" "$FAST" lb
  run trial-plc "$q1" "$SLOW" "$FAST" lc
elif [ "$PART" = trial2 ]; then # 4 runs with the settings chosen from the part trial, for a look before the part all
  q1=${QS%% *}
  run trial-2g1 "$q1" "$SLOW" "$SLOW" stat:g1
  run trial-2mem "$q1" "$SLOW" "$SLOW" mem
  run trial-p2mem "$q1" "$SLOW" "$FAST" mem
  run trial-p2ld "$q1" "$SLOW" "$FAST" ld
elif [ "$PART" = trial3 ]; then # 2 runs: does perf record end with exit code 0 when its window ends before the lab threads end?
  q1=${QS%% *}
  run trial-3mem "$q1" "$SLOW" "$SLOW" mem
  run trial-3ld "$q1" "$SLOW" "$SLOW" ld
else
  q1=${QS%% *}
  run cal-w$SLOW "$q1" "$SLOW" "$SLOW" cal
  run cal-w$FAST "$q1" "$FAST" "$FAST" cal
  for qp in $QS; do
    run t-q$qp-pair "$qp" "$SLOW" "$FAST" none
    r=0; for w in $SLOW $FAST $FAST $SLOW; do r=$((r + 1)); run t-q$qp-w$w-r$r "$qp" "$w" "$w" none; done
  done
  for qp in $QS; do
    for pass in 1 2; do
      [ $pass = 1 ] && order="$SLOW $FAST" || order="$FAST $SLOW"
      for g in g1 g2 g3; do
        for w in $order; do run c-q$qp-w$w-$g-p$pass "$qp" "$w" "$w" stat:$g; done
      done
    done
    r=0; for w in $SLOW $FAST $FAST $SLOW; do
      r=$((r + 1))
      run s-q$qp-w$w-mem-r$r "$qp" "$w" "$w" mem
      run s-q$qp-w$w-ld-r$r "$qp" "$w" "$w" ld
    done
  done
  for r in 1 2; do # the pair runs: both W places in one process
    for qp in $QS; do
      for tool in mem ld lb lc; do run p-q$qp-$tool-r$r "$qp" "$SLOW" "$FAST" $tool; done
    done
  done
fi
{
  echo "end $(date -u +%FT%TZ); load average $(cut -d' ' -f1-3 /proc/loadavg); free pages of 1 GiB per memory node: $(cat /sys/devices/system/node/node*/hugepages/hugepages-1048576kB/free_hugepages 2>/dev/null | tr '\n' ' ')"
  echo "kernel.perf_event_max_sample_rate $(cat /proc/sys/kernel/perf_event_max_sample_rate 2>/dev/null); capture files left in $TMP: $(ls "$TMP" 2>/dev/null | grep -c '\.data$')"
} >> "$OUT/kvcap-$PART.facts" 2>&1
say "part $PART ended"
echo "end $(date -u +%FT%TZ); runs $(grep -c ' tool ' "$OUT/kvcap-$PART.log"); lines with PROBLEM: $(grep -c PROBLEM "$OUT/kvcap-$PART.log"); capture files left: $(ls "$TMP" 2>/dev/null | grep -c '\.data$')" > "$OUT/kvcap-$PART.done"

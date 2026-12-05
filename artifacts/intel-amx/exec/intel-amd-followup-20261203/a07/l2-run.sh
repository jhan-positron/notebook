#!/usr/bin/env bash
# intel-amd-followup-20261203/a07 (copied from exec/amd-fix-20261128 on 2026-12-03 for the K-row capture on
# andoria-07; record: exec/intel-amd-followup-20261203/amd-capture.md). Changes of this copy, all marked "a07":
#   - the results folder (exec/results/intel-amd-followup-20261203/<host>/tron-cap/l2) and the local folder,
#   - one record line with the clock time of the load start,
#   - four new hooks (the old hooks are unchanged): KSTAT1 and KSTAT2 (two counter groups, each in a window of its
#     own), KIBSOP and KIBSCYC (AMD IBS samples with the raw registers, see the comment at the hooks),
#   - after the engines stopped: the IBS captures are turned into one line per sample, and the run fails when a
#     requested sample list is missing or short, or when a counter file does not hold one count per event.
# amd-fix-20261128 (copied from exec/amd-regress-20261127 on 2026-11-28, with four additions that are marked
# "amd-fix" below: the record of the huge page files before the first run, a second load snapshot after the
# run, the exit code 5 for a run that ended with a foreign load, and an arm environment per cell).
# ONE run of one cell on one arm at level L2: the rinzler executable of a nightly tron package,
# started by hand, with the load and the read-out of the nightly test (l2-load.py).
# Words: tron = the inference program under test. rinzler = its production server. Arm = one package under test
# (x, y, z, u, v: see the settings file). Cell = one model with one load setting. Engine = one rinzler process with
# its own FPGA cards. Round = all users send one request at the same time.
# Steps: load snapshot (the run is refused when the machine is not free), proof of the binary (sha256 of the
# rinzler file of the arm), start of one engine per entry of INSTANCES, the load, stop of the engines.
# Inputs (environment): SETTINGS, RUN (run name), ARM, MODEL, LAYOUT (TP4 or TP2), USERS (in total), ROUNDS,
#   PROMPT (prompt length in tokens), LEN (generated tokens), PERF (optional, "<delay>:<seconds>": a profile of the
#   worker threads during the load; such a run is a pilot run and is not counted. PERF_THREADS is a pattern for
#   the names of the threads to measure, default "worker$"; the thread of the forward pass is named "rinzler" and
#   the driver threads hold "TX-" or "RX-"), PERFSTAT (optional,
#   "<delay>:<seconds>": event counts of the worker threads, with PERFSTAT_EVENTS; also a pilot run), CAPTURE (optional,
#   "<delay>:<milliseconds>": tron's own trace capture during the load; also a pilot run).
# Outputs in exec/results/amd-fix-20261128/<host>/l2/: <RUN>.json (every request), <RUN>.txt (the record of the
#   run), <RUN>.ok (marker of a complete run), logs/<RUN>.<instance>.log. Exit code 0 only for a complete run.
#   Exit code 3: the run was refused before its start (the machine was not free). Exit code 5: the run is void,
#   because a process of another account was above the limit, or another account was logged in, at its end.
set -u
HERE=$(dirname "$(readlink -f "$0")")
. "${SETTINGS:?SETTINGS=<settings file> is required}"
# The capture client of tron (the same file in the packages of both nightly commits).
FUSE_CAPTURE=/home/jhan/workspace/ai-runs/amd-regress-20261127-debs/unpacked/2026.11.26-d78690db/opt/positron/bin/fuse-capture
RUN=${RUN:?}; ARM=${ARM:?}; MODEL=${MODEL:?}; LAYOUT=${LAYOUT:?}; USERS=${USERS:?}; ROUNDS=${ROUNDS:?}; PROMPT=${PROMPT:?}; LEN=${LEN:?}
NAME=intel-amd-followup-20261203
RES=/home/jhan/workspace/intel-AMX/exec/results/$NAME/$HOST/tron-cap/l2   # a07
LOCAL=$BINROOT/$NAME/tron-cap   # a07
VERSION=$(eval echo "\$L2_VER_$ARM"); WANT=$(eval echo "\$L2_SHA_$ARM")
# An arm can carry its own extra environment for the engines (L2_ENV_<arm> in the settings file or in the
# environment), for example a glibc setting. It is added to ENVX, the extra environment of all arms.
# amd-fix: an arm can also carry an environment per cell (L2_ENV_<arm>_<cell key>, for example L2_ENV_N_G). Step S5
# needs it: the glibc setting at which a build is fastest or slowest differs from cell to cell. The cell key is the
# first part of the run name.
ARMENV=$(eval echo "\${L2_ENV_${ARM}_${RUN%%__*}:-\${L2_ENV_$ARM:-}}")
# Every arm has its own tree, and all tree paths have the same length. Arm z is a second copy of package x.
export ROOT=$BINROOT/l2-arm-$ARM
W=$ROOT/tron-$VERSION
ts() { date -u +%FT%TZ; }
[ "$(hostname)" = "$HOST" ] || { echo "the settings file is for $HOST"; exit 1; }
case $LAYOUT in
  TP4) INSTANCES=$INST_TP4; AFFS=$L2_AFF_TP4; HP=$((4 * HP_PER_SLICE)) ;;
  TP2) INSTANCES=$INST_TP2; AFFS=$L2_AFF_TP2; HP=$((2 * HP_PER_SLICE)) ;;
  *) echo "unknown layout $LAYOUT"; exit 1 ;;
esac
mkdir -p "$RES/logs" "$LOCAL"
[ -e "$RES/$RUN.ok" ] && { echo "$(ts) $RUN is already done"; exit 0; }
exec {LOCK_FD}>"$LOCAL/run.lock"
flock -n "$LOCK_FD" || { echo "$(ts) another run holds $LOCAL/run.lock"; exit 1; }
rec=$RES/$RUN.txt
# amd-fix: the sizes of the huge page files before the first run of this work on the machine. tron resizes the
# files of other accounts, and restore-hugepages.sh sets them back from this record.
[ -e "${RES%/l2}/hugepages-before.txt" ] || stat -c '%n %s %U %G %a %y' /dev/hugepages/* >"${RES%/l2}/hugepages-before.txt" 2>/dev/null
python3 -B "$HERE/load-snapshot.py" 5 "$FOREIGN_PROC_LIMIT" "$BUSY_LIMIT" $CARDS >"$rec.load" 2>&1; lrc=$?
{ echo "### run=$RUN arm=$ARM package=$VERSION model=$MODEL layout=$LAYOUT instances=[$INSTANCES] users=$USERS rounds=$ROUNDS prompt=$PROMPT len=$LEN hugepages_per_engine=$HP $(ts)"; head -1 "$rec.load"; } >"$rec"
if [ $lrc -ne 0 ]; then echo "RUN-REFUSED $(tail -1 "$rec.load")" | tee -a "$rec"; exit 3; fi
# The files are checked (and copied, if they are missing) by a process on one CPU (L2_PREP_CPU of the settings
# file, default CPU 0). If the kernel dropped the file from
# its memory since the last run, the new memory copy then comes from NUMA node 0 for every arm. The record line
# says where the file is in memory before the engines start.
( exec {LOCK_FD}>&-; VERSION=$VERSION PREPARE_ONLY=1 taskset -c "${L2_PREP_CPU:-0}" bash "$HERE/l2-start.sh" ) >>"$rec" 2>&1 || { echo "RUN-FAILED $RUN: the files of the package could not be prepared" | tee -a "$rec"; exit 1; }
echo "page cache before the start: $(taskset -c "${L2_PREP_CPU:-0}" python3 -B "$HERE/filepages.py" "$W/bin/rinzler" 2>&1)" >>"$rec"
# start the engines, all at the same time
set -- $AFFS; i=0; ports=""; spids=""
for inst in $INSTANCES; do
  port=$((L2_PORT_BASE + i)); ports="$ports $port"
  ( exec {LOCK_FD}>&-; ENVX="${ENVX:-} $ARMENV" VERSION=$VERSION MODEL=$MODEL INSTANCE=$inst PORT=$port HP=$HP AFFINITY=$1 bash "$HERE/l2-start.sh" ) >"$rec.start$i" 2>&1 &
  spids="$spids $!"; shift; i=$((i + 1))
done
ok=1
for p in $spids; do wait "$p" || ok=0; done
cat "$rec".start* >>"$rec"; rm -f "$rec".start*
sha=$(sha256sum "$W/bin/rinzler" 2>/dev/null | cut -c1-16)
nproc_ok=0
for inst in $INSTANCES; do
  pid=$(cat "$W/log/${inst/,/-}.pid" 2>/dev/null)
  [ -n "$pid" ] && [ "$(readlink /proc/$pid/exe 2>/dev/null)" = "$W/bin/rinzler" ] && nproc_ok=$((nproc_ok + 1))
  echo "engine $inst pid $pid exe=$(readlink /proc/$pid/exe 2>/dev/null) cpus_allowed=$(awk '/Cpus_allowed_list/{print $2}' /proc/$pid/status 2>/dev/null)" >>"$rec"
  echo "engine $inst extra environment: $(tr '\0' '\n' <"/proc/$pid/environ" 2>/dev/null | grep -E '^(GLIBC_TUNABLES|TRON_|MALLOC_CONF)' | tr '\n' ' ')" >>"$rec"
done
echo "binary: sha256 $sha (expected $WANT), $nproc_ok of $(wc -w <<<"$INSTANCES") engine processes run it" >>"$rec"
[ "$sha" = "$WANT" ] || { ok=0; echo "RUN-ABORTED the rinzler file of arm $ARM has sha256 $sha, expected $WANT" | tee -a "$rec"; }
[ "$nproc_ok" -eq "$(wc -w <<<"$INSTANCES")" ] || ok=0
if [ $ok -eq 1 ]; then
  engines=$(for p in $ports; do printf '127.0.0.1:%s,' "$p"; done); engines=${engines%,}
  t0=$(date +%s)
  # Counters of the kernel for the whole machine, before and after the load: page faults, the work of the automatic
  # NUMA balancing, and the interrupts per CPU (timer, rescheduling, function calls, TLB shootdowns). The files are
  # readable for every account. The difference of the two snapshots is the activity during the load.
  ksnap() { { echo "### $1 $(date -u +%FT%T.%NZ)"; grep -E "^(numa_|pgfault|pgmajfault|pgmigrate_|thp_fault|nr_tlb_|compact_stall|pgscan_|pgsteal_)" /proc/vmstat
              grep -E "^ *(LOC|RES|CAL|TLB|NMI|PMI|IWI|RTR|TRM|THR|MCP):" /proc/interrupts; } >>"$RES/logs/$RUN.kernel" 2>/dev/null; }
  : >"$RES/logs/$RUN.kernel"; ksnap before
  if [ -n "${CAPTURE:-}" ]; then
    # CAPTURE=<seconds after the start of the load>:<milliseconds>, e.g. CAPTURE=32:1500. In that window tron's own
    # trace capture records the application events of every engine (perfetto/README.fuse-captures.md of the tron
    # source; the client is the file bin/fuse-capture of the nightly package). Recording slows the engines, so a
    # run with CAPTURE is a pilot run and is not counted. The trace files go to <results>/l2/traces/.
    ( exec {LOCK_FD}>&-
      sleep "${CAPTURE%%:*}"
      for inst in $INSTANCES; do
        tag=${inst/,/-}
        ( out=$(python3 "$FUSE_CAPTURE" --fuse-mount "$W/fuse-$tag" start --duration-ms "${CAPTURE##*:}" --label "$RUN" --wait --timeout-s 180 2>&1); rc=$?
          echo "capture: engine $inst rc=$rc at $(date -u +%T): $(tr '\n' ' ' <<<"$out" | cut -c1-300)"
          f=$(tail -1 <<<"$out"); [ $rc -eq 0 ] && [ -f "$f" ] && echo "$tag $f" >>"$rec.tracefiles" ) &
      done
      wait ) >"$rec.capture" 2>&1 &
  fi
  if [ -n "${FREQ:-}" ]; then
    # FREQ=<seconds after the start of the load>:<seconds>. In that window freq-sample.py reads the frequency of
    # every CPU every 2 s (small files of the kernel). The result goes to <results>/l2/logs/<run>.freq.json.
    ( exec {LOCK_FD}>&-
      taskset -c "$L2_CLIENT_CPUS" python3 -B "$HERE/freq-sample.py" "${FREQ%%:*}" "${FREQ##*:}" 2 "$RES/logs/$RUN.freq.json" ) >"$rec.freq" 2>&1 &
  fi
  if [ -n "${PERFC2C:-}" ]; then
    # PERFC2C=<seconds after the start of the load>:<seconds>. In that window "perf c2c" samples the memory accesses
    # of the worker threads of the first engine. Its report lists the cache lines that several CPU cores write and
    # read at the same time (shared lines), with the code addresses that touch them. Also a pilot run.
    ( exec {LOCK_FD}>&-
      sleep "${PERFC2C%%:*}"
      inst=${INSTANCES%% *}; tag=${inst/,/-}; pid=$(cat "$W/log/$tag.pid" 2>/dev/null)
      tids=$(ps -L -o tid=,comm= -p "$pid" | awk -v re="${PERF_THREADS:-worker\$}" '$2 ~ re {print $1}' | paste -sd,)
      echo "perf c2c: engine $inst pid $pid, $(tr ',' '\n' <<<"$tids" | grep -c .) worker threads, ${PERFC2C##*:} s from $(date -u +%T)"
      perf c2c record -- -t "$tids" -o "$LOCAL/$RUN.$tag.c2c.data" sleep "${PERFC2C##*:}" 2>&1 | tail -5
      perf c2c report -i "$LOCAL/$RUN.$tag.c2c.data" --stdio 2>&1 | grep -v "^$" | cut -c1-400 | head -600 >"$RES/logs/$RUN.$tag.c2c.txt"
      ls -la "$LOCAL/$RUN.$tag.c2c.data" 2>&1 | cut -c1-200
      rm -f "$LOCAL/$RUN.$tag.c2c.data" ) >"$rec.c2c" 2>&1 &
  fi
  if [ -n "${PERFMEM:-}" ]; then
    # PERFMEM=<seconds after the start of the load>:<seconds>. In that window perf samples the memory accesses of the
    # selected threads of every engine (AMD IBS, instruction-based sampling: about PERFMEM_HZ samples per second and
    # thread). A sample of a load carries the address of the instruction, the address of the data, the cache level
    # that held the data, and the time that the load waited for the data. Also a pilot run. The sample list goes to
    # <results>/l2/logs/<run>.<engine>.mem.gz.
    ( exec {LOCK_FD}>&-
      sleep "${PERFMEM%%:*}"
      for inst in $INSTANCES; do
        tag=${inst/,/-}; pid=$(cat "$W/log/$tag.pid" 2>/dev/null)
        tids=$(ps -L -o tid=,comm= -p "$pid" | awk -v re="${PERF_THREADS:-worker\$}" '$2 ~ re {print $1}' | paste -sd,)
        echo "perf mem: engine $inst pid $pid, $(tr ',' '\n' <<<"$tids" | grep -c .) threads, ${PERFMEM##*:} s from $(date -u +%T)"
        ( perf record -q -e ibs_op// -F "${PERFMEM_HZ:-2000}" -d -W --data-page-size --sample-cpu -t "$tids" -o "$LOCAL/$RUN.$tag.mem.data" -- sleep "${PERFMEM##*:}" 2>"$LOCAL/$RUN.$tag.mem.err" ||
          { echo "perf mem: engine $inst first form failed: $(tail -2 "$LOCAL/$RUN.$tag.mem.err" | tr '\n' ' ' | cut -c1-200); retry without the page size"
            perf record -q -e ibs_op// -F "${PERFMEM_HZ:-2000}" -d -W --sample-cpu -t "$tids" -o "$LOCAL/$RUN.$tag.mem.data" -- sleep "${PERFMEM##*:}" 2>&1 | tail -2; } ) &
      done
      wait
      for inst in $INSTANCES; do
        tag=${inst/,/-}
        perf script -i "$LOCAL/$RUN.$tag.mem.data" -F comm,tid,cpu,ip,dso,dsoff,addr,weight,data_src,data_page_size 2>/dev/null | gzip -1 >"$RES/logs/$RUN.$tag.mem.gz"
        if [ "$(stat -c %s "$RES/logs/$RUN.$tag.mem.gz" 2>/dev/null || echo 0)" -lt 1000 ]; then
          perf script -i "$LOCAL/$RUN.$tag.mem.data" -F comm,tid,cpu,ip,dso,dsoff,addr,weight,data_src 2>&1 | gzip -1 >"$RES/logs/$RUN.$tag.mem.gz"
        fi
        ls -la "$LOCAL/$RUN.$tag.mem.data" "$RES/logs/$RUN.$tag.mem.gz" 2>&1 | cut -c1-200
        rm -f "$LOCAL/$RUN.$tag.mem.data" "$LOCAL/$RUN.$tag.mem.err"
      done ) >"$rec.perfmem" 2>&1 &
  fi
  if [ -n "${PERFSP:-}" ]; then
    # PERFSP=<seconds after the start of the load>:<seconds>. In that window perf samples the pool workers of every
    # engine at a low rate (PERFSP_HZ, default 99 per second and thread) and stores, with every sample, the value of
    # the stack pointer register. The list (<run>.<engine>.sp.gz) shows where the stack frames of the workers lie.
    ( exec {LOCK_FD}>&-
      sleep "${PERFSP%%:*}"
      for inst in $INSTANCES; do
        tag=${inst/,/-}; pid=$(cat "$W/log/$tag.pid" 2>/dev/null)
        tids=$(ps -L -o tid=,comm= -p "$pid" | awk '$2 ~ /worker$/ {print $1}' | paste -sd,)
        echo "perf sp: engine $inst pid $pid, $(tr ',' '\n' <<<"$tids" | grep -c .) worker threads, ${PERFSP##*:} s from $(date -u +%T)"
        perf record -q -e cycles:u -F "${PERFSP_HZ:-99}" --user-regs=sp -t "$tids" -o "$LOCAL/$RUN.$tag.sp.data" -- sleep "${PERFSP##*:}" 2>&1 | tail -2 &
      done
      wait
      for inst in $INSTANCES; do
        tag=${inst/,/-}
        perf script -i "$LOCAL/$RUN.$tag.sp.data" -F comm,tid,ip,dso,dsoff,uregs 2>/dev/null | gzip >"$RES/logs/$RUN.$tag.sp.gz"
        rm -f "$LOCAL/$RUN.$tag.sp.data"
      done ) >"$rec.perfsp" 2>&1 &
  fi
  if [ -n "${PERFSTAT:-}" ]; then
    # PERFSTAT=<seconds after the start of the load>:<seconds>. In that window perf counts events of the worker
    # threads of every engine (user mode only), without samples. PERFSTAT_EVENTS names the events (at most 5, so
    # that every event is counted all the time). The run is a pilot run and is not counted.
    ( exec {LOCK_FD}>&-
      sleep "${PERFSTAT%%:*}"
      for inst in $INSTANCES; do
        tag=${inst/,/-}; pid=$(cat "$W/log/$tag.pid" 2>/dev/null)
        tids=$(ps -L -o tid=,comm= -p "$pid" | awk -v re="${PERF_THREADS:-worker\$}" '$2 ~ re {print $1}' | paste -sd,)
        echo "perf stat: engine $inst pid $pid, $(tr ',' '\n' <<<"$tids" | grep -c .) worker threads, ${PERFSTAT##*:} s from $(date -u +%T)"
        perf stat -x, -e "${PERFSTAT_EVENTS:-cycles:u,instructions:u,branches:u,branch-misses:u,L1-icache-load-misses:u}" -t "$tids" \
          -o "$RES/logs/$RUN.$tag.perfstat" -- sleep "${PERFSTAT##*:}" &
      done
      wait ) >"$rec.perfstat" 2>&1 &
  fi
  if [ -n "${PERF:-}" ]; then
    # PERF=<seconds after the start of the load>:<seconds of profile>, e.g. PERF=30:15. In that window perf samples
    # the worker threads of every engine (user mode only; events: CPU cycles and instructions). perf disturbs the
    # engines a little, so a run with PERF is a pilot run and is not counted.
    ( exec {LOCK_FD}>&-
      sleep "${PERF%%:*}"
      for inst in $INSTANCES; do
        tag=${inst/,/-}; pid=$(cat "$W/log/$tag.pid" 2>/dev/null)
        tids=$(ps -L -o tid=,comm= -p "$pid" | awk -v re="${PERF_THREADS:-worker\$}" '$2 ~ re {print $1}' | paste -sd,)
        echo "perf: engine $inst pid $pid, $(tr ',' '\n' <<<"$tids" | grep -c .) threads (names that match ${PERF_THREADS:-worker\$}), ${PERF##*:} s from $(date -u +%T)"
        perf record -q --sample-cpu -e cycles:u,instructions:u -F "${PERF_HZ:-500}" -t "$tids" -o "$LOCAL/$RUN.$tag.perf.data" -- sleep "${PERF##*:}" &
      done
      wait
      for inst in $INSTANCES; do
        tag=${inst/,/-}
        { perf report -i "$LOCAL/$RUN.$tag.perf.data" --stdio --sort dso -F overhead,sample,period 2>/dev/null | grep -v "^$" | cut -c1-200 | head -40
          perf report -i "$LOCAL/$RUN.$tag.perf.data" --stdio --sort dso,symbol -F overhead,sample,period 2>/dev/null | grep -v "^$" | cut -c1-300 | head -120
        } >"$RES/logs/$RUN.$tag.perf.txt"
        perf script -i "$LOCAL/$RUN.$tag.perf.data" -F comm,tid,cpu,event,period,ip,dso,dsoff 2>/dev/null | gzip >"$RES/logs/$RUN.$tag.perf.ips.gz"
        rm -f "$LOCAL/$RUN.$tag.perf.data"
      done ) >"$rec.perf" 2>&1 &
  fi
  # ---- a07: four new hooks for the K-row capture --------------------------------------------------------------
  # Words: IBS = instruction-based sampling of AMD CPUs. The CPU picks one operation, and reports its instruction
  # address, its data address, cache and TLB results (TLB = the table that translates addresses) and wait times.
  # KSTAT1, KSTAT2 = <seconds after the start of the load>:<seconds>. In that window perf counts the events of
  #   KSTAT1_EVENTS or KSTAT2_EVENTS (at most 5 per group, so that every event is counted all the time) on the
  #   worker threads of every engine. Output: <results>/l2/logs/<run>.<engine>.kstat1 and .kstat2.
  # KIBSOP, KIBSCYC = <seconds after the start of the load>:<seconds>. In that window perf takes IBS samples of the
  #   worker threads and keeps the raw IBS registers of every sample (-R).
  #   KIBSOP counts operations between two samples (cnt_ctl=1): every executed operation has the same chance.
  #   KIBSCYC counts clock cycles (cnt_ctl=0): the share of the samples at an instruction is its share of the time.
  #   KIBS_PERIOD_OP and KIBS_PERIOD_CYC give the count between two samples (default 1000000).
  #   The capture file stays on the local disk. The step "a07: IBS lists" near the end turns it into one line per
  #   sample and removes it.
  # The windows must not overlap: the two IBS windows use the same sampling unit of the CPU, and a counter group
  # must not see the cost of the sampling. perf itself runs on the CPUs of the load client (no engine thread there).
  # A run with one of these hooks is a pilot run and is not counted.
  kstat() { # $1 = group (kstat1, kstat2), $2 = <start>:<seconds>, $3 = events
    ( exec {LOCK_FD}>&-
      sleep "${2%%:*}"
      for inst in $INSTANCES; do
        tag=${inst/,/-}; pid=$(cat "$W/log/$tag.pid" 2>/dev/null)
        tids=$(ps -L -o tid=,comm= -p "$pid" | awk -v re="${PERF_THREADS:-worker\$}" '$2 ~ re {print $1}' | paste -sd,)
        echo "$1: engine $inst pid $pid, $(tr ',' '\n' <<<"$tids" | grep -c .) threads, ${2##*:} s from $(date -u +%T.%N) epoch $(date +%s.%N)"
        taskset -c "$L2_CLIENT_CPUS" perf stat -x, -e "$3" -t "$tids" -o "$RES/logs/$RUN.$tag.$1" -- sleep "${2##*:}" &
      done
      wait
      echo "$1: window ended $(date -u +%T.%N) epoch $(date +%s.%N)" ) >"$rec.$1" 2>&1 &
  }
  kibs() { # $1 = name (ibsop, ibscyc), $2 = <start>:<seconds>, $3 = value of cnt_ctl, $4 = count between two samples
    ( exec {LOCK_FD}>&-
      sleep "${2%%:*}"
      if [ "$(df -k --output=avail "$LOCAL" | tail -1)" -lt 4000000 ]; then echo "$1: less than 4 GB free in $LOCAL; no capture"; exit 0; fi
      for inst in $INSTANCES; do
        tag=${inst/,/-}; pid=$(cat "$W/log/$tag.pid" 2>/dev/null); b=$LOCAL/$RUN.$tag.$1
        rm -f "$b.data" "$b.err"
        tids=$(ps -L -o tid=,comm= -p "$pid" | awk -v re="${PERF_THREADS:-worker\$}" '$2 ~ re {print $1}' | paste -sd,)
        # The text mapping of the rinzler program: ibs_parse2.py needs it to turn an instruction address into a
        # file offset.
        grep -E ' r-xp .*/bin/rinzler$' "/proc/$pid/maps" >"$b.map" 2>/dev/null
        echo "$1: engine $inst pid $pid, $(tr ',' '\n' <<<"$tids" | grep -c .) threads, cnt_ctl=$3, period $4, ${2##*:} s from $(date -u +%T.%N) epoch $(date +%s.%N)"
        taskset -c "$L2_CLIENT_CPUS" perf record -q -e "ibs_op/cnt_ctl=$3/" -c "$4" -R -d -T --sample-cpu -t "$tids" -o "$b.data" -- sleep "${2##*:}" 2>"$b.err" &
      done
      wait
      echo "$1: window ended $(date -u +%T.%N) epoch $(date +%s.%N)"
      for inst in $INSTANCES; do
        tag=${inst/,/-}; b=$LOCAL/$RUN.$tag.$1
        [ -s "$b.err" ] && echo "$1: engine $inst, messages of perf record: $(head -c 400 "$b.err" | tr '\n' ' ')"
      done ) >"$rec.$1" 2>&1 &
  }
  if [ -n "${KSTAT1:-}" ]; then kstat kstat1 "$KSTAT1" "${KSTAT1_EVENTS:?KSTAT1 needs KSTAT1_EVENTS}"; fi
  if [ -n "${KSTAT2:-}" ]; then kstat kstat2 "$KSTAT2" "${KSTAT2_EVENTS:?KSTAT2 needs KSTAT2_EVENTS}"; fi
  if [ -n "${KIBSOP:-}" ]; then kibs ibsop "$KIBSOP" 1 "${KIBS_PERIOD_OP:-1000000}"; fi
  if [ -n "${KIBSCYC:-}" ]; then kibs ibscyc "$KIBSCYC" 0 "${KIBS_PERIOD_CYC:-1000000}"; fi
  echo "load start $(date -u +%T.%N) epoch $(date +%s.%N)" >>"$rec"   # a07
  taskset -c "$L2_CLIENT_CPUS" python3 -B "$HERE/l2-load.py" --engines "$engines" --model "$MODEL" --users "$USERS" --rounds "$ROUNDS" \
    --prompt-length "$PROMPT" --generate-length "$LEN" --out "$RES/$RUN.json" >>"$rec" 2>&1 || ok=0
  ksnap after
  echo "load wall $(( $(date +%s) - t0 )) s" >>"$rec"
  if [ -n "${PERF:-}" ]; then wait; cat "$rec.perf" >>"$rec" 2>/dev/null; rm -f "$rec.perf"; fi
  if [ -n "${FREQ:-}" ]; then wait; cat "$rec.freq" >>"$rec" 2>/dev/null; rm -f "$rec.freq"; fi
  if [ -n "${PERFC2C:-}" ]; then wait; cat "$rec.c2c" >>"$rec" 2>/dev/null; rm -f "$rec.c2c"; fi
  if [ -n "${PERFMEM:-}" ]; then wait; cat "$rec.perfmem" >>"$rec" 2>/dev/null; rm -f "$rec.perfmem"; fi
  if [ -n "${PERFSP:-}" ]; then wait; cat "$rec.perfsp" >>"$rec" 2>/dev/null; rm -f "$rec.perfsp"; fi
  if [ -n "${PERFSTAT:-}" ]; then
    wait; cat "$rec.perfstat" >>"$rec" 2>/dev/null; rm -f "$rec.perfstat"
    for inst in $INSTANCES; do sed "s/^/perf stat ${inst}: /" "$RES/logs/$RUN.${inst/,/-}.perfstat" 2>/dev/null | grep -v "^perf stat [0-9,]*: *$\|#" >>"$rec"; done
  fi
  # a07: the records of the new hooks, and the counter lines of the two groups
  for k in kstat1 kstat2 ibsop ibscyc; do
    [ -e "$rec.$k" ] || continue
    wait; cat "$rec.$k" >>"$rec" 2>/dev/null; rm -f "$rec.$k"
    case $k in kstat*)
      for inst in $INSTANCES; do sed "s/^/$k ${inst}: /" "$RES/logs/$RUN.${inst/,/-}.$k" 2>/dev/null | grep -v "^$k [0-9,]*: *$\|#" >>"$rec"; done ;;
    esac
  done
  if [ -n "${CAPTURE:-}" ]; then
    wait; cat "$rec.capture" >>"$rec" 2>/dev/null; rm -f "$rec.capture"
    mkdir -p "$RES/traces"
    while read -r tag f; do
      [ -f "$f" ] && gzip -1 -c "$f" >"$RES/traces/$RUN.$tag.trace.gz" && rm -f "$f" && echo "trace of engine $tag: $RES/traces/$RUN.$tag.trace.gz ($(stat -c %s "$RES/traces/$RUN.$tag.trace.gz") bytes)" >>"$rec"
    done <"$rec.tracefiles" 2>/dev/null
    rm -f "$rec.tracefiles"
  fi
fi
# After the load and before the stop: where the memory of each engine is (numa_maps: pages per NUMA node of every
# mapping of our own process), and its threads with the CPUs that they may use and the CPU that they ran on last.
for inst in $INSTANCES; do
  pid=$(cat "$W/log/${inst/,/-}.pid" 2>/dev/null); [ -n "$pid" ] && [ -r "/proc/$pid/numa_maps" ] || continue
  cat "/proc/$pid/numa_maps" >"$RES/logs/$RUN.${inst/,/-}.numa_maps" 2>/dev/null
  # The address ranges of the mappings, and for every mapping with 1 MB or more in memory: how much of it the
  # kernel backs with transparent huge pages of 2 MB (AnonHugePages). Both files of the kernel are our own process.
  cat "/proc/$pid/maps" >"$RES/logs/$RUN.${inst/,/-}.maps" 2>/dev/null
  awk '/^[0-9a-f]+-[0-9a-f]+ /{h=$1" "$2" "$6} /^Rss:/{r=$2} /^AnonHugePages:/{a=$2} /^KernelPageSize:/{k=$2}
       /^VmFlags:/{if (r >= 1024) print h, "rss_kB=" r, "anon_huge_kB=" a, "kernel_page_kB=" k, $0}' "/proc/$pid/smaps" >"$RES/logs/$RUN.${inst/,/-}.smaps" 2>/dev/null
  for t in /proc/$pid/task/*; do
    echo "$(cat "$t/comm" 2>/dev/null) last_cpu=$(awk '{print $(NF-13)}' "$t/stat" 2>/dev/null) allowed=$(awk '/Cpus_allowed_list/{print $2}' "$t/status" 2>/dev/null)"
  done | sort | uniq -c >"$RES/logs/$RUN.${inst/,/-}.threads" 2>/dev/null
  # tron's own attention statistics (README.stats.md of the tron source), when the engines run with
  # TRON_ATTN_STATS=1 (pass ENVX="TRON_ATTN_STATS=1"): wall time of the attention jobs per layer, busy time and join
  # wait per pool worker, in ticks of the time stamp counter, summed since the model state was built.
  if [ -d "$W/fuse-${inst/,/-}/model" ]; then
    for f in "$W/fuse-${inst/,/-}"/model/*/attention/*; do
      [ -f "$f" ] && { echo "== ${f#$W/fuse-${inst/,/-}}"; cat "$f"; echo; }
    done >"$RES/logs/$RUN.${inst/,/-}.attnstats" 2>/dev/null
    [ -s "$RES/logs/$RUN.${inst/,/-}.attnstats" ] || rm -f "$RES/logs/$RUN.${inst/,/-}.attnstats"
  fi
  # Per thread, summed since the thread started: minor page faults, and the switches away from the CPU that the
  # thread asked for (voluntary) and that the kernel forced (nonvoluntary). Also the page faults of the process.
  for t in /proc/$pid/task/*; do
    echo "${t##*/} $(cat "$t/comm" 2>/dev/null | tr ' ' '_') minflt=$(awk '{print $(NF-42)}' "$t/stat" 2>/dev/null) $(awk '/ctxt_switches/{printf "%s=%s ", $1, $2}' "$t/status" 2>/dev/null)"
  done >"$RES/logs/$RUN.${inst/,/-}.switches" 2>/dev/null
done
for inst in $INSTANCES; do
  f=$W/log/${inst/,/-}.log
  grep -E "Version:|Configured instance|Memory allocation policy|Memory admission|HW attention|Bitfile Release|hugepages" "$f" 2>/dev/null | grep -v debug | sed -E 's/^\[[^]]*\] //' | sort -u | cut -c1-200 | sed "s/^/engine $inst: /" >>"$rec"
  cp "$f" "$RES/logs/$RUN.${inst/,/-}.log" 2>/dev/null
done
( exec {LOCK_FD}>&-; VERSION=$VERSION bash "$HERE/l2-stop.sh" ) >>"$rec" 2>&1
rm -f "$rec.load"
# amd-fix: a second load snapshot, after the engines stopped. The machine is a worker of a batch scheduler, so a
# job of another account can start during a run. The snapshot before the run cannot see such a job. A run that
# ends with a process of another account above the limit, or with another account logged in, is void.
python3 -B "$HERE/load-snapshot.py" 5 "$FOREIGN_PROC_LIMIT" "$BUSY_LIMIT" $CARDS >"$rec.load2" 2>&1
echo "load after the run: $(head -1 "$rec.load2" | sed 's/^load: //')" >>"$rec"
void=""; last=$(tail -1 "$rec.load2")
case $last in *" of user "*|*"another account is logged in"*) void=${last#LOAD-REFUSED } ;; esac
rm -f "$rec.load2"
# a07: IBS lists. One line per sample from every IBS capture of this run (ibs_parse2.py). The engines are stopped
# at this point, so the dump disturbs no measurement. A capture file is removed when its list holds at least 1000
# samples. Otherwise it stays on the local disk, the record says so, and the run fails. The run also fails when a
# requested counter file does not hold one count per event. All dumps of a run run at the same time.
load_ok=$ok
td=$(date +%s)
for k in ibsop ibscyc; do
  case $k in ibsop) want=${KIBSOP:-} ;; *) want=${KIBSCYC:-} ;; esac
  [ -n "$want" ] || continue
  for inst in $INSTANCES; do
    b=$LOCAL/$RUN.${inst/,/-}.$k
    if [ $load_ok -ne 1 ]; then rm -f "$b.data" "$b.err" "$b.map"; continue; fi
    [ -s "$b.data" ] || continue
    ( perf script -D -F comm,tid,cpu,ip,dso,dsoff,addr -i "$b.data" 2>"$b.script.err" | python3 -B "$HERE/ibs_parse2.py" --map "$b.map" 2>"$b.parse" | gzip -1 >"$b.tsv.gz"
      n=$(awk '/^samples /{print $2}' "$b.parse" 2>/dev/null | head -1)
      if [ "${n:-0}" -lt 1000 ]; then
        # second form, without the field list: the plain dump holds the same raw registers
        perf script -D -i "$b.data" 2>"$b.script.err" | python3 -B "$HERE/ibs_parse2.py" --map "$b.map" 2>"$b.parse" | gzip -1 >"$b.tsv.gz"
      fi ) &
  done
done
wait   # all dumps run at the same time
for k in ibsop ibscyc; do
  case $k in ibsop) want=${KIBSOP:-} ;; *) want=${KIBSCYC:-} ;; esac
  [ -n "$want" ] || continue
  [ $load_ok -eq 1 ] || { echo "$k: the load failed; the capture files of this run were removed" >>"$rec"; continue; }
  for inst in $INSTANCES; do
    tag=${inst/,/-}; b=$LOCAL/$RUN.$tag.$k
    n=$(awk '/^samples /{print $2}' "$b.parse" 2>/dev/null | head -1); n=${n:-0}
    cp "$b.tsv.gz" "$RES/logs/$RUN.$tag.$k.tsv.gz" 2>/dev/null; cp "$b.map" "$RES/logs/$RUN.$tag.$k.map" 2>/dev/null
    echo "$k engine $inst: capture file $(stat -c %s "$b.data" 2>/dev/null || echo 0) bytes, list file $(stat -c %s "$RES/logs/$RUN.$tag.$k.tsv.gz" 2>/dev/null || echo 0) bytes; $(tr '\n' ' ' 2>/dev/null <"$b.parse" | cut -c1-1000)" >>"$rec"
    if [ "$n" -ge 1000 ] && cmp -s "$b.tsv.gz" "$RES/logs/$RUN.$tag.$k.tsv.gz"; then
      rm -f "$b.data" "$b.err" "$b.script.err" "$b.parse" "$b.map" "$b.tsv.gz"
    else
      echo "RUN-ABORTED $k engine $inst: the sample list is missing or too short ($n samples). Capture file: $b.data. perf script said: $(head -c 300 "$b.script.err" 2>/dev/null | tr '\n' ' ')" | tee -a "$rec"; ok=0
    fi
  done
done
if [ -n "${KIBSOP:-}${KIBSCYC:-}" ]; then echo "IBS lists: the dump step took $(( $(date +%s) - td )) s" >>"$rec"; fi
for k in kstat1 kstat2; do
  case $k in kstat1) want=${KSTAT1:-}; evs=${KSTAT1_EVENTS:-} ;; *) want=${KSTAT2:-}; evs=${KSTAT2_EVENTS:-} ;; esac
  [ -n "$want" ] && [ $load_ok -eq 1 ] || continue
  need=$(tr ',' '\n' <<<"$evs" | grep -c .)
  for inst in $INSTANCES; do
    f=$RES/logs/$RUN.${inst/,/-}.$k
    got=$(grep -c '^[0-9][0-9]*,' "$f" 2>/dev/null); got=${got:-0}
    [ "$got" -eq "$need" ] || { echo "RUN-ABORTED $k engine $inst: $got counts for $need events in $f" | tee -a "$rec"; ok=0; }
  done
done
if [ $ok -eq 1 ] && [ -n "$void" ]; then
  echo "RUN-VOID $RUN: $void" | tee -a "$rec"
  t=$(date -u +%H%M%S); mv "$RES/$RUN.json" "$RES/$RUN.void.$t.json" 2>/dev/null; cp "$rec" "$rec.void.$t"
  exit 5
fi
if [ $ok -eq 1 ]; then echo "RUN-OK $RUN" | tee -a "$rec"; grep "^L2-LOAD" "$rec" | cut -c1-300; : >"$RES/$RUN.ok"; exit 0; fi
echo "RUN-FAILED $RUN" | tee -a "$rec"; grep -E "L2-LOAD|ended during|did not answer|error" "$rec" | tail -4 | cut -c1-300
mv "$RES/$RUN.json" "$RES/$RUN.failed.$(date -u +%H%M%S).json" 2>/dev/null
exit 1

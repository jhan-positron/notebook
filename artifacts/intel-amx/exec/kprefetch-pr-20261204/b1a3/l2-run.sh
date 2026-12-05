#!/usr/bin/env bash
# amd-mech-20261130, copy for andoria-b1a3 (made 2026-12-01 from exec/amd-fix-20261128/l2-run.sh). Changes, each
# marked "b1a3" below: the name of the work in the paths, and the rules of the machine before the start of a run
# (guard-b1a3.sh: the run is not started when the lease is busy, when a nightly engine is up, or when the run would
# not end before the stop time; exit code 6). The run itself is unchanged.
# The text of the fix work follows.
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
# Inputs (environment): SETTINGS, RUN (run name), ARM, MODEL, LAYOUT (TP4, TP2, TP4A or TP4A16), USERS (in total), ROUNDS,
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
NAME=amd-mech-20261130   # b1a3
RES=/home/jhan/workspace/intel-AMX/exec/results/$NAME/$HOST/l2
LOCAL=$BINROOT/$NAME
# b1a3: the rules of the machine. GUARD_STOP_EPOCH comes from the queue. EST_RUN_S = est. length of this run.
GUARD_NAME=$NAME; GUARD_FLAG=${GUARD_FLAG:-$LOCAL/stop.flag}
. "$HERE/guard-b1a3.sh"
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
  # Added 2026-12-02 for the plan muse-glimmer/status/PR5666-intel-amd-difference.md (test 1, cell H): the first
  # engine of the layout TP4 alone, with the same cards, CPUs and huge pages. The other engine is not started.
  TP4A) INSTANCES=${INST_TP4%% *}; AFFS=${L2_AFF_TP4%% *}; HP=$((4 * HP_PER_SLICE)) ;;
  # Added 2026-12-02 for test 1b of the same plan (cell I): the layout TP4A with 16 huge pages for the engine, the
  # count of the Intel runs of exec/pr5666-intel-amd-20261201 (4 per card there).
  TP4A16) INSTANCES=${INST_TP4%% *}; AFFS=${L2_AFF_TP4%% *}; HP=16 ;;
  *) echo "unknown layout $LAYOUT"; exit 1 ;;
esac
mkdir -p "$RES/logs" "$LOCAL"
[ -e "$RES/$RUN.ok" ] && { echo "$(ts) $RUN is already done"; exit 0; }
exec {LOCK_FD}>"$LOCAL/run.lock"
flock -n "$LOCK_FD" || { echo "$(ts) another run holds $LOCAL/run.lock"; exit 1; }
rec=$RES/$RUN.txt
# b1a3: a run starts only when the rules of the machine allow it.
if ! why=$(guard_run_allowed "${EST_RUN_S:-240}"); then
  echo "RUN-STOPPED $RUN $(ts): $why" | tee -a "${RES%/l2}/stopped-runs.txt"; exit 6
fi
# The sizes of the huge page files before the first run of this work on the machine. b1a3: this is a record only.
# Nothing is set back by hand here: the prep step deletes the unused files, and the nightly engines make new ones.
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
        perf script -i "$LOCAL/$RUN.$tag.sp.data" -F comm,tid,ip,dso,dsoff,uregs 2>/dev/null >"$LOCAL/$RUN.$tag.sp.txt"
        # kprefetch-pr-20261204: perf 5.15 on andoria-b1a3 does not know the field dsoff and prints nothing. Then the
        # list is written without it: the address of the instruction, and the stored map of the engine
        # (<run>.<engine>.maps) gives the offset inside the program file (reader: exec/kprefetch-pr-20261204/sp-place.py).
        grep -q "SP:0x" "$LOCAL/$RUN.$tag.sp.txt" ||
          perf script -i "$LOCAL/$RUN.$tag.sp.data" -F comm,tid,ip,dso,uregs 2>/dev/null >"$LOCAL/$RUN.$tag.sp.txt"
        gzip <"$LOCAL/$RUN.$tag.sp.txt" >"$RES/logs/$RUN.$tag.sp.gz"
        echo "perf sp: engine $inst, $(grep -c "SP:0x" "$LOCAL/$RUN.$tag.sp.txt") samples stored"
        rm -f "$LOCAL/$RUN.$tag.sp.data" "$LOCAL/$RUN.$tag.sp.txt"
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
if [ $ok -eq 1 ] && [ -n "$void" ]; then
  echo "RUN-VOID $RUN: $void" | tee -a "$rec"
  t=$(date -u +%H%M%S); mv "$RES/$RUN.json" "$RES/$RUN.void.$t.json" 2>/dev/null; cp "$rec" "$rec.void.$t"
  exit 5
fi
if [ $ok -eq 1 ]; then echo "RUN-OK $RUN" | tee -a "$rec"; grep "^L2-LOAD" "$rec" | cut -c1-300; : >"$RES/$RUN.ok"; exit 0; fi
echo "RUN-FAILED $RUN" | tee -a "$rec"; grep -E "L2-LOAD|ended during|did not answer|error" "$rec" | tail -4 | cut -c1-300
mv "$RES/$RUN.json" "$RES/$RUN.failed.$(date -u +%H%M%S).json" 2>/dev/null
exit 1

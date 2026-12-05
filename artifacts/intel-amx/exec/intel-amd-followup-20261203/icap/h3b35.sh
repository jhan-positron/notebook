#!/usr/bin/env bash
# h3b35.sh - looks and starts of the kvhello and kvmini blocks on delphi-3b35 (the Intel test machine), after the
# queue fq has ended. It runs ON delphi-3b35:
#   ssh delphi-3b35 'bash /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/icap/h3b35.sh <what>'
#   look   read-only facts: kernel.perf_event_paranoid, the caches of CPU 96, our processes, load average, huge pages
#   h4     the mirror of kvhello chain 4 (../README.md, "Mirror for the Intel machine"): binary kvhello.h4,
#          FORCE_GAP=50us, then the extra list list-3b35-h4x.txt (chain h4x).
#          End markers: <results>/hello/chain-h4.done, then <results>/hello/chain-h4x.done
#   k3     kvmini-3b35-1.sh, then the scans of list-3b35-h3.txt with the binary of chain 3.
#          End markers: <results>/hello/kvmini-run1.done and <results>/hello/chain-h3.done
#   m4     the matched-rate test: ../hello/kvmini4-3b35-3.sh (kvmini4 with 16, 8, 4, 2 and 1 query rows).
#          End marker: <results>/hello/kvmini4-run3.done
#   r5     two repeats of the scan h4-c50-all (list-3b35-h4r.txt, chain name h4r), then the frequency look
#          freq-look.sh (not a timed run). End marker: <results>/hello/r5.done
#   chk    read-only look before the matched-load test: our-cpus-check.py (second hardware threads of our cores,
#          busy share of our 96 CPUs, threads and affinity of other accounts, free memory of our memory node)
#   m5     the matched-load test of the main session: ../hello/kvmini4-3b35-5.sh (kvmini4 lab threads with the
#          memory read load membw.v3 on other cores of our socket). End marker: <results>/hello/kvmini4-run5.done
#   m6     the heavy-load test of the main session: ../hello/kvmini4-3b35-6.sh (lab copy kvmini4.load3, stream
#          threads that can write). End marker: <results>/hello/kvmini4-run6.done
#   m7     the second heavy-load test: ../hello/kvmini4-3b35-7.sh (stream modes copy and fill, with a scan).
#          End marker: <results>/hello/kvmini4-run7.done
#   m8     the control run of the copy-load effect: ../hello/kvmini4-3b35-8.sh (16 runs, est. 1 minute).
#          End marker: <results>/hello/kvmini4-run8.done
#   m9     the test of the cache-ways hypothesis: ../hello/kvmini4-3b35-9.sh (lab copy kvmini4.load4, 60 runs,
#          est. 4 minutes). End marker: <results>/hello/kvmini4-run9.done
#   m10    the control of the copy load: ../hello/kvmini4-3b35-10.sh (lab copy kvmini4.load5, 27 timed runs and
#          2 sampled runs, est. 2 minutes)
#   m11    the place of the query row source: ../hello/kvmini4-3b35-11.sh (lab copy kvmini4.load6, 38 runs,
#          est. 2 minutes). End marker: <results>/hello/kvmini4-run11.done
#   cap2   counters and load samples on kvhello (hello-cap/chain-3b35-cap2.sh, staged by icap-stage.sh). It needs
#          kernel.perf_event_paranoid at 1 or lower. End marker: <results>/hello-cap/chain-cap2.done
# A start refuses when the queue fq has no end marker, when a process of ours runs, or when the block has run before.
# Every start is detached.
# Words: kvhello = the small test program of ../hello that imitates the attention kernel of tron (the inference
# program under test). kvmini = its short form. Engine = one process of rinzler, the production server of tron.
set -u
WHAT=${1:?look, h4, k3, m4, r5, chk, m5, m6, m7, m8, m9, m10, m11 or cap2}
X=/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203
R=/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35
D=/var/tmp/jhan/intel-amd-followup-20261203
S=$X/hello; O=$R/hello; LH=$D/hello
KV3_SHA=5bf0fd1d0a6611bd   # kvhello of chain 3 (levels 0 to 3)
date -u +"%FT%TZ on $(hostname): $WHAT"
[ -e "$R/queue-fq.done" ] || { echo "NOT DONE: the end marker $R/queue-fq.done does not exist"; exit 9; }
q=$(ps -u jhan -o args= | grep -c "[q]ueue-extra.sh\|[i]cap-seq.sh\|[c]hain-h4.sh\|[c]hain-list.sh\|[c]hain-3b35-cap\|[k]vmini-3b35\|[l]2-chain.sh\|[l]2-run.sh")
e=$(ps -u jhan -o args= | grep -c "[b]in/rinzler")
k=$(pgrep -u jhan -x -c 'kvhello(\..*)?|kvmini4?(\..*)?|membw(\..*)?'); p=$(pgrep -u jhan -x -c perf)
echo "processes of ours: queue or chain scripts $q, engines $e, kvhello, kvmini and membw $k, perf $p"
echo "load average $(cut -d' ' -f1-3 /proc/loadavg); kernel.perf_event_paranoid = $(cat /proc/sys/kernel/perf_event_paranoid)"
echo "free 1 GiB pages per memory node: $(cat /sys/devices/system/node/node*/hugepages/hugepages-1048576kB/free_hugepages | tr '\n' ' ')"
for f in /dev/hugepages/*; do [ -e "$f" ] && echo "  huge page file $f $(stat -c '%s bytes, owner %U' "$f")"; done
busy=$([ "$q" = 0 ] && [ "$e" = 0 ] && [ "$k" = 0 ] && [ "$p" = 0 ] && echo 0 || echo 1)
started() { sleep 2; date -u +"%FT%TZ after the start command"; ps -u jhan -o pid=,etime=,psr=,args= | grep "[c]hain-h4.sh\|[c]hain-list.sh\|[c]hain-3b35-cap\|[k]vmini\|[k]vhello\|[m]embw" | cut -c1-170 | head -8; }
case $WHAT in
  look)
    echo "caches of CPU 96 (sysfs):"
    for i in /sys/devices/system/cpu/cpu96/cache/index*; do
      [ -r "$i/level" ] || continue
      echo "  level $(cat "$i/level") $(cat "$i/type"): size $(cat "$i/size"), ways $(cat "$i/ways_of_associativity"), sets $(cat "$i/number_of_sets"), line $(cat "$i/coherency_line_size") bytes, shared by the CPUs $(cat "$i/shared_cpu_list")"
    done
    echo "CPU: $(grep -m1 'model name' /proc/cpuinfo | sed 's/.*: //'); microcode $(grep -m1 microcode /proc/cpuinfo | sed 's/.*: //')"
    echo "CPU flags of interest: $(grep -m1 '^flags' /proc/cpuinfo | tr ' ' '\n' | grep -x 'rtm\|waitpkg\|avx512_bf16\|amx_tile\|amx_bf16\|pdpe1gb' | tr '\n' ' ')"
    echo "perf program (not run): $(command -v perf || echo none)"
    # Frequency settings of our CPUs 96-143, from sysfs (read only). CPUs with equal settings share one line.
    P=/sys/devices/system/cpu/intel_pstate
    echo "frequency driver $(cat /sys/devices/system/cpu/cpu96/cpufreq/scaling_driver 2>/dev/null); intel_pstate: status $(cat $P/status 2>/dev/null), no_turbo $(cat $P/no_turbo 2>/dev/null), max_perf_pct $(cat $P/max_perf_pct 2>/dev/null), min_perf_pct $(cat $P/min_perf_pct 2>/dev/null), hwp_dynamic_boost $(cat $P/hwp_dynamic_boost 2>/dev/null)"
    for c in $(seq 96 143); do
      d=/sys/devices/system/cpu/cpu$c
      echo "$c governor=$(cat $d/cpufreq/scaling_governor 2>/dev/null) min_kHz=$(cat $d/cpufreq/scaling_min_freq 2>/dev/null) max_kHz=$(cat $d/cpufreq/scaling_max_freq 2>/dev/null) hardware_max_kHz=$(cat $d/cpufreq/cpuinfo_max_freq 2>/dev/null) base_kHz=$(cat $d/cpufreq/base_frequency 2>/dev/null) preference=$(cat $d/cpufreq/energy_performance_preference 2>/dev/null) cppc_highest=$(cat $d/acpi_cppc/highest_perf 2>/dev/null) cppc_nominal=$(cat $d/acpi_cppc/nominal_perf 2>/dev/null)"
    done | awk '{c=$1; $1=""; if (!($0 in g)) o[++n]=$0; g[$0]=g[$0] " " c} END {for (i=1;i<=n;i++) print "  CPUs" g[o[i]] ":" o[i]}'
    echo "idle states of CPU 96: $(for s in /sys/devices/system/cpu/cpu96/cpuidle/state*; do echo -n "$(cat $s/name 2>/dev/null)$([ "$(cat $s/disable 2>/dev/null)" = 1 ] && echo '(off)') "; done)"
    echo "local folder $D: $(ls "$D" 2>/dev/null | tr '\n' ' ')"
    ;;
  h4)
    L=$LH/h4
    [ "$busy" = 0 ] || { echo "NOT STARTED: a process of ours runs"; exit 9; }
    [ ! -e "$O/chain-h4.log" ] || { echo "NOT STARTED: a chain h4 has run here ($O/chain-h4.log)"; exit 9; }
    mkdir -p "$L" "$O" && cp "$S/kvhello.h4" "$L/kvhello" && cp "$S/run-ladder.sh" "$S/chain-h4.sh" "$S/h4_tools.py" "$L/" || { echo "NOT STARTED: the copy failed"; exit 9; }
    want=$(cut -c1-64 "$S/kvhello.h4.sha256"); got=$(sha256sum "$L/kvhello" | cut -c1-64)
    echo "binary of chain 4: sha256 ${got:0:16} (recorded ${want:0:16})"
    [ -n "$want" ] && [ "$got" = "$want" ] || { echo "NOT STARTED: the copy of the binary differs from the recorded sha256"; exit 9; }
    "$L/kvhello" -L 4 -t 1 -c 96 -m 4k -b 512 -n 64 -r 1 -x -d 211 -s 2304:2304:64 >"$L/selftest.txt" 2>"$L/selftest.err"; rc=$?
    echo "self-test of the binary (level 4, 1 thread on CPU 96, 4 KiB pages): exit $rc, R lines $(grep -c '^R ' "$L/selftest.txt")"
    [ "$rc" = 0 ] || { head -3 "$L/selftest.err"; echo "NOT STARTED: the self-test failed"; exit 9; }
    # BUDGET: no scan starts later than this number of seconds after the chain start (the list is ordered by importance)
    cp "$X/icap/list-3b35-h4x.txt" "$L/" || { echo "NOT STARTED: the copy of the extra list failed"; exit 9; }
    echo "extra list: $(grep -c '^h4-' "$L/list-3b35-h4x.txt") scans"
    # One detached sequence: the chain of the README (probe for the gap 50us, then the list of h4_tools.py), then the
    # extra list of the main session (chain name h4x: level 4 with 48, 12 and 1 threads, level 3, 4 KiB pages).
    nohup setsid bash -c "OUT='$O' FORCE_GAP=50us BUDGET=${H4_BUDGET:-450} bash '$L/chain-h4.sh' h4 3b35; OUT='$O' LISTFILE='$L/list-3b35-h4x.txt' BUDGET=300 bash '$L/chain-h4.sh' h4x 3b35" >"$L/chain-h4.out" 2>&1 </dev/null &
    echo "chain h4, then chain h4x, started detached: FORCE_GAP=50us, BUDGET=${H4_BUDGET:-450} s. Last end marker: $O/chain-h4x.done"
    started
    ;;
  k3)
    [ "$busy" = 0 ] || { echo "NOT STARTED: a process of ours runs"; exit 9; }
    [ ! -e "$O/kvmini-run1.txt" ] && [ ! -e "$O/chain-h3.done" ] || { echo "NOT STARTED: kvmini-run1 or chain h3 has run here"; exit 9; }
    mkdir -p "$LH" "$O"
    if [ "$(sha256sum "$LH/kvhello" 2>/dev/null | cut -c1-16)" != "$KV3_SHA" ]; then
      src=; for f in kvhello kvhello.chain3; do [ "$(sha256sum "$S/$f" 2>/dev/null | cut -c1-16)" = "$KV3_SHA" ] && { src=$S/$f; break; }; done
      [ -n "$src" ] && cp "$src" "$LH/kvhello" && chmod +x "$LH/kvhello" || { echo "NOT STARTED: no kvhello file with sha256 $KV3_SHA"; exit 9; }
    fi
    cp "$S/chain-list.sh" "$S/run-ladder.sh" "$S/list-3b35-h3.txt" "$LH/" || { echo "NOT STARTED: the copy failed"; exit 9; }
    echo "binary of chain 3: sha256 $(sha256sum "$LH/kvhello" | cut -c1-16) (expected $KV3_SHA); kvmini in the shared folder: $(sha256sum "$S/kvmini" | cut -c1-16)"
    echo "scans in the list: $(grep -c '^i-' "$LH/list-3b35-h3.txt")"
    # The main thread of kvmini waits in a spin loop. taskset keeps it (and the script) on our CPUs 72-74, which hold
    # no worker thread. The worker threads pin themselves to the CPUs of the list. kvhello sleeps while it waits,
    # so the scans start as the README shows.
    nohup setsid bash -c "taskset -c 72-74 bash '$S/kvmini-3b35-1.sh'; OUT='$O' bash '$LH/chain-list.sh' '$LH/list-3b35-h3.txt' h3" >"$LH/k3.out" 2>&1 </dev/null &
    echo "kvmini-3b35-1.sh, then the scans of list-3b35-h3.txt, started detached"
    started
    ;;
  m4)
    [ "$busy" = 0 ] || { echo "NOT STARTED: a process of ours runs"; exit 9; }
    [ ! -e "$O/kvmini4-run3.txt" ] || { echo "NOT STARTED: kvmini4-run3 has run here"; exit 9; }
    mkdir -p "$LH" "$O"
    echo "binaries in the shared folder: $(for n in 16 8 4 2 1; do echo -n "kvmini4.h$n $(sha256sum "$S/kvmini4.h$n" 2>/dev/null | cut -c1-16) "; done)"
    # The main thread of kvmini4 waits in a spin loop. taskset keeps it (and the script) on our CPUs 72-74, which
    # hold no worker thread. The worker threads pin themselves to the CPUs of the list.
    nohup setsid taskset -c 72-74 bash "$S/kvmini4-3b35-3.sh" >"$LH/m4.out" 2>&1 </dev/null &
    echo "kvmini4-3b35-3.sh started detached, pinned to our CPUs 72-74"
    started
    ;;
  r5)
    L=$LH/h4
    [ "$busy" = 0 ] || { echo "NOT STARTED: a process of ours runs"; exit 9; }
    [ ! -e "$O/chain-h4r.log" ] && [ ! -e "$O/r5.done" ] || { echo "NOT STARTED: block r5 has run here"; exit 9; }
    want=$(cut -c1-64 "$S/kvhello.h4.sha256"); got=$(sha256sum "$L/kvhello" 2>/dev/null | cut -c1-64)
    [ -n "$want" ] && [ "$got" = "$want" ] || { echo "NOT STARTED: $L/kvhello is not the binary of chain 4"; exit 9; }
    cp "$X/icap/list-3b35-h4r.txt" "$L/" || { echo "NOT STARTED: the copy of the list failed"; exit 9; }
    echo "binary of chain 4: sha256 ${got:0:16}; repeats in the list: $(grep -c '^h4-' "$L/list-3b35-h4r.txt")"
    nohup setsid bash -c "OUT='$O' LISTFILE='$L/list-3b35-h4r.txt' BUDGET=120 bash '$L/chain-h4.sh' h4r 3b35; taskset -c 72-74 bash '$X/icap/freq-look.sh' > '$O/freq-look.txt' 2>&1; cp '$L/freq-load.txt' '$O/freq-load.txt'; date -u +'%FT%TZ end of block r5' > '$O/r5.done'" >"$L/r5.out" 2>&1 </dev/null &
    echo "chain h4r (two repeats), then the frequency look, started detached. End marker: $O/r5.done"
    started
    ;;
  chk)
    taskset -c 72-74 python3 -B "$X/icap/our-cpus-check.py" "${CHK_SAMPLE:-5}"
    ;;
  m5)
    [ "$busy" = 0 ] || { echo "NOT STARTED: a process of ours runs"; exit 9; }
    [ ! -e "$O/kvmini4-run5.txt" ] || { echo "NOT STARTED: kvmini4-run5 has run here"; exit 9; }
    mkdir -p "$LH" "$O"
    echo "binaries in the shared folder: $(for f in kvmini4.pt kvmini4.h8 kvmini4.h4 membw.v3; do echo -n "$f $(sha256sum "$S/$f" 2>/dev/null | cut -c1-16) "; done)"
    # The main thread of kvmini4 waits in a spin loop. taskset keeps it (and the script with its helper commands) on
    # our side CPUs 72-74, which hold no lab thread and no stream thread. The lab threads and the stream threads pin
    # themselves to the CPUs of their lists. The main thread of membw sleeps while it waits.
    nohup setsid taskset -c 72-74 bash "$S/kvmini4-3b35-5.sh" >"$LH/m5.out" 2>&1 </dev/null &
    echo "kvmini4-3b35-5.sh started detached, pinned to our CPUs 72-74"
    started
    ;;
  m6)
    # The heavy-load test of the main session: ../hello/kvmini4-3b35-6.sh (lab copy kvmini4.load3: lab threads and
    # stream threads in one program, the stream threads can write). End marker: <results>/hello/kvmini4-run6.done
    [ "$busy" = 0 ] || { echo "NOT STARTED: a process of ours runs"; exit 9; }
    [ ! -e "$O/kvmini4-run6.txt" ] || { echo "NOT STARTED: kvmini4-run6 has run here"; exit 9; }
    mkdir -p "$LH" "$O"
    echo "binary in the shared folder: kvmini4.load3 $(sha256sum "$S/kvmini4.load3" 2>/dev/null | cut -c1-16)"
    # The main thread of kvmini4.load3 waits in a spin loop. taskset keeps it (and the script) on our side CPUs
    # 72-74. The lab threads and the stream threads pin themselves to the CPUs of their lists.
    nohup setsid taskset -c 72-74 bash "$S/kvmini4-3b35-6.sh" >"$LH/m6.out" 2>&1 </dev/null &
    echo "kvmini4-3b35-6.sh started detached, pinned to our CPUs 72-74"
    started
    ;;
  m7)
    # The second heavy-load test of the main session: ../hello/kvmini4-3b35-7.sh (kvmini4.load3 in the stream modes
    # copy and fill, with a scan). End marker: <results>/hello/kvmini4-run7.done
    [ "$busy" = 0 ] || { echo "NOT STARTED: a process of ours runs"; exit 9; }
    [ ! -e "$O/kvmini4-run7.txt" ] || { echo "NOT STARTED: kvmini4-run7 has run here"; exit 9; }
    mkdir -p "$LH" "$O"
    echo "binary in the shared folder: kvmini4.load3 $(sha256sum "$S/kvmini4.load3" 2>/dev/null | cut -c1-16)"
    nohup setsid taskset -c 72-74 bash "$S/kvmini4-3b35-7.sh" >"$LH/m7.out" 2>&1 </dev/null &
    echo "kvmini4-3b35-7.sh started detached, pinned to our CPUs 72-74"
    started
    ;;
  m8)
    # The control run of the copy-load effect: ../hello/kvmini4-3b35-8.sh (kvmini4.load3: pairs without stream
    # threads, the pair swapped, the prefetch request). End marker: <results>/hello/kvmini4-run8.done
    [ "$busy" = 0 ] || { echo "NOT STARTED: a process of ours runs"; exit 9; }
    [ ! -e "$O/kvmini4-run8.txt" ] || { echo "NOT STARTED: kvmini4-run8 has run here"; exit 9; }
    mkdir -p "$LH" "$O"
    echo "binary in the shared folder: kvmini4.load3 $(sha256sum "$S/kvmini4.load3" 2>/dev/null | cut -c1-16)"
    nohup setsid taskset -c 72-74 bash "$S/kvmini4-3b35-8.sh" >"$LH/m8.out" 2>&1 </dev/null &
    echo "kvmini4-3b35-8.sh started detached, pinned to our CPUs 72-74"
    started
    ;;
  m9)
    # The test of the cache-ways hypothesis: ../hello/kvmini4-3b35-9.sh (lab copy kvmini4.load4, extra arrays kept
    # in the first-level data cache). End marker: <results>/hello/kvmini4-run9.done
    [ "$busy" = 0 ] || { echo "NOT STARTED: a process of ours runs"; exit 9; }
    [ ! -e "$O/kvmini4-run9.txt" ] || { echo "NOT STARTED: kvmini4-run9 has run here"; exit 9; }
    mkdir -p "$LH" "$O"
    echo "binaries in the shared folder: kvmini4.load3 $(sha256sum "$S/kvmini4.load3" 2>/dev/null | cut -c1-16), kvmini4.load4 $(sha256sum "$S/kvmini4.load4" 2>/dev/null | cut -c1-16)"
    nohup setsid taskset -c 72-74 bash "$S/kvmini4-3b35-9.sh" >"$LH/m9.out" 2>&1 </dev/null &
    echo "kvmini4-3b35-9.sh started detached, pinned to our CPUs 72-74"
    started
    ;;
  m10)
    # The control of the copy load: ../hello/kvmini4-3b35-10.sh (lab copy kvmini4.load5 with the copy modes copy,
    # cploop, cpnt and movsb; instruction pointer samples with spsample). End marker: <results>/hello/kvmini4-run10.done
    [ "$busy" = 0 ] || { echo "NOT STARTED: a process of ours runs"; exit 9; }
    [ ! -e "$O/kvmini4-run10.txt" ] || { echo "NOT STARTED: kvmini4-run10 has run here"; exit 9; }
    mkdir -p "$LH" "$O"
    echo "binaries in the shared folder: kvmini4.load3 $(sha256sum "$S/kvmini4.load3" 2>/dev/null | cut -c1-16), kvmini4.load5 $(sha256sum "$S/kvmini4.load5" 2>/dev/null | cut -c1-16), spsample $(sha256sum "$S/spsample" 2>/dev/null | cut -c1-16)"
    nohup setsid taskset -c 72-74 bash "$S/kvmini4-3b35-10.sh" >"$LH/m10.out" 2>&1 </dev/null &
    echo "kvmini4-3b35-10.sh started detached, pinned to our CPUs 72-74"
    started
    ;;
  m11)
    # The place of the query row source (qsrc): ../hello/kvmini4-3b35-11.sh (lab copy kvmini4.load6, which prints
    # the addresses of each lab thread and can set the place of qsrc). End marker: <results>/hello/kvmini4-run11.done
    [ "$busy" = 0 ] || { echo "NOT STARTED: a process of ours runs"; exit 9; }
    [ ! -e "$O/kvmini4-run11.txt" ] || { echo "NOT STARTED: kvmini4-run11 has run here"; exit 9; }
    mkdir -p "$LH" "$O"
    echo "binaries in the shared folder: kvmini4.load5 $(sha256sum "$S/kvmini4.load5" 2>/dev/null | cut -c1-16), kvmini4.load6 $(sha256sum "$S/kvmini4.load6" 2>/dev/null | cut -c1-16)"
    nohup setsid taskset -c 72-74 bash "$S/kvmini4-3b35-11.sh" >"$LH/m11.out" 2>&1 </dev/null &
    echo "kvmini4-3b35-11.sh started detached, pinned to our CPUs 72-74"
    started
    ;;
  cap2)
    H=$D/hello-cap
    [ "$busy" = 0 ] || { echo "NOT STARTED: a process of ours runs"; exit 9; }
    [ "$(cat /proc/sys/kernel/perf_event_paranoid)" -le 1 ] || { echo "NOT STARTED: counter access is closed. Command for jhan: sudo sysctl -w kernel.perf_event_paranoid=1"; exit 4; }
    [ -x "$H/kvhello" ] && [ -x "$H/kvhello.h4" ] && [ -r "$H/chain-3b35-cap2.sh" ] || { echo "NOT STARTED: the staged folder $H is not complete (icap-stage.sh)"; exit 9; }
    [ ! -e "$R/hello-cap/facts-cap2.txt" ] || { echo "NOT STARTED: chain cap2 has run here"; exit 9; }
    nohup setsid bash "$H/chain-3b35-cap2.sh" >"$H/chain-cap2.log" 2>&1 </dev/null &
    echo "chain cap2 started detached"
    started
    ;;
  *) echo "unknown block $WHAT"; exit 9 ;;
esac

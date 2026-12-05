# amd-mech-20261130: the rules of andoria-b1a3 as shell functions. Every queue, chain and run script sources this file.
# Source of the rules: ~/.claude/CLAUDE.md, section "andoria-b1a3", and ~/workspace/notebook/handoffs/andoria-b1a3.md.
# Words: andoria-b1a3 = the AMD machine of the nightly tests. Lease = the file /run/lock/systems-test-ci.lease that
# the nightly test writes while it holds the machine. Nightly engines = the systemd units rinzler@0 to rinzler@3 of
# the nightly test (rinzler = the production server of tron, the inference program under test). Prep step = the root
# timer at 02:45 UTC that prepares the machine for the nightly test. It ends only programs named runtron or rinzler,
# and it fails when a process still holds a huge page file.
# Stop time = GUARD_STOP_EPOCH (seconds since 1970, UTC). Nothing of ours may run after it. The caller sets it to
# 02:10 UTC of the run window, 5 minutes before the limit of the machine rules (02:15 UTC).
# Stop flag = the file $GUARD_FLAG. A script writes it when a rule forbids the next run. Every loop reads it and ends.
# This file never writes or removes the lease, never starts or stops a nightly engine, and changes no setting.
# The caller sets: BINROOT (settings file), GUARD_NAME (name of the work, part of the results path), GUARD_FLAG.
# Test hooks (dry tests only): GUARD_NOW (a made-up clock, seconds), GUARD_LEASE_FILE (a made-up lease file),
# GUARD_ENGINES (a made-up answer of the engine check: "active" or "inactive").

GUARD_LEASE_FILE=${GUARD_LEASE_FILE:-/run/lock/systems-test-ci.lease}
# Seconds that must remain between the estimated end of a run and the stop time.
GUARD_MARGIN_S=${GUARD_MARGIN_S:-120}
# The longest accepted distance from now to a stop time. One run window (03:45 to 02:10 UTC) is under 23 hours.
GUARD_MAX_WINDOW_S=${GUARD_MAX_WINDOW_S:-82800}

guard_now() { echo "${GUARD_NOW:-$(date +%s)}"; }
guard_ts() { date -u +%FT%TZ; }

# 0 = the lease is busy: the file exists, its state is "busy" and its expiry time lies in the future.
# A file that exists and cannot be read or parsed also counts as busy. 1 = not busy.
# Plain bash, no other program: the watchdog calls it every 10 s during a measurement.
guard_lease_busy() {
  local raw state exp
  [ -e "$GUARD_LEASE_FILE" ] || return 1
  raw=$(<"$GUARD_LEASE_FILE") 2>/dev/null || return 0
  [[ $raw =~ \"state\"[[:space:]]*:[[:space:]]*\"([^\"]*)\" ]] || return 0
  state=${BASH_REMATCH[1],,}
  [[ $raw =~ \"expires_at_epoch\"[[:space:]]*:[[:space:]]*([0-9]+) ]] || return 0
  exp=${BASH_REMATCH[1]}
  # The file can hold a fraction of a second. The whole second is compared, with "<=" on the safe side.
  [ "$state" = busy ] && [ "$(guard_now)" -le "$exp" ]
}

# 0 = a nightly engine is up: a unit rinzler@0..3 is active or changes its state, or (without the argument "units")
# a process of another account runs a file named rinzler or runtron. 1 = none.
guard_nightly_engines_active() {
  if [ -n "${GUARD_ENGINES:-}" ]; then [ "$GUARD_ENGINES" = active ]; return; fi
  local s
  for s in $(systemctl is-active rinzler@0 rinzler@1 rinzler@2 rinzler@3 2>/dev/null); do
    case $s in active|activating|reloading|deactivating) return 0 ;; esac
  done
  [ "${1:-}" = units ] && return 1
  # A tron program renames its threads, so the search goes by the program path at the start of the command line.
  ps -eo user=,args= | awk -v me="$(id -un)" '$1 != me && $2 ~ /\/(rinzler|runtron)$/ {found = 1} END {exit found ? 0 : 1}'
}

# The stop time must be set, must lie in the future and must not be farther away than one run window.
guard_stop_time_valid() {
  local now left
  now=$(guard_now)
  case ${GUARD_STOP_EPOCH:-} in ''|*[!0-9]*) echo "GUARD_STOP_EPOCH is not set (seconds since 1970)"; return 1 ;; esac
  left=$((GUARD_STOP_EPOCH - now))
  [ "$left" -gt 0 ] || { echo "the stop time $(date -u -d "@$GUARD_STOP_EPOCH" +%FT%TZ) is not in the future"; return 1; }
  [ "$left" -le "$GUARD_MAX_WINDOW_S" ] || { echo "the stop time is $left s away, more than one run window"; return 1; }
  return 0
}

# guard_run_allowed <estimated length of the run in seconds>
# 0 = the run may start. Otherwise it prints the reason, writes the stop flag and returns:
# 10 = the lease is busy, 11 = a nightly engine is up, 12 = the run would not end before the stop time,
# 13 = the stop time is not valid, 14 = the stop flag is already set.
guard_run_allowed() {
  local est=${1:?estimated length of the run in seconds} now why="" rc=0
  now=$(guard_now)
  if [ -n "${GUARD_FLAG:-}" ] && [ -e "$GUARD_FLAG" ]; then echo "the stop flag is set: $(head -c 300 "$GUARD_FLAG")"; return 14; fi
  if ! why=$(guard_stop_time_valid); then rc=13
  elif guard_lease_busy; then why="the lease $GUARD_LEASE_FILE is busy: the nightly test holds the machine"; rc=10
  elif guard_nightly_engines_active; then why="a nightly engine (unit rinzler@N, or a rinzler or runtron process of another account) is up"; rc=11
  elif [ $((now + est + GUARD_MARGIN_S)) -gt "$GUARD_STOP_EPOCH" ]; then
    why="a run of est. $est s plus $GUARD_MARGIN_S s margin does not end before the stop time $(date -u -d "@$GUARD_STOP_EPOCH" +%FT%TZ)"; rc=12
  fi
  [ $rc -eq 0 ] && return 0
  echo "$why"
  [ -n "${GUARD_FLAG:-}" ] && echo "$(guard_ts) $why" >"$GUARD_FLAG"
  return $rc
}

# guard_sleep <seconds>: sleep in steps of 5 s. Return 1 at once when the stop flag appears or the stop time is reached.
guard_sleep() {
  local left=$1
  while [ "$left" -gt 0 ]; do
    [ -n "${GUARD_FLAG:-}" ] && [ -e "$GUARD_FLAG" ] && return 1
    [ "$(guard_now)" -ge "${GUARD_STOP_EPOCH:-0}" ] && return 1
    sleep $((left < 5 ? left : 5)); left=$((left - 5))
  done
  return 0
}

# The pid of the calling shell and of every parent of it, as " p1 p2 ... ".
guard_ancestors() {
  local p=$$ out=" $BASHPID "
  while [ -n "$p" ] && [ "$p" -gt 1 ]; do
    out="$out$p "
    p=$(sed -E 's/^.*\) [A-Za-z] ([0-9]+) .*/\1/' "/proc/$p/stat" 2>/dev/null)
  done
  echo "$out"
}

# guard_our_processes: the processes whose program file lies under $BINROOT, one per line (pid, program). These are
# the engines of ours: every arm is copied to $BINROOT before it runs. The search goes by the program file and not
# by the command line. A search by a path in the command line would also match a shell, an editor or a "tail" of
# another session that only names such a path. One call of ls, so the cost does not grow with the machine.
# The scripts, the load client and perf are found by the session of their queue (guard_session_processes).
guard_our_processes() {
  ls -l /proc/[0-9]*/exe 2>/dev/null | GUARD_SKIP=$(guard_ancestors) GUARD_P1="$BINROOT/" awk '
    { for (i = 1; i < NF; i++) if ($i == "->") { split($(i - 1), a, "/"); pid = a[3]; exe = $(i + 1)
        if (index(exe, ENVIRON["GUARD_P1"]) == 1 && !index(ENVIRON["GUARD_SKIP"], " " pid " ")) print pid, exe, ":: program under BINROOT" } }'
}

# Processes of this account that have a huge page file open or mapped, one per line. Such a process makes the prep
# step fail. The files of other accounts under /proc cannot be read, so only processes of this account are found.
guard_hugepage_holders() {
  local pid me
  me=$(id -u)
  { grep -l "/dev/hugepages/" /proc/[0-9]*/maps 2>/dev/null | cut -d/ -f3
    ls -l /proc/[0-9]*/fd 2>/dev/null | awk '/^\/proc\// {split($0, a, "/"); pid = a[3]} /\/dev\/hugepages\// {print pid}'
  } | sort -un | while read -r pid; do
    [ "$(stat -c %u "/proc/$pid" 2>/dev/null)" = "$me" ] && echo "$pid $(readlink "/proc/$pid/exe" 2>/dev/null)"
  done
}

# guard_session_processes <session id> <epoch>: the processes of this account in that session that started at or
# after the epoch, one per line (pid, program, command). A queue is started with setsid, so every process that it
# starts is in its session: the scripts, the engines, the load client, perf, and every "sleep". The start time
# keeps a later session with the same number apart. The calling shell and its parents are left out.
guard_session_processes() {
  local sid=$1 since=$2 skip pid exe args btime hz start
  skip=$(guard_ancestors)
  btime=$(awk '/^btime/ {print $2}' /proc/stat); hz=$(getconf CLK_TCK)
  for pid in $(pgrep -u "$(id -u)" -s "$sid" 2>/dev/null); do
    case $skip in *" $pid "*) continue ;; esac
    start=$(sed -E 's/^.*\) //' "/proc/$pid/stat" 2>/dev/null | awk -v b="$btime" -v h="$hz" '{printf "%d", b + $20 / h}')
    [ -n "$start" ] && [ "$start" -ge "$since" ] || continue
    exe=$(readlink "/proc/$pid/exe" 2>/dev/null) || continue
    args=$(tr '\0' ' ' <"/proc/$pid/cmdline" 2>/dev/null)
    echo "$pid $exe :: ${args:0:160}"
  done
}

# guard_sweep <log file> [<session id of the queue> <epoch of its start>]: end everything of ours and check it.
# "Ours" = the processes whose program file lies under $BINROOT (the engines), plus every process of the session of
# the queue when it is given (scripts, load client, perf, waits).
# Order: the engines (SIGTERM, after 30 s SIGKILL), then every other process of ours (SIGTERM, after 10 s SIGKILL),
# then the statistics mounts of the engines, then the pid files that engines of ours wrote to /var/log/positron (an
# engine that ended by SIGKILL leaves its file there, and a nightly engine of the account positron could not
# overwrite a file of this account). It removes no huge page file: the prep step does that.
# The last line is "SWEEP-CLEAN" when no process of ours, no mount of ours, no pid file of ours and no huge page
# file held by this account is left. Return code 0 only then.
guard_sweep() {
  local log=$1 sid=${2:-} since=${3:-0} p pid i left m held runfiles f
  ours() { { guard_our_processes; [ -n "$sid" ] && guard_session_processes "$sid" "$since"; } | sort -u -k1,1n; }
  {
    echo "$(guard_ts) sweep starts (session of the queue: ${sid:-not given})"
    for p in "$BINROOT"/l2-arm-*/tron-*/log/*.pid; do
      [ -e "$p" ] || continue
      pid=$(cat "$p" 2>/dev/null)
      if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null && [ "$(basename "$(readlink "/proc/$pid/exe" 2>/dev/null)")" = rinzler ]; then
        kill -TERM "$pid" 2>/dev/null; echo "sent SIGTERM to the engine pid $pid ($p)"
      fi
    done
    ours | awk '$2 ~ /\/rinzler$/ {print $1}' | while read -r pid; do kill -TERM "$pid" 2>/dev/null; done
    for i in $(seq 1 30); do
      left=$(ours | awk '$2 ~ /\/rinzler$/' | wc -l); [ "$left" -eq 0 ] && break; sleep 1
    done
    ours | awk '$2 ~ /\/rinzler$/ {print $1}' | while read -r pid; do kill -KILL "$pid" 2>/dev/null; echo "sent SIGKILL to the engine pid $pid"; done
    ours | while read -r pid rest; do kill -TERM "$pid" 2>/dev/null; echo "sent SIGTERM to pid $pid $rest"; done
    for i in $(seq 1 10); do [ -z "$(ours)" ] && break; sleep 1; done
    ours | while read -r pid rest; do kill -KILL "$pid" 2>/dev/null; echo "sent SIGKILL to pid $pid $rest"; done
    sleep 1
    rm -f "$BINROOT"/l2-arm-*/tron-*/log/*.pid 2>/dev/null
    # The list comes from /proc/mounts: the mount of an engine that was ended by SIGKILL no longer answers a test of
    # its folder.
    awk -v b="$BINROOT/" 'index($2, b) == 1 {print $2}' /proc/mounts | while read -r m; do
      fusermount3 -u "$m" 2>/dev/null || fusermount3 -uz "$m" 2>/dev/null; echo "released the statistics mount $m"
    done
    for f in /var/log/positron/rinzler-*.run; do
      [ -e "$f" ] && [ -O "$f" ] && rm -f "$f" && echo "removed the pid file $f (written by an engine of ours)"
    done
    left=$(ours)
    m=$(grep -c " $BINROOT/" /proc/mounts 2>/dev/null)
    held=$(guard_hugepage_holders)
    runfiles=$(for f in /var/log/positron/rinzler-*.run; do [ -e "$f" ] && [ -O "$f" ] && echo "$f"; done)
    if [ -z "$left" ] && [ "$m" -eq 0 ] && [ -z "$held" ] && [ -z "$runfiles" ]; then
      echo "$(guard_ts) SWEEP-CLEAN: no process of ours, no mount of ours, no pid file of ours, no huge page file held by this account"
    else
      echo "$(guard_ts) SWEEP-NOT-CLEAN: processes [$(tr '\n' ';' <<<"$left")] mounts under $BINROOT: $m; huge page holders [$(tr '\n' ';' <<<"$held")] pid files [$runfiles]"
    fi
  } >>"$log" 2>&1
  tail -1 "$log" | grep -q "SWEEP-CLEAN"
}

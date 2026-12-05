#!/usr/bin/env bash
# amd-mech-20261130: check that the nightly engines of andoria-b1a3 are idle, and stop them through platformd.
# Words: nightly engines = the systemd units rinzler@0 and rinzler@1 of the nightly test (rinzler = the production
# server of tron, the inference program under test). Between two nightly tests they stay up and hold all 8 FPGA
# cards. platformd = their control service, on port 8080. Lease = the file that the nightly test writes while it
# holds the machine.
# Rule of the machine (~/.claude/CLAUDE.md, section "andoria-b1a3"): stop the engines only when jhan allowed it for
# the task, only when they are idle, and only through platformd (POST /api/inference/down). Never start them again:
# the prep step at 02:45 UTC and the nightly test bring them back. jhan allowed the stop for the root-cause plan on
# 2026-12-01 (chat answer "Yes, for this task").
# The recipe is the one of delphi-3bda (exec/lib-guard.sh, rinzler_takeover_if_idle), with two changes for this
# machine: the engine log /opt/positron/alderaan.log replaces the system journal (no sudo here), and "idle" means
# that the log of the last 10 minutes holds nothing but idle statistics lines. The engines write no line per
# request. During a load they write lines such as "KV cache footprint" and statistics lines with open sessions.
#
# Usage on the machine:  bash engines-down-b1a3.sh check    (reads only, stops nothing)
#                        bash engines-down-b1a3.sh stop     (the same checks, then the stop, then a watch of 5 minutes)
# Last line and exit code:
#   ENGINES-DOWN  0  no nightly engine is up (after "stop": they were stopped and stayed down for 5 minutes)
#   ENGINES-IDLE  0  mode check: the engines are up and idle, a stop would be allowed
#   ENGINES-KEPT  3  the lease is busy            4  an engine is up for less than 10 minutes
#                 5  the engine log shows activity in the last 10 minutes, or it cannot be read
#                 7  a connection from another host is open        8  platformd did not answer or refused
#   ENGINES-BACK  6  a unit was active again after the stop: run nothing, report
set -u
MODE=${1:?check or stop}
HERE=$(dirname "$(readlink -f "$0")")
. "$HERE/settings-$(hostname).sh"
GUARD_NAME=amd-mech-20261130
. "$HERE/guard-b1a3.sh"
PD=${GUARD_PLATFORMD:-http://localhost:8080}
ENGINE_LOG=${GUARD_ENGINE_LOG:-/opt/positron/alderaan.log}
IDLE_S=600
say() { echo "$(guard_ts) $*"; }
case $MODE in check|stop) ;; *) echo "usage: $0 check|stop"; exit 2 ;; esac
[ "$(hostname)" = "$HOST" ] || { echo "the settings file is for $HOST"; exit 2; }
say "engines-down-b1a3.sh $MODE on $HOST"
if guard_lease_busy; then say "ENGINES-KEPT: the lease is busy, the nightly test holds the machine"; exit 3; fi
say "lease: not busy ($([ -e "$GUARD_LEASE_FILE" ] && echo "file exists" || echo "file absent"))"
say "units: $(for u in rinzler@0 rinzler@1 rinzler@2 rinzler@3; do printf '%s=%s ' "$u" "$(systemctl is-active "$u" 2>/dev/null)"; done)"
if ! guard_nightly_engines_active; then say "ENGINES-DOWN: no nightly engine is up"; exit 0; fi
for u in rinzler@0 rinzler@1 rinzler@2 rinzler@3; do
  [ "$(systemctl is-active "$u" 2>/dev/null)" = active ] || continue
  since=$(systemctl show -p ActiveEnterTimestamp --value "$u" 2>/dev/null)
  age=$(( $(date +%s) - $(date -d "$since" +%s 2>/dev/null || echo 0) ))
  say "$u is active since $since ($age s)"
  [ "$age" -ge "$IDLE_S" ] || { say "ENGINES-KEPT: $u is active for less than $IDLE_S s"; exit 4; }
  UP_TAGS="${UP_TAGS:-} rz${u#rinzler@}:$age"
done
# The engine log of the last 10 minutes. A line starts with "[HH:MM:SS.fraction|rz<engine>/<engines>|...". The log
# has the time of day only, so the age of a line is taken modulo one day. A line without a time belongs to the line
# before it.
# The last statistics line counts only for an engine whose unit is up (UP_TAGS, "rz<engine>:<age of the unit in s>"),
# and only when the line is younger than the unit. On 2026-12-04 the log still held lines of the engines rz2 and rz3
# of a 4-engine test that had ended two hours before. Their last lines showed open sessions, and both units were
# inactive. Without this rule such lines refuse the stop for as long as they stay in the last 4 MB of the log.
python3 - "$ENGINE_LOG" "$IDLE_S" "${UP_TAGS:-}" <<'PY'
import os, re, sys, time
path, window = sys.argv[1], int(sys.argv[2])
up = dict((t.split(":")[0], int(t.split(":")[1])) for t in sys.argv[3].split())
try:
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        f.seek(max(0, size - 4_000_000))
        lines = f.read().decode("utf-8", "replace").split("\n")[1:]
except OSError as e:
    print("engine log: cannot be read (%s)" % e); sys.exit(5)
now = time.gmtime()
now_s = now.tm_hour * 3600 + now.tm_min * 60 + now.tm_sec
stamp = re.compile(r"^\[(\d\d):(\d\d):(\d\d)\.\d+\|(rz\d+)/\d+\|")
IDLE_STATS = "Open=0, Closed=0, Busy=0"
age, in_window, other, busy_stats, last_stats = None, 0, [], [], {}
for line in lines:
    m = stamp.match(line)
    if m:
        t = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3))
        age = (now_s - t) % 86400
        if "SYSTEM_STATS" in line:
            last_stats[m.group(4)] = (age, line)
    if not line.strip() or age is None or age >= window:
        continue
    in_window += 1
    if "SYSTEM_STATS" in line:
        if IDLE_STATS not in line:
            busy_stats.append(line)
    elif "#EVT#" not in line:
        other.append(line)
mtime_age = time.time() - os.path.getmtime(path)
print("engine log: last write %.0f s ago; lines of the last %d s: %d; statistics lines with sessions: %d; other lines (load, start or stop of an engine): %d" % (
    mtime_age, window, in_window, len(busy_stats), len(other)))
for tag in sorted(last_stats):
    a, line = last_stats[tag]
    note = "" if tag in up else " (unit not up: not counted)"
    print("engine log: last statistics line of %s, %d s old%s: %s" % (tag, a, note, line[line.index("SYSTEM_STATS"):][:90]))
for line in (busy_stats + other)[:5]:
    print("engine log: not idle: " + line[:200])
def idle_line(tag):
    if tag not in last_stats:
        print("engine log: no statistics line of %s, whose unit is up" % tag); return False
    a, l = last_stats[tag]
    if a >= up[tag]:
        print("engine log: the last statistics line of %s (%d s old) is older than its unit (%d s)" % (tag, a, up[tag])); return False
    return "Open=0" in l and "Busy=0" in l
idle_last = bool(up) and all([idle_line(tag) for tag in sorted(up)])
if busy_stats or other:
    sys.exit(5)
if not idle_last:
    print("engine log: an engine that is up has no statistics line since its start, or its last one shows an open or busy session"); sys.exit(5)
sys.exit(0)
PY
lrc=$?
[ $lrc -eq 0 ] || { say "ENGINES-KEPT: the engine log shows activity in the last $IDLE_S s, or it cannot be read"; exit 5; }
# Connections from another host to the ports that reach the engines: 80 (web server), 3000 to 3020 (advertised
# ports), 13000 to 13020 (engine ports). A failure of the tool counts as a connection.
conns=$(ss -Htn state established 2>/dev/null | awk '
  { n = split($3, a, ":"); port = a[n] + 0
    if ((port == 80 || (port >= 3000 && port <= 3020) || (port >= 13000 && port <= 13020)) && $4 !~ /^(127\.0\.0\.1|\[::1\]|\[::ffff:127\.0\.0\.1\]):/) print $3 " <- " $4 }') || conns="ss failed"
say "connections from another host to the ports 80, 3000-3020, 13000-13020: $(grep -c . <<<"$conns")"
[ -z "$conns" ] || { echo "$conns" | head -5; say "ENGINES-KEPT: a connection from another host is open"; exit 7; }
status=$(curl -s -m 10 "$PD/api/inference/status" 2>/dev/null)
[ -n "$status" ] || { say "ENGINES-KEPT: platformd does not answer on $PD"; exit 8; }
say "platformd: $(python3 -c 'import json,sys
d = json.load(sys.stdin).get("results", {})
print("; ".join("engine %s %s port %s health %s" % (e.get("instance"), e.get("status"), e.get("api", {}).get("port"), e.get("health", {}).get("status")) for e in d.get("engines", [])) or "no engine listed")' <<<"$status" 2>&1 | head -c 400)"
if [ "$MODE" = check ]; then say "ENGINES-IDLE: every check passed. Mode check: nothing was stopped"; exit 0; fi

say "all checks passed: POST $PD/api/inference/down"
resp=$(curl -s -m 60 -X POST "$PD/api/inference/down" 2>&1 | head -c 400)
say "platformd answered: ${resp:-(nothing)}"
down=0
for i in $(seq 1 36); do guard_nightly_engines_active || { down=1; break; }; sleep 5; done
if [ $down -ne 1 ]; then
  say "units: $(for u in rinzler@0 rinzler@1; do printf '%s=%s ' "$u" "$(systemctl is-active "$u" 2>/dev/null)"; done)"
  say "ENGINES-KEPT: a nightly engine is still up 180 s after the request to platformd"; exit 8
fi
say "the nightly engines are down after $((i * 5)) s. Watching for 300 s that they stay down"
for i in $(seq 1 20); do
  sleep 15
  if guard_nightly_engines_active; then
    say "units: $(for u in rinzler@0 rinzler@1 rinzler@2 rinzler@3; do printf '%s=%s ' "$u" "$(systemctl is-active "$u" 2>/dev/null)"; done)"
    say "ENGINES-BACK: a nightly engine is up again after the stop. Run nothing"; exit 6
  fi
done
say "cards (0 = closed): $(for c in $CARDS; do printf '%s=%s ' "${c:5:2}" "$(cat "/sys/bus/pci/devices/$c/enable" 2>/dev/null)"; done)"
say "huge pages: $(grep -E 'HugePages_(Total|Free)' /proc/meminfo | tr -s ' \n' ' ')"
ls -l --time-style=long-iso /dev/hugepages 2>&1 | sed 's/^/   /'
say "pid files of engines in /var/log/positron: $(ls /var/log/positron/rinzler-*.run 2>/dev/null | tr '\n' ' ')"
say "ENGINES-DOWN: stopped through platformd, and down for 300 s"
exit 0

# icap-events.sh - bash functions that read events-gnr.txt (the event list of the Intel capture).
# Source this file. ICAP_EVENTS_FILE names the list (default: events-gnr.txt beside this file).
# Words: counter group = the events that perf counts in one window. Sample event = an event that perf samples
# with PEBS (precise event-based sampling of Intel CPUs).
ICAP_EVENTS_FILE=${ICAP_EVENTS_FILE:-$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/events-gnr.txt}

# icap_group g1  -> the perf text of the base events and of the events of group g1, joined by commas
icap_group() {
  awk -F'|' -v g="$1" '!/^#/ && ($1 == "base" || $1 == g) {printf "%s%s", sep, $3; sep = ","}' "$ICAP_EVENTS_FILE"
}

# icap_group_count g1  -> the number of events that icap_group g1 names
icap_group_count() {
  awk -F'|' -v g="$1" '!/^#/ && ($1 == "base" || $1 == g) {n++} END {print n + 0}' "$ICAP_EVENTS_FILE"
}

# icap_sample memld  -> the perf text of one sample event
icap_sample() {
  awk -F'|' -v n="$1" '!/^#/ && $1 == "smp" && $2 == n {print $3}' "$ICAP_EVENTS_FILE"
}

# icap_samples all_loads l1_miss stlb_hit_loads  -> the perf texts of several sample events, joined by commas
icap_samples() {
  local out="" n t
  for n in "$@"; do t=$(icap_sample "$n"); [ -n "$t" ] || { echo "icap_samples: no sample event $n" >&2; return 1; }; out="$out${out:+,}$t"; done
  printf '%s' "$out"
}

# icap_period all_loads  -> the count between two samples of a sample event (the term period= of its perf text)
icap_period() {
  icap_sample "$1" | sed -n 's/.*period=\([0-9][0-9]*\).*/\1/p'
}

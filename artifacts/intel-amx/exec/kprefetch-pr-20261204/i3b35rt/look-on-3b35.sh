#!/usr/bin/env bash
# kprefetch-pr-20261204: a read-only look at delphi-3b35 after a queue. It runs ON delphi-3b35 and changes nothing.
date -u +"%FT%TZ on $(hostname): look"
echo "processes of a queue, an engine or a runtron of our account: $(ps -u "$(id -u)" -o args= | grep -c -E "[q]ueue-extra.sh|[l]2-chain.sh|[b]in/rinzler|[g]en/runtron|[q]ueue-3b35-s7.sh")"
for c in 0000:90:00.0 0000:93:00.0 0000:b9:00.0 0000:bc:00.0; do echo "card $c enable=$(cat /sys/bus/pci/devices/$c/enable 2>/dev/null)"; done
echo "free huge pages of 1 GiB per NUMA node: $(cat /sys/devices/system/node/node*/hugepages/hugepages-1048576kB/free_hugepages | tr '\n' ' ')"
ls -la /dev/hugepages/ | tail -n +2 | cut -c1-120
mount | grep -c "swd-kprfix" | sed 's/^/mounts under our staged trees: /'
ls -d /var/tmp/jhan/swd-kprfix-* /var/tmp/jhan/kprefetch-pr-20261204/* 2>/dev/null | tr '\n' ' '; echo
uptime | sed 's/.*load average/load average/'

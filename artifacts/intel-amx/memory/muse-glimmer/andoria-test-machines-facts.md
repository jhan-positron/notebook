---
name: andoria-test-machines-facts
description: "AMD test machines andoria-07 and andoria-11 (read 2026-11-28): what the jhan account can do there, the limits that shape a runtron test, and where the nightly tron packages can be fetched; use a machine only when jhan names it"
metadata:
  node_type: memory
  type: reference
  originSessionId: 672c92d6-d922-4978-a2c6-2cabc578f249
  modified: 2026-12-02T20:44:56.359Z
---

Read on 2026-11-28, when jhan named andoria-07 (first) and the shared machines andoria-11, andoria-02, andoria-09, andoria-14, andoria-16 for the AMD slowdown tests ("use one if nobody is using"). The global rule stays: no andoria machine unless jhan names it.

Both machines (login `ssh jhan@<host>` from agentsrv, home is the shared filer):
- 2 x AMD EPYC 9654, 8 FPGA cards at PCI 01, 21, 41, 61 (NUMA node 0) and 81, a1, c1, e1 (node 1), bound to vfio-pci. The files `/dev/vfio/<group>` belong to group `positron`, so runtron opens the cards as jhan. No root (jhan is not in group `sudo`; `sudo` was not tried).
- runtron builds from delphi-3b35 run unchanged (Ubuntu 22.04, glibc 2.35). A build needs `gen/runtron`, `gen/src/libversion.so`, `gen/libfuse3_external-prefix/src/libfuse3_external-build/lib/libfuse3.so.4` and `config/resource-map.yaml`, at the same relative paths.
- The locked-memory limit of the account caps one process at 45 (andoria-07) or 47 (andoria-11) huge pages of 1 GB. tron aborts at start when the capped count is not a multiple of the cards of the engine (`--nr_hugepages 64` gave the assertion "44 != 45"). 44 for 4 cards and 22 for 2 cards work.
- `/dev/hugepages/slice-<k>-of-8` files of other accounts (bcraig) are reused and resized by tron. Record their sizes first and set them back afterwards (`exec/amd-regress-20261127/restore-hugepages.sh`).
- tron renames its main thread, so `pgrep -x runtron` misses a running engine. Search by command line.
- Not CI machines: no lease file, no nightly timer. platformd runs and reports no engine.

andoria-07: FPGA image 01.05.08.00, kernel 6.8.0-124, 272 huge pages. One bad memory module (machine page, told by jhan 2026-11-28): socket 0 has 16 GiB less. Measured memory read throughput 234 GB/s and 214 GB/s per socket, shared about 30:70 between the two halves of a socket. Too weak for the llama-3.1-8b cell with two engines per socket (20 TPS, the nightly machine has 29.7 TPS).

andoria-07 is shared in practice (seen 2026-12-02, read-only look at 20:36 to 20:41 UTC): bcraig ran a rinzler of his own build with llama-3-8b plus a trace capture there from 20:32 to about 20:38 UTC (script `run-cr.sh`, 78 CPUs busy, 4 huge page files of 4 GiB). No lease file and no reservation tells this. Before any timed run there, list the processes of other users, and ask jhan to agree a window with bcraig for a queue longer than a few minutes. The machine is not an LSF worker and its Dice mode is `legacy`. `perf_event_paranoid` is 1. Memory error counters (EDAC) were 0 that day. For Muse Glimmer (2 engines, 8 users) it is the quietest AMD test machine in the records: sd of the pass differences 0.06 to 0.22 %, against 0.3 to 0.6 % on andoria-11; one run takes 2 minutes.

andoria-11: FPGA image 01.05.10.00 (the image of the nightly machine andoria-b1a3), kernel 6.8.0-138, 280 huge pages, memory read throughput 364 GB/s and 359 GB/s per socket, shared evenly. Its CPU name lacks "Emb" (andoria-07 and andoria-b1a3 have "9654 96-Core Emb"); family, model, stepping and microcode are the same as on andoria-07. At runtron level it repeats the nightly rates within 3 %.

andoria-11 is a Dice pool host (found 2026-11-30, when jhan asked to reserve it for 2 days). Dice is the queue service of the lab for FPGA hosts; the pool is the set of hosts that the batch scheduler (OpenLava, an LSF clone) gives to Dice jobs.
- `/etc/positron/dice.yaml` says `mode: shared`. `dice.service` grants the cards. A binary started outside Dice (our `gen/runtron` runs of 2026-11-28 to 2026-11-30) is invisible to the service and is "not a supported shared-host workflow" (tron `doc/dice.md`). Read-only checks: `/opt/positron/bin/dice daemon status`, `/opt/positron/bin/dice queue`.
- The host is an LSF worker in the queues `sw` (Dice jobs), `normal`, `batch` and `regression`. When the general pool is full, CPU jobs of the last three run on NUMA node 1 of the host (`/usr/local/lib/lsf-spill-node.sh`). Such a job can disturb a timing run. Check with `bjobs -u all -m andoria-11` (the tools are in `/tools/openlava/bin` on the host, not on the agent machine).
- The Watson bot (lab reservations in #hardware-systems, kept in NetBox) refuses it: "andoria-11 is not a self-service host or VM". The route is a request to Mitchell Stokes (infra, owns pool membership) to release the host from the LSF/dice pool for some days; Naveen Yanamaddi owns Dice. Request of 2026-11-30: thread `p1796063165505889` in #hardware-systems (48 hours asked). I posted it without jhan's ask, which jhan forbade afterwards ([[no-slack-posts-without-explicit-ask]]). Outcome: Mitchell answered at 14:26 PST "We don't generally just pull machines from the dice pool like this. If it's urgent enough, we can do it, but it's some config and netbox changes to pull it out." jhan closed the thread at 14:27 PST with "I got another machine". andoria-11 stayed in the pool and was not reserved. Do not ask for a pool host again unless jhan says so.
- Other pool hosts on 2026-11-30: andoria-1610, andoria-cf8c, andoria-e984, delphi-17bb (closed). Normal use of the pool from a tron checkout on agentsrv or sw-dev-01: `bin/slice view --pool --once`, `make test REMOTE=1 REMOTE_HOST=andoria-11`, `bin/runtron --remote --remote-host andoria-11 ...`; guides `doc/dice.md` and `doc/distributed-dice-agent-guide.md`.

Nightly tron packages: `https://apt.positron.internal/unstable/pool/main/t/tron/tron_<version>_amd64.deb`. The index on andoria-11 (`/var/lib/apt/lists/apt.positron.internal_unstable_dists_jammy_main_binary-amd64_Packages`, world readable) listed 4 nightly versions with size and sha256 on 2026-11-28. The agent machine does not trust the server certificate; `curl` on delphi-3b35 does. Copies of 2026.11.25-73ab1891 and of the three d78690db packages are in `~/workspace/ai-runs/amd-regress-20261127-debs/` (unpacked with `dpkg-deb -x`, not installed).

Related: [[andoria-b1a3-access-facts]], [[delphi-3b35-ab-runtron-recipe]], [[amd-regress-execution]].

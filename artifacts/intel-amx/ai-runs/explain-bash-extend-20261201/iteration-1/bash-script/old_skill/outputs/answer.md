## Purpose (short version)

`b1a3-state.sh` logs in once to andoria-b1a3 (the AMD machine of the nightly tests) and prints a text report of its state, without changing anything there. Its exit code (the number a program returns when it ends) says whether the nightly test (the automatic test that uses this machine every night) holds the machine now.

## Main flow

```
agent machine                          andoria-b1a3
b1a3-state.sh  --- one SSH login --->  12 report sections, read only
print report   <---- report text ----
exit code 0, 3 or 1
```

1. **Where it runs.** The script runs on the agent machine (the Linux server where the agent sessions run), not on andoria-b1a3. It logs in as `jhan@andoria-b1a3`. Set the environment variable `HOST` to use another login.

2. **One remote login.** The script opens one SSH (remote login) connection and gives a fixed block of commands to a shell on the machine.
   - It never asks for a password. Without a working key the login fails.
   - It stops the attempt when the connection is not made within 15 s.
   - It ends the whole call after 90 s.
   - It keeps everything that the machine prints, error messages included.

3. **The remote block** prints 12 sections. Each section starts with a title line `=== <name>`.

   - **host and time**: the machine name, the time in UTC, the time since the last boot, and the load averages (the mean number of threads that run or wait to run, over the last 1, 5 and 15 minutes).
   - **lease**: a short Python program reads the lease (the file `/run/lock/systems-test-ci.lease`, which the nightly test writes while it holds the machine). It prints one line that starts with `LEASE`:
     - `LEASE absent`: the file cannot be opened. The message says that the nightly test does not hold the machine.
     - `LEASE BUSY`: the field `state` is `busy`, and the expiry time in the file lies in the future.
     - `LEASE not busy`: the file is readable, and one of these two conditions fails.
     - `LEASE BUSY (assumed)`: the file exists, and its content is not valid JSON (the text data format of the lease).

     The line also shows the state, the owner, the lease ID and the seconds until expiry. After it, the section lists the entries of the folder `/run/lock` that mention `lease` or `nightly`, with full time stamps.
   - **next 02:45 step**: asks systemd (the service manager of Linux) for all its timers. It keeps the title line and the line of `nightly-prepare` (the root timer that prepares the machine for the nightly test at 02:45 UTC). That line shows when the timer runs next.
   - **engines**: three readings.
     - For each of `rinzler@0` to `rinzler@3`: whether systemd reports the service as active. rinzler is the production server. The engines are `rinzler@0` and `rinzler@1`, which stay up between two nightly tests [Ref1]. The header comment names these two engines, and the loop asks about four instance numbers, 0 to 3.
     - The processes whose name contains `rinzler`, `runtron` (the command-line tool of tron, the inference program under test) or `platformd` (the control service of the engines) [Ref1]. Each line shows the process ID, the owner, the thread count, the CPU share and the run time. The highest CPU share comes first, and the list has at most 8 lines, the title line included.
     - The last 2 `SYSTEM_STATS` lines (statistics lines that the engines write) in the last 200,000 bytes of the engine log `/opt/positron/alderaan.log` [Ref1].

     `ps` (the process list tool) gives a CPU share as the mean over the whole life of a process or thread, not as the value of this moment [Ref2]. This holds for every CPU share in the report.
   - **busy threads per process**: counts, for each process, the threads above 50 % CPU. It prints the 6 processes with the most such threads: the count, the process ID, the owner and the command line.
   - **cores with a spinning thread**: "spinning thread" is the script's name for a thread above 50 % CPU. The section takes the CPU number on which each such thread ran last. Each core has two CPU numbers, n and n + 192 [Ref1]. So the CPU number modulo 192 (the remainder after division by 192) gives the core. For each of the 2 sockets (the 2 CPU chips of the machine, 96 cores each), the section prints how many cores carry a spinning thread, and it lists the cores that carry none.
   - **processes of other accounts above 5 % CPU**: the processes above 5 % CPU whose owner is not `jhan` and whose name does not contain `rinzler`, at most 8 lines.
   - **processes of jhan**: the processes of the account `jhan` with process ID, CPU share, run time and command line, at most 12 lines. The commands of this report itself are removed from the list.
   - **logged in**: the accounts that are logged in now, with login time and idle time, at most 8 lines. The closing line `(end of list)` follows. So an empty list still prints something.
   - **huge pages**: the total number and the free number of huge pages (memory pages of 1 GB on this machine; tron keeps its data in files under `/dev/hugepages`) [Ref1]. Then it lists up to 10 files of `/dev/hugepages` with owner, group, access rights, size in bytes and name.
   - **counter access**: a counter is a register of the CPU that counts one kind of event [Ref1]. The section prints the kernel setting `perf_event_paranoid`, which limits who may use counters. Then it asks `perf` (the tool that creates and reads counters) to count the instructions of a command that does nothing. It prints the first result line that holds either the count or the refusal `Access to performance ...`.
   - **kernel and tron package**: the kernel release, and the name and the version of the installed tron package.

4. **Print and exit.** The script prints the text that it kept. Then it chooses the exit code. The tests run in this order:

   | Exit code | Condition | Meaning |
   |---|---|---|
   | 1 | The login fails, or the 90 s limit ends the call. | No answer. The script also prints `NO ANSWER from <login>`. |
   | 3 | A report line starts with `LEASE BUSY`. | The nightly test holds the machine, or the lease file is not valid JSON. |
   | 1 | No report line starts with `LEASE`. | The lease section printed no result. |
   | 0 | Every other case. | The lease is absent or not busy. |

No command of the remote block writes a file, stops a service or starts a test.

## References

- [Ref1] `/home/jhan/workspace/notebook/handoffs/andoria-b1a3.md`, sections "Words used here" and "Facts for a run on this machine" (row CPU).
- [Ref2] Manual page of `ps` (procps-ng), field `%cpu`: "the CPU time used divided by the time the process has been running".

**Purpose**

`b1a3-state.sh` reads the current state of andoria-b1a3 (the AMD server that the nightly test runs on) through one remote login, and prints it as a text report. It changes nothing on that server, and its exit code (the number that a program returns to its caller) tells whether the nightly test holds the server now.

**Main flow**

```
local machine                        andoria-b1a3
b1a3-state.sh ---- one ssh call ---> 12 read-only checks
              <---- text report ----
print the report, exit with 0, 3 or 1
```

1. **Choose the server.** The script takes no arguments. It logs in as `jhan@andoria-b1a3`, unless the environment variable `HOST` names another login.

2. **Make one remote call.** The script opens one ssh (remote login) connection and sends a block of commands to a bash shell on the server.
   - The connection never asks for a password. It fails instead.
   - It stops trying to connect after 15 s.
   - The whole call is ended after 90 s.
   - The script keeps all the text that comes back, error messages included.

3. **Run 12 checks on the server.** Each check prints a `===` heading and then its result. Every list is cut to a fixed number of lines, between 6 and 12, and long lines are shortened.
   - **host and time**: the server name, the time in UTC, and the `uptime` line. That line gives the load averages of the last 1, 5 and 15 minutes (the mean number of processes that run or wait).
   - **lease**: a short Python program reads the lease. The lease is the file `/run/lock/systems-test-ci.lease`, which the nightly test writes while it holds the server. The program prints one line that starts with `LEASE`:
     - `LEASE absent`: the file cannot be opened, whether it is missing or not readable.
     - `LEASE BUSY`: the file says state `busy`, and its expiry time has not passed yet. The line also gives the owner, the lease id and the seconds left.
     - `LEASE not busy`: the state is not `busy`, or the expiry time has passed.
     - `LEASE BUSY (assumed)`: the file exists but cannot be read as JSON (a structured text format).

     The check then lists the folder `/run/lock/` with full time stamps, and keeps the entries whose names contain `lease` or `nightly`.
   - **next 02:45 step**: the next run time of `nightly-prepare`. This is a scheduled job of the root account that prepares the server for the nightly test at 02:45 UTC. The check takes the line from the timer list of systemd (the service manager of Linux).
   - **engines**: three reads.
     - Whether each of the four services `rinzler@0` to `rinzler@3` is active. rinzler is the production server of tron (the inference program under test). The engines are `rinzler@0` and `rinzler@1`, the two instances that stay up between two nightly tests.
     - The processes whose names contain `rinzler`, `runtron` (the command-line tool of tron) or `platformd` (the control service of the engines). Each line gives the process id, owner, thread count, CPU share and running time. The highest CPU share comes first.
     - The last 2 `SYSTEM_STATS` lines (statistics lines of the engines) in the last 200,000 bytes of the engine log `/opt/positron/alderaan.log`.
   - **busy threads**: the number of threads above 50 % CPU, counted per process. The check prints the 6 processes with the most such threads, each with its count, process id, owner and command line.
   - **cores with a spinning thread**: for each of the 2 CPU sockets (physical processors), the number of its 96 cores that carry a thread above 50 % CPU, and the list of the cores that carry none. The check counts CPU number N and CPU number N + 192 as one core (the two hardware threads of that core).
   - **processes of other accounts**: the processes above 5 % CPU that do not belong to the account jhan and are not rinzler.
   - **processes of jhan**: the processes of the account jhan, without the processes of this check itself. A run of ours that has not ended shows here.
   - **logged in**: the logged-in users with their idle time.
   - **huge pages**: the total number and the free number of huge pages (memory pages of 1 GB, in which tron keeps its data). Then the files under `/dev/hugepages` with owner, group, permissions, size and name.
   - **counter access**: the kernel setting `kernel.perf_event_paranoid`, which decides which accounts may read CPU event counters (CPU registers that count events such as executed instructions). Then a trial: `perf` (the Linux tool that reads these counters) counts the instructions of a command that does nothing. The check prints either the count or the refusal message.
   - **kernel and tron package**: the kernel version, and the name and version of the installed tron package.

   One fact for reading the CPU numbers above: `ps` (the tool that lists processes) computes CPU share as CPU time divided by running time. So each value is an average over the life of the process or thread. It is not the load at this moment.

4. **Handle a failed call.** If the remote call fails or reaches the 90 s limit, the script prints the text it got and the line `NO ANSWER from <host>`. It then exits with code 1.

5. **Print the report and set the exit code.** The script writes no file itself. Its header shows the usual call, which sends the report to a file under `results/amd-mech-20261130/`.

   | Exit code | Condition | Meaning |
   |---|---|---|
   | 3 | a report line starts with `LEASE BUSY` | the nightly test holds the server (the assumed case included) |
   | 1 | no report line starts with `LEASE` | the lease check gave no result |
   | 0 | any other `LEASE` line | the lease is absent, expired, or not in state `busy` |

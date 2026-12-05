# What `b1a3-state.sh` does

## Purpose (short version)

The script logs in to andoria-b1a3 (the AMD machine of the nightly tests) over ssh, runs a set of read-only checks there, and prints the result as one text report. Its exit code tells whether the nightly test holds the machine now (has reserved it for its run).

The header comment gives the intended use. Run it from the agent machine before every run window, and redirect the output to a dated file in the results folder [Ref1].

## Words used here

- **lease**: the file `/run/lock/systems-test-ci.lease`. The nightly test writes it while it holds the machine.
- **engines**: `rinzler@0` and `rinzler@1`, two instances of rinzler (the production server). They stay up between two nightly tests.
- **02:45 step**: the root timer `nightly-prepare`. It prepares the machine for the nightly test at 02:45 UTC.
- **tron, runtron, platformd**: tron is the inference program under test. runtron is its command-line tool. platformd is the service through which the engines are stopped.
- **huge pages**: large memory pages that the kernel reserves ahead of time. The engines hold them between two nightly tests.
- **systemd**: the Linux service manager. It starts services and timers.
- **hardware thread**: one of the 2 logical CPUs that one core offers to the kernel.

## Main flow

```
agent machine                          andoria-b1a3
-------------                          ------------
b1a3-state.sh --- ssh, 90 s limit ---> bash runs the check block
              <--- report text -------- (read-only commands)
print the report
read the LEASE line ---> exit code 0, 3 or 1
```

**1. Settings.** `set -u` makes the script stop if it uses a variable that was never set. The target is `jhan@andoria-b1a3`, unless the environment variable `HOST` names another target.

**2. One ssh call.** The script opens one ssh connection to the target. It sends the text between `<<'EOF'` and `EOF` to a `bash` on that machine, and that `bash` runs it.

- ssh never asks for a password. It fails when a password is needed.
- ssh waits at most 15 s for the connection.
- The whole call is ended after 90 s.
- The script keeps everything that the remote side prints in one variable, error messages included.

**3. The check block.** It prints these sections in this order:

| Heading in the report | What the section shows |
|---|---|
| host and time | The host name, the time in UTC, and the `uptime` line: time since boot, number of logins, and the load averages (mean number of runnable tasks) of the last 1, 5 and 15 minutes. |
| lease | One line that starts with `LEASE`, from a short Python program (the three cases are below the table). Then the files in `/run/lock` whose names contain `lease` or `nightly`, with full time stamps. |
| next 02:45 step | The row of the `nightly-prepare` timer from the systemd timer list, under the header row. It shows when the timer runs next. |
| engines | The state that systemd reports for each of `rinzler@0` to `rinzler@3`, for example `active` or `inactive`. The header comment names 2 engines, and the loop asks about 4 names. Then up to 7 processes named rinzler, runtron or platformd, highest CPU use first: process id, account, thread count, CPU use in percent, run time. Then the last 2 `SYSTEM_STATS` lines (statistics lines that the engines write) from the last 200,000 bytes of the engine log `/opt/positron/alderaan.log`, cut to 175 characters. This part stays empty when the log has no such line there. |
| busy threads (above 50 % CPU) per process | The script counts the threads above 50 % CPU for each process. It prints the 6 processes with the most such threads: count, process id, account, command line. |
| cores with a spinning thread | A "spinning thread" is a thread above 50 % CPU. For each of the 2 CPU sockets (physical CPUs), the line gives how many of its 96 cores carry such a thread. It also lists the cores that carry none. The script turns a CPU number into a core number with "CPU number modulo 192". So the 2 hardware threads of one core count as one core [Ref2]. |
| processes of other accounts above 5 % CPU (not the engines) | Up to 7 processes that use more than 5 % CPU, are not named rinzler, and do not belong to the account jhan. |
| processes of jhan | Up to 11 processes of the account jhan, with the full command line. The processes of this check are filtered out. |
| logged in | Up to 8 login sessions, with their idle time. |
| huge pages | The total count and the free count of huge pages. Then up to 10 files in `/dev/hugepages`: owner and group, access rights, size, name. |
| counter access | The kernel setting `kernel.perf_event_paranoid`. It limits the access of normal accounts to the CPU performance counters. Then one test: `perf stat` counts the instructions of `true` (a command that does nothing). The report keeps the first line that shows a count or the refusal text "Access to performance". |
| kernel and tron package | The kernel version, then the name and the version of the installed tron package. |

The `LEASE` line has three cases:

- **The file cannot be opened.** The line is `LEASE absent: the nightly test does not hold the machine`.
- **The file holds JSON** (a common text format for structured data). The program reads the fields `state`, `owner`, `lease_id` and `expires_at_epoch`. It prints `LEASE BUSY` only when the state is `busy` and the expiry time lies in the future. In every other case it prints `LEASE not busy (expired or not in state busy)`. Both lines carry the fields and the seconds until expiry.
- **The file exists and is not JSON.** The line is `LEASE BUSY (assumed)`, followed by the first 200 characters of the file. So a file that the program cannot parse counts as busy.

**4. Back on the agent machine.** The script handles the answer in this order:

- The ssh call failed or reached the 90 s limit. The script prints what arrived, then `NO ANSWER from <target>`, and ends with exit code 1.
- In every other case it prints the whole report.
- Then it sets the exit code from the `LEASE` line:

| Exit code | Meaning |
|---|---|
| 0 | A `LEASE` line is present and it does not say busy. The lease is absent, expired, or not in state `busy`. |
| 3 | A line starts with `LEASE BUSY`. The nightly test holds the machine. |
| 1 | No answer from the machine, or the report has no `LEASE` line (for example, the Python program failed). |

## Details that change how to read the result

- **The script only reads.** Every remote command reads state. The counter test starts `true`, and `true` does nothing.
- **Exit code 0 covers the lease only.** It does not say that the engines are idle or that the load is low. Read the report for those facts.
- **CPU use in percent is an average over the whole life of a thread.** `ps` divides the CPU time used by the time since the thread or the process started [Ref3]. So "above 50 %" means busy for more than half of its life. It does not mean busy at this moment.
- **"Absent" includes "cannot open".** The Python program prints `LEASE absent` for every failure to open the file. That includes a file that exists and that the account may not read. The `/run/lock` file list directly below that line shows whether a lease file exists.

## References

- [Ref1] `/home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/b1a3-state.sh`, 55 lines. The header comment is lines 2 to 9.
- [Ref2] `/home/jhan/workspace/notebook/handoffs/andoria-b1a3.md`, line 260 (machine table, CPU row): 2 AMD EPYC 9654 CPUs with 96 cores and 192 hardware threads each. The first CPU has the CPU numbers 0 to 95 and 192 to 287. The second has 96 to 191 and 288 to 383.
- [Ref3] The `ps` manual page of procps-ng, entry `%cpu`: CPU time used divided by the time the process has been running. I cite it from memory. The manual pages are not installed on the agent machine, so I did not re-read it for this answer.

## Purpose (short version)

`b1a3-state.sh` prints a read-only report on the state of andoria-b1a3 (the AMD machine of the nightly tests): who holds the machine, what runs on it, and how busy it is. Its exit code tells whether the nightly test (the automatic system test that uses this machine every night) holds the machine at that moment.

## Main flow

```
agent machine                          andoria-b1a3
b1a3-state.sh  -- ssh, 90 s limit -->  12 read-only checks
               <-- text of the checks --
print the text, set the exit code from the LEASE line
```

1. **Choose the login.** The script logs in as `jhan@andoria-b1a3`, unless the caller sets the environment variable `HOST`. It takes no arguments.

2. **Send the checks to the remote machine.** The script opens one ssh connection (a remote login over the network) and sends the block between `<<'EOF'` and `EOF` to a bash shell there. So that block runs on andoria-b1a3, not on the local machine. ssh never asks for a password, and the script ends the remote part after 90 s. All remote output, error messages included, goes into one variable.

3. **Run the 12 checks.** Each check prints a `=== title` line and then its result. Every command only reads: none writes a file, changes a setting or stops a process. A check that fails does not stop the next ones.

   - **host and time**: the machine name, the time in UTC, and the `uptime` line with the load averages (the mean number of processes that run or wait, over the last 1, 5 and 15 minutes).
   - **lease**: the lease is the file `/run/lock/systems-test-ci.lease`, which the nightly test writes while it holds the machine. A short Python program reads it and prints one of four lines:
     - `LEASE absent`: the file cannot be opened. A file that exists but is unreadable gives the same line.
     - `LEASE BUSY`: the field `state` is `busy`, and the time in the field `expires_at_epoch` has not passed.
     - `LEASE not busy`: one of those two conditions fails.
     - `LEASE BUSY (assumed)`: the file exists and is not JSON (the text format of named fields that the lease uses).

     Then the check lists the files in `/run/lock` whose names contain `lease` or `nightly`, with their time stamps.
   - **next 02:45 step**: the next and the last run time of the timer `nightly-prepare`, taken from the timer list of systemd (the service manager of Linux). This root timer prepares the machine for the nightly test at 02:45 UTC.
   - **engines**: the engines are `rinzler@0` and `rinzler@1`, two instances of rinzler (the production server) that stay up between two nightly tests. The check prints three things:
     - Whether systemd reports each of `rinzler@0` to `rinzler@3` as active. The loop asks for four numbers, although the comment in the file names two engines.
     - Up to 7 processes named `rinzler`, `runtron` (the command-line tool of tron, the inference program under test) or `platformd` (the control service of the engines [Ref1]). Each line shows owner, thread count, CPU share and running time, with the highest CPU share first.
     - The last 2 statistics lines (`SYSTEM_STATS`) of the engine log `/opt/positron/alderaan.log` [Ref1].
   - **busy threads (above 50 % CPU) per process**: the 6 processes with the most threads above 50 % of one CPU, each with its thread count, process ID, owner and command line.
   - **cores with a spinning thread**: for each of the 2 sockets (CPU packages), how many of its 96 cores have a thread above 50 % CPU, and the numbers of the cores that have none. The two hardware threads of core k have the CPU numbers k and k + 192 on this machine [Ref1]. So the check takes the CPU number modulo 192. "Spinning" here means above 50 % CPU, so the check cannot tell a wait loop from real work.
   - **processes of other accounts above 5 % CPU (not the engines)**: up to 7 processes that use more than 5 % CPU, do not belong to jhan, and are not named `rinzler`.
   - **processes of jhan**: up to 11 processes of jhan with CPU share, running time and command line. The check removes its own lines by the words `sshd`, `bash -s`, `ps -u`, `grep`, `cut -c` and `head -`. Any other process of jhan with one of these words in its command line is hidden too.
   - **logged in**: up to 8 login sessions with their idle time.
   - **huge pages**: the total and the free number of huge pages (memory pages of 1 GB on this machine [Ref1]). Then up to 10 files in `/dev/hugepages`, where tron keeps its data [Ref1], with owner, access rights and size.
   - **counter access**: the kernel setting `kernel.perf_event_paranoid`, which limits the use of counters (CPU registers that count events) by a normal account. Then a test: `perf` (the Linux tool that reads counters) counts the instructions of `true`, a program that does nothing. The check keeps the line with the count or with the refusal.
   - **kernel and tron package**: the kernel release, and the version of the installed `tron` package.

   One caution for the three checks with a CPU limit: `ps` (the tool that lists processes) computes the CPU share as CPU time divided by the time since the thread or process started [Ref2]. So the limits of 50 % and 5 % test an average over that whole time, not the last seconds.

4. **Print the report and set the exit code.** This step runs on the local machine again. The script prints the collected text to the standard output. It writes no file itself, so the caller redirects the output to a results file. The exit code follows this table:

| Exit code | Meaning | When |
|---|---|---|
| 0 | The nightly test does not hold the machine | A line starts with `LEASE absent` or `LEASE not busy` |
| 3 | The nightly test holds the machine | A line starts with `LEASE BUSY`, the assumed case included |
| 1 | No answer | ssh failed or the 90 s passed (the script then adds the line `NO ANSWER from <login>`), or the report holds no `LEASE` line |

## References

- [Ref1] `~/workspace/notebook/handoffs/andoria-b1a3.md`, sections "Words used here", "The engines" and "Facts for a run on this machine".
- [Ref2] Manual page `ps(1)` of procps-ng, field `%cpu` (alias `pcpu`): the CPU time used divided by the time the process has been running.

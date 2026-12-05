**Purpose (short version)**

`gc_after_publication.py` frees disk space on a CI (continuous integration) build machine at the end of a build job, when less than 200 GiB is free. It first waits until the build outputs have been copied to the shared cache, and then asks Nix (the package manager that CI uses for the build) to delete the stored outputs that nothing uses any more.

**Words used here**

- **Nix store**: the folder `/nix/store`, where Nix keeps every build output.
- **GC (garbage collection)**: Nix deletes the store entries that nothing refers to any more.
- **Publisher queue**: the folder `/var/lib/tron-nix-cache-publisher/queue`. The script treats each entry in it as an output that still waits for its copy to the shared cache.
- **`::warning::`**: a line prefix. GitHub Actions (the CI system here) shows such a line as a warning on the job page.

**Main flow**

```
queue folder empty? --no--> re-check every 5 s --time limit--> stop
        | yes
free space < 200 GiB? --no--> stop (enough space)
        | yes
nix-store --gc until 300 GiB is free, or the time limit passes
```

1. **Read the arguments.** `--timeout N` sets one time limit in whole seconds for the whole run, waiting and cleanup together. The default is 300 seconds (5 minutes). A value of 0 or less ends the script with a usage error. `--no-wait` tells the script not to wait for the queue.
2. **Wait for the publisher queue.** The script checks whether the queue folder has any entry. An empty folder lets it continue. Otherwise it sleeps 5 seconds and checks again, until the time limit passes. It prints a `::warning::` line and stops without cleanup in three cases:
   - the folder cannot be read,
   - the folder is still not empty at the time limit,
   - `--no-wait` is set and the first check finds an entry.
3. **Measure free space.** The script reads the free space of the disk that holds the Nix store. With 200 GiB or more free, it prints the byte count and stops. A failed measurement gives a warning, and the script stops too.
4. **Run the GC.** The script computes how many bytes are missing to reach 300 GiB free. Example: with 150 GiB free, it asks for 150 GiB. If no time is left at this point, it prints a warning and stops. Otherwise it runs `nix-store --gc --max-freed <bytes>`. This command deletes unused store entries and stops once that many bytes are freed. The command gets only the time that is left of the limit. Python stops the command when that time is used up.
5. **Report.** The script prints a warning when the command could not start, was stopped at the time limit, or ended with a non-zero status.

**Details that change behavior**

- The script ignores the result of its cleanup function. So every outcome of steps 2 to 5 ends with exit status 0. A skipped or failed cleanup shows only as a line in the log.
- The running build job still holds references to its own outputs, as a comment in the code states. So the GC does not delete them.
- The 100 GiB gap between the start level (200 GiB) and the goal (300 GiB) makes repeated cleanups less frequent [Ref1].
- The CI workflow calls the script in two ways [Ref2]. After a build that was not cancelled, it uses the defaults. After a cancelled build, it uses `--no-wait --timeout 30` (a limit of 30 seconds), so the cancelled build gives its machine back quickly [Ref1].

**References**

- [Ref1] `/home/jhan/workspace/tron/README.ci.md`, lines 117 to 131
- [Ref2] `/home/jhan/workspace/tron/.github/workflows/gcp-nix.yml`, lines 517 to 527

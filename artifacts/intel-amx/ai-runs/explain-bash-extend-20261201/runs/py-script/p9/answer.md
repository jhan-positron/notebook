## Purpose

`gc_after_publication.py` frees disk space on a CI runner (a machine that runs the automatic build and test jobs). It waits until no build output still waits for upload to the shared cache, and then it deletes unused packages and build outputs, but only when less than 200 GiB is free.

## Main flow

The run starts at the block at the bottom of the file (`if __name__ == "__main__":`). Python runs this block only when the file is started as a program, not when another file loads it [Ref1].

**Options**

- `--timeout N`: the total time budget, in seconds, for the wait and the cleanup together. The default is 300 s (5 minutes). A value of 0 or less ends the script with an error message.
- `--no-wait`: do not wait for pending uploads. Skip the cleanup at once when an upload is pending.

The CI workflow runs the script with no options at the end of a normal build job (the job named "Build Tron"). It runs the script with `--no-wait --timeout 30` after a cancelled job [Ref2].

**Steps**

The block calls the function `collect_when_drained`, which does all the work:

1. **Set one deadline.** The deadline is the start time plus the time budget. The wait and the cleanup must both finish before it.
2. **Wait for an empty publisher queue.** The queue is the folder `/var/lib/tron-nix-cache-publisher/queue`. The script reads any entry in it as an upload that is still pending. It looks again every 5 s until the folder is empty. It stops with a warning when the folder cannot be read, when `--no-wait` is set, or when the deadline passes.
3. **Measure the free space** of the disk that holds `/nix/store`. Nix (the package manager of this build) keeps every package and build output in that folder. The script stops here when 200 GiB or more is free (`MIN_FREE_BYTES`; 1 GiB is 1024³ bytes). It also stops, with a warning, when it cannot measure.
4. **Compute how much to delete**: 300 GiB (`TARGET_FREE_BYTES`) minus the free space. For example, with 180 GiB free it asks for 120 GiB. The 100 GiB gap between the trigger and the target reduces repeated cleanups [Ref3]. The script stops with a warning when the deadline has already passed.
5. **Run the cleanup** with the command `nix-store --gc --max-freed <bytes>`. The command deletes the entries of `/nix/store` that nothing uses any more (GC, garbage collection). It stops once it has deleted at least that number of bytes. This is the only step that deletes data. The running job has marked its own inputs and outputs as in use. Nix keeps such entries. The script ends the command when the deadline passes.
6. **Report the result.** The script prints a warning when the cleanup ran out of time, could not start, or ended with an error status.

**Good to know**

- Every warning line starts with `::warning::`. GitHub Actions (the service that runs the CI jobs) shows such a line as a warning on the job page.
- The script exits with status 0 (success) in every case above, also after a skip or a failed cleanup. `collect_when_drained` returns "true" only after a completed cleanup, but the bottom block ignores that value. Only a bad option gives a non-zero exit status (2).

## References

- [Ref1] `/home/jhan/workspace/tron/bin/ci/nix-cache/gc_after_publication.py`: lines 77-97 (bottom block), lines 15-74 (`collect_when_drained`).
- [Ref2] `/home/jhan/workspace/tron/.github/workflows/gcp-nix.yml`, lines 517-527: the two cleanup steps of the "Build Tron" job.
- [Ref3] `/home/jhan/workspace/tron/README.ci.md`, lines 117-131: the same cleanup described in prose.

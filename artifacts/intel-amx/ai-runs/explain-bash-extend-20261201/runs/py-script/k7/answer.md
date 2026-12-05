## Purpose

This Python script frees disk space on a build machine of the CI (the automatic build and test system) at the end of a build job. It waits for the upload of the build outputs to finish, and then it asks Nix (the package manager that the build uses) to delete unused packages when the disk is low on space.

## Main flow

1. **Read the arguments.** Both are optional.
   - `--timeout N` gives one time limit, in whole seconds, for the wait and the cleanup together. The default is 300 seconds (5 minutes). A value of 0 or less ends the script with an error message.
   - `--no-wait` tells the script not to wait for a pending upload. The CI job that calls the script passes `--no-wait --timeout 30` after a cancelled build, and no arguments otherwise [Ref1].

2. **Set one deadline.** The deadline is the start time plus the time limit. Steps 3 and 5 check this same deadline.

3. **Wait until the upload queue is empty.** The script lists the folder `/var/lib/tron-nix-cache-publisher/queue`. This folder is the queue of the publisher (the program on the build machine that uploads build outputs to the shared Nix cache). Every entry in the folder counts as a pending upload. The wait keeps pending uploads safe from the cleanup [Ref2].
   - No entry: go to step 4.
   - The folder cannot be read: print a warning and end without a cleanup.
   - Entries exist and `--no-wait` is set: print a warning and end.
   - Entries exist and the deadline has passed: print a warning and end.
   - Otherwise: sleep 5 seconds, or the time left when that is shorter, and list the folder again.

4. **Measure the free disk space.** The script reads the free bytes of the disk that holds `/nix/store` (the Nix store, the folder where Nix keeps every package and build output).
   - 200 GiB or more is free (1 GiB is 1,073,741,824 bytes): print the number and end. No cleanup is needed.
   - The measurement fails: print a warning and end.

5. **Run the cleanup.** The script computes the bytes that are missing to reach 300 GiB free. It then runs `nix-store --gc --max-freed <bytes>`. In plain words: delete the store entries that nothing refers to any more, and stop when at least that many bytes are freed.
   - The deadline has already passed: print a warning and do not run the command.
   - The command still runs at the deadline: Python stops it by force and prints a warning.
   - The command cannot start, or it returns an error status: print a warning.

Two facts outside this flow change the behavior:

- **The script never reports a failure.** Every case in steps 3 to 5 ends with exit status 0 (the value that means success to the caller). A problem shows only as a line that starts with `::warning::`. GitHub Actions (the CI service that runs the job) shows such a line as a warning on the page of the run.
- **The cleanup keeps the outputs of the current build.** A comment in the code says that the build job still holds its roots during the cleanup [Ref3]. Roots are the references that tell Nix which store entries to keep.

## References

- [Ref1] `/home/jhan/workspace/tron/.github/workflows/gcp-nix.yml`, lines 517 to 527.
- [Ref2] `/home/jhan/workspace/tron/bin/ci/nix-cache/test_gc_after_publication.py`, line 2.
- [Ref3] `/home/jhan/workspace/tron/bin/ci/nix-cache/gc_after_publication.py`, line 58.

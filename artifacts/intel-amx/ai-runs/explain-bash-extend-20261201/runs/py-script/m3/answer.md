**Purpose (short version)**

This Python file frees disk space on a CI build machine (CI: the automated build and test system of tron). It deletes unused build outputs from `/nix/store` only when two conditions hold: no build output is still waiting to be copied to the shared cache, and the disk has less than 200 GiB free. Every failure ends as a warning, and the program still exits with success.

**Words used here**

- **Nix store**: the folder `/nix/store`. Nix (the build tool of this CI) keeps every build output there.
- **GC (garbage collection)**: the Nix command that deletes store entries that nothing refers to any more.
- **Publisher queue**: the folder `/var/lib/tron-nix-cache-publisher/queue`. The publisher is a separate program. It copies build outputs to a shared cache, and later test jobs fetch them from there [Ref3][Ref4]. This file treats any entry in the folder as a copy that is not finished.
- **GiB**: 1024³ bytes (about 1.07 billion bytes).

**Main flow**

The run starts at the block at the bottom of the file (`if __name__ == "__main__":`), not at line 1. The lines above that block only define two size limits and one function.

1. **Read the options.** The caller can pass two options.
   - `--timeout N`: the time budget in seconds for the wait and the cleanup together. The default is 300 seconds (5 minutes). A value of 0 or less stops the program with a usage error.
   - `--no-wait`: do not wait for the queue.
   - The CI workflow uses both forms [Ref2]. At the normal end of the build job it passes no options. After a cancelled job it passes `--no-wait --timeout 30`.
2. **Set one deadline.** The block calls `collect_when_drained`, the only function of the file ("drained" means that the queue is empty). The function sets a deadline: the current time plus the time budget. Steps 3 to 5 share this deadline.
3. **Wait until the publisher queue is empty.** The function checks whether the queue folder contains at least one entry.
   - The folder cannot be read (for example, it does not exist): skip the cleanup.
   - No entry: continue with step 4.
   - An entry, and `--no-wait` was passed: skip the cleanup immediately.
   - An entry, and the deadline has passed: skip the cleanup.
   - Otherwise: sleep 5 seconds (or the time left, when that is shorter), then check again.
4. **Measure the free space** of the disk that holds `/nix/store`. With 200 GiB or more free, the function prints the number and stops. It deletes nothing. A failed measurement also skips the cleanup.
5. **Run the cleanup.** The function computes the number of bytes that are missing to reach 300 GiB free. Then it runs `nix-store --gc --max-freed <bytes>`. In plain words: delete store entries that nothing refers to, and stop when that many bytes are freed. The command may use only the time left before the deadline. When that time ends, Python stops the command by force.

Two points to know:

- **Step 5 deletes files.** It removes only entries that nothing refers to. A comment in the file says that the running build keeps its references ("job roots") during the cleanup [Ref1]. So the outputs of the running build stay.
- **Failures do not change the exit status.** This covers every "skip" case above, a cleanup command that fails, and a cleanup command that runs out of time. In each case the function prints a line that starts with `::warning::`. GitHub Actions (the service that runs the CI) shows such a line as a warning on the page of the run. The function then returns `False`, and the block at the bottom ignores that value. The program therefore exits with status 0 (success). Only a wrong option gives status 2 (usage error).

The target of 300 GiB is 100 GiB above the trigger of 200 GiB. The CI readme says that this gap reduces repeated cleanups [Ref3].

**References**

- [Ref1] `/home/jhan/workspace/tron/bin/ci/nix-cache/gc_after_publication.py`: size limits on lines 11-12, function on lines 15-74, comment about job roots on line 58, entry block on lines 77-97.
- [Ref2] `/home/jhan/workspace/tron/.github/workflows/gcp-nix.yml`, lines 517-527: the two steps that call this file.
- [Ref3] `/home/jhan/workspace/tron/README.ci.md`, lines 113-131: the publication queue and the cleanup rules.
- [Ref4] `/home/jhan/workspace/tron/bin/ci/nix-cache/publish_lab.py`, lines 32-40: the step that hands build outputs to the publisher.

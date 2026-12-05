---
name: exec-folder-no-git-copy-before-patch
description: "The folder ~/workspace/intel-AMX is not a git repository (only muse-glimmer inside it is), so scripts, records and page generators under exec/ have no history - copy a file before a patch and patch with exact-once replacements"
metadata:
  node_type: memory
  type: project
  originSessionId: 62013e3d-656a-4524-adf5-03b755751b4e
  modified: 2026-12-05T01:09:52.224Z
---

`/home/jhan/workspace/intel-AMX` is not a git repository. Only `muse-glimmer` inside it is one. So the run scripts,
the records and the page generators under `exec/` (for example `exec/intel-amd-followup-20261203/report/*.py`,
14,000 lines) have no history and no undo.

**How to apply:**

- Copy a file to the session scratchpad before a patch, with a name that says the state ("part10-before-g2.py").
- Patch with a script of exact-once replacements: it stops when an old text matches 0 or 2 times, and it compiles
  the file after the change. A copy of such a script: `patch_rev3.py` in the scratchpad of session 62013e3d (the
  scratchpad can be cleared, so write a new one from this description when it is gone).
- Chain commands that depend on each other with `&&`. On 2026-12-04 a generator run started after a patch that had
  failed, and the page was built from the old code.
- Before a sentence uses a number name of the generator (`{name}`), check that the name exists. One patch of
  2026-12-04 went in with names that did not exist.
- A record file such as `intel-queue.md` gets a copy too before a section is inserted.
- The Edit tool refuses a file outside the working directory that was not read first. A python replacement with an
  exact-once check works there.
- A command of the form `rm -rf $A/$B` (two variables in the path) is denied by a built-in safety check. Do not work
  around it: use a fresh folder name ([[no-junk-tokens-in-commands]]).

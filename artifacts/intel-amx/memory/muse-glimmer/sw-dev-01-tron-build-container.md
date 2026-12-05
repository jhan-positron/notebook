---
name: sw-dev-01-tron-build-container
description: "How to build tron on sw-dev-01 so that the binary equals a delphi-3b35 build and runs on the Ubuntu 22.04 test machines: the container claude-dev, the tool chain installed there on 2026-11-28, the recipe script, build times, traps"
metadata:
  node_type: memory
  type: reference
  originSessionId: 0eefed59-0114-49d5-ae2e-ca99f9aea3b3
  modified: 2026-11-28T19:31:03.930Z
---

Set up on 2026-11-28 for the fix of the AMD decode slowdown ([[amd-regress-execution]]). jhan's build machine rule is in `~/.codex/AGENTS.md` ("dev build machine": sw-dev-01, with a container to install tools in). `~/.claude/CLAUDE.md` has no such rule.

Facts:
- `ssh jhan@sw-dev-01` (Tailscale name). The host runs Ubuntu 24.04 with glibc 2.39. The test machines (delphi-3b35, andoria-07, andoria-11) run Ubuntu 22.04 with glibc 2.35. Do not build on the host for them.
- The container is `claude-dev` (podman, host name `claude-sw-dev-01`, Ubuntu 22.04, root inside, `/home/jhan` is the shared home). Enter with `ssh jhan@sw-dev-01 'podman exec claude-dev bash -c "..."'`, detached with `podman exec -d`.
- The account has 8 CPUs on sw-dev-01 (cgroup). The local disk has about 32 GB free for all users, so build trees go to the shared folder (`~/workspace/ai-runs/amd-fix-20261128-build/swd-<tag>`, 13 GB each).
- I installed in the container the packages that delphi-3b35 uses for the build outside Nix, at the same versions: clang-19 and lld-19 `1:19.1.7~++20250114103320+cd708029e0b2` from apt.llvm.org (jammy), libstdc++-12-dev, libclang-rt-19-dev, ccache, meson, libgmp-dev, libffi-dev and the tron libraries. Script: `intel-AMX/exec/amd-fix-20261128/swdev-setup.sh`. Package list: `exec/results/amd-fix-20261128/build/swdev-setup.txt`. Side effect: libc6 of the container went from 2.35-0ubuntu3.14 to 3.18.
- Recipe: `intel-AMX/exec/amd-fix-20261128/build-swdev.sh` (`TAG=<letter> REF=<commit or branch>`). It needs `uv` 0.9.5 and the Muse Glimmer seed trace, both copied to `~/workspace/ai-runs/amd-fix-20261128-build/{tools,seed-traces}`. A cold build of runtron and rinzler with two models took 339 s with `-j8`.
- Result of the check: the build of commit d78690dbf6 there has both attention kernels equal to the delphi-3b35 build instruction by instruction, the same TLS size and the same `.text` size. Only `.rodata` is larger (longer source paths), so code addresses shift.

Traps:
- The clang driver needs `libclang-rt-19-dev` installed (the builtins library in its own folder). An unpacked copy with `COMPILER_RT_BUILTINS_ROOT` passes the configure step and fails at link.
- The Haskell ingest build needs `libgmp-dev` and `libffi-dev`.
- A failed configure leaves a cached library path in `gen/CMakeCache.txt`. Remove `gen/CMakeCache.txt` and `gen/CMakeFiles` before the next try.
- A staged rinzler of such a build needs the version name pattern `???build.*` in `l2-start.sh` (links for its library paths).

Related: [[delphi-3b35-ab-runtron-recipe]], [[andoria-test-machines-facts]].

## Additions of 2026-12-04/05

- **One tree, many builds: the runtron is overwritten.** A build of a patched text in the tree of the base build replaces `gen/runtron` of the base build. Copy the runtron of each build to a keep folder right after its build (`~/workspace/ai-runs/kprefetch-pr-20261204-stage/runtron/<tag>`). A rebuild of the base text from the compiler cache took 20 s and was equal byte for byte.
- **The driver can fail to take its patch out.** `git apply --reverse` once failed with "unable to open or read h/tron/models/self_attention.hpp" (lag of the network file system). Check `git status` of the tree after every driver run, and reverse the patch by hand when it is still applied.
- **Proof that a text change left the code unchanged:** compare the sizes and sha256 of the sections `.text`, `.rodata` and `.data` of the two rinzler builds (`results/kprefetch-pr-20261204/build/sections-k-n.txt`). Equal sections mean that the measured build stands for the new text. The whole-file sha256 differs because of debug information.
- Unit test driver for one patch: `exec/kprefetch-pr-20261204/unit-tests-tag.sh` (applies the patch, builds, runs `t_llama_unit` with and without `TRON_AMX_DISABLE=1`, `t_amx_dispatch_dtype`, `t_amx_numerics`, takes the patch out).

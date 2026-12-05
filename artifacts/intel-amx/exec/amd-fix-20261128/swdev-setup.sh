#!/usr/bin/env bash
# amd-fix-20261128, step S0 item 6 of muse-glimmer/status/fix-amd-regression.md: the tool chain of the build
# machine. It runs INSIDE the container claude-dev on sw-dev-01 (host name claude-sw-dev-01, Ubuntu 22.04), as root
# of the container:   ssh jhan@sw-dev-01 'podman exec claude-dev bash <this file>'
# Words: tron = the inference program under test. Tool chain = the compiler, the linker and the libraries that a
# build uses. The earlier builds X, A, B, Y of this work were made on delphi-3b35 outside Nix (tron's deprecated
# but supported path), with clang 19.1.7 from apt.llvm.org and the C++ library of GCC 12.
# What it does: it adds the package source apt.llvm.org (jammy, version 19) and installs the packages that
# delphi-3b35 has for a tron build, at the same versions (read from delphi-3b35 on 2026-11-28). Nothing else of the
# container is upgraded. The list of what was installed goes to the results folder.
# The Haskell tools (GHC 9.12.2, Cabal 3.16.0.0) come from ~/.ghcup of the shared home folder, and the Rust tools
# from ~/.cargo and ~/.rustup there. The build script uses a copy of uv 0.9.5 (see build-swdev.sh).
set -eu
[ "$(hostname)" = claude-sw-dev-01 ] || { echo "this script runs inside the container claude-dev on sw-dev-01 (here: $(hostname))"; exit 1; }
RES=/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/build
mkdir -p "$RES"
export DEBIAN_FRONTEND=noninteractive
LLVM="1:19.1.7~++20250114103320+cd708029e0b2-1~exp1~20250114103432.75"
# The list of before is written once, so a second run of this script keeps the state of before the first run.
[ -e "$RES/swdev-packages-before.txt" ] || dpkg-query -W -f='${Package} ${Version}\n' | sort >"$RES/swdev-packages-before.txt"
install -d /etc/apt/keyrings
[ -s /etc/apt/keyrings/apt.llvm.org.asc ] || curl -fsSL https://apt.llvm.org/llvm-snapshot.gpg.key -o /etc/apt/keyrings/apt.llvm.org.asc
echo "deb [signed-by=/etc/apt/keyrings/apt.llvm.org.asc] http://apt.llvm.org/jammy/ llvm-toolchain-jammy-19 main" >/etc/apt/sources.list.d/llvm-toolchain-jammy-19.list
apt-get update -qq
# Left out, although delphi-3b35 has them: libomp-19-dev, libclang-19-dev, llvm-19-dev, cargo, rustc and graphviz
# (a build of runtron and rinzler does not use them; the Rust tools come from the tree). Add one only if a build
# asks for it.
# Second run of 2026-11-28 19:20 UTC: the first build showed three more needs. (1) The clang driver links the
# builtins library of its runtime from its own folder, so libclang-rt-19-dev is installed after all. It brings the
# 32-bit C library packages, and apt upgrades libc6, libc6-dev and libc-dev-bin of the container from
# 2.35-0ubuntu3.14 to the current 2.35 package for that. (2) The Haskell tools link libgmp and libffi.
# (3) libncurses-dev, as on delphi-3b35.
apt-get install -y --no-install-recommends \
  clang-19="$LLVM" lld-19="$LLVM" llvm-19="$LLVM" \
  libstdc++-12-dev=12.3.0-1ubuntu1~22.04.3 libgcc-12-dev=12.3.0-1ubuntu1~22.04.3 \
  ccache=4.5.1-1 meson=0.61.2-1 \
  libtbb-dev=2021.5.0-7ubuntu2 libck-dev=0.7.1-6ubuntu2 libpci-dev=1:3.7.0-6 libunwind-dev=1.3.2-2build2.1 \
  libhwloc-dev=2.7.0-2ubuntu1 libssl-dev=3.0.2-0ubuntu1.30 libjsoncpp-dev=1.9.5-3 uuid-dev=2.37.2-4ubuntu3.6 \
  libjemalloc-dev=5.2.1-4ubuntu1 libcurlpp-dev=0.8.1-5 libcurl4-openssl-dev=7.81.0-1ubuntu1.30 \
  libbrotli-dev=1.0.9-2ubuntu0.1 liblzma-dev=5.2.5-2ubuntu1.2 libnuma-dev=2.0.14-3ubuntu2 libudev-dev=249.11-0ubuntu3.23 \
  libclang-rt-19-dev="$LLVM" libgmp-dev libffi-dev libncurses-dev
dpkg-query -W -f='${Package} ${Version}\n' | sort >"$RES/swdev-packages-after.txt"
{ echo "### swdev-setup.sh on $(hostname) $(date -u +%FT%TZ)"
  echo "packages added or changed:"; comm -13 "$RES/swdev-packages-before.txt" "$RES/swdev-packages-after.txt" | sed 's/^/  /'
  echo "compiler: $(clang++-19 --version | head -1)"; echo "linker: $(ld.lld-19 --version | head -1)"
  echo "C++ library that clang selects: $(clang++-19 -v -x c++ -E /dev/null 2>&1 | grep -E 'Selected GCC installation' )"
  echo "disk after the install: $(df -h / | tail -1)"; } | tee "$RES/swdev-setup.txt"

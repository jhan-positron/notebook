#!/usr/bin/env bash
# amd-mech-20261130: build attn-kloop (the stand-alone test program of step 3) with the compiler and the flags of
# the tron build. Run it on the agent machine. It compiles in the container claude-dev on the build machine
# sw-dev-01 (Ubuntu 22.04, clang 19.1.7, the tool chain of the tron builds of this work).
# Words: tron = the inference program under test. Flags = the options of clang++ that the tron build uses for the
# model code (read from gen/compile_commands.json of the build tree of tron main d78690dbf6), without the options
# that only matter inside the tron source tree (-fPIC, the macro prefix maps, the section options).
# The C++ library is linked into the file, so the binary runs on the test machines without a matching library.
# Output: ~/workspace/ai-runs/amd-mech-20261130-build/kloop/attn-kloop and its sha256 in build.txt beside it.
set -eu
HERE=$(dirname "$(readlink -f "$0")")
OUT=/home/jhan/workspace/ai-runs/amd-mech-20261130-build/kloop
FLAGS="-O2 -g -DNDEBUG -fno-omit-frame-pointer -msse4.2 -mavx -mbmi2 -mfma -mavx2 -mclflushopt -ftree-vectorize -funroll-loops -O3 -mavx512f -mavx512dq -mavx512bw -mavx512vl -mavx512vbmi2 -mavx512vpopcntdq -mavx512vp2intersect -mavx512bf16 -std=gnu++2b"
mkdir -p "$OUT"
ssh -o BatchMode=yes -o ConnectTimeout=15 jhan@sw-dev-01 "podman exec claude-dev bash -c 'set -e; clang++-19 $FLAGS -Wall -Wextra -pthread -static-libstdc++ -static-libgcc $HERE/attn-kloop.cpp -o $OUT/attn-kloop.new && mv $OUT/attn-kloop.new $OUT/attn-kloop && clang++-19 --version | head -1'"
{ echo "built $(date -u +%FT%TZ) on sw-dev-01 (container claude-dev)"; echo "flags: $FLAGS -pthread -static-libstdc++ -static-libgcc"; echo "source sha256 $(sha256sum "$HERE/attn-kloop.cpp" | cut -c1-64)"; echo "binary sha256 $(sha256sum "$OUT/attn-kloop" | cut -c1-64)"; } | tee "$OUT/build.txt"
# The queue script of the test machine (b1a3/queue-kloop.sh) checks the binary against this value before every queue.
sha256sum "$OUT/attn-kloop" | cut -c1-64 >"$HERE/../b1a3/kloop.sha256"

#!/usr/bin/env bash
# asm-check-20261203, question 1, step 3: compile demo.cpp (function form) and demo-oneline.cpp (one-line form)
# with clang++-19 at -O0 and at -O2, and list symbols, calls and compare instructions.
# It runs inside the container claude-dev on the build machine sw-dev-01:
#   ssh jhan@sw-dev-01 'podman exec claude-dev bash <this file>'
set -u
D=$(dirname "$(readlink -f "$0")")
echo "# $(date -u +%FT%TZ) on $(hostname); $(clang++-19 --version | head -1)"
for src in demo demo-oneline; do
  for opt in O0 O2; do
    o=$D/$src.$opt.o
    echo; echo "===== $src.cpp at -$opt"
    echo "command: nice -n10 clang++-19 -std=c++20 -$opt -c $D/$src.cpp -o $o"
    nice -n10 clang++-19 -std=c++20 -$opt -c "$D/$src.cpp" -o "$o" || { echo "COMPILE FAILED"; continue; }
    echo "--- symbols (nm -C): T = function in this object, W = weak function (a copy the linker may merge), U = used, defined elsewhere"
    nm -C "$o"
    echo "--- disassembly with relocations (objdump -d -r -C --no-show-raw-insn)"
    objdump -d -r -C --no-show-raw-insn "$o" | sed -n '/^Disassembly/,$p'
  done
done

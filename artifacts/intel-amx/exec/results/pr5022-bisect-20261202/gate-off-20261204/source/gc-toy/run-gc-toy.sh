#!/bin/bash
# gate-off-20261204/source/gc-toy: does a linker with --gc-sections drop an explicit instantiation that nothing calls,
# and its thread-local buffer?
# LIMIT: this machine has g++ 11 and the linkers GNU ld and gold. The tron builds use clang++-19 and lld-19.
# So this toy shows the mechanism with other tools. It does not show what lld-19 does.
# The sources are copies of asm-check-20261203/q3-second-p/toy (toy.hpp, toy_kernel.cpp, toy_main.cpp), unchanged.
# Case: two instances (4 and 16 heads), only the 4-head one is called (as build g, and as the 16-head kernels of build o).
# Usage: run-gc-toy.sh <folder of the toy>
T=$1
echo "# gc toy run $(date -u +%Y-%m-%dT%H:%M:%SZ) on $(hostname); compiler: $(g++ --version | head -1)"
echo "# linkers: $(ld.bfd --version | head -1); $(ld.gold --version | head -1)"
one() {  # name, extra compile flags, extra link flags, words
  name=$1; cflags=$2; lflags=$3; what=$4
  echo; echo "=== $name: $what"
  echo "    compile flags: [-std=c++20 -O2 $cflags]   link flags: [$lflags]"
  g++ -std=c++20 -O2 $cflags -DINST4 -DINST16 -c $T/toy_kernel.cpp -o $T/k-$name.o || { echo "    COMPILE FAILED"; return; }
  g++ -std=c++20 -O2 $cflags -DCALL4 -c $T/toy_main.cpp -o $T/m-$name.o || { echo "    COMPILE FAILED"; return; }
  echo "    TLS sections of the kernel object file: $(readelf -SW $T/k-$name.o | grep -c -E '\.tbss|\.tdata') ($(readelf -SW $T/k-$name.o | grep -o -E '\.tbss[^ ]*|\.tdata[^ ]*' | tr '\n' ' '))"
  if g++ $lflags $T/k-$name.o $T/m-$name.o -o $T/toy-$name 2> $T/link-$name.err; then
    echo "    TLS block (readelf -lW, memory size): $(readelf -lW $T/toy-$name | awk '$1=="TLS" {print $6}')"
    echo "    TLS symbols: $(readelf -sW $T/toy-$name | awk '$4=="TLS" {print $8 " (" $3 " bytes)"}' | sort -u | tr '\n' ' ')"
    echo "    kernel functions: $(nm -S $T/toy-$name | grep kernel | grep -v '1P$' | awk '{print $4}' | tr '\n' ' ')"
  else
    echo "    LINK FAILED: $(head -3 $T/link-$name.err | cut -c1-200)"
  fi
}
one bfd-nogc      "-ffunction-sections -fdata-sections"                 "-fuse-ld=bfd"                     "GNU ld, no section removal (as the link line of the tron build tree)"
one bfd-gc        "-ffunction-sections -fdata-sections"                 "-fuse-ld=bfd -Wl,--gc-sections"   "GNU ld with --gc-sections"
one gold-gc       "-ffunction-sections -fdata-sections"                 "-fuse-ld=gold -Wl,--gc-sections"  "gold with --gc-sections"
one bfd-gc-weak   "-ffunction-sections -fdata-sections -fno-gnu-unique" "-fuse-ld=bfd -Wl,--gc-sections"   "GNU ld with --gc-sections, buffer symbol weak as clang emits it"
one gold-gc-weak  "-ffunction-sections -fdata-sections -fno-gnu-unique" "-fuse-ld=gold -Wl,--gc-sections"  "gold with --gc-sections, buffer symbol weak as clang emits it"

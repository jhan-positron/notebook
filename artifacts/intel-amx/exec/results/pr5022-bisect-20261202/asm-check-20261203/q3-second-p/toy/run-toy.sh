#!/bin/bash
# Toy test of the C++ rule behind "second P" (g++ of this machine, not the tron tool chain).
# Each variant: compile the two files, link, then read the thread-local block (PT_TLS) and the TLS symbols.
# Usage: run-toy.sh <folder of the toy>
T=$1
echo "# toy run $(date -u +%Y-%m-%dT%H:%M:%SZ) on $(hostname); compiler: $(g++ --version | head -1); linker: $(ld --version | head -1)"
variant() {   # name, flags of the kernel file, flags of the caller file, words
  name=$1; kflags=$2; mflags=$3; what=$4
  echo
  echo "=== variant $name: $what"
  echo "    kernel file flags: [$kflags]   caller file flags: [$mflags]"
  g++ -std=c++20 -O2 $kflags -c $T/toy_kernel.cpp -o $T/k-$name.o || { echo "    COMPILE of the kernel file FAILED"; return; }
  g++ -std=c++20 -O2 $mflags -c $T/toy_main.cpp -o $T/m-$name.o || { echo "    COMPILE of the caller file FAILED"; return; }
  echo "    symbols of the kernel object file (nm -S, kernel functions and TLS symbols):"
  nm -S $T/k-$name.o | grep -E " [TtWwBbDdVvuU] " | grep -E "kernel|one_buffer|1P$" | sed 's/^/      /'
  if g++ $T/k-$name.o $T/m-$name.o -o $T/toy-$name 2> $T/link-$name.err; then
    echo "    link: ok"
    echo "    readelf -lW, TLS line: $(readelf -lW $T/toy-$name | grep -E '^ +TLS' | sed 's/  */ /g')"
    echo "    TLS symbols of the program (readelf -sW, type TLS):"
    readelf -sW $T/toy-$name | awk '$4=="TLS" {print "      offset 0x" $2 ", size " $3 " bytes, binding " $5 ", " $8}' | sort -u
    echo "    kernel functions of the program (nm -S):"
    nm -S $T/toy-$name | grep kernel | grep -v "1P$" | sed 's/^/      /'
  else
    echo "    link: FAILED"
    sed 's/^/      /' $T/link-$name.err | cut -c1-240
  fi
}
variant A "-DINST4"          "-DCALL4"          "one instance (4 heads), called: like the commit before the PR"
variant B "-DINST4 -DINST16" "-DCALL4"          "two instances, the 16-head one has NO caller: like build g"
variant C "-DINST4 -DINST16" "-DCALL4 -DCALL16" "two instances, both called: like PR 5022 (build D)"
variant D "-DINST4"          "-DCALL4 -DCALL16" "the 16-head instance is called, but NOT explicitly instantiated"
variant E "-DINST4 -DINST16 -DONE_BUFFER" "-DCALL4 -DCALL16" "two instances that share one buffer: like build b"
variant F ""                 ""                 "no explicit instantiation, no call"

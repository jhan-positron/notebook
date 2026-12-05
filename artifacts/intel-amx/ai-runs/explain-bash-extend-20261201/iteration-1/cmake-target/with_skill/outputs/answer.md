## Purpose (short version)

This file tells CMake (the tool that prepares the build) how to build one library, `librinzler`, in the tron project (the inference program under test) [Ref1]. The library holds the code of rinzler (the production server) that works on text and requests: tokenizers, chat templates, parsers for model output, tool calls, response streaming and statistics.

## Main flow

CMake compiles nothing itself. It reads the file once, top to bottom (the configure step), and writes the build files that make or ninja (two build tools) run later. So each command here declares something about a target (a program or library to build). `src/CMakeLists.txt` reads this file through `add_subdirectory(rinzler)` [Ref2].

**Settings from outside.** The file defines no switch of its own. It reads three settings, which the user sets with `-DNAME=value`:

- `AVX512` (default ON) adds the AVX-512 flags below. AVX-512 is a set of CPU instructions that work on 512 bits of data at a time. The top-level file is `CMakeLists.txt` at the root of the repository. With `BUILD_NATIVE` ON (the default), it runs `lscpu` (the Linux command that lists the CPU features) on the build machine during the configure step. It sets `AVX512` to OFF when one of 6 required AVX-512 features is missing [Ref3].
- `CMAKE_BUILD_TYPE` (the build type, for example `Debug` for debugging, or `Release`) selects the optimization flags below.
- `COVERAGE` (default OFF) is the switch for a build that measures test coverage. When it is ON, the link-time optimization below stays off [Ref4].

**The one target, `librinzler`.** Every command in the file describes it.

```
who links to it       the target        what it links to
---------------       ----------        ----------------
runtron                                 tron               PUBLIC
rinzler                                 hf_tokenizers_ffi  PRIVATE
rinzler_mock    --->  librinzler  --->  harmony_ffi        PRIVATE
rinzler_proxy         (20 .cpp)         llguidance_ffi     PRIVATE
tests                                   minijinja_ffi      PRIVATE
```

The left column lists runtron (the command-line tool of tron), rinzler, two rinzler variants and the tests that name the library [Ref5].

- **What it is**: a static library (an archive of compiled code, copied into each program that links to it).
- **Built from**: the 20 `.cpp` files that the file names one by one. A file that is not in the list is not compiled. `mock-token-processor.cpp` is in the same folder, and only one test compiles it [Ref6].
- **Links to `tron`, `PUBLIC`**: `tron` is the library with the inference engine [Ref7]. `PUBLIC` gives a setting to this target and to everything that links to it. So a program that links to `librinzler` also links to `tron`.
- **Links to four libraries, `PRIVATE`**: `PRIVATE` gives a setting to this target only. The four are written in Rust (another programming language), and the top-level file declares how to build them [Ref8]. In the order of the diagram, they provide the HuggingFace tokenizers, the OpenAI Harmony message format, output that must follow a grammar, and chat templates in the Jinja template language.
- **Header folders**: `librinzler` alone can include headers from `rust/llguidance/target/release`, where the Rust build writes `llguidance.h`. `librinzler`, and everything that links to it, can include headers from the folder `h` at the top of the source tree.
- **Public header list**: find every `.hpp` file under `h/rinzler`, subfolders included, and check the folder again at every build. Record these files as the headers that an install step would copy. No install rule names `librinzler` today [Ref9]. So this list has no effect on the build now, and neither has the folder `include` that the file gives for an installed copy.
- **`lto(librinzler)`**: a CMake macro (a named group of commands) of the top-level file. It turns on link-time optimization (the compiler optimizes across source files when the program is linked) if the compiler supports it [Ref4].
- **Compiler flags**, all `PUBLIC`, applied only when the C++ compiler is GCC or Clang:
  - Always: allow the CPU instruction sets SSE4.2, AVX, AVX2, BMI2, FMA and CLFLUSHOPT. Let the compiler rewrite loops so that one instruction handles several values. Unroll loops (copy the loop body several times so that the loop makes fewer jumps).
  - When `AVX512` is ON: also allow 8 groups of AVX-512 instructions, and define the C++ macro `TRON_AVX512_ENABLED` (a compile-time switch in the source code). The `tron` headers compile their 512-bit functions only when this macro is defined [Ref10].
  - In every build type except Debug: full optimization (`-O3`), and define the macros `TRON_IGNORE_NAN` and `TRON_IGNORE_FTZ`. With them, the number format conversions in the `tron` headers skip two special cases: NaN (not a number) values, and very small values that the conversion would otherwise set to zero [Ref11].
  - In a Debug build: no optimization (`-O0`).

The flags are `PUBLIC`. So every program that links to `librinzler` is compiled with them too. Such a program needs a CPU with these instruction sets. The comment in the file states the intent: the headers under `h/rinzler` count as part of the library, and may rely only on the macros that this file publishes.

## References

Paths are relative to `/home/jhan/workspace/tron`, at commit `e6c53ba70a`.

- [Ref1] `CMakeLists.txt:4-8`, the `project(tron ...)` call.
- [Ref2] `src/CMakeLists.txt:55`, `add_subdirectory(rinzler)`.
- [Ref3] `CMakeLists.txt:38` and `:44` (the options `BUILD_NATIVE` and `AVX512`), `CMakeLists.txt:95-117` (the `lscpu` check).
- [Ref4] `CMakeLists.txt:43` (the option `COVERAGE`), `:82-93` (the support check), `:154-164` (the macro `lto`).
- [Ref5] `src/CMakeLists.txt:71`, `:98`, `:117`, `:134` (the four programs), `t/CMakeLists.txt` (the tests).
- [Ref6] `t/CMakeLists.txt:675-677`, the test `t_rinzler_tokens`.
- [Ref7] `src/tron/CMakeLists.txt:187`, `add_library(tron STATIC ...)`.
- [Ref8] `CMakeLists.txt:445-563`, the four Rust libraries.
- [Ref9] `src/CMakeLists.txt:143-151`, `src/tron/CMakeLists.txt:445` and `t/CMakeLists.txt:946-949`: the `install(TARGETS ...)` rules of the repository. None names `librinzler`.
- [Ref10] `h/tron/simd/bf16.hpp:43-50`.
- [Ref11] `h/tron/simd/fp8.hpp:51-69`, `h/tron/simd/bf16.hpp:57-58`.

**Purpose**

This file describes how to build `librinzler`, a static library (an archive of compiled code that is copied into each program that links it). The library holds the code of rinzler (the production server) that converts chat requests to model input, and model output to responses: tokenizers (code that splits text into tokens, the units that a model reads), chat templates, tool calls and response streaming.

**Main flow**

CMake compiles nothing itself: it reads this file top to bottom to describe the build (the configure step), and a build tool such as make or ninja compiles later.

The file is one part of a larger build. `src/CMakeLists.txt` includes it. That file links `librinzler` into the programs `rinzler`, `rinzler_mock`, `rinzler_proxy` and `runtron` (the command-line tool of tron, the inference program under test) [Ref2]. The tests link it too [Ref4].

The file declares no setting of its own. It depends on three settings that a user passes to CMake as `-DNAME=value`:

- `AVX512` (default `ON`) lets the compiler use AVX-512 instructions. AVX is a family of CPU instruction sets, and AVX-512 is its member for 512-bit vectors. By default, the top-level `CMakeLists.txt` switches it to `OFF` when the CPU of the build machine lacks one of 6 required AVX-512 features [Ref1].
- `CMAKE_BUILD_TYPE` names the build type, for example `Debug` or `RelWithDebInfo`.
- `COVERAGE` (default `OFF`) disables step 5 when it is `ON` [Ref1].

Every command in the file acts on one target (a product of the build), `librinzler`. In file order:

1. **Create the library** from the 20 listed `.cpp` files of this folder. CMake does not search the folder. A new `.cpp` file must be added to the list.
2. **Link the libraries it needs.**
   - `tron`, the static library that `src/tron` builds. Every program that links `librinzler` also gets `tron` and its compile settings.
   - Four libraries written in Rust (another programming language): `hf_tokenizers_ffi` (HuggingFace tokenizers), `harmony_ffi` (Harmony message encoding and parsing), `llguidance_ffi` (grammar-constrained output) and `minijinja_ffi` (chat templates in the Jinja template language) [Ref1]. FFI means foreign function interface, the layer through which C++ code calls Rust code. These four stay internal. The final program is linked with them, but it gets no compile settings from them.

   ```
   programs, tests --> librinzler --+--> tron (passed on)
                                    +--> 4 Rust libraries (internal)
   ```
3. **Add two folders to the header search path.**
   - `rust/llguidance/target/release`, for `librinzler` only. The Rust build writes the header `llguidance.h` there.
   - `h` at the repository root, for `librinzler` and for every program that links it. An installed copy would use the folder `include` instead.
4. **Record the public headers.** Collect every `.hpp` file under `h/rinzler`, subfolders included, and record the list as the public headers of `librinzler`. The build tool checks the folder again at every build, and it re-runs CMake when a file was added or removed. Only an install rule would use this list, and no install rule names `librinzler` today [Ref4]. The comment above the command says that these headers may rely only on the compile-time names (such as `TRON_AVX512_ENABLED` in step 6) that this file passes on to users.
5. **Turn on link-time optimization.** `lto(librinzler)` calls a helper command that the top-level `CMakeLists.txt` defines [Ref1]. With link-time optimization, the compiler optimizes across source files when a program is linked. The helper turns it on if the compiler supports it.
6. **Let the compiler use newer CPU instructions.** For C++ files compiled with the GCC or Clang compiler, add the instruction-set extensions SSE4.2, AVX, AVX2, BMI2, FMA and CLFLUSHOPT. Also turn on two loop optimizations: process several values per instruction, and repeat the loop body to save jumps. If `AVX512` is on, add 8 AVX-512 feature groups and define the macro `TRON_AVX512_ENABLED` (a macro is a name that C++ code can test at compile time). The C++ code tests this macro to select its AVX-512 code [Ref3]. The `$<...>` text in these lines is a condition that CMake evaluates later, when it writes the build files.
7. **Set the optimization level.** A `Debug` build gets `-O0` (no optimization). Every other build type gets `-O3` (a high optimization level) and the macros `TRON_IGNORE_NAN` and `TRON_IGNORE_FTZ`. With these two macros, the code that converts numbers between floating-point formats skips two special cases: NaN values (not a number), and very small values that it would otherwise set to zero [Ref3].

Two effects of steps 6 and 7 to know:

- The flags are passed on. Every program that links `librinzler` is compiled with the same flags and macros.
- A program built with these flags needs a CPU that has these instruction sets.

**References**

- [Ref1] `/home/jhan/workspace/tron/CMakeLists.txt`: line 44 (`AVX512`), line 43 (`COVERAGE`), lines 95-117 (CPU check), line 74 (`CXX_GccOrClang`, the GCC-or-Clang condition), lines 154-164 (`lto`), lines 445-563 (the four Rust libraries).
- [Ref2] `/home/jhan/workspace/tron/src/CMakeLists.txt`: line 55 (includes this folder), lines 71-139 (the four programs).
- [Ref3] `/home/jhan/workspace/tron/h/tron/simd/types.hpp:42` (`TRON_AVX512_ENABLED`), `/home/jhan/workspace/tron/h/tron/simd/fp8.hpp:51-69` (`TRON_IGNORE_NAN`, `TRON_IGNORE_FTZ`).
- [Ref4] A search for `librinzler` in the CMake files of `/home/jhan/workspace/tron` (branch main, commit e6c53ba70a, 2026-12-01). Three files name it: the explained file, `src/CMakeLists.txt` and `t/CMakeLists.txt` (the tests). None names it in an `install` command.

**Purpose (short version)**

This file tells CMake (the tool that writes the build instructions of this repository) how to build `librinzler`, a static library with the tokenizer, chat-template and message-protocol code of rinzler (the production server). runtron (the command-line tool of tron, the inference program under test), the rinzler programs and many tests link this library [Ref1].

**Words used here**

- **Target**: one thing that the build produces. Here it is the library `librinzler`.
- **Static library**: an archive of compiled code. The build copies the needed parts into each program that links it.
- **Link**: join compiled code and libraries into one program.
- **Header file**: a C++ file of declarations that other source files include.
- **PRIVATE / PUBLIC**: a PRIVATE setting applies to the library's own files only. A PUBLIC setting applies also to every target that links the library.

**Main flow**

CMake reads this file when `src/CMakeLists.txt` adds the `rinzler` folder [Ref1]. The file compiles nothing by itself. Each command records one fact about `librinzler`. A build tool (make or ninja) compiles later.

```
runtron, rinzler,                    +- PUBLIC --> tron
rinzler_mock,      --> librinzler ---+
rinzler_proxy, tests                 +- PRIVATE -> 4 Rust libraries
```

An arrow means "links".

1. **Source files** (`add_library`). Declare the static library `librinzler` and name its 20 source files, all in this folder. The file names each source file explicitly. A new file in the folder joins the library only after its name is added here.

2. **Libraries it uses** (`target_link_libraries`).
   - `tron`, PUBLIC: a program that links `librinzler` also gets tron's code, header folders and compiler flags.
   - Four Rust libraries, PRIVATE: `hf_tokenizers_ffi` (HuggingFace tokenizers), `harmony_ffi` (the OpenAI Harmony message format), `llguidance_ffi` (output that must follow a grammar) and `minijinja_ffi` (rendering of Jinja2 chat templates). FFI means foreign function interface (the layer through which C++ calls Rust). The top-level `CMakeLists.txt` builds them with cargo (the Rust build tool) [Ref2]. A program that links `librinzler` still gets their code at the link step.

3. **Folders searched for header files** (`target_include_directories`).
   - PRIVATE: `rust/llguidance/target/release` under the repository root. `llguidance.cpp` includes `llguidance.h` from that folder [Ref3].
   - PUBLIC: the folder `h` under the repository root. The second entry, `include`, applies only to an installed copy of the library.

4. **Public header list** (`file(GLOB_RECURSE ...)`, `set_target_properties`). Find every `.hpp` file under `h/rinzler`, at any depth, and record the list as the public headers of the library. The word `CONFIGURE_DEPENDS` makes each build check the folder again, and CMake runs again when a header was added or removed. CMake uses this list only in an install rule (a rule that copies built files to their final place on the machine). I found no install rule for `librinzler` in the CMake files of the repository [Ref4]. So this list and the `include` entry of step 3 have no effect on the build today.

5. **Link-time optimization** (`lto(librinzler)`). `lto` is a macro of the top-level `CMakeLists.txt` [Ref5]. It enables link-time optimization (the compiler optimizes across source files at the link step) when the compiler supports it. With the Clang compiler it also adds the flag `-flto=thin`. In a coverage build (the option `COVERAGE` is on) the macro does nothing.

6. **Compiler flags** (`target_compile_options`, `target_compile_definitions`). All are PUBLIC. All apply only to C++ files compiled with GCC or Clang (two C++ compilers) [Ref6].
   - Always: allow the CPU instruction sets SSE4.2, AVX, AVX2, BMI2, FMA and CLFLUSHOPT. Also ask for loop vectorization (one instruction processes several array elements) and loop unrolling (one pass of a loop runs several copies of its body).
   - When the option `AVX512` is on: allow eight parts of the AVX-512 instruction set (F, DQ, BW, VL, VBMI2, VPOPCNTDQ, VP2INTERSECT, BF16) and define the symbol `TRON_AVX512_ENABLED`. The C++ headers test that symbol to choose their AVX-512 code. The option is on by default. The top-level file checks the CPU of the build machine (option `BUILD_NATIVE`, on by default) and sets `AVX512` to off when the CPU lacks one of the first six parts [Ref7].
   - In every build type except Debug: optimization level `-O3` (high), plus the symbols `TRON_IGNORE_NAN` and `TRON_IGNORE_FTZ`. With these two symbols, tron's number conversion code skips its special steps for NaN (not a number) values and for setting very small numbers to zero [Ref8].
   - In a Debug build (the build type meant for a debugger): `-O0` (no optimization).

   A program built with these flags needs a CPU that has the allowed instruction sets [Ref9].

**References**

Paths are relative to `/home/jhan/workspace/tron`, at commit `e6c53ba70a`.

- [Ref1] `src/CMakeLists.txt:55` adds the folder. Lines 71, 98, 117 and 134 link `librinzler` into runtron, rinzler, rinzler_mock and rinzler_proxy. `t/CMakeLists.txt:253-256` shows four of the tests.
- [Ref2] `CMakeLists.txt:445-563`. The purposes come from the comments at lines 445, 504 and 533, and from `rust/harmony/Cargo.toml:11`.
- [Ref3] `src/rinzler/llguidance.cpp:26`, `rust/llguidance/target/release/llguidance.h`.
- [Ref4] A search for `install(TARGETS` in every `CMakeLists.txt` and `*.cmake` file (folders named `.claude`, `_deps`, `build` and `target` left out) finds `src/CMakeLists.txt:143-151` and `src/tron/CMakeLists.txt:445`. None of them names `librinzler`.
- [Ref5] `CMakeLists.txt:152-164` (the macro), `CMakeLists.txt:82-93` (the support check and the coverage rule).
- [Ref6] `CMakeLists.txt:74` (the variable `CXX_GccOrClang`).
- [Ref7] `CMakeLists.txt:38`, `CMakeLists.txt:44` (the two options), `CMakeLists.txt:95-117` (the CPU check). Headers that test the symbol: for example `h/tron/simd/types.hpp` and `h/tron/kernels/dotter.hpp`.
- [Ref8] `h/tron/simd/fp8.hpp:51-69`, `h/tron/simd/bf16.hpp:57`.
- [Ref9] GCC manual, section "x86 Options" (the `-m` flags permit the compiler to use these instructions).

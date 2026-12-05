**Purpose (short version)**

This file is a CMake build description, not a shell script. It tells CMake (the build tool of this repository) how to build `librinzler`, a library that rinzler (the production server), runtron (the command-line tool of tron, the inference program) and several tests link [Ref1]. It also sets compiler flags, and those flags pass on to every program that links the library.

```
rinzler, runtron, tests --> librinzler --> tron library (passed on)
                                |
                                +--> 4 Rust libraries (internal use)
```

**Main flow**

CMake runs these commands from top to bottom when it prepares the build.

1. **Define the library** (`add_library`). Build a static library named `librinzler` from the 20 listed `.cpp` files of this folder. A static library is an archive of compiled code that the linker copies into each program that uses it. The file names point to tokenizers, chat templates, tool calls and response streaming. The list is explicit, so a new `.cpp` file is compiled only after someone adds it here. For example, `mock-token-processor.cpp` is in the folder but not in the list, and one test compiles it directly [Ref2].

2. **Link the tron library and pass it on** (`target_link_libraries ... PUBLIC`). `librinzler` needs the `tron` library (the core code of the inference program). `PUBLIC` means that every program that links `librinzler` also gets `tron` and its build settings.

3. **Link four Rust libraries for internal use** (`target_link_libraries ... PRIVATE`). The four names end in `_ffi` (foreign function interface, the layer that lets C++ call Rust code). They wrap the Hugging Face tokenizers, the Harmony library of OpenAI, llguidance (output that must follow a grammar) and minijinja (chat templates). The top-level build file builds them with cargo (the Rust build tool) [Ref3]. `PRIVATE` means that only the code inside `librinzler` uses them directly.

4. **Add one private header folder** (first `target_include_directories`). Let the sources of `librinzler` find header files in `rust/llguidance/target/release`, the output folder of the llguidance Rust build. That folder holds `llguidance.h`, which `llguidance.cpp` includes [Ref4].

5. **Add the public header folder** (second `target_include_directories`). Add the `h/` folder of the repository to the header search path of `librinzler` and of every program that links it. For an installed copy of the library, the path would be `include`.

6. **Record the public headers** (`file(GLOB_RECURSE ...)` and `set_target_properties`). Find every `.hpp` file under `h/rinzler/`, subfolders included (56 files today), and mark them as the public headers of the library. `CONFIGURE_DEPENDS` makes each build check the folder again, so a new header is found without a manual CMake run. The comment above this step states a rule for these headers: they may rely only on the compile definitions (named switches that C++ code tests at compile time) that this file publishes. The header list matters only to an install step. No install rule in the CMake files of the repository names `librinzler` today, so this step and the `include` path of step 5 change nothing in a current build [Ref5].

7. **Turn on link-time optimization** (`lto(librinzler)`). `lto` is a helper from the top-level build file [Ref6]. It asks the compiler to optimize across source files at the link step, when the compiler and linker support that. It does nothing in a coverage build (a build that records which lines the tests execute).

8. **Allow newer CPU instructions** (first `target_compile_options`). With the GCC or Clang compiler, six flags let the compiler use these CPU instruction sets: SSE4.2, AVX, AVX2, BMI2, FMA and CLFLUSHOPT. Two more flags turn on loop vectorization (one instruction handles several values) and loop unrolling (the loop body is repeated to save loop overhead). The compiled code can then fail on a CPU that lacks one of these instruction sets.

9. **Add AVX-512 when the option is on** (`if(AVX512)`). AVX-512 is a group of CPU instructions that work on 512-bit registers. `AVX512` is a build option, and it is on by default. By default the top-level build file probes the CPU of the build machine, and it switches the option off when a required AVX-512 feature is missing [Ref7]. When the option is on, this block allows eight AVX-512 feature groups. It also sets the compile definition `TRON_AVX512_ENABLED`, which the C++ headers test to select their AVX-512 code.

10. **Set the optimization level by build type** (last `target_compile_options`). A Debug build gets `-O0` (no optimization). Every other build type gets `-O3` (the highest standard optimization level) and two compile definitions, `TRON_IGNORE_NAN` and `TRON_IGNORE_FTZ`. In the tron headers these two definitions remove extra code from number-format conversions [Ref8]. The removed code handles NaN (not-a-number) values and turns very small values into zero. So a Debug build keeps this handling, and the other builds skip it.

**References** (paths relative to `/home/jhan/workspace/tron`)

- [Ref1] `src/CMakeLists.txt:55,71,94-139` (this folder is added to the build; runtron, rinzler, rinzler_mock and rinzler_proxy link `librinzler`), `t/CMakeLists.txt:224,253-256` (tests)
- [Ref2] `t/CMakeLists.txt:675-677`
- [Ref3] `CMakeLists.txt:445-563`, `rust/*/Cargo.toml`
- [Ref4] `src/rinzler/llguidance.cpp:26`
- [Ref5] `src/CMakeLists.txt:143-151`, `src/tron/CMakeLists.txt:245,445` (all `install(TARGETS ...)` rules; none lists `librinzler`)
- [Ref6] `CMakeLists.txt:152-164`
- [Ref7] `CMakeLists.txt:38,44,95-117`
- [Ref8] `h/tron/simd/fp8.hpp:51-69`, `h/tron/simd/bf16.hpp:57`

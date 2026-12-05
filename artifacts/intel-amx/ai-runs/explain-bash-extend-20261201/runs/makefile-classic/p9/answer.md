## Purpose (short version)

This Makefile (an instruction file for `make`, the build tool) builds a small test program, `test_i2c`, and can run it on the Fast Model (the software simulator of the Asimov chip, built on Arm Fast Models). The program runs bare-metal (with no operating system) on the simulated SCP (System Control Processor, the chip's Cortex-M7 management processor), and it checks the simulator's model of the I2C controller (I2C is a two-wire serial bus).

## Main flow

**How it runs.** A Makefile is a set of rules, not a script that runs from top to bottom. A rule names a target (a file to build, or a command name), its prerequisites (the files it is made from) and a recipe (the shell commands that make it). `make` builds a target from its prerequisites, and it skips a target that is already up to date (newer than its prerequisites).

**Settings a caller can change.** Four variables take a value from the `make` command line or from the environment. Example: `make run ISIM=/path/to/isim_system`.

- `CROSS_COMPILE` (default `arm-none-eabi-`) is the name prefix of the compiler tools. The default selects the Arm GNU Toolchain (a compiler that runs on the PC and produces code for Arm processors). The file header asks for version 12.3.
- `BUILD_CONFIG` (default `Linux64-Release-GCC-12.3`) is the name of the simulator's build folder under `model/`. It is used only in the default of `ISIM`.
- `ISIM` is the path of the simulator program. The default is `../../../model/<BUILD_CONFIG>/isim_system`.
- `CMN_YML` is the path of the mesh file. This file describes the CMN (Coherent Mesh Network, the on-chip network that links the processors) to the simulator. The default is `../../../model/cmn_s3_asimov_6x6_fvp.yml`.

The other variables (`CC`, `CFLAGS`, `LDFLAGS`, `TARGET` and the rest) are fixed in the file. Only a value on the `make` command line replaces them.

**What a plain `make` does.** A plain `make` (no target name) builds `all`, the first target in the file, in three steps.

```
test_i2c.c --gcc--> test_i2c.elf --objcopy--> test_i2c.bin
                         |                         |
                    size report           make run -> simulator
```

1. **`test_i2c.elf` from `test_i2c.c`.** One compiler call compiles and links the C file into an ELF file (a program file that keeps section names and load addresses).
   - The compiler flags ask for Thumb instructions (the instruction encoding of Cortex-M processors) for the Cortex-M7, no standard C library and no standard startup code, all common warnings, and optimisation level 2.
   - Two linker flags fix addresses. The vector table (section `.vectors`, the list of start and fault-handler addresses that the processor reads at reset) goes to address 0x0, the start of the processor's instruction memory [Ref1]. The stack (section `.stack`) goes to address 0x20000000, the start of its data memory [Ref1].
2. **`test_i2c.bin` from `test_i2c.elf`.** `objcopy` copies the program into a raw binary image (only the bytes to load into memory, with no header), and it leaves out the `.stack` section.
   - The Makefile does not say why. Likely reason: a raw image has no gaps, and the stack sits 512 MiB above the vector table.
   - I measured this on a substitute test program of 7 lines with the PC's gcc 11.4.0 (my shell has no Arm compiler). With the section kept, the image was 536,875,008 bytes (512 MiB plus the 4 KiB stack). The same test with `arm-none-eabi-gcc` would confirm it for this program.
3. **Size report.** `size` prints the byte counts of the code and data sections of `test_i2c.elf`. The leading `@` stops `make` from printing the command line itself.

**Other targets.**

- **`make run`** builds `test_i2c.bin` if needed, and then starts the simulator. Each `-C name=value` option sets one parameter of the simulator [Ref1].
  - It loads `test_i2c.bin` into the memory of the SCP processor at address 0x0 (`--data scp.m7=test_i2c.bin@0x0`).
  - It opens no display window.
  - It gives the simulator the mesh file as an absolute path.
  - It sends the output of the SCP's UART (serial port) to the terminal, one character at a time.
  - It turns off semihosting (a debug feature that lets the simulated program use the files and the console of the PC).
  - It starts no telnet server (a network text console) on any of the six simulated terminals. A terminal with a server and no client stops taking UART output after 16 KiB, and the program then stalls [Ref1].
  - It prints run statistics at exit (`--stat`), and it stops after 3 seconds of real time (`-T 3`) [Ref1].
- **`make clean`** deletes `test_i2c.elf` and `test_i2c.bin`, and it reports no error when a file is absent.

`all`, `run` and `clean` are declared `.PHONY`. They are command names, not files, so `make` runs their recipes every time.

**Things to know.**

- **`make run` does not decide pass or fail.** The program prints one `[PASS]` or `[FAIL]` line per check, and then `AsimovI2c test successful.` or `AsimovI2c test FAILED.` [Ref2]. You must read that output. The program then waits forever, so the 3-second limit is what ends the run [Ref2]. The automatic check is the pytest file `test_i2c.py`. It calls this Makefile only for the build, and it starts the simulator itself [Ref3].
- **A header change alone rebuilds nothing.** `test_i2c.c` includes `../scp_test_helpers.h`, but the rule lists only `test_i2c.c` as a prerequisite [Ref2]. Run `make clean` first after an edit of that header.
- **The Makefile does not create the simulator or the mesh file.** Both must exist before `make run`. Neither exists in this checkout today: `model/` has no `Linux64-Release-GCC-12.3` folder and no `.yml` file. The top-level `make build` produces the simulator, and `scripts/prepare_fvp_mesh.py` writes the mesh file [Ref4].

I read the files and did not run the Makefile.

## References

- [Ref1] `/home/jhan/dev/terminus/model/README.md`: section "SCP memory map" (lines 200-208), and section "Running `isim_system` directly" with its note on telnet terminals and its table "Common flags" (lines 296-396).
- [Ref2] `/home/jhan/dev/terminus/tests/scp/test_i2c/test_i2c.c`: line 26 (the include), lines 157-171 (the `[PASS]` and `[FAIL]` lines), lines 358-374 (the result lines and the endless wait loop).
- [Ref3] `/home/jhan/dev/terminus/tests/scp/test_i2c.py`: lines 120-162.
- [Ref4] `/home/jhan/dev/terminus/tests/scp/conftest.py` line 46 (the message "run 'make build' first"), and `/home/jhan/dev/terminus/scripts/prepare_fvp_mesh.py` lines 14-16 and 54-55.

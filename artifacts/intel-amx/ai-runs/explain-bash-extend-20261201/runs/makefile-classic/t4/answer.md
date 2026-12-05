## Purpose

This Makefile builds `test_i2c`, a small bare-metal test program (it runs without an operating system) for the SCP (System Control Processor, a Cortex-M7 core inside the Asimov chip that handles boot, reset and power control). `make run` then runs the program on the Fast Model (Arm's software simulator of the chip), and the program checks the simulated I2C controller (I2C is a two-wire serial bus).

```
test_i2c.c --> test_i2c.elf --> test_i2c.bin --> simulator
           gcc            objcopy         make run
```

## Main flow

A Makefile is a set of rules. Each rule names an output (a "target"), its input files, and the command that makes the output. make runs only the rules that the requested target needs, and it skips a rule when the output is newer than the inputs.

**Settings at the top**

- The tools are `arm-none-eabi-gcc`, `arm-none-eabi-objcopy` and `arm-none-eabi-size`. They run on the PC and produce code for an ARM processor. The file header says to put them on the PATH first, with `source .../product/asimov/env.sh` from the asimov-scp-firmware repository.
- Four settings use `?=`: the prefix of the tool names (`CROSS_COMPILE`), the name of the simulator build folder (`BUILD_CONFIG`), the path of the simulator program (`ISIM`) and the path of a simulator configuration file (`CMN_YML`). `?=` means "use this value unless the user gave another one". Example: `make run ISIM=/other/path/isim_system`.

**Plain `make`** starts at `all`, the first target in the file. `all` needs two files, and make builds them in this order:

1. **`test_i2c.elf` from `test_i2c.c`.** One `gcc` call compiles and links the C file into code for the Cortex-M7 processor, with the common warnings on and optimization level 2. It adds no standard C library and no startup code, and the program supplies its own start function. Two linker options fix two addresses. The vector table (the table that gives the processor its first stack address and its start address) goes to address 0x0, and the 4096-byte stack goes to address 0x20000000 [Ref1]. These are the first addresses of the M7 core's instruction memory and of its data memory [Ref2]. The output is an ELF file (an executable that also carries addresses and names for tools).
2. **`test_i2c.bin` from `test_i2c.elf`.** `objcopy` copies only the raw memory bytes of the program into a new file, and the simulator loads this form. The command leaves out the stack section. Likely reason (the file gives none): a raw file that covered the stack would need about 512 MiB of filler bytes, the distance from address 0x0 to address 0x20000000.
3. **Size report.** `all` then prints the sizes of the program's code and data sections.

One limit of the first rule: it names only `test_i2c.c` as input. The C file also includes `../scp_test_helpers.h` [Ref1]. So a change to that header alone does not trigger a rebuild.

**Targets that the user calls by name**

- `make run` builds `test_i2c.bin` if needed, then starts the simulator with it. The one long command does this:
  - It loads `test_i2c.bin` into the memory of the SCP's M7 core at address 0x0.
  - It opens no graphics window.
  - It gives the simulator the mesh file `CMN_YML` (the layout of the chip's internal mesh network), as a full path.
  - It prints the output of the SCP's UART (serial port) on the terminal, character by character.
  - It turns off semihosting (a debug feature that lets the simulated program use the files and the console of the PC).
  - It starts no telnet server for the six simulated terminals. Without these options, a terminal that nobody reads blocks its UART after 16 KiB of output [Ref2].
  - It stops after 3 seconds of wall-clock time, and it prints the simulator's statistics at exit [Ref2].
- `make clean` deletes `test_i2c.elf` and `test_i2c.bin`. It reports no error when they are absent.

Two facts about `make run` change what the user sees:

- **It does not check the result.** The test program prints a `[PASS]` or `[FAIL]` line for each check. Then it prints `AsimovI2c test successful.` or `AsimovI2c test FAILED.`, and then it waits in an endless loop [Ref1]. The command sets no stop condition other than the 3-second limit. You read the result from the printed lines. The automated check is `tests/scp/test_i2c.py`: it builds with this Makefile, starts the simulator itself and searches the output [Ref3].
- **It needs two files that the Makefile neither builds nor checks.** These are the simulator program and the mesh file. Both are generated files, and both are absent in this checkout [Ref4]. The simulator comes from the top-level `make build` [Ref2].

## References

- [Ref1] `/home/jhan/dev/terminus/tests/scp/test_i2c/test_i2c.c`: line 26 (the included header), lines 63-64 (the stack), lines 73-82 (the vector table), lines 157-171 (the `[PASS]` and `[FAIL]` lines), lines 358-374 (the result lines and the endless loop).
- [Ref2] `/home/jhan/dev/terminus/model/README.md`: line 48 (the simulator is a build output), lines 206 and 208 (memory map), lines 304-311 (telnet terminals), lines 385-387 and 392 (the simulator options), line 425 (`make build`).
- [Ref3] `/home/jhan/dev/terminus/tests/scp/test_i2c.py`: lines 120-162.
- [Ref4] Checked on 2026-12-01 with `ls`: `/home/jhan/dev/terminus/model` holds no `Linux64-*` folder and no `.yml` file. Line 14 of `/home/jhan/dev/terminus/.gitignore` tells git to ignore the mesh file, and `scripts/prepare_fvp_mesh.py` writes it.

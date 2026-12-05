**Purpose (short version)**

This Makefile builds one small test program, `test_i2c`, and can run it on a software simulator of the Asimov chip. The program tests AsimovI2c, the simulator's model of the chip's I2C controller (I2C is a two-wire serial bus between chips). The file gives three commands: `make` builds the program, `make run` builds and runs it, and `make clean` deletes the built files.

```
test_i2c.c -gcc-> test_i2c.elf -objcopy-> test_i2c.bin -> simulator
(C source)        (linked program)        (raw image)     (make run)
```

**Main flow**

A Makefile is a list of rules for the `make` tool. Each rule names a file to produce (the target), the files it needs, and the commands that produce it. `make` runs a rule only when the target is missing or older than a file it needs.

**1. Settings that the caller can replace**

Four settings have defaults [Ref1]. A value from the environment or from the command line replaces a default, for example `make run ISIM=/other/path/isim_system`.

- `CROSS_COMPILE`: the name prefix of the compiler tools, `arm-none-eabi-` by default. The header comment says to load this tool set first with `source .../env.sh`.
- `BUILD_CONFIG`: the name of the simulator's build folder.
- `ISIM`: the path of the simulator program `isim_system`.
- `CMN_YML`: the path of the mesh description file (the layout of the chip's internal network).

The two default paths are relative paths. They are correct only when `make` runs in the Makefile's folder. So run `make` there, or use `make -C <folder>`.

**2. `make`: build the program**

`make` with no argument runs the first rule, named `all`. It does three steps.

1. Compile and link `test_i2c.c` into `test_i2c.elf` in one call of the Arm cross compiler (a compiler that runs on the PC and produces code for another CPU). ELF is the file format of a linked program. The options ask for:
   - Thumb code (the compact instruction encoding of Cortex-M CPUs) for a Cortex-M7 CPU
   - no standard C library and no standard startup code. The program is bare-metal: it runs with no operating system and contains its own start code
   - the common warnings, and optimization level 2
   - the vector table at address 0x0 and the stack area at address 0x20000000. The vector table is the list from which the CPU reads its first stack address and its start address after reset
2. Copy the program out of `test_i2c.elf` into `test_i2c.bin`, a raw memory image with no headers. The stack area is left out.
3. Print the sizes of the code and data parts of `test_i2c.elf`.

Two details matter here:

- The build rule names only `test_i2c.c` as input. The program also includes the shared header `../scp_test_helpers.h` [Ref2]. A change in that header alone does not start a rebuild. Run `make clean` first in that case.
- Likely reason for the left-out stack area (a hypothesis, the file gives no reason): a raw image covers every address from its lowest part to its highest part, and the stack area sits 512 MiB above the code. To confirm, build once without `--remove-section=.stack` and read the size of the `.bin` file.

**3. `make run`: run the program on the simulator**

`make run` first builds `test_i2c.bin` if needed. Then it starts `isim_system`. This is the Fast Model (Arm's name for a software simulator of a chip) of this repository. The options tell it to [Ref3]:

- load `test_i2c.bin` at address 0x0 into the memory of `scp.m7`. This is the Cortex-M7 CPU of the SCP (System Control Processor, the management processor of the chip)
- open no graphics window
- read the mesh description file, given as an absolute path
- print the text that the program sends to the SCP's UART (serial text port) in the terminal, character by character
- turn off semihosting (a feature that lets the simulated program use the files and the console of the PC)
- open no telnet port for the six simulated terminals. An unread telnet terminal blocks its UART after 16 KiB of output, and the program then hangs
- print simulation statistics at exit, and stop after 3 seconds of real time

What to know before using it:

- The Makefile does not check the test result. The program prints `[PASS]` or `[FAIL]` for each check and ends with `AsimovI2c test successful.` or `AsimovI2c test FAILED.` [Ref2]. Read these lines. Do not rely on the exit status of `make run`. The repository's test code notes that the simulator may exit with an error status for an unrelated warning [Ref4].
- The program never exits. After the result line it waits forever [Ref2]. This Makefile sets no option that stops the simulator earlier, so the 3-second limit ends the run.
- `make run` builds neither the simulator nor the mesh file. Neither default file exists in this checkout today [Ref5]. So `make run` fails here until both exist, or until `ISIM` and `CMN_YML` point to existing files.

**4. `make clean`: remove the built files**

Delete `test_i2c.elf` and `test_i2c.bin`. A missing file causes no error.

**References**

Paths are relative to `/home/jhan/dev/terminus`.

- [Ref1] `tests/scp/test_i2c/Makefile`, the file explained: settings in lines 11 to 24, build rules in lines 28 to 35, run rule in lines 37 to 51, clean rule in lines 53 to 54.
- [Ref2] `tests/scp/test_i2c/test_i2c.c`: line 26 (include of the shared header), lines 63 to 64 (stack area), lines 165 and 168 (`[PASS]` and `[FAIL]`), lines 359 to 374 (result lines and the endless wait).
- [Ref3] `model/README.md`: lines 304 to 311 (telnet terminals), lines 368 to 376 (bare-metal SCP test options), lines 385 to 392 (simulator options, `-T` counts real time).
- [Ref4] `tests/scp/conftest.py`: lines 114 to 115.
- [Ref5] `ls` of `model/` on 2026-12-01: no `Linux64-Release-GCC-12.3` folder and no `cmn_s3_asimov_6x6_fvp.yml`. Both are generated files, listed in `.gitignore` lines 14 and 16.

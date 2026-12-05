**Purpose**

This Makefile builds `test_i2c`, a small test program for the simulated Asimov chip, and can run it on the simulator. The program checks the simulator's model of the chip's I2C controller (I2C is a two-wire serial bus).

**Main flow**

Make does not run a Makefile from top to bottom. The file is a set of rules. Each rule names a target (usually a file to produce), its prerequisites (the files that must be up to date first) and a recipe (the shell commands that produce the target). Make skips a target that is already newer than its prerequisites.

```
make:      test_i2c.c --> test_i2c.elf --> test_i2c.bin
make run:  test_i2c.bin --> simulator, for 3 seconds
```

The caller can change four settings, on the command line (`make run ISIM=/some/path`) or as environment variables:

- `CROSS_COMPILE`, default `arm-none-eabi-`: the name prefix of the compiler tools. The default selects the Arm GNU compiler `arm-none-eabi-gcc`, which must be on the shell's search path.
- `BUILD_CONFIG`, default `Linux64-Release-GCC-12.3`: the name of the simulator's build folder under `model/` at the repository root.
- `ISIM`, default `../../../model/<BUILD_CONFIG>/isim_system`: the simulator program.
- `CMN_YML`, default `../../../model/cmn_s3_asimov_6x6_fvp.yml`: the configuration file of the CMN (Arm's Coherent Mesh Network, the network inside the chip that links its processors).

Only `make run` uses the last three.

A plain `make` builds the target `all`, because `all` is the first rule in the file. It does three things in this order:

1. It makes `test_i2c.elf` by compiling and linking `test_i2c.c` in one command.
   - The code is for the Arm Cortex-M7 processor, in its Thumb instruction set. The SCP (System Control Processor, the processor that manages the chip) is a Cortex-M7.
   - The program is bare-metal (it runs without an operating system). So the command leaves out the standard C library and its start-up code.
   - The linker puts the vector table (the list of addresses where the processor starts and where it jumps on a fault) at address `0x0`. It puts the stack at address `0x20000000`.
   - Common warnings and optimization are on.
   - An ELF file holds the program together with its addresses and names.
2. It makes `test_i2c.bin` from `test_i2c.elf`. It copies the program bytes into a raw binary file (bytes only, without addresses or names). It leaves out the `.stack` section, which holds no data to load.
3. It prints the sizes of the code and data in `test_i2c.elf`, in bytes.

The other targets, which the caller names:

- `make run` first makes `test_i2c.bin` if it is missing or out of date. Then it starts the simulator with these instructions:
  - Load `test_i2c.bin` into the memory of the SCP's processor at address `0x0`.
  - Open no display window.
  - Read the CMN configuration from the file `CMN_YML`, given as an absolute path.
  - Print the output of the SCP's UART (serial port) on the terminal, immediately and without buffering.
  - Turn off semihosting (a debug feature that lets the simulated program use files and the console of the host machine).
  - Start no telnet server (a network port for a remote text terminal) for any of the six simulated serial terminals.
  - Print run statistics at exit.
  - Stop after 3 seconds of real time on the host machine.
- `make clean` deletes `test_i2c.elf` and `test_i2c.bin`. It reports no error when they are already gone.

**Three things to know**

- `make run` needs two files that this Makefile does not produce: the simulator program and the CMN configuration file.
  - `make build` at the repository root builds the simulator [Ref1].
  - The script `scripts/prepare_fvp_mesh.py` writes the configuration file [Ref2].
  - Neither file exists in this copy of the repository today. So `make run` would fail here.
- `make run` does not report pass or fail. It only shows the program's output.
  - The program prints one `[PASS]` or `[FAIL]` line per check. Its last line is `AsimovI2c test successful.` or `AsimovI2c test FAILED.` [Ref3].
  - The automated test `tests/scp/test_i2c.py` uses this Makefile only for the build. It then starts the simulator itself with its own options, among them a 15-second limit and the setting `scp.scp_reset_ctrl.por_held=false`. It checks those output lines [Ref4].
- The rule for `test_i2c.elf` names only `test_i2c.c` as a prerequisite. `test_i2c.c` also includes the header `../scp_test_helpers.h` [Ref5]. So make does not rebuild after a change to that header alone. Run `make clean` first in that case.

**References** (paths from the repository root `/home/jhan/dev/terminus`)

- [Ref1] `Makefile` lines 90-91, `scripts/build.sh` line 315
- [Ref2] `scripts/prepare_fvp_mesh.py` lines 16 and 54
- [Ref3] `tests/scp/test_i2c/test_i2c.c` lines 157-171 and 359-368
- [Ref4] `tests/scp/test_i2c.py` lines 120-162, `tests/scp/conftest.py` lines 106-110
- [Ref5] `tests/scp/test_i2c/test_i2c.c` line 26

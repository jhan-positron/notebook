## Short version

This Makefile builds one small program, `dsl-baremetal.bin`, that runs on the Arm chip with no operating system. It compiles `start.S` and `main.c` with a cross compiler, links them at a fixed address, and then converts the result to a raw image. Five optional variables on the `make` command line change addresses and test options at compile time.

## Words used here

- **dsl**: the name of this benchmark. It measures how long one command submission (a group of memory writes to a device address) takes [Ref2]. The files I read do not expand the three letters.
- **bare metal**: a program that runs directly on the CPU, with no operating system.
- **BL33**: the last program in the Arm Trusted Firmware boot chain (BL1, BL2, BL31, BL33). It is normally the Linux kernel, and here the benchmark takes that place [Ref7].
- **payload**: the program that the boot chain loads and starts.
- **cross compiler**: a compiler that runs on one CPU type (x86) and produces code for another (aarch64, the 64-bit Arm instruction set).
- **buildroot**: the tool that the asimov-os repository uses to build Linux and a matching cross compiler.
- **ELF**: the standard program file format on Linux. It holds code plus headers and symbol names.
- **GIC**: Generic Interrupt Controller, the Arm interrupt controller. GIC-600 is one Arm design of it. GICD_IIDR is its read-only identification register.
- **FVP**: Fixed Virtual Platform, Arm's software model of a chip. Terminus is the name the file gives to the model used here.
- **Palladium**: the Cadence hardware emulator that runs the chip design.
- **PA**: physical address.
- **PMU**: Performance Monitors Unit, the event counters of the CPU. A "sysreg" is a CPU system register.
- **CNTVCT**: the counter register of the Arm timer. The program reads it to measure time.
- **`udf #0`**: an instruction that is always invalid. It causes an exception.
- **vectors**: the table of handlers that the CPU jumps to on an exception.

## Line by line

Blank lines (14, 17, 20, 24, 40, 42, 45, 48, 51) only separate the blocks.

| Line | Source | Meaning |
|---|---|---|
| 1 | `# dsl-baremetal - BL33 payload build.` | Comment. The file builds the dsl-baremetal program as a BL33 payload. |
| 2 | `#` | Empty comment line. |
| 3 | `#   make CROSS_COMPILE=aarch64-none-linux-gnu-` | Comment. An example call that names the compiler prefix by hand. |
| 4 | `#` | Empty comment line. |
| 5 | `# Defaults to the asimov-os buildroot toolchain if present.` | Comment. Without `CROSS_COMPILE`, the file uses the buildroot compiler when it exists. Line 16 does this. |
| 6 | `#` | Empty comment line. |
| 7 | `# Knobs (all optional):` | Comment. It starts the list of the five build switches ("knobs"). |
| 8 | `#   GIC=0x2C000008   GICD_IIDR base (default = Terminus FVP 0x2F000008;` | Comment. `GIC=` sets the address of the GICD_IIDR register. The default 0x2F000008 fits the Terminus FVP. |
| 9 | `#                    Palladium GIC-600 = 0x2C000008)` | Comment, continued. On Palladium the register is at 0x2C000008. Lines 25-27 apply it. |
| 10 | `#   TARGET=0x...     bench store-target PA (default 0x90000000)` | Comment. `TARGET=` sets the physical address that the benchmark writes to. Lines 28-30 apply it. |
| 11 | `#   NO_PMU=1         skip all PMU sysregs; CNTVCT timing only` | Comment. `NO_PMU=1` builds a program that touches no PMU register. It still measures time with CNTVCT. Lines 31-33 apply it. |
| 12 | `#   QUICK=1          trimmed sweep for slow-wall-clock first runs` | Comment. `QUICK=1` builds a shorter test, for platforms where a run takes a long real time. Lines 34-36 apply it. |
| 13 | `#   TRAP_TEST=1      execute udf #0 after the banner to prove the vectors` | Comment. `TRAP_TEST=1` makes the program run `udf #0` after its first printed line. The exception shows that the vectors work. Lines 37-39 apply it. |
| 15 | `BR_HOST := $(HOME)/asimov/asimov-os/buildroot/output/host/bin` | Stores the folder where the asimov-os build puts its compiler. `$(HOME)` is the home folder of the user. `:=` computes the value once, at this line. |
| 16 | `CROSS_COMPILE ?= $(if $(wildcard $(BR_HOST)/aarch64-none-linux-gnu-gcc),$(BR_HOST)/aarch64-none-linux-gnu-,aarch64-linux-gnu-)` | Sets the compiler prefix, but only when the caller did not set it (`?=`). `$(wildcard file)` gives the file name when the file exists. `$(if test,A,B)` picks A when the test gave a name, and B otherwise. So the prefix is the buildroot compiler when it exists, or else `aarch64-linux-gnu-` from the search path of the shell. |
| 18 | `CC      := $(CROSS_COMPILE)gcc` | The compiler command: the prefix plus `gcc`, for example `aarch64-linux-gnu-gcc`. |
| 19 | `OBJCOPY := $(CROSS_COMPILE)objcopy` | The `objcopy` command (a tool that converts program files) from the same tool set. |
| 21 | `CFLAGS  := -O2 -Wall -Wextra -std=gnu11 -ffreestanding -fno-builtin \` | Compiler options, first part. The `\` joins the next line to this one. Each option is explained below the table. |
| 22 | `           -fno-stack-protector -fno-pic -march=armv8.2-a` | Compiler options, second part. |
| 23 | `LDFLAGS := -nostdlib -static -Wl,--build-id=none -T linker.ld` | Linker options, explained below the table. |
| 25 | `ifdef GIC` | A condition. The next line counts only when the variable `GIC` has a value. |
| 26 | `CFLAGS += -DGIC_IIDR_PHYS=$(GIC)UL` | Adds one compiler option. It defines the C constant `GIC_IIDR_PHYS` as the given address. `UL` marks the number as an unsigned 64-bit value. Without it, `main.c` uses 0x2F000008 [Ref2]. |
| 27 | `endif` | End of the `GIC` condition. |
| 28 | `ifdef TARGET` | Condition: `TARGET` has a value. |
| 29 | `CFLAGS += -DTARGET_PHYS=$(TARGET)UL` | Defines the C constant `TARGET_PHYS` as the given address. Without it, `main.c` uses 0x90000000 (a reserved memory region on Terminus) [Ref2]. |
| 30 | `endif` | End of the `TARGET` condition. |
| 31 | `ifdef NO_PMU` | Condition: `NO_PMU` has a value. |
| 32 | `CFLAGS += -DDSL_BM_NO_PMU` | Defines the C name `DSL_BM_NO_PMU`. Then `main.c` replaces its PMU functions with empty ones that return 0, and `start.S` skips its read of a PMU register [Ref3]. |
| 33 | `endif` | End of the `NO_PMU` condition. |
| 34 | `ifdef QUICK` | Condition: `QUICK` has a value. |
| 35 | `CFLAGS += -DDSL_BM_QUICK` | Defines `DSL_BM_QUICK`. Then `main.c` uses smaller counts, for example 512 commands per timed run in place of 4096 [Ref4]. |
| 36 | `endif` | End of the `QUICK` condition. |
| 37 | `ifdef TRAP_TEST` | Condition: `TRAP_TEST` has a value. |
| 38 | `CFLAGS += -DDSL_BM_TRAP_TEST` | Defines `DSL_BM_TRAP_TEST`. Then `main.c` runs `udf #0` right after it prints its first line [Ref5]. |
| 39 | `endif` | End of the `TRAP_TEST` condition. |
| 41 | `all: dsl-baremetal.bin` | The first rule in the file, so a plain `make` starts here. It says: "all" is done when `dsl-baremetal.bin` is up to date. |
| 43 | `dsl-baremetal.elf: start.S main.c linker.ld` | Rule for the ELF file. Make rebuilds it when it is missing, or when one of the three named files is newer. |
| 44 | `	$(CC) $(CFLAGS) $(LDFLAGS) -o $@ start.S main.c` | The command of that rule. It compiles both source files and links them in one compiler call. `$@` stands for the target name, `dsl-baremetal.elf`. The line starts with a tab character, which make requires on every command line. |
| 46 | `dsl-baremetal.bin: dsl-baremetal.elf` | Rule for the raw image. It needs the ELF file first. |
| 47 | `	$(OBJCOPY) -O binary $< $@` | Copies only the program bytes out of the ELF file into a file with no headers. `$<` is the input (`dsl-baremetal.elf`) and `$@` is the output (`dsl-baremetal.bin`). |
| 49 | `clean:` | Rule that a user calls by name: `make clean`. |
| 50 | `	rm -f dsl-baremetal.elf dsl-baremetal.bin` | Deletes the two output files. `-f` means no error when a file is already absent. |
| 52 | `.PHONY: all clean` | Tells make that `all` and `clean` are action names, not files. Make then runs them even when a file with that name exists. |

## Options on lines 21 to 23

Compiler options (`CFLAGS`):

- `-O2`: optimise the code for speed, at the usual level.
- `-Wall -Wextra`: report most kinds of suspicious code as warnings.
- `-std=gnu11`: the language is C of the 2011 standard, plus the GNU extensions.
- `-ffreestanding`: there is no operating system and no standard C library.
- `-fno-builtin`: do not replace functions such as `puts` with compiler-internal versions. `main.c` has its own `putc` and `puts` [Ref8].
- `-fno-stack-protector`: do not add stack overflow checks. These checks need support code that does not exist here.
- `-fno-pic`: produce code for one fixed load address.
- `-march=armv8.2-a`: use instructions up to version 8.2 of the Arm architecture and none newer.

Linker options (`LDFLAGS`):

- `-nostdlib`: do not link the standard start code or libraries. `start.S` supplies the entry point.
- `-static`: produce one complete program that needs no loader.
- `-Wl,--build-id=none`: tell the linker not to add an identification note to the program.
- `-T linker.ld`: take the memory layout from `linker.ld`. That file puts the code at address 0x80200000 and reserves 0x8000 bytes (32 KiB) of stack [Ref6]. BL31 jumps to that address [Ref7].

## What a plain `make` does

```
start.S  ─┐
main.c   ─┼─ gcc ─> dsl-baremetal.elf ─ objcopy ─> dsl-baremetal.bin
linker.ld ┘
```

1. Make reads lines 15-39 and fixes the compiler name and the options.
2. Make starts at `all` (line 41), which needs `dsl-baremetal.bin`, which needs `dsl-baremetal.elf`.
3. Line 44 builds the ELF file. With no switches and the fallback compiler, the command is:
   `aarch64-linux-gnu-gcc -O2 -Wall -Wextra -std=gnu11 -ffreestanding -fno-builtin -fno-stack-protector -fno-pic -march=armv8.2-a -nostdlib -static -Wl,--build-id=none -T linker.ld -o dsl-baremetal.elf start.S main.c`
4. Line 47 converts the ELF file to the raw image.

`make clean` deletes both output files.

## Things to know before use

- **A changed switch does not cause a rebuild.** The ELF rule depends only on the three source files (line 43). After `make`, a second call such as `make QUICK=1` reports that nothing is to be done, and the old image stays. Run `make clean` first.
- **`ifdef` tests for any value, not for 1.** `make NO_PMU=0` also switches `NO_PMU` on.
- **Environment variables count too.** Make reads them as variables. An exported variable named `TARGET`, `GIC` or `QUICK` in the shell changes the build.
- **The switches reach `start.S` as well.** gcc runs the C preprocessor on a file that ends in a capital `.S`. `start.S` uses `DSL_BM_NO_PMU` [Ref3].
- **No compiler found on this machine.** I did not run the Makefile, I only checked the paths in my shell.
  - `/home/jhan/asimov` does not exist, so line 16 falls back to `aarch64-linux-gnu-`.
  - `command -v aarch64-linux-gnu-gcc` finds nothing.
  - The asimov-os clone here is at `/home/jhan/dev/asimov-os`, and I found no aarch64 gcc under its `buildroot/output/host/bin`.
  - A plain `make` here would therefore fail at line 44.

## References

- [Ref1] `/home/jhan/dev/asimov-bench/presilicon-perf/dsl/baremetal/Makefile` (the file explained)
- [Ref2] `/home/jhan/dev/asimov-bench/presilicon-perf/dsl/baremetal/main.c:1-26` (purpose, defaults of `TARGET_PHYS` and `GIC_IIDR_PHYS`)
- [Ref3] `main.c:116-121` and `/home/jhan/dev/asimov-bench/presilicon-perf/dsl/baremetal/start.S:35-41` (effect of `DSL_BM_NO_PMU`)
- [Ref4] `main.c:33-43` (counts with and without `DSL_BM_QUICK`)
- [Ref5] `main.c:363-365` (`udf #0` after the banner)
- [Ref6] `/home/jhan/dev/asimov-bench/presilicon-perf/dsl/baremetal/linker.ld:1-17` (entry point, address 0x80200000, stack size)
- [Ref7] `/home/jhan/dev/asimov-bench/presilicon-perf/dsl/baremetal/README.md:3-8` (BL31 jumps to 0x80200000)
- [Ref8] `main.c:55-60` (own `putc` and `puts`)
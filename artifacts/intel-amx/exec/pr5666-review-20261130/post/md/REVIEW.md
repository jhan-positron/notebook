Both findings are fixed in 31d665ab90. The replies are in the two threads.

Runs at this commit, started by hand:

- AMD build host (no AMX): `t_llama_unit`, `t_amx_numerics` and `t_amx_dispatch_dtype` pass.
- Intel test machine, with AMX on and with AMX off: the same three programs pass.
- The description has the counts.

Not run at this head:

- The jobs `Build Tron`, `Test host` and `Test FPGA` of the GCP Nix workflow. They are skipped for a draft without the label `Run CI`.
- The CMake workflow (`cmake-single-platform.yml`), which builds the AMX code.

Both run before the merge. The description lists them under "Open items".

One user, temperature 0, `--pay-for-determinism`, seed 1, prompt 1024, 256 generated tokens, with runtron on the Intel host. Both pairs must be identical.

| Model | AMX | Base build, repeat | Fix build against base build |
|---|---|---|---|
| Muse Glimmer 30B | on | identical, 256 of 256 tokens | identical, 256 of 256 tokens |
| Muse Glimmer 30B | `TRON_AMX_DISABLE=1` | identical, 256 of 256 tokens | identical, 256 of 256 tokens |
| llama-3.1-8b | on | identical, 256 of 256 tokens | identical, 256 of 256 tokens |
| llama-3.1-8b | `TRON_AMX_DISABLE=1` | identical, 256 of 256 tokens | identical, 256 of 256 tokens |

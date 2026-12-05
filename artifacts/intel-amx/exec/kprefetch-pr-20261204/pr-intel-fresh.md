Intel host, 2026-12-05: runtron with 4 cards, users and prompt lengths as above, llama-3.1-8b with CPU attention (`USE_HW_ATTN=0`), and 4 passes that each run both builds once in random order. The CPUs of the test were 0.0 to 0.1 % busy before each run, and another account kept the other CPU socket 42.4 to 42.6 % busy.

| Model | Decode rate, fix build - base build (97.5 % interval), AMX on | With `TRON_AMX_DISABLE=1` | Limit |
|---|---|---|---|
| Muse Glimmer 30B | +0.17 % (-0.39 to +0.73) | +0.64 % (-0.00 to +1.29) | -0.85 % |
| llama-3.1-8b | +0.43 % (+0.12 to +0.73) | +13.86 % (+13.60 to +14.12) | -0.55 % |

What the table says:

- Every interval lies above its limit (half of the nightly loss), so no case loses decode rate of the nightly size.
- With `TRON_AMX_DISABLE=1`, llama-3.1-8b decodes 13.9 % faster with the request: 15.51 against 13.62 tokens per second per user.

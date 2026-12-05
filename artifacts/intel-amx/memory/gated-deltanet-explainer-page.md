---
name: gated-deltanet-explainer-page
description: "2026-12-01 page ~/tmp/GatedDeltaNet.html (Raschka sections 2.5/2.6 with code explanations) is generated; edit the generator, not the HTML"
metadata:
  node_type: memory
  type: reference
  originSessionId: 991b8b63-1448-49c9-a527-c443d7cdc6ab
  modified: 2026-12-02T03:08:20.029Z
---

`~/tmp/GatedDeltaNet.html` (made 2026-12-01 for jhan from `~/tmp/beyond-standard-llms-2-5-and-2-6.html`) is a generated file.

- Generator folder: `~/workspace/ai-runs/gated-deltanet-page/`. Rebuild with `python3 gen_page.py [output path]`. It needs only `out/results.json`.
- `check.py` re-creates `out/results.json` (92 checks). It needs a Python venv with PyTorch (CPU build 2.14.1 was used; the venv lived in a session scratchpad and is gone).
- Page text lives in `text_25.py`, `text_26.py`, `text_fwd.py`, `pagelib.py`; figures in `figs.py`; tests in `behave.py` (headless Chromium) and `prosecheck.py` (plain-English scan).
- Every statement of the page carries a check tag. The generator fails when a cited check is missing or failed.

Facts verified by the check run (PyTorch 2.14.1):

- Line 67 of the article's Gated DeltaNet listing (`gate = gate.transpose(1, 2)`) is a defect: `forward()` fails at line 101 unless num_tokens equals num_heads. The author's repository removed it on 2026-06-02 (commit ff0b3d92e3).
- The variable `alpha` of that listing is the logarithm of the decay gate.
- `.contiguous()` at line 95 is not needed in this PyTorch version: RMSNorm returns a tensor stored in order.

**How to apply:** when jhan asks for a change to this page, change the generator sources and rebuild. Related project: [[gdn-amx-project]].

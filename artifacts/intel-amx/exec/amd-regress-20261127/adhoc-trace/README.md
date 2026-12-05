# Ad-hoc trace scripts of 2026-11-28

Short version: these are the first, quick trace queries of the AMD slowdown work, with their text outputs. They ran
on delphi-3b35 against the trace captures of andoria-07 (passes 21 and 22). The scripts one level up replaced them:
`trace-layer-timeline.py`, `trace-last-section.py` and `trace-section-excess.py`.

- `attn-sections.py`, `attn-perworker.py`: time per dot product of the ready sections, per trace and per worker thread.
- `attn-handoff.py`: time between the end of the Q rotation and the start of the sections.
- `perdev.py`: matrix jobs per FPGA card and decode step.
- `layer-explore.py`: the events of two model layers in time order (used to learn the order of the steps).

Words: trace capture = tron's own recording of its events. Ready section = the attention work of one pool worker
over stored K and V pages. Dot product = one query vector times one K vector.

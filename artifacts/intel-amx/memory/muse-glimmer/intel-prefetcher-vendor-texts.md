---
name: intel-prefetcher-vendor-texts
description: "Intel vendor documents on the hardware prefetchers of the Xeon 6962P core (Redwood Cove), on disk since 2026-12-02 with page-wise text; what they state on 4 KiB page boundaries, streams and stores, what the AMD texts leave out, and what is still not read on our machines"
metadata:
  node_type: memory
  type: reference
  originSessionId: 521d9b36-52d0-49cb-8578-742599be1d0e
  modified: 2026-12-02T19:47:25.812Z
---

**Where.** `~/workspace/ai-runs/intel-prefetch-docs-20261202/`. `SOURCES.txt` there lists every document with its
URL, sha256 and the PDF pages of the prefetcher texts. `text/` holds one text file per PDF (page marks
`===== PDF page N of M =====`). The AMD counterpart is `intel-AMX/exec/results/amd-mech-20261130/vendor-texts.md`.

**Documents (all public Intel downloads).**

- Optimization Reference Manual volume 1, 248966-051 (October 2026): section 2.1.1 is the Redwood Cove core of the
  Xeon 6 P-core CPUs.
- The same manual, volume 2, 356477-051: the earlier cores. Section 2.1.7 "Data Prefetching" is the Sandy Bridge
  text of 2011.
- Software Developer's Manual volume 4, 335592-093: the register MSR 1A4H.

**What the Intel texts state.**

- This core (volume 1, PDF pages 48 to 49): a next-page prefetcher that sees accesses "about to reach the end of a
  page" and starts the next page early. An LLC page prefetcher that works two pages ahead and tries to bring a
  whole 4 KiB page into the third-level cache (switch: bit 6 of MSR 1A4H). An array-of-pointers prefetcher (bit 7).
  A miss queue of the second-level cache with 64 entries (before: 48).
- Older cores, not repeated for this core (volume 2, PDF pages 37 to 38): the streamer of the second-level cache
  stays inside one 4 KiB page, runs up to 20 lines ahead, and follows up to 32 streams, one forward and one
  backward per 4 KiB page. The first-level prefetch needs "not a continuous stream of stores".
- Register MSR 1A4H: the Xeon 6 P-core table of the register volume (Table 2-56) has no entry for it. Bits 0 to 8
  stand in Table 2-53 (Core Ultra 7, the client CPU with the same core), bits 0 to 3 and 5 in Table 2-52 (the two
  Xeon generations before).

**What the AMD texts state.** Five prefetchers by name (L1 Stream, L1 Stride, L1 Region, L2 Stream, L2 Up/Down),
one switch bit each in MSR C000_0108. Nothing on a 4 KiB page boundary, on the number of streams, on the distance,
or on stores. Silence is not a "no".

**Not known on 2026-12-02.** Which prefetchers the firmware leaves on, on delphi-3b35 and on andoria-b1a3. No
register was read (it needs root on both). No test has shown that a prefetcher causes the offset loss, and no
document explains why the offset of the softmax array matters.

**Why this exists.** jhan asked on 2026-12-02 which prefetcher differences the plan of [[intel-amd-difference-plan]]
meant. It named none: its source was row 4 of section 1.5 of the handoff ("each vendor builds its own set"), a
hypothesis. See [[name-the-items-behind-a-collective-term]].

Related: [[amd-mech-investigation]], [[one-system-only-prove-the-difference]].

## Addition of 2026-12-05: the AMD text on a prefetch instruction with an invalid address

AMD64 Architecture Programmer's Manual, Volume 1, publication 24592, revision 3.25 (May 2026), section 3.9.6.1 "Cache Prefetching": "If the operand specifies an invalid memory address, no exception occurs, and the instruction has no effect." Local copy: `~/workspace/ai-runs/amd-mech-20261130-docs/apm/`. The Intel counterpart is the Optimization Reference Manual, document 248966-051, section 9.3.3. An earlier note of mine said that the AMD text has no such sentence. That note was wrong: search the manual text before writing "the text is silent".

---
name: byte-numbers-say-what-kind
description: "jhan was confused on 2026-12-04 by 2,048 / 4,096 / 3,968 in the stack-place reports; say for every byte number whether it is a place, a move, a size or a setting, and correct a wrong premise of a prompt in the Short version; on 2026-12-05 he took a zone for a part of the page (a zone is a set of start bytes of the score array)"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 48276f04-8817-4dfe-8954-67f1bc4dcd64
  modified: 2026-12-05T01:16:55.687Z
---

On 2026-12-04 jhan read "+2,048 bytes" for the second `P` on the block-search page and asked: "between fast zone and
slow zone, what is the offset? Initially I believe it was said 4096 bytes. After reasing reports from multi runs, I am
confused."

Facts, checked against the stored results (answer page https://claude.ai/artifact/WWuXbQnVgjF9TauSKnLZ2w, generator
and evidence lists in `muse-glimmer/pr5022-bisect/zone-offset`):

- The zones are ranges of the start byte of the score array inside its 4,096-byte memory page (Muse Glimmer, AMD CPU):
  slow at byte 0 to 640, fast at byte 768 to 3,584, the border before the page end is not resolved. 4,096 is the
  period of the pattern. It is never a distance between a fast and a slow place. A move by a whole page kept the loss
  in two tests (nightly build with the setting 4,608; page-shift scan KS).
- PR 5022: 2,048 bytes (second `P`) + 3,520 bytes (gate line: frame +4,416, array 896 higher in it) = 5,568 bytes
  = 4,096 + 1,472. So the array goes from byte 1,984 to byte 512.
- The 4 KB belief stands in jhan's prompt of 2026-12-03 22:24 UTC ("moving the data by 4KB mitigated the problem").
  My correction stood in one bullet of a long chat answer and in part 2 of the follow-up page only. No report sentence
  of mine gives 4,096 bytes as a distance between the zones (search: `find_4096_sentences.py` in that folder).

Second confusion, 2026-12-05 (UTC): jhan read a zone as a region of the memory page. His example: data of 4,100
bytes that start at byte 768 have "most of the 4100 B ... in fast zone". After my answer he restated it himself: "it is
not the distribution between fast/slow, it is whether the start byte is at fast or slow".

- A zone is a set of start bytes of the whole score array. It is not a part of the page. A 4,096-byte array covers
  each byte of a page once at every start byte. Start byte 0 (no tail in the next page) is slow.
- The map belongs to one model on the AMD CPU. llama-3.1-8b (array of 1,024 bytes) is slow at start byte 0 to 128,
  384, 1,280 to 1,536 and 2,304 to 2,560. Byte 2,304, where the draft PR 5666 keeps the Muse Glimmer array, is slow
  for it.
- No test used an array larger than 4,096 bytes.
- Cheat sheet that he asked for: https://claude.ai/artifact/ECERmYaRykdg5sVf7Wfj33 (file
  `slow-fast-offset-thread-local-cheat-sheet.html` and generator `gen_cheat_sheet.py` in
  `muse-glimmer/pr5022-bisect/zone-offset`, 3 printed pages, every number asserted against the stored files).

**Why:** the reports used the same numbers in several roles. 4,096: page size, size of the score array, alignment of
the fix PR 5666, control shift. 2,048: size of `P` and a place. 3,968: a C library setting and a place. 512: the
default setting and the slow byte. 2,496: a setting and a stack pointer position. "Position" (stack pointer) stood
beside "place" (start of the array). See [[tron-attention-stack-position-effect]] for the rule of the place.

**How to apply** (my reading, not jhan's words):

- Write every byte number with its kind: "byte N of its page" for a place, "N bytes lower" or "higher" for a move,
  "N bytes" with its object for a size, "setting N" for the C library setting.
- Give a move larger than 4,096 bytes as whole pages plus the rest inside the page.
- Write "start byte of the score array", and say once in a report that a zone is a set of start bytes and not a part
  of the page. Name the model and the CPU with every zone.
- When a prompt of jhan takes something for proved that no test shows, say so in the Short version of the answer and
  of the page, not only in a later section. Related: [[report-part1-fit-and-claim-lessons]].

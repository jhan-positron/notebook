---
name: investigation-report-content-rules
description: "jhan 2026-12-03, two requests on the PR 5022 block search page: an investigation result page has both parts of the skill report-investigation; a claim such as 'N code lines' shows the code with its surrounding code; a divide-and-conquer report lists every block and states which blocks and block sets were tested, and says plainly when the method differs from the one jhan described"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 4c2eda6b-c7b5-4bda-ba96-ff5ca7fd1ac2
  modified: 2026-12-03T05:12:46.508Z
---

jhan, 2026-12-03, about the result page of the PR 5022 block search ([[pr5022-block-bisect-front]]):

1. 02:41 UTC: "`the gate line (1 code line) and the second thread-local buffer (2 code lines).` : add these code
   changes and their surrounding code to the report. The report seems was processed by skill report-investigation,
   but it seems only part 1 is included in the report and part 2 is missing".
2. 03:57 UTC: "Please list all product code changes in blocks of PR5022 in the report, and state which blocks and
   block combinations did you test reverting during divide-conquer".

**Why:** the page of 01:55 UTC was a 2-page brief in the style of [[brief-report-style]]. It was not written with
the skill, so it had no investigation record. It named two code changes by a line count and showed no code. And the
task text said "We pick a code change block and revert it, do this one block a time", while my runs added changes
to the commit before the PR. I had announced the direction in a plan, but no report said plainly that no block was
reverted. jhan had to ask.

**How to apply** (the three rules are my reading of the two requests):

- A result page of an investigation for jhan follows the skill `report-investigation` with both parts: part 1 on
  at most 2 letter pages, then "End of part 1", then the investigation record. The brief style of
  [[brief-report-style]] still holds for part 1.
- When the answer names code ("the gate line", "2 code lines"), show that code in part 1 with the lines around it,
  copied from the commits or the patch files, with file names and line numbers.
- A divide-and-conquer or bisect report lists every unit of the search (here: the 5 blocks, with every changed
  code line in the record) and one table of builds against units that says what was in, what was not in, and what
  was taken out. State untested units and sets as "not tested".
- When my method differs from the method in the task text, say so in the first report, in one plain sentence. Then
  ask, or run jhan's method too. Here I ran the revert builds without a new question (builds need no go,
  andoria-07 was named for the task) and labelled them so.
- After a section is inserted into a generated report, every section reference must move: also bare letters in a
  table column and labels of code blocks. Version `1796271548-ef72` of the page had both faults. Derive section
  letters from one list in the generator.
- Before a report says what an earlier page version held (a fault list, a correction note), check that version
  itself: a generator backup of that time, or the live page. On 2026-12-03 I listed four faults of version
  `1796271548-ef72`. A check against its exact copy showed that one was a sentence of an unpublished draft and a
  second was half wrong. A sub-agent can rebuild the live page from `read_artifact` parts, and `list_files` gives
  the sha256 to compare. Keep the copy with the results.
- When a prediction fails, read the hypothesis it rested on again against the raw data. The prediction "stable"
  for the PR without block 4 rested on "its changed instructions never run on the AMD CPU". The desk-read table of
  the same record already showed a changed loop that does run.

export const meta = {
  name: 'pr5666-reply-final-check',
  description: 'Final independent check of the reply text before it is posted: facts and form',
  phases: [{ title: 'Final check', detail: 'two reviewers on the final text' }],
}

const W = '/home/jhan/workspace/intel-AMX/exec/pr5666-intel-amd-20261201'
const R = '/home/jhan/workspace/intel-AMX/exec/results/pr5666-intel-amd-20261201/delphi-3b35'
const X = '/home/jhan/workspace/intel-AMX/exec'

const CTX = `
CONTEXT. tron is an inference program (GitHub positron-ai/tron). Its draft PR 5666 gives two stack arrays of the CPU attention code (s_pages and dot_q) a constant offset inside a 4096-byte memory page. A reviewer comment (https://github.com/positron-ai/tron/pull/5666#issuecomment-7321862151) asks whether a measurement shows that the same data lie at different memory locations on the Intel and on the AMD machine, and whether the Intel location is a faster one. The final reply text is ${W}/reply/reply.md. It will be posted as a GitHub comment within minutes. An earlier draft was checked by four reviewers; their results are in ${W}/reply/check/result-check-*.json. The text was then rewritten: narrower claims, exact references, and supporting detail moved into two folded blocks. All runs are finished now.

SOURCES. The record of the work: ${W}/README.md (state table; rows by UTC time). Results: ${R} (A1-look1.json, A1-look2-with-pair9.json, A2-look1.json, S1-scan.json, B1-look2.json, B2-look1.json, B3-look2.json, LQ-31001.json, LQ-31101-8.json, LQ-31201.json, l2/sp/*.positions.json, sp/*.positions.json, l2/*.txt, rt-results.txt). Evidence reports: ${W}/evidence/ (read-*.txt, verify-*.json, amd-se-scan-152.json, pr5666-body-20261201.md). AMD records: ${X}/results/amd-fix-20261128/array-address-check.txt, ${X}/amd-fix-20261128/README.md, ${X}/results/amd-regress-20261127/andoria-07/analysis-L2-fix.txt, ${X}/results/amd-mech-20261130/andoria-b1a3/v1-G-8pairs-c.txt, ${X}/amd-mech-20261130/README.md (a peer session edits it; cite rows by time). Earlier replies on the PR: gh api repos/positron-ai/tron/issues/5666/comments --paginate (GET only).

RULES FOR YOU. Read only. Do not edit reply.md or any other file, except files of your own under ${W}/reply/check-final/ (create it). No ssh, no post, no gh write call. Never use cd in a shell command: use absolute paths. Keep shell commands light. Be exact and brief: the coordinator needs a go or a short list of defects with a sentence to paste for each. Report only real defects: a wrong number, a statement that the source does not carry, a broken reference, a sentence that a reader will misread, a GitHub form error. Do not report taste.
`

const SCHEMA = {
  type: 'object',
  properties: {
    verdict: { type: 'string', enum: ['go', 'go_after_fixes', 'stop'] },
    summary: { type: 'string', description: 'At most 6 sentences.' },
    defects: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          severity: { type: 'string', enum: ['must_fix', 'should_fix', 'optional'] },
          quote: { type: 'string' },
          problem: { type: 'string' },
          evidence: { type: 'string' },
          fix: { type: 'string', description: 'The corrected sentence, ready to paste.' },
        },
        required: ['severity', 'quote', 'problem', 'fix'],
      },
    },
    confirmed: { type: 'array', items: { type: 'string' }, description: 'One line per claim that you recomputed or checked against its source.' },
  },
  required: ['verdict', 'summary', 'defects', 'confirmed'],
}

const results = await parallel([
  () => agent(`${CTX}
YOUR TASK: final fact check. Read reply.md completely, the visible part and the three folded blocks. For every number, date, count, machine name, file name and verdict word, find the source and compare; recompute from JSON and raw files where you can (python3 -B, scripts under ${W}/reply/check-final/). Pay most attention to the sentences that are new or changed since the first check: the Short version; the entry "Pair, interval, verdict"; the bullet on the arithmetic ("So two machines with the same libraries ..."); both tables (every cell); the paragraph under the second table; the bullet on the word "premium"; the item on the two slow runs (2 of 9 runs, 6.5 % and 2.0 %, +0.39 % (-0.28 % to +1.06 %) after 8 pairs); the folded block "More from the measurements" (19,921 and 16,497 bytes; the scan sentences; 0.00 % (-0.38 % to +0.38 %), 8 pairs; +0.22 % (-0.10 % to +0.54 %), 4 pairs; 4.8 %; the vendor sentence; the prefetch numbers); the folded block "Limits" (0.34 %; 42 %; 3.41 %; 1.80 %; which AMD machine gave which value; 4.7 us with 4 pairs; 28 tests; 1472 and 3136; 0.6 % over 8 glibc settings; -0.59 %; TSX); and the five references (does each named file exist, and does each named README row exist at that time and hold what the reply says: rows 20:22, 20:58, 22:07 and 22:20 UTC of ${W}/README.md for [Ref2], including "19 of 19"; rows 13:01, 13:32 and 16:53 UTC of the peer README for [Ref4]).`,
    { label: 'final:facts', phase: 'Final check', schema: SCHEMA }).then(r => ({ key: 'facts', r })),
  () => agent(`${CTX}
YOUR TASK: final form and reader check.
1. GitHub form: every paragraph and list item on one line; tables with a separator row and equal cell counts; blank lines after <summary> lines and before </details>; no character that GitHub reads as markup by mistake; the text has no "@". You may render it with the read-only endpoint: python3 -B ${W}/reply/post_reply.py --render writes ${W}/reply/render.html (it posts nothing; do not run it with --post).
2. Plain English by /home/jhan/.claude/skills/plain-english/SKILL.md: only violations that hurt a reader (an undefined term in the visible part, a sentence with two claims that can be misread, a number without unit or base, a citation that stands alone, an idiom). The Short version must have at most three sentences and be readable alone.
3. Reader view (a senior engineer who doubts the premise of the PR): do the first paragraph and the two tables answer both questions; does any visible sentence claim more than the tables and the record carry; is the one unfavourable observation (two slow runs at one layout on the Intel CPU) stated plainly in the visible part; does any sentence contradict the PR description (${W}/evidence/pr5666-body-20261201.md) or an earlier reply.
4. Words that grade things down ("only", "merely", "just", "small") and promises of later work must not be in the text.
5. Count: words of the visible part and of the whole text.
Return go when nothing must be fixed.`,
    { label: 'final:form', phase: 'Final check', schema: SCHEMA }).then(r => ({ key: 'form', r })),
])
const out = {}
for (const x of results.filter(Boolean)) out[x.key] = x.r
return out

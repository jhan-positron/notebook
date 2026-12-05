export const meta = {
  name: 'pr5666-reply-check',
  description: 'Independent checks of the draft reply to PR 5666 comment 7321862151: facts, reader view, plain English, consistency',
  phases: [
    { title: 'Check', detail: 'four independent reviewers with different lenses' },
  ],
}

const W = '/home/jhan/workspace/intel-AMX/exec/pr5666-intel-amd-20261201'
const R = '/home/jhan/workspace/intel-AMX/exec/results/pr5666-intel-amd-20261201/delphi-3b35'
const X = '/home/jhan/workspace/intel-AMX/exec'
const DRAFT = `${W}/reply/reply-draft.md`

const CTX = `
CONTEXT. tron is an inference program (GitHub positron-ai/tron). Its draft PR 5666 gives two stack arrays of the CPU attention code (s_pages and dot_q) a constant offset inside a 4096-byte memory page, because the AMD CPU (EPYC 9654) is about 2 % slower when s_pages starts 0 to 640 bytes after a page boundary. A reviewer comment (https://github.com/positron-ai/tron/pull/5666#issuecomment-7321862151, 2026-12-01 18:56 UTC) asks:

"libtron is 1 binary and it runs at both Intel and AMD machines. The gist of this PR claims the problem of perf regression on AMD machine is because some function's local data are not placed at premium memory location. However AMD and Intel are generally compatible, do we have measurement indicating the same data were placed at different memory location between Intel and AMD? And Intel location is premium from speed perspective?"

The coordinating session measured on the Intel test machine today and wrote a draft reply: ${DRAFT}. It will be posted as a GitHub comment on the PR. Two places of the draft are still open and marked with double square brackets ([[NIGHTLY_OFF]] and [[OPEN_INTEL]]): their runs are not finished. Do not report them as defects.

SOURCES.
- The record of today's work: ${W}/README.md (design, rule, state table with every result). Results: ${R} (A1-look1.json, A2-look1.json, S1-scan.json, B1-look1.json, B2-look1.json, B3-look1.json, LQ-31001.json, LQ-31101.json, LQ-31201.json, l2/sp/*.positions.json, l2/*.txt run records, rt-results.txt).
- Evidence reports of sub-agents with sources: ${W}/evidence/read-amd.txt, read-intel.txt, read-peer.txt, read-pr.txt, read-cpu.txt, read-mechanics.txt, and verify-*.json.
- AMD records: ${X}/amd-fix-20261128/README.md, ${X}/amd-regress-20261127/README.md, ${X}/results/amd-fix-20261128/array-address-check.txt, ${X}/results/amd-mech-20261130/andoria-b1a3/v1-G-8pairs-c.txt, ${X}/amd-mech-20261130/README.md (a peer session edits this file now; cite its rows by time).
- The PR description: ${W}/evidence/pr5666-body-20261201.md. Earlier replies on the PR: gh api repos/positron-ai/tron/issues/5666/comments --paginate (GET only).

RULES FOR YOU.
- Read only. Do not edit the draft or any other file, except files of your own under ${W}/reply/check/ (create the folder if needed). Do not log in to any machine (no ssh). Do not post anywhere (no gh write call). Never use cd in a shell command (a hook prints a file list): use absolute paths. Shell commands are pinned to 6 CPUs: keep them light.
- Ground every finding in the draft text (quote the sentence) and in a source (path and line, row time or JSON key).
- Your final answer is data for the coordinator. Be exact. Do not pad it.
`

const SCHEMA = {
  type: 'object',
  properties: {
    verdict: { type: 'string', enum: ['ready', 'ready_after_small_fixes', 'not_ready'] },
    summary: { type: 'string', description: 'At most 8 sentences.' },
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          severity: { type: 'string', enum: ['wrong_fact', 'overclaim', 'missing', 'unclear', 'style', 'note'] },
          quote: { type: 'string', description: 'The sentence or cell of the draft.' },
          problem: { type: 'string' },
          evidence: { type: 'string', description: 'Source with path and locator, and the value found there.' },
          fix: { type: 'string', description: 'The corrected sentence, ready to paste.' },
        },
        required: ['severity', 'quote', 'problem', 'fix'],
      },
    },
    checked_ok: { type: 'array', items: { type: 'string' }, description: 'Claims that you checked and confirmed, one line each with the source.' },
  },
  required: ['verdict', 'summary', 'findings', 'checked_ok'],
}

const LENSES = [
  {
    key: 'facts',
    prompt: `${CTX}
YOUR TASK: adversarial fact check. Go through the draft sentence by sentence and table cell by table cell. For every number, name, date, verdict and causal statement, find the source and compare. Recompute numbers from the JSON files and run records where you can (python3 -B, small scripts under ${W}/reply/check/). Check in particular:
- the five rows of the offsets table: the AMD values against ${X}/results/amd-fix-20261128/array-address-check.txt and the address checks that ${W}/evidence/verify-mechanics.json and read-amd.txt name (which machine, which file by sha256), and the Intel values against ${R}/l2/sp/*.positions.json; is each Intel file the same file (sha256) as the AMD one; do "280 to 311 readings of 50 or 51 worker threads" hold for exactly the five rows;
- the speed table: +2.44 % (+1.58 % to +3.29 %) from the 8 pairs of v1-G-8pairs-c.txt in percent of side B; -0.13 % (-0.90 % to +0.65 %) from LQ-31001.json; +0.22 % (-0.35 % to +0.79 %) from LQ-31201.json; 3.22 % (+2.90 % to +3.54 %) from the AMD records (which machine, how many passes, which two arms);
- the scan sentence (0.9 % to 1.9 % on AMD: which build, machine and reference level; -0.01 % on Intel: which points are in and out);
- 4.8 % of the key tokens with AMX on (recompute from one l2/logs/*.attnstats file of a run of comparison 31201);
- +0.53 us and +3.92 us (peer README row of 2026-12-01 13:32);
- the definition of the limit (2.6 us over 221.8 us = 1.17 %), and "The rule was fixed before the runs" (README of today: is each rule fixed in a section that is dated before its runs?);
- "19 of 19 stored positions" and "one test program prints the same offsets on an AMD machine and on the Intel machine" (which AMD machine? is the wording exact?);
- every statement about what the description says (quote check against the PR description);
- the load statement of the folded section.
Default to a finding when the source does not carry the statement as written.`,
  },
  {
    key: 'reader',
    prompt: `${CTX}
YOUR TASK: read the draft as the commenter. The commenter is a senior engineer who knows CPUs and doubts the premise of the PR. Answer:
1. Does the draft answer both questions directly and early (same data at different locations on Intel and AMD? is the Intel location a faster one)? Is the first paragraph enough for a reader who stops there?
2. Which objections would this reader still raise? For each: is the answer in the draft, in the record (${W}/README.md), or nowhere? Think of: different programs or loads on the two machines; one engine against two; 4 pairs against 8; a limit that looks chosen after the fact; the tool that reads registers; whether "does not react" is too strong for an interval of -0.9 % to +0.7 %; whether the nightly machines were measured; whether AMX hides the effect on Intel; whether an Intel-specific slow layout exists (the record has an open observation: 2 slow runs of 43 at one layout); whether the reply hides anything unfavourable.
3. Does any sentence claim more than the data carry (overclaim), or state a mechanism as known?
4. Is anything in the draft likely to be misread? Is anything missing that the record holds and that this reader needs? Is anything in it that this reader does not need (the earlier guidance of the PR author for replies: the simplest answer and the shortest explanation; no promise of later work; no tracking issue)?
5. Does the draft contradict the PR description, an earlier reply on the PR, or the newest rows of the peer record ${X}/amd-mech-20261130/README.md?
Give concrete rewritten sentences for every finding.`,
  },
  {
    key: 'plain',
    prompt: `${CTX}
YOUR TASK: language and form check. The PR author's rules for prose are in /home/jhan/.claude/skills/plain-english/SKILL.md (read it; use its Check mode). Also check the form for GitHub:
- Rule by rule: idioms or uncommon words; more than one claim per sentence; long sentences; paragraphs with several points; citations ([RefN] must follow a sentence, and every reference must be used and defined); numbers without unit or meaning; the Short version (at most three sentences, readable alone); every term, code name, abbreviation and statistic defined at first use or in "Words used here" (the project's term list is in /home/jhan/workspace/intel-AMX/CLAUDE.md).
- Terms that the earlier replies on this PR fixed and that this draft should reuse with the same meaning (read the earlier replies with gh api, GET only): for example "Premium location", "AMD CPU, Intel CPU", "offset", "layer time", "dotter loop".
- GitHub Markdown: a newline inside a paragraph renders as a line break in comments, so every paragraph and list item must be one line; tables need a header separator row and equal cell counts; a blank line must follow <summary> lines and precede </details>; characters that GitHub may read as markup (for example a leading "+" or "-" in table cells, "#5022" as an issue link, underscores, tildes, "<" and ">"); headings inside a comment.
- Words that grade things down ("only", "merely", "just", "I accept") and apologies: the PR author does not want them in replies.
- Count the words of the visible part (outside <details>) and of the whole comment.
Return every violation with the exact phrase and a corrected phrase.`,
  },
  {
    key: 'consistency',
    prompt: `${CTX}
YOUR TASK: consistency with what is already public on the PR and with the peer session's newest findings.
1. Read the PR description and all earlier comments and replies of PR 5666 (gh api, GET only). List every number and term that the draft shares with them (layer times in us, percents, offsets, machine names, the names of builds, "half of the nightly loss", the cells) and check that the draft does not contradict them. Where the draft uses another number for the same thing (for example 2.4 % against 4.7 us or 4.60 us or 5.40 us), say whether a reader can see why.
2. Read the newest state rows and sections of ${X}/amd-mech-20261130/README.md (the peer session's work on the cause; check the file time with date -u -r). Does any sentence of the draft conflict with a result there, or lean on a reading that the peer has withdrawn? Is the sentence on the prefetch request exact (which build, which offsets, which numbers, which verdict words)? Is "The mechanism is not identified yet, and that investigation continues" true at the newest row?
3. The draft says what "the description says". Check the quote and the reading.
4. The earlier replies used references to local files with the phrase "a local file of the PR author, in no repository". Check that every reference of the draft names a file that exists and holds what the draft says it holds (open each).
5. Is there any statement in the draft that will be stale within a day because the peer session is still running tests? Propose wording that stays true.
6. Comment 7321713778 (18:52 UTC, four minutes earlier) repeats an older request for a general placement solution. Does this draft need a sentence on it, or would that mix two threads? Give your reasoning in two sentences; the coordinator decides.`,
  },
]

const results = await parallel(LENSES.map(l => () =>
  agent(l.prompt, { label: `check:${l.key}`, phase: 'Check', schema: SCHEMA }).then(r => ({ key: l.key, result: r }))))
const out = {}
for (const r of results.filter(Boolean)) out[r.key] = r.result
const missing = LENSES.map(l => l.key).filter(k => !out[k])
if (missing.length) log(`Checks without a result: ${missing.join(', ')}`)
return out

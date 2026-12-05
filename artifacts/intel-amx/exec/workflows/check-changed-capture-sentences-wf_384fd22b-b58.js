export const meta = {
  name: 'check-changed-capture-sentences',
  description: 'Check the page sentences changed in this round against the read-outs, the record and the C source, then try to refute each finding',
  phases: [
    { title: 'Review', detail: 'three independent readers of the changed sentences' },
    { title: 'Verify', detail: 'one checking agent for each finding list tries to refute every finding' },
  ],
}

const SCR = '/tmp/claude-0/-home-jhan-workspace-intel-AMX-muse-glimmer/62013e3d-656a-4524-adf5-03b755751b4e/scratchpad'
const X = '/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203'
const R = '/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35'

const COMMON = `
You review text of an HTML result page of an engineering investigation. You only read files. Rules for your own work:
- Do NOT edit, create or delete any file outside your own scratch notes. Do NOT run ssh or any command on another machine. Do NOT run the page generator and do NOT run a print check. Do NOT use the network.
- Never use "cd" in a shell command. Use absolute paths. Never search the whole file system: stay inside the paths given here.
- Every statement of yours needs a source that you opened yourself: file path plus line number, JSON key or table row. If you cannot check a thing, say "not checked" and why.

Files:
- ${SCR}/rev3/changes.txt : THE SCOPE. 52 changes of the page text made in this round. For each change the old line(s) and the new line(s). Only the NEW lines are under review. The old lines are context.
- ${SCR}/rev3/page-after.txt : the whole page as text after the changes (one paragraph, list item or table row for each line). Lines 1 to about 160 are part 1 (it ends with the line "End of part 1"). The rest is part 2, the record.
- ${X}/intel-capture.md : the record of the capture on the Intel CPU, written by another session (the page quotes it and reads its numbers).
- ${X}/amd-capture.md : the record of the capture on the AMD CPU.
- ${R}/hello-cap3/kvcap-readout.json and kvcap-readout.txt : read-out of the C program under the copy load, compared between processes (measures.<1088|2816>.<key>: slow, fast, slow_mean, fast_mean, yardstick, word, main).
- ${R}/hello-cap3/kvpair-readout.json, kvpair-readout.txt, kvpair-readout-posthoc.json, kvpair-readout-posthoc.txt : the pair runs (both places inside one process), by the rule and outside the rule.
- ${R}/tron-cap/icap-readout.json and icap-readout.txt : read-out of the capture on tron (the inference program under test).
- ${R}/hello-cap/ : read-outs of the long C program without load threads.
- ${X}/hello/kvmini4_load6.c : the C program of the capture under the copy load.
- ${X}/icap/events-gnr.txt : the events of the capture. /home/jhan/workspace/ai-runs/intel-perfmon-events-20261204/gnr-core/graniterapids_core.json : the event list of the Intel CPU.
- ${X}/report/part11.py, ${X}/report/part2_7cd.py, ${X}/report/report_text.py : the code that writes these texts (read only).

Conventions of the page that are decided and are NOT findings:
- "K-row read" means ONE load of K-row data on the whole page. The counters are given "for each 1,000 K rows read (4 loads each)". The capture record uses "K-row read" for the 4 loads together; the page says so where it quotes the record.
- W is the softmax array of the C program. S is the score array. Q holds the query copies. The query row source (code name qsrc) is a heap array.
- "the capture tool" is perf. "slow place / fast place" of the copy-load capture: W at offset 2,560 against 1,088.
- Part 1 must fit two printed US Letter pages and has no free line. So a fix for a sentence of part 1 must not be longer than the sentence it replaces. Say the character count of a proposed part-1 text.
- The user's writing rules (skill plain-english, already in your context through CLAUDE.md): no idioms, one claim per sentence, short sentences, numbers with units and meaning, terms defined at first use, estimates marked "est.", no semicolons.
- Texts quoted word for word from a record or a read-out are not under review, but a page sentence that describes them is.

Report only real defects of the NEW lines: a wrong number, a claim that is wider than its data, a contradiction with another place of the page, a term without a definition, a sentence that a first-time reader must guess at. Do not report taste. Do not repeat a point for every occurrence: one finding with all places. If you find nothing in an area, say which areas you checked without a finding.`

const FINDINGS = {
  type: 'object',
  properties: {
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          id: { type: 'string' },
          severity: { type: 'string', enum: ['major', 'minor', 'note'] },
          where: { type: 'string', description: 'change number of changes.txt and line number of page-after.txt' },
          quote: { type: 'string', description: 'the exact words under review' },
          problem: { type: 'string' },
          evidence: { type: 'string', description: 'file, line or JSON key, and the values read there' },
          fix: { type: 'string', description: 'the proposed text, word for word' },
        },
        required: ['id', 'severity', 'where', 'quote', 'problem', 'evidence', 'fix'],
      },
    },
    checked_without_finding: { type: 'array', items: { type: 'string' } },
  },
  required: ['findings', 'checked_without_finding'],
}

const VERDICTS = {
  type: 'object',
  properties: {
    verdicts: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          id: { type: 'string' },
          real: { type: 'boolean' },
          confidence: { type: 'string', enum: ['high', 'medium', 'low'] },
          reason: { type: 'string', description: 'what you opened yourself and what it showed' },
          better_fix: { type: 'string', description: 'empty when the proposed fix is right; otherwise the better text, word for word' },
        },
        required: ['id', 'real', 'confidence', 'reason', 'better_fix'],
      },
    },
  },
  required: ['verdicts'],
}

const LENSES = [
  {
    key: 'numbers',
    prompt: `${COMMON}

YOUR LENS: numbers and claims against the data. Go through changes.txt change by change. For every number, count, range, percent, word of the rule ("differs", "no difference", "not resolved"), counter name, event name, section number of a record, and every statement about what the C program or the capture does, open the source and compare. Recompute derived values yourself with a small script (sums, differences, percents, ranges, counts of runs). Check in particular:
- the sums of the two or three read counters (ctr_l1_hit, ctr_l1_miss, ctr_fb_hit) and the statement that they split the reads;
- the statement that the program writes every line of the arrays S, Q and W before it reads it in each visit (read the C source), and the statement on the query row source;
- every TLB statement: which events the capture counted (events-gnr.txt), the values and words of all TLB measures at both places, and whether "counts reads" and "stores were not counted" hold for the tron capture and for the C program capture;
- the statements on the kernel limit of the sample rate and on a repeat of the pair runs against section 15.10 of the capture record;
- the statements on build E (commit, what it reads from its environment, generated tokens) against both capture records;
- the statement on the yardstick, its relative parts and floors, against sections 4.2 and 4.3 of the capture record and against the yardstick values in the JSON;
- the counts of runs (2, 4, 6 runs for each side; 3 groups, 2 forms; 48 and 52 runs; 18 trial runs).
Use ids N1, N2, ...`,
  },
  {
    key: 'reader',
    prompt: `${COMMON}

YOUR LENS: the first-time reader and the writing rules. Read part 1 of page-after.txt (up to the line "End of part 1") once as an engineer who has never seen the project. Then read every NEW line of changes.txt in its place in page-after.txt (read some lines before and after it). Report where a new sentence breaks a writing rule in a way that costs understanding, where a term is used before it is defined or with two meanings, where a pronoun has no clear owner, where a number has no unit, and where a new sentence of part 1 cannot be understood without part 2. Check that every new sentence says the same thing as the other places of the page that state the same fact (search page-after.txt for the same numbers and terms). Remember the length rule for part 1. Use ids E1, E2, ...`,
  },
  {
    key: 'logic',
    prompt: `${COMMON}

YOUR LENS: conclusions that are wider than their data. The user leans to the view that a TLB miss causes the delay on the AMD CPU, and expects that the Intel CPU does not show the effect. The page must not overstate or understate what the captures show. For each NEW line of changes.txt that draws a conclusion ("So ...", "does not show", "not tested", "not confirmed", "agrees with", "an observation", "no TLB measure differs", "held", "failed"), decide whether the data and the method support exactly that conclusion: which runs, how many, compared how, with which limits. Check the reasoning of the changed hypothesis paragraph (the one that starts "Hypothesis, tested on ...") step by step: the 62 reads, which counters would see an array that left the first-level cache, what happens for an array that is written first, and whether the proposed test would decide it. Check whether part 1 (answer row 4, the heading of finding 3 and its Intel bullet) and part 2 say the same about the TLB on the Intel CPU and about the stores, and whether the statement on the AMD stores (0.82 % against 0.26 %) is placed so that a reader does not take the Intel result as covering stores. Check that the page nowhere says or implies that the cause of the larger AMD loss is found. Use ids L1, L2, ...`,
  },
]

const results = await pipeline(
  LENSES,
  lens => agent(lens.prompt, { label: `review:${lens.key}`, phase: 'Review', schema: FINDINGS }),
  (review, lens) => {
    if (!review || !review.findings || review.findings.length === 0) return { lens: lens.key, findings: [], verdicts: [], checked: review ? review.checked_without_finding : [] }
    return agent(`${COMMON}

YOUR TASK: another agent reviewed the changed sentences with the lens "${lens.key}" and reported the findings below. Try to REFUTE each finding. Open every source yourself and recompute every number. A finding is real only when the page text is wrong, wider than its data, contradicts another place of the page, or cannot be understood by a first-time reader. A finding is not real when the page already says the point close by, when the reviewer misread the data or the code, or when it is a question of taste. If a finding is real but its proposed fix is wrong, too long for part 1, or not exact, give a better fix word for word. Give one verdict for every finding id.

FINDINGS (JSON):
${JSON.stringify(review.findings, null, 1)}`, { label: `verify:${lens.key}`, phase: 'Verify', schema: VERDICTS })
      .then(v => ({ lens: lens.key, findings: review.findings, verdicts: v ? v.verdicts : null, checked: review.checked_without_finding }))
  }
)

return { results: results.filter(Boolean) }

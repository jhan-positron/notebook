export const meta = {
  name: 'check-count-queue-texts',
  description: 'Independent check of the page texts on the last queue (count of slow starts, nightly layout at two stack positions) against its read-out, then an attempt to refute each finding',
  phases: [
    { title: 'Review', detail: 'two independent readers: numbers against the frozen read-outs, conclusions and the first-time reader' },
    { title: 'Verify', detail: 'one checking agent for each finding list tries to refute every finding' },
  ],
}

const SCR = '/tmp/claude-0/-home-jhan-workspace-intel-AMX-muse-glimmer/62013e3d-656a-4524-adf5-03b755751b4e/scratchpad'
const X = '/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203'
const F = SCR + '/rev6/frozen'

const COMMON = `
You review text of an HTML result page of an engineering investigation. You only read files. Rules for your own work:
- Do NOT edit, create or delete any file outside your own scratch notes (put notes under ${SCR}/rev6-notes-<your lens>/). Do NOT run ssh or any command on another machine. Do NOT run the page generator and do NOT run a print check. Do NOT use the network.
- Never use "cd" in a shell command. Use absolute paths. Never search the whole file system: stay inside the paths given here.
- Every statement of yours needs a source that you opened yourself: file path plus line number, JSON key or table row. If you cannot check a thing, say "not checked" and why.
- Read ONLY the frozen copies named below for the values of the page.

The page text under review: ${SCR}/rev6/page-c.txt (the whole page as text, one paragraph, list item or table row for each line; a table row has its cells joined with " | "). Lines 1 to 151 are part 1 (it ends with the line "End of part 1"). The rest is part 2, the record. Section headings start a line, for example "5.15 Slow starts with 4 users, and a count of them by layout".
The lines that are new since the last reviewed page text are listed in ${SCR}/rev6/changes-aq7.txt (11 changes, OLD and NEW lines with the line numbers of page-c.txt). Change 1 and the last line of change 4 are time stamps and are not under review. ONLY these changed lines are in scope, together with the sentences of the page that they must agree with. Another workflow reviews the rest of the page.

Background. tron is the inference program under test. AMX is an instruction set of the Intel CPU. With AMX on, the AMX code handles about 96.3 % of the key tokens and has five work arrays (Q, T, S, P, O). The "switch build" (arm YB in the files) is a test build with one offset switch for each of the five arrays. It is not committed, and no product code is changed. An offset is the start address of an array modulo 4,096 bytes. A placement is one offset for each of the five arrays. The "second test of item 3" ran on the Intel machine delphi-3b35 in several queues. The ones that matter here (names of the design note in brackets):
- "second queue" (aq2): pair comparisons with 6 pairs for each user count. Its part G compares the layout of the nightly build (= "setting N": Q 3968, T 3008, S 512, P 1792, O 512) with the same layout at a second stack position (= "setting N2": Q 3968, T 704, S 2304, P 1792, O 2304).
- "the repeat" (aq4): 12 new pairs of setting N against setting N2 with 4 users.
- "confirmation queue" (aq5): 12 new pairs of placement 14 against placement 0, 4 users.
- "new queue of the count" (aq7): 20 rounds, each with one run of setting N2 and one run of setting N, 4 users, plus 3 reference runs (43 run lines). It is the LAST queue of the test. It ran 2026-12-05 02:14:36 to 02:56:15 UTC and was read at 02:57:07 UTC. Its results on the page are the subject of this review.
Names: cell T = 4 users, cell X = 16 users, cell H = the load of the reference runs. A "start" is one start of the engine with one run of the load. The page writes the words of the rules as: "same" = "no difference of the size that counts", "open" = "undecided", "differs" = "a difference of the size that counts".
Rule of a pair comparison: difference in percent of the second side for each pair. Interval = mean plus and minus a factor times the sd of the pair differences (sd with n-1; factor = t(0.9875, n-1) / sqrt(n): 1.2914 for 6 pairs, 0.7486 for 12 pairs, 0.5441 for 20 pairs). Layer time: "same" when the whole interval lies inside +-1.17 %, "differs" when it lies outside, else "open". Decode rate: the same with +-0.85 %.
Rule of the count of slow starts (written into the design note at 2026-12-05 01:54 UTC, before the first run of the queue aq7): base side = setting N, test side = setting N2. Limit of a queue = median layer time of the runs of its base side times 1.006. A slow start = a run of either side above the limit. Fisher's exact test with one side (more slow starts at the test side) on the two counts. Word "more slow starts at the test side" when p is at or below 0.05, else "not shown". The pairs of the queue aq7 get no word for their mean. No repeat: no further queue follows, whatever the word is.
The author's predictions for the queue aq7 (design note): setting N2 has 5 to 11 slow starts of 20 and setting N has 0 to 2, word "more slow starts at the test side". The reference runs span less than 1.17 %. The mean of N minus N2 lies between -0.8 and 0 % (a read-out without a rule).

Frozen files with the data and the rules (all under ${F}/):
- aq-slow-aq7-readout.json and aq-slow-aq7-readout.txt : read-out of the queue aq7. Keys: count (limit, median, test and base with n and slow, p), part (layer, rate, kernel with first = setting N2 and second = setting N, d = pair differences in percent of the second side, mean, sd, lo, hi, factor), references, word, valid, complete, runs_listed, runs (one entry for each run: layer_us, tps, load, amx_share, pass, cell), groups, sides.
- aq-g2-readout.json : read-out of the repeat. Key part_g2 = the 12 pairs of the queue aq4 (first = setting N, second = setting N2). Key old = the 6 pairs of part G of the queue aq2 with 4 users (first = setting N, second = setting N2).
- aq-readout.json : read-out of the first queue, the sampled runs, the second queue and the queue of the second pass (keys part_a .. part_g, runs, ...).
- aq-slow-aq5-readout.json : the count of slow starts on the confirmation queue.
- look-20261205-0257-after-aq7.txt : the look at the machine after the queue.
- intel-queue.md : the design note (a copy). Useful headings: "### Count of slow starts (queues aq5 and aq7): what was seen, reason and rule", "### Results of the count of slow starts, queue aq5", "### Results of the count of slow starts, queue aq7", and the paragraph that starts "**A look outside the rule at the single runs of the queue aq7".
Other files that you may read (they do not change): ${X}/aq-slow.py, ${X}/aq-readout.py, ${X}/aq-g2.py (read-out code), ${X}/README.md (record of the task; its last rows concern the queue aq7 and the release of the machine).
For the paragraph of section 12 (change 10) only: ${SCR}/rev4/journal-dump.txt holds the findings and verdicts of the second check workflow (ids C1 to C5, P1 to P10, K1 to K16), and /home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/62013e3d-656a-4524-adf5-03b755751b4e/subagents/workflows/wf_384fd22b-b58/journal.jsonl is the journal of the check of the 52 changes of the capture texts (large lines: read it with a small script, do not print whole lines).
The page code under ${X}/report/ is a pointer only, never proof.

Conventions of the page that are decided and are NOT findings:
- Part 1 must fit two printed US Letter pages and has no free line. So a fix for a sentence of part 1 must not be longer than the sentence it replaces. Give the character count of a proposed part-1 text and of the text that it replaces.
- The user's writing rules (skill plain-english, already in your context through CLAUDE.md): no idioms, one claim per sentence, short sentences, numbers with units and meaning, terms defined at first use, estimates marked "est.", no semicolons.
- Texts quoted word for word from the design note or a read-out are not under review, but a page sentence that describes them is.
- The list "Words used here" is printed at the start of part 2. Part 1 keeps it folded.
- The page says in section 12 that a third check workflow was still running when this version was made. That is true and is not a finding.

Report only real defects: a wrong number, a claim that is wider than its data, a contradiction with another place of the page or with the record, a term without a definition, a sentence that a first-time reader must guess at. Do not report taste. Do not repeat a point for every occurrence: one finding with all places. If you find nothing in an area, say which areas you checked without a finding.`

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
          where: { type: 'string', description: 'line number(s) of page-c.txt, or the heading of the design note' },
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

YOUR LENS: numbers against the data. Recompute with a small script from the frozen JSON files, and compare with every changed line:
- Section 5.15, the paragraph and the table of the new queue (lines 898 to 901): 43 of 43 runs, the read time, "No run is void", the span of the three reference runs (0.60 %) and that the queue is not noisy, the three load ranges, the 20 layer times of each side in the order of the rounds (to 2 decimals), which values are slow starts by the limit, the counts 0 of 20 and 2 of 20.
- Line 902: the limit 228.03 us and the median 226.67 us of the base side, the p value of Fisher's exact test with one side (compute it yourself from the counts: the chance of a count at least as high at the test side), the word.
- Line 903: the mean of the pair differences and its interval (-0.17 %, -0.38 to +0.03 %), the direction of the difference, the factor for 20 pairs.
- Line 904 (the look outside the rule): "7 of the 20 starts of the nightly layout lie above the highest start of the nightly layout at the second stack position (227.28 us)" and the seven values.
- Line 905 (three queues): the mean of the pair differences "nightly layout minus second stack position" in percent of the second stack position for the queue aq2 (6 pairs, key old of aq-g2-readout.json), the repeat (12 pairs, key part_g2) and the new queue (20 pairs, key part of aq-slow-aq7-readout.json, where the sides are stored in the other order), the value over all 38 pairs and its sd. Is it right to call the queue aq2 "the second queue" and the queue aq4 "the repeat" here (compare with how the page names them elsewhere)?
- Line 906 ("What the counts say"): every count.
- Part 1, line 141: "about 1.12 % higher", "7 of 18 starts against 0 of 18", "20 new pairs", "0 of 20 against 2 of 20". Line 144: "19 predictions failed" against the list of section 9 (line 5171 and the lines around it: count the failed predictions that section 9 names, and say how the page reaches 19).
- Lines 412 to 417 (the table of the numbers of part 1): each value and its source key.
- Line 471 (the long form of the bullet of finding 4 in part 2): the part of it that is new, against the data.
- Section 5.19, line 1090 and lines 1116 to 1118: "22 of the 27", "11 of these", "18 of 27 held, 9 failed" (count the rows of the table and their words; compare the times of the predictions in the design note with the run times), the three new rows (result and word held or failed, against the prediction texts of the design note). The third new row gives "+0.18 %" for "the nightly layout minus the second stack position": recompute it and say in percent of which side.
- Line 5171 (section 9): the part on the second test of item 3: does it list the two new failed predictions with the right numbers?
- Line 5301 (section 12): the counts of the two finished check workflows (52 changes, 27 findings, 22 confirmed. 31 findings, 30 confirmed, 1 refuted) against the two journals named above.
- Line 5348 ([Ref19]): does the reference name the read-out files of the queue aq7, and do the named files exist under ${X}/../results/intel-amd-followup-20261203/delphi-3b35/ (list that folder, read only)?
- The design note (frozen copy), section "### Results of the count of slow starts, queue aq7" and the paragraph "A look outside the rule at the single runs of the queue aq7": every number against the frozen read-out (the chance 0.0042 that the 7 slowest of 40 starts all fall on one given side of 20: compute it as C(20,7)/C(40,7)). Report a contradiction between the design note and the page.
Use ids A1, A2, ...`,
  },
  {
    key: 'conclusions',
    prompt: `${COMMON}

YOUR LENS: conclusions that are wider than their data, consistency, and the first-time reader. Check in the changed lines (section 5.15 lines 898 to 906, part 1 lines 141 and 144, line 471, section 5.19 lines 1090 and 1116 to 1118, section 9 line 5171, section 12 line 5301):
- For each sentence that draws a conclusion ("not shown", "do not show", "stay an observation that the new runs did not repeat", "So the new runs give no sign that the second stack position is the slower layout", "so the three queues do not show one slower layout", "Not explained", "Chance can give that", "A property that differs between the queues can give it too", "These runs do not tell the two apart", "The cause of a slow start is not known", "held", "failed"): do the data and the method support exactly that conclusion? Is any sentence wider than its data, or weaker than the data allow?
- "not shown" is the word of a test with one side that looked for MORE slow starts at the second stack position. The new queue has 0 slow starts there and 2 at the nightly layout. Does the page say anywhere that the layouts are equal, or that the second stack position is faster, or anything else that the rule does not give? The mean of the pairs has no rule: is it marked so everywhere it appears?
- Choices made after data were seen: the count of slow starts was thought of after single runs of earlier queues were seen, its limit of 1.006 was chosen on stored runs, the look at the 7 highest starts was made after the runs were read, and each later queue was chosen after the earlier one was read. Does the page say each of these plainly at the place where the result is given? Is any such look presented as if it were a planned test?
- Part 1, line 141, read without part 2: "Some starts with 4 users have a layer time about 1.12 % higher. In the stored runs the nightly layout at the second stack position had them more often (7 of 18 starts against 0 of 18). 20 new pairs do not show that: 0 of 20 against 2 of 20." Can a first-time reader follow which side each count belongs to, what "stored runs" and "new pairs" are, and that the cause is not known? Does the line agree with section 5.15? Does it stand in a contradiction with the heading of finding 4 (line 137) or with answer row 3 (line 111)?
- Consistency between the page and the design note (frozen copy): the section "### Results of the count of slow starts, queue aq7" and the paragraph "A look outside the rule at the single runs of the queue aq7". Name each pair of sentences that a reader can take as a contradiction. Note: the bullet "Not explained" of that paragraph was changed after the frozen copy of the design note was made only if you see the words "Corrected 2026-12-05 03:04 UTC" in it. Check that its corrected form and the page say the same.
- The three failed or held predictions of the new queue (lines 1116 to 1118): is each word fair to the prediction as the design note has it? Line 1090: is the sentence on when the predictions were written true for the three new ones (the design note gives the time of the rule and the predictions, and the README.md or the design note gives the start time of the queue)?
- Section 12, line 5301: is each sentence true and clear to a first-time reader (which check read which text, what "third check" means beside the "second check" of the next paragraph, what is not checked by an independent reader)? Note that this review of yours is not named in that paragraph: say whether the paragraph then tells the reader something false about what was checked.
- Writing rules that cost understanding in the changed lines: a term used before its definition ("stack position", "nightly layout", "slow start", "stored runs", "the new queue", "the second queue", "the repeat"), a pronoun without a clear owner, a number without a unit, a label of the records used as a plain word outside a quote ("setting N2", "cell T", "aq7").
Use ids B1, B2, ...`,
  },
]

const results = await pipeline(
  LENSES,
  lens => agent(lens.prompt, { label: `review:${lens.key}`, phase: 'Review', schema: FINDINGS }),
  (review, lens) => {
    if (!review || !review.findings || review.findings.length === 0) return { lens: lens.key, findings: [], verdicts: [], checked: review ? review.checked_without_finding : [] }
    return agent(`${COMMON}

YOUR TASK: another reviewer (lens "${lens.key}") reported the findings below on the changed lines of page-c.txt. Try to REFUTE each one. Open the page text and the frozen files yourself, and recompute every number that a finding rests on. A finding is real only when the page text is wrong, wider than its data, in contradiction with another place, or cannot be followed by a first-time reader. A finding is not real when the reviewer misread the page, used a wrong file or key, asks for taste, or asks for text that part 1 has no room for (a part-1 fix must not be longer than the text it replaces). For each finding give a verdict with what you opened and what it showed. When the finding is real and its proposed fix is wrong, too long or not plain English, write a better fix word for word.

FINDINGS (JSON):
${JSON.stringify(review.findings, null, 1)}`, { label: `verify:${lens.key}`, phase: 'Verify', schema: VERDICTS })
      .then(v => ({ lens: lens.key, findings: review.findings, verdicts: v ? v.verdicts : null, checked: review.checked_without_finding }))
  }
)

return results
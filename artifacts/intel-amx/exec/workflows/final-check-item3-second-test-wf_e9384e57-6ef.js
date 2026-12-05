export const meta = {
  name: 'final-check-item3-second-test',
  description: 'Final check of the sections of the second test of item 3 that no reviewer has read yet (second pass, repeat, confirmation runs, slow starts, predictions, part 1) and of the sentences changed after the last review, then an attempt to refute each finding',
  phases: [
    { title: 'Review', detail: 'three independent readers: numbers of the new results, the fixes of the last review, conclusions and the first-time reader' },
    { title: 'Verify', detail: 'one checking agent for each finding list tries to refute every finding' },
  ],
}

const SCR = '/tmp/claude-0/-home-jhan-workspace-intel-AMX-muse-glimmer/62013e3d-656a-4524-adf5-03b755751b4e/scratchpad'
const X = '/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203'
const F = SCR + '/rev5/frozen'

const COMMON = `
You review text of an HTML result page of an engineering investigation. You only read files. Rules for your own work:
- Do NOT edit, create or delete any file outside your own scratch notes (put notes under ${SCR}/rev5-notes-<your lens>/). Do NOT run ssh or any command on another machine. Do NOT run the page generator and do NOT run a print check. Do NOT use the network.
- Never use "cd" in a shell command. Use absolute paths. Never search the whole file system: stay inside the paths given here.
- Every statement of yours needs a source that you opened yourself: file path plus line number, JSON key or table row. If you cannot check a thing, say "not checked" and why.
- Read ONLY the frozen copies named below for the values of the page. The live result folder and the live design note change while you work (one more queue is being read out). Do not judge the page by a file that is newer than the page text.

The page text under review: ${SCR}/rev5/page-b.txt (the whole page as text, one paragraph, list item or table row for each line; a table row has its cells joined with " | "). Lines 1 to 150 are part 1 (it ends with the line "End of part 1"). The rest is part 2, the record. Section headings start a line, for example "5.14 Confirmation runs of the placement with the highest mean of the two passes".

Background. tron is the inference program under test. AMX is an instruction set of the Intel CPU. With AMX on, the AMX code handles about 96.3 % of the key tokens and has five work arrays (Q, T, S, P, O). The "switch build" (arm YB in the files) is a test build with one offset switch for each of the five arrays. It is not committed, and no product code is changed. An offset is the start address of an array modulo 4,096 bytes. A placement is one offset for each of the five arrays. The "second test of item 3" ran on the Intel machine delphi-3b35 in these queues (names of the design note in brackets):
- "first queue" (aq): part A (score array S at 512 against 2,304, 6 pairs for each user count) and part B (the scan: 40 placements, one run each, against 8 runs of placement 0, for 4 and for 16 users). Complete.
- four "sampled runs" (aq2p). Complete.
- "second queue" (aq2): parts C to G, pair comparisons with 6 pairs for each user count. Complete.
- "queue of the second pass" (aq3): a second pass of the scan with 4 users (40 placements once more, 8 base runs of its own). Complete.
- "queue of the repeat" (aq4): 12 new pairs of part G with 4 users (the layout of the nightly build = setting N, against the same layout at a second stack position = setting N2). Complete.
- "confirmation queue" (aq5): 12 new pairs of placement 14 (the placement with the highest mean of the two scan passes with 4 users) against placement 0, 4 users. Complete. A second stage with 16 users (aq6) runs only when the rule asks for it. The rule did not ask for it, so it never ran.
- "new queue of the count" (aq7): 20 pairs of setting N2 against setting N, for a count of slow starts. It was RUNNING when this page text was made. The page says "No read-out yet" for it. Its results are OUT OF SCOPE. The text that explains its rule IS in scope.
Names: cell T = 4 users, cell X = 16 users, cell H = the load of the reference runs. The page writes the words of the rules as: "same" = "no difference of the size that counts", "open" = "undecided", "differs" = "a difference of the size that counts".
Rule of a pair comparison: difference in percent of the second side for each pair. Interval = mean plus and minus a factor times the sd of the pair differences (sd with n-1; factor 1.2914 for 6 pairs, 0.7486 for 12 pairs). Layer time: "same" when the whole interval lies inside +-1.17 %, "differs" when it lies outside, else "open". Decode rate: the same with +-0.85 %. Kernel time: no rule.
Rule of the confirmation runs: the words as above from the 12 new pairs alone, plus a second word for the layer time: "a small difference is confirmed" when the first word is "same" or "open" and the whole interval lies above 0, "not confirmed" when the interval holds 0 or lies below it. Stage 2 (16 users) runs only with "differs" or "a small difference is confirmed".
Rule of the count of slow starts: limit of a queue = median layer time of the runs of its base side times 1.006. A slow start = a run of either side above the limit. Fisher's exact test with one side on the two counts. Word "more slow starts at the test side" when p is at or below 0.05, else "not shown".

Frozen files with the data and the rules (all under ${F}/):
- aq-readout.json : read-out of the first queue, the sampled runs, the second queue and the queue of the second pass. Keys: part_a, part_b, part_b2 (second pass), second_pass, part_c .. part_g (each with cells T and X; layer, rate, kernel with d = pair differences, mean, sd, lo, hi, factor, word, first, second, mean_first, mean_second), scan_cells, references, references_c, references_3, exploring, positions, positions_check, runs (one entry for each run: layer_us, tps, wq_cpu, load, amx_share, threads_seen, pass, cell), aq_runs, aq2_runs, aq3_runs.
- aq-g2-readout.json and aq-g2-readout.txt : read-out of the repeat (keys part_g2, old, all, sides, references, plan, runs).
- aq-p14-readout.json and aq-p14-readout.txt : read-out of the confirmation runs by the rule of the mean (keys part, sides, second_word, stage2_runs, references, plan, runs).
- aq-slow-aq5-readout.json and aq-slow-aq5-readout.txt : the count of slow starts on the runs of the confirmation queue (keys count, part, sides, references, word).
- intel-queue.md : the design note (a copy). It holds the rules, each with the time at which it was written, the predictions, and the result sections of every queue but the new queue of the count. Useful headings: "### Repeat of part G with 4 users (queue aq4): reason and rule", "### Confirmation runs of placement 14 (queues aq5 and aq6): reason and rule", "### Count of slow starts (queues aq5 and aq7): what was seen, reason and rule", "### Results of the repeat of part G with 4 users, queue aq4", "### Results of the confirmation runs of placement 14 with 4 users, queue aq5", "### Results of the count of slow starts, queue aq5".
Other files that you may read (they do not change): ${X}/aq-readout.py, ${X}/aq-g2.py, ${X}/aq-p14.py, ${X}/aq-slow.py, ${X}/make-aq-spec.py, ${X}/make-p14-spec.py (read-out code and run-list code), ${X}/intel-capture.md and ${X}/amd-capture.md (records of the captures), ${X}/README.md (record of the task), ${X}/icap/events-gnr.txt, /home/jhan/workspace/ai-runs/intel-perfmon-events-20261204/gnr-core/graniterapids_core.json (the list of events that Intel publishes for this CPU model).
The page code under ${X}/report/ is still under edit. Use it as a pointer only, never as proof.

Conventions of the page that are decided and are NOT findings:
- Part 1 must fit two printed US Letter pages and has no free line. So a fix for a sentence of part 1 must not be longer than the sentence it replaces. Give the character count of a proposed part-1 text and of the text that it replaces.
- The user's writing rules (skill plain-english, already in your context through CLAUDE.md): no idioms, one claim per sentence, short sentences, numbers with units and meaning, terms defined at first use, estimates marked "est.", no semicolons.
- Texts quoted word for word from a record, the design note or a read-out are not under review, but a page sentence that describes them is.
- Values of the new queue of the count (aq7) and sentences that say "No read-out yet" for it are out of scope.
- The list "Words used here" is printed at the start of part 2. Part 1 keeps it folded.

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
          where: { type: 'string', description: 'line number(s) of page-b.txt' },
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
    key: 'new-numbers',
    prompt: `${COMMON}

YOUR SCOPE: the parts of page-b.txt that no reviewer has read yet. In part 2: section 5.13 (what the scan excludes, and its second pass), section 5.14 (confirmation runs), section 5.15 (slow starts: the observations on the stored runs, the rule in short, and the count on the confirmation queue), in section 5.16 the paragraph and the table on the repeat of the layout of the nightly build at two stack positions, in section 5.19 the rows on the second pass, the repeat, the confirmation runs and the count of slow starts, and the sentence above that table. In part 1: answer row 3 (line 111), the heading of finding 4 (line 137) and its bullets (lines 138 to 142).
YOUR LENS: numbers against the data. Recompute with a small script from the frozen JSON files:
- second pass: for each placement the mean of its two differences, the value that the mean of two passes excludes, the count of placements that are not excluded, the correlation of the two passes and its limit, the ranges "-0.56 to +1.02 %" of the single runs over both passes, the highest mean of two passes and its placement (14, +0.83 %), the reference runs of that queue;
- repeat: the 12 pair differences, mean, interval with the factor 0.7486, the words of layer time and decode rate, the sd of the single runs of each side, the value over all 18 pairs, the reference runs, the load;
- confirmation runs: the 12 pairs of placement 14 against placement 0 (means of both sides, difference, interval, first word, second word, the decision on stage 2), decode rate, kernel time, the reference runs, the load, the single runs of both sides;
- count of slow starts on the confirmation queue: the limit (median of the base side times 1.006), the counts of both sides, the p value of Fisher's exact test with one side, the word, and the sentence on the start that lies within 0.10 us of the limit (the counts and p with that start on the other side);
- the observations on the stored runs in section 5.15 (7 of 18 against 0 of 18, the means 228.75 us and 226.22 us, 1.12 %, the decode rate, "17 of 176 runs more than 0.7 % above their median", "0 of 104 with 16 users", the kernel time of the two groups): recompute what the frozen JSON files allow (the runs of the settings N and N2 are in aq-readout.json, part_g, and in aq-g2-readout.json), and compare the rest with the design note;
- section 5.19: every result and every word held or failed in the rows named above, against the data and against the prediction texts of the design note, and the counts in the sentence above the table ("19 of the 24", "8 of these", "17 of 24 held, 7 failed");
- part 1: every number and count of answer row 3, of the heading of finding 4 and of its bullets ("undecided in 6 of 14 pair comparisons", "12 new pairs each", "after 6 undecided pairs", "at most ... in a single run", the slow starts, "40 of its 64 possible places"), and the number of failed predictions that part 1 names (search part 1 for "predictions"), against part 2 and the data.
Use ids N1, N2, ...`,
  },
  {
    key: 'fixes',
    prompt: `${COMMON}

YOUR SCOPE: the sentences that changed after the last review. ${SCR}/rev5/changes-fixes.txt lists 35 changes (OLD and NEW sentences, with the line numbers of page-b.txt). Changes 1 and 10 are time stamps and are not under review. The last review reported 31 findings, and a second agent checked each one. All findings and verdicts stand in ${SCR}/rev4/journal-dump.txt (ids C1 to C5, P1 to P10, K1 to K16; where a verdict gives a "better_fix", that text counts). The line numbers in that file belong to an older page text, so find each place by its words.
YOUR LENS: is each fix right, complete and free of new defects?
- For each finding id: find the place in page-b.txt, and decide whether the new text removes the defect. Name every finding that is not fixed, fixed in one place only, or fixed with a text that says something else than the checked fix. Finding K8 was refuted, and the page changed two sentences there anyway: check that they are right. Finding P7 (the tense of "So I repeated the comparison") needs no change now, because the repeat has run: check that the sentence is true in page-b.txt.
- Check every NEW sentence against its source. Examples: the counts "19 of the 24" and "8 of these" above the table of predictions (design note: when was each prediction written, and which runs had been seen); the margin values 0.63 % and 0.31 % and the list of placements 14, 29, 32, 34 and 36 with "4 slower, 1 faster" (aq-readout.json, part_b); "26 different offsets with 4 users and at 32 with 16 users" (positions); the AMX shares 96.28 %, 96.31 % and 95.18 % and the count of 240 runs of the switch build with the three queue names (runs, aq_runs, aq2_runs, aq3_runs); the ranks 1, 3, 7, 12, 70 and 89, the chance of 0.19 % and "46 settings" (design note); "ratios 0.98 to 1.06" and "35 of 4,251 against 12 of 4,675" (amd-capture.md); the six event names and "version 1.21, 399 events" (the JSON list of Intel); the offsets 512 and 3,968 of the stored samples (README.md, intel-capture.md); "This table has 4 such counters, and the table of the 7 other measures has 2 more"; "layer time -1.52 % (-1.73 to -1.31 %) in 8 pairs" and the pointers "(finding 4, and section 3.1)", "(section 3.1)", "(next section)", "section 5 (item 3)" (do the named places hold what the sentence says?); the new entries of "Words used here" (stack position, layout of the nightly build, kernel time, sd) against the design note and the read-out code; the long form of the bullet of finding 4 in part 2 (line 472): "In each pair of values that follows ...", the order of the two values in each comparison, and the two counts of the decode rate ("6 of the 12 pair comparisons of the first two queues", "6 of 14 pair comparisons" with the repeat and the confirmation runs).
- Answer row 3 of part 1 (line 111) is new in this round: "Tested with AMX on, in two tests on test builds. No product code is changed. ... Layer time: no offset effect of the size that counts. Decode rate: undecided in part (finding 4)." Check each clause against part 2 and the data (is "no offset effect of the size that counts" true for every comparison of the layer time with a rule in both tests, repeat and confirmation runs included? Which comparisons of the decode rate are undecided?).
- Look for a contradiction between a changed sentence and an unchanged sentence elsewhere on the page (search the page for the same fact).
Use ids F1, F2, ...`,
  },
  {
    key: 'conclusions',
    prompt: `${COMMON}

YOUR SCOPE: in part 1 answer row 3 (line 111), the heading of finding 4 (line 137) and its bullets (lines 138 to 142), and the line of part 1 on wrong predictions. In part 2 the sections 5.13, 5.14, 5.15, the repeat paragraph of section 5.16, sections 5.19 and 5.20, and the list of section 9 ("Wrong predictions and errors") as far as it concerns the second test of item 3.
YOUR LENS: conclusions that are wider than their data, and the first-time reader. The user asked: "You meant you did moving it during the A/B tests, but did not move it in product code through git push/merge, correct?" The true answer is no: the first A/B test did not move the arrays of the AMX code at all. It moved one array of the dot-product loop, which handles about 3.7 % of the key tokens with AMX on. The second test then moved the five arrays of the AMX code with a test build. Product code is unchanged. Check:
- Does part 1 say exactly this, so that a reader who has not seen part 2 can follow it? Does any sentence of part 1 still allow the reading that the arrays of the AMX code were moved in the first test, or that product code was changed?
- For each sentence that draws a conclusion ("So ...", "excludes", "does not exclude", "no difference", "undecided", "not confirmed", "not shown", "held", "failed"): do the data and the method support exactly that conclusion (which runs, how many, compared how, with which limits)?
- Choices made after data were seen. The repeat was chosen after its first 6 pairs were seen. Placement 14 was chosen for confirmation runs because it had the highest mean of the two scan passes. The count of slow starts was thought of after single runs were seen, and its limit of 1.006 was chosen on stored runs. Does the page say each of these plainly at the place where the result is given, and does it say that the rule was written before the new runs? Is any result of such a choice presented as if it were a planned test?
- Section 5.14: "not confirmed" and the decision that the pairs with 16 users do not run: do they follow from the rule as the design note has it? Does the page say what the 12 pairs leave open (the size of a difference that the interval does not exclude)?
- Section 5.15: the observations on the stored runs are read-outs without a rule. Is each one marked as such? Does any sentence name or suggest a cause of the slow starts without a test? Are "slow start", "start", "limit" defined before they are used? Is the hypothesis marked as a hypothesis with the measurement that would test it?
- Section 5.19 and section 9: is every failed prediction of the second test listed in section 9, and does part 1 give the right total? Is each "held" or "failed" fair to the prediction as written?
- Consistency: do answer row 3, the heading of finding 4, its bullets and part 2 say the same thing about the layer time, the decode rate, the scan, the nightly layout and the slow starts? Name each pair of sentences that a reader can take as a contradiction (for example "no offset effect of the size that counts" beside the sentences on slow starts).
- Writing rules that cost understanding: a term used before its definition, a pronoun without a clear owner, a number without a unit, a label of the records used as a plain word outside a quote ("part G", "setting N2", "cell T", "aq5") without an explanation.
Use ids K1, K2, ...`,
  },
]

const results = await pipeline(
  LENSES,
  lens => agent(lens.prompt, { label: `review:${lens.key}`, phase: 'Review', schema: FINDINGS }),
  (review, lens) => {
    if (!review || !review.findings || review.findings.length === 0) return { lens: lens.key, findings: [], verdicts: [], checked: review ? review.checked_without_finding : [] }
    return agent(`${COMMON}

YOUR TASK: another agent reviewed the page with the lens "${lens.key}" and reported the findings below. Try to REFUTE each finding. Open every source yourself and recompute every number. A finding is real only when the page text is wrong, wider than its data, contradicts another place of the page or the record, or cannot be understood by a first-time reader. A finding is not real when the page already says the point close by, when the reviewer misread the data or the code, when it concerns the new queue of the count (aq7), or when it is a question of taste. If a finding is real but its proposed fix is wrong, too long for part 1, or not exact, give a better fix word for word. Give one verdict for every finding id.

FINDINGS (JSON):
${JSON.stringify(review.findings, null, 1)}`, { label: `verify:${lens.key}`, phase: 'Verify', schema: VERDICTS })
      .then(v => ({ lens: lens.key, findings: review.findings, verdicts: v ? v.verdicts : null, checked: review.checked_without_finding }))
  }
)

return { results: results.filter(Boolean) }
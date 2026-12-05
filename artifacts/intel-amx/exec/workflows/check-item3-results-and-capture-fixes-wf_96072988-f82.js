export const meta = {
  name: 'check-item3-results-and-capture-fixes',
  description: 'Check the result sections of the second test of item 3 and the capture sentences changed in this round against the read-outs and records, then try to refute each finding',
  phases: [
    { title: 'Review', detail: 'three independent readers: pair numbers, capture changes, conclusions' },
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
- The folder ${R} is live: a queue is running and writes new files there. Read ONLY the frozen copies named below for the values of the page. Do not judge the page by a file that is newer than the page text.

The page text under review: ${SCR}/rev4/page-a.txt (the whole page as text, one paragraph, list item or table row for each line; a table row has its cells joined with " | "). Lines 1 to 143 are part 1 (it ends with the line "End of part 1"). The rest is part 2, the record.

Background. tron is the inference program under test. AMX is an instruction set of the Intel CPU. With AMX on, the AMX code handles about 96.3 % of the key tokens and has five work arrays (Q, T, S, P, O). The "switch build" (arm YB in the files) is a test build with one offset switch for each of the five arrays. An offset is the start address of an array modulo 4,096 bytes. The "second test of item 3" ran on the Intel machine delphi-3b35 in queues:
- "first queue" = queue aq (part A: score array S at 512 against 2,304; part B: scan of 40 placements, one run each, against 8 runs of placement 0), complete;
- four "sampled runs" = queue aq2p (position runs), complete;
- "second queue" = queue aq2 (parts C to G, pair comparisons with 6 pairs each), complete;
- "third queue" = queue aq3 (second pass of the scan with 4 users): NOT complete in this page text. Its values read "pending". OUT OF SCOPE.
- "fourth queue" = queue aq4 (a repeat of part G with 4 users in 12 new pairs): NOT started in this page text ("The repeat has no read-out yet"). Its results are OUT OF SCOPE. The text that explains the repeat and quotes its rule IS in scope.
Names: cell T = 4 users, cell X = 16 users, cell H = the load of the reference runs. Part C = slowest against fastest placement of the scan. Part D = control of the patch (switch build against probe build Y). Part E = places of the probe build against the base placement. Part F = places of the nightly build against the base placement. Part G = the layout of the nightly build at two stack positions (setting N against setting N2). The page writes the words of the rule as: "same" = "no difference of the size that counts", "open" = "undecided", "differs" = "a difference of the size that counts".
Rule of a pair comparison: difference in percent of the second side for each pair. Interval = mean plus and minus 1.2914 times the sd of the 6 pair differences (sd with n-1). Layer time: "same" when the whole interval lies inside +-1.17 %, "differs" when it lies outside, else "open". Decode rate: the same with +-0.85 %. Kernel time: no rule.

Files with the data and the rules:
- ${SCR}/rev4/frozen/aq-readout.json : the JSON read-out behind this page text (read 2026-12-05 00:26:41 UTC). Keys: part_a, part_b, part_c .. part_g (each with cells T and X; layer, rate, kernel with d = pair differences, mean, sd, lo, hi, factor, word, first, second, mean_first, mean_second), references, references_c, reference_all, exploring, positions, runs (one entry for each run: layer_us, tps, wq_cpu, load, amx_share, threads_seen, pass, cell), aq_runs, aq2_runs.
- ${SCR}/rev4/frozen/aq-readout-aq2.txt : the same read-out as text.
- ${X}/intel-queue.md : the design note with the rules (section "Part 3", from line 673), the result sections of the queues aq, aq2p and aq2 (from line 1271), and the reason and rule of the repeat (section "Repeat of part G with 4 users (queue aq4)").
- ${X}/aq-readout.py, ${X}/make-aq-spec.py, ${X}/fq-readout.py : the read-out code and the run-list code (read only).
- ${X}/report/part10.py : the code that writes the item-3 texts of the page (read only).
For the capture sections (item 4):
- ${SCR}/rev4/changes-capture.txt : 26 changes of the page text made in this round (old line and new line for each change; line numbers of page-a.txt). Change 1 is the time stamp of the page and is not under review.
- ${X}/intel-capture.md : the record of the capture on the Intel CPU, written by another session. ${X}/amd-capture.md : the record of the capture on the AMD CPU.
- ${R}/hello-cap3/kvcap-readout.json and kvcap-readout.txt : read-out of the C program under the copy load (measures.<1088|2816>.<key>: slow, fast, slow_mean, fast_mean, rel, floor, yardstick, word, main; mem.<run>.cls.<array>: sample classes with weights w, L1, LFB, L2, L3, RAM). These files are complete and do not change.
- ${R}/tron-cap/icap-readout.json and icap-readout.txt : read-out of the capture on tron. Complete, they do not change.
- ${X}/hello/kvmini4_load6.c : the C program of the capture under the copy load.
- ${X}/icap/events-gnr.txt : the events of the capture. /home/jhan/workspace/ai-runs/intel-perfmon-events-20261204/gnr-core/graniterapids_core.json : the event list of the Intel CPU.
- ${X}/report/part11.py, ${X}/report/part2_7cd.py, ${X}/report/report_text.py : the code that writes these texts (read only).

Conventions of the page that are decided and are NOT findings:
- "K-row read" means ONE load of K-row data on the whole page. The counters are given "for each 1,000 K rows read (4 loads each)".
- W is the softmax array of the C program. S is the score array. Q holds the query copies. The query row source (code name qsrc) is a heap array.
- Part 1 must fit two printed US Letter pages and has no free line. So a fix for a sentence of part 1 must not be longer than the sentence it replaces. Say the character count of a proposed part-1 text.
- The user's writing rules (skill plain-english, already in your context through CLAUDE.md): no idioms, one claim per sentence, short sentences, numbers with units and meaning, terms defined at first use, estimates marked "est.", no semicolons.
- Texts quoted word for word from a record, the design note or a read-out are not under review, but a page sentence that describes them is.
- Values that read "pending" and sentences on the third queue and on results of the repeat are out of scope.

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
          where: { type: 'string', description: 'line number(s) of page-a.txt, and the change number when the line is in changes-capture.txt' },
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
    key: 'pair-numbers',
    prompt: `${COMMON}

YOUR SCOPE: lines 779 to 1023 of page-a.txt (sections 5.11, 5.12, 5.14, 5.15, 5.16, 5.17, 5.19; in section 5.13 only the lines on one pass of the scan), and line 105 of part 1 (answer row 3) with the item-3 bullet of finding 4 in part 1 (search part 1 for "Item 3, test 2").
YOUR LENS: numbers against the data. Recompute with a small script from ${SCR}/rev4/frozen/aq-readout.json:
- every row of the pair tables of section 5.14 (means of both sides, difference, interval from the pair differences with the factor 1.2914, the word of the rule from the interval and the limit, the count of pairs);
- the scan table of section 5.12 (mean, sd and span of the base runs, lowest and highest placement with its number, sd of the 40 placements) for layer time, kernel time and decode rate, both user counts;
- the sentences on the reach of the scan and on what one pass excludes (5.12 and 5.13: 1.80 %, 1.48 %, 0.54 %, 0.86 %, counts of placements above the value), with the formulas that the page states;
- the correlation +0.10 and its limit 0.264;
- section 5.11: counts of runs (123, 87, 192), spans of the reference runs (0.55 %, 0.27 %, 0.74 %), the AMX share, the count of threads, the machine load ranges;
- section 5.15 against the key positions of the JSON (places, thread counts, sample counts, counts of Q offsets);
- section 5.16: every reference run and every row of the table by the CPU of work_queue (count of runs, mean, lowest, highest, mean layer time) from the runs of the switch build;
- section 5.17: every result cell and every word held or failed against the data and against the prediction texts of the design note (find each prediction in intel-queue.md and compare the wording and the stated range), and the counts in "12 of 19 held, 2 failed, and 5 have no result yet";
- the read-outs without a rule after the pair tables (base placement in both queues, nightly layout against the mean placement of the scan), and the caption sentences of the figures 6 to 9 ("6 of 12 intervals of the decode rate reach past the band");
- section 5.19: sample 8 rows of the table of placements against part_b of the JSON.
- part 1, answer row 3 and the item-3 bullet: every number and count ("1 of the 12 pair comparisons", "40 placements", the ranges of the scan, the values of part G).
Use ids P1, P2, ...`,
  },
  {
    key: 'capture-changes',
    prompt: `${COMMON}

YOUR SCOPE: the NEW lines of ${SCR}/rev4/changes-capture.txt (changes 2 to 26). Read each new line in its place in page-a.txt, with some lines before and after it.
YOUR LENS: numbers and claims of the changed capture sentences against the data. For every number, count, range, percent, word of the rule, counter name, event name and section number of a record, open the source and compare. Recompute derived values with a small script. Check in particular:
- the new paragraph "Two sample rows of this table do not agree ..." in its three places (lines 1900, 2001, 2032): every value against k_l1_miss_precise, k_beyond_lfb and k_not_l1 of icap-readout.json (tron) and of kvcap-readout.json (measures.1088 and measures.2816), the factor "times", the statement that the counter of the event leaves out the reads that found their line in a fill buffer (compare the counters ctr_l1_hit, ctr_fb_hit, ctr_l1_miss and the event list), and whether "The capture record gives no reason for this gap" holds (search intel-capture.md);
- the new label of the row of the precise samples (lines 1898, 1994, 2025) against events-gnr.txt;
- the paragraph before each table of the copy load (lines 1980 and 2011): rows 15 to 19, the method check of section 14.4 of the capture record, the word "differs, higher at the slow place", the yardsticks 0.9 % and 1.17 % against the rel, floor and yardstick values of the JSON files, and the count "4 counters of cycles";
- the yardstick sentence of the tron part (line 1878): which main measures have which relative part and floor (icap-readout.json, section 4.3 of the capture record), and the source of "3.7 to 4.6 percentage points between offset 512 and offset 3,968";
- the hypothesis paragraph (line 3490): the shares "99.99 to 100.00 %" and "1.4 to 2.0 %" from mem.<run>.cls of kvcap-readout.json (pool the runs of a side with the weights w, L1, L2), the statement that the program writes every line of S, Q and W before it reads it (C source), "est. 500 for each 1,000 K rows read (512 lines for each visit)", "10 % ... est. 50 or more", and the event name L1D.REPLACEMENT;
- the four TLB event names for stores and instructions (line 1868) against the event list, and the statement "every one of them looks at reads only" against events-gnr.txt;
- the statements on build E and probe build Y with their commits (lines 254, 1067, 1871) against intel-capture.md, amd-capture.md and intel-queue.md;
- the word-list entry "slow place, fast place" (lines 50 and 174) against the places that the page uses in finding 1, finding 2 and the capture under the copy load;
- the part-1 lines 107 and 129: the numbers, and the character count of each changed sentence against its old form in changes-capture.txt.
Use ids C1, C2, ...`,
  },
  {
    key: 'conclusions',
    prompt: `${COMMON}

YOUR SCOPE: lines 779 to 1023 of page-a.txt (sections 5.11 to 5.19, without the pending values of the third queue and without results of the repeat), answer row 3 and the item-3 bullet of finding 4 in part 1, and the NEW lines of ${SCR}/rev4/changes-capture.txt.
YOUR LENS: conclusions that are wider than their data, and the first-time reader. The user asked whether the arrays of the AMX code were moved in the A/B test. The page must say exactly what the second test moved, what it found and what it leaves open. For each sentence that draws a conclusion ("So ...", "excludes", "does not exclude", "no difference", "undecided", "held", "failed", "proves", "shows no"), decide whether the data and the method support exactly that conclusion: which runs, how many, compared how, with which limits. Check in particular:
- the paragraph on the repeat of the comparison with 4 users (after the last pair table of section 5.14): does it say plainly that the repeat was chosen after the 6 pairs were seen, that its rule was written before its first run, that the words come from the 12 new pairs alone, and does the page text agree with the quoted design note and with intel-queue.md? Is any sentence there wider than the facts?
- the sentence "The 6 pairs above leave the layer time undecided: the lower end of their interval lies beyond the limit of -1.17 %" against the interval;
- section 5.13: the reasoning on what one pass of the scan excludes (the margin, "in 95 % of the cases", "for each placement"), and whether a reader could take "the scan excludes" as "no placement of the five arrays has an effect";
- section 5.15: the sentence "So the settings ... stand at places that were measured in the cells of the test" (what was measured, in which builds, in how many runs);
- section 5.14, control of the patch: what the control can show, the statement on the order of the runs, and the statement that four comparisons share their runs;
- section 5.18: the two paragraphs on a positive control (one is a quote of the design note, one is page text): do they agree, and is "finding 1" the right pointer for "the same pair method found a difference ... in the first queue, with AMX off and 16 users"? (search the page for that result);
- section 5.17: is each "held" or "failed" fair to the prediction as written (a prediction with two parts, a mean outside a predicted range)?
- part 1, answer row 3 and the item-3 bullet: do they say the same as part 2, with no wider claim, and can a reader who has not seen part 2 follow them?
- the changed capture sentences: is any new sentence wider than its data, or does it leave a reader with a wrong picture of the TLB result (the Intel capture counted TLB events of reads only; the one small TLB difference of the AMD capture stands at stores)?
- writing rules that cost understanding: a term used before its definition, a pronoun without a clear owner, a number without a unit, a label of the records used as a plain word (for example "part G", "setting N", "cell T", "aq2" outside a quote without an explanation).
Use ids K1, K2, ...`,
  },
]

const results = await pipeline(
  LENSES,
  lens => agent(lens.prompt, { label: `review:${lens.key}`, phase: 'Review', schema: FINDINGS }),
  (review, lens) => {
    if (!review || !review.findings || review.findings.length === 0) return { lens: lens.key, findings: [], verdicts: [], checked: review ? review.checked_without_finding : [] }
    return agent(`${COMMON}

YOUR TASK: another agent reviewed the page with the lens "${lens.key}" and reported the findings below. Try to REFUTE each finding. Open every source yourself and recompute every number. A finding is real only when the page text is wrong, wider than its data, contradicts another place of the page or the record, or cannot be understood by a first-time reader. A finding is not real when the page already says the point close by, when the reviewer misread the data or the code, when it concerns a value that reads "pending" or the results of the third or fourth queue, or when it is a question of taste. If a finding is real but its proposed fix is wrong, too long for part 1, or not exact, give a better fix word for word. Give one verdict for every finding id.

FINDINGS (JSON):
${JSON.stringify(review.findings, null, 1)}`, { label: `verify:${lens.key}`, phase: 'Verify', schema: VERDICTS })
      .then(v => ({ lens: lens.key, findings: review.findings, verdicts: v ? v.verdicts : null, checked: review.checked_without_finding }))
  }
)

return { results: results.filter(Boolean) }
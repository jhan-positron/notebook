export const meta = {
  name: 'pr5022-gate-off-results',
  description: 'Verify the results of the return-false test of PR 5022 from the raw run records, bring the test into the result page, review and fix',
  phases: [
    { title: 'Verify', detail: 'recompute the pairs, run integrity, reading against the fixed rule' },
    { title: 'Page', detail: 'generator edits, new page, print check' },
    { title: 'Review', detail: 'facts, plain English, regression and layout' },
    { title: 'Fix', detail: 'apply the findings, final check' },
  ],
}

const REC = '/home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202'
const RESULTS = '/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202'
const RUNS = RESULTS + '/andoria-07'
const EVID = RESULTS + '/gate-off-20261204'
const PAGE = '/home/jhan/workspace/intel-AMX/muse-glimmer/pr5022-bisect'
const A = args || {}
const PASSES = A.passes || '601-604'            // '601-604' or '601-608'
const ANALYSIS = A.analysis || 'analysis-gateoff.json'
const RESULT_TEXT = A.result_text || '(the orchestrator gave no result text: read the README section)'

const TASK = `jhan's task text of 2026-12-04 06:41 UTC (verbatim): "Please do one more text, when reverting block 1, instead of \`return model_head_size == HEAD_SIZE_128 && (model_kv_mul == GROUP_HEADS_4 || model_kv_mul == 16);\`, just do \`return False;\`. This basically tell compiler not to bring in Muse Glimmer AMX code at all, neither the data associated with it, right? E.g. the 2nd P. So we shall see no regression at AMD. But we will still cannot get rid off the code for AMD because we build one binary for both processors and cpuid read is at run time. Anyway, please do the above test to confirm my understanding"`

const COMMON = `CONTEXT (read all of it).
You work for jhan on the record and the result page of a performance investigation, the block search of tron PR 5022 on the AMD CPU. Your output is data for the orchestrator (another AI agent), who reports to jhan.

Words: tron = the inference program under test. rinzler = its production server. A "build" = one compiled rinzler (write "build", never "file" or "binary", for it). PR 5022 (merge commit 67a380d9c0, the commit before it is 1a7e0b637e) lets the AMX code (Intel tile-matrix instructions) serve the model Muse Glimmer (16 query heads per KV head). The search found: the decode perf loss on the AMD CPU (about 2.7 % in our builds) comes from two changes that move stack data to a slow place: the gate line (the compile-time condition shape_ok accepts the shape of Muse Glimmer, so the compiler inlines the AMX page code into the attention kernel and its stack frame grows) and a second thread-local buffer P (2,048 bytes, created by the explicit instantiation of the 16-head PV kernel), which makes the thread-local (TLS) block larger and so moves the stack of the worker threads.

${TASK}

What was done for this task (all in the record ${REC}/README.md, section "## Test of jhan of 2026-12-04: the gate set to \`return false\` (builds o and l (lower-case L), passes 601 to 604)"; read the WHOLE section first, it holds the word list, the builds, the desk read, the predictions and the reading rule that were fixed before the runs, the notes of the record review, the results and the State rows at the end of the file):
- Build o = the PR with \`return false;\` as the body of shape_ok (patch ${REC}/patches/gate-return-false.patch). Build l (lower-case L) = build o without the three explicit instantiations for 16 heads (second patch ${REC}/patches/no-16-head-instantiations.patch). Arm p = a second copy of build o. Arms C (commit before the PR), D (the PR), g (the PR without the gate line, a revert build of 2026-12-03) ran again as comparisons.
- Desk read (no run): in build o the attention kernel of Muse Glimmer has no AMX page code and equals the kernel of build g in all 1,771 instructions, but the second P and all six AMX kernel functions stay in the build (0 references), because the explicit instantiations do not depend on shape_ok and the link step has no --gc-sections. Build l has one P and the TLS block of build C. Data file: ${EVID}/desk/desk-facts.json. Readable: ${EVID}/desk/desk-read.md. Verifier: ${EVID}/verify-desk. Source reading: ${EVID}/source/source-reading.md. All agent results: ${EVID}/workflow-desk-result.json.
- Runs on the AMD test machine andoria-07, 2026-12-04 from 16:05 UTC: two sampler runs (passes 9601, 9602; they measure the stack place; never counted), then the counted passes ${PASSES} with the arms C D g o p l (cell G = Muse Glimmer, 2 engines, 8 users, prompt length 1024 tokens; 4 rounds per run; random arm order per pass).
- Read-out: ${RUNS}/${ANALYSIS} (written by ${REC}/analyze.py), ${RUNS}/places.json (written by ${REC}/places.py). Run records: ${RUNS}/l2 (one record per run, named G__<arm>__p<pass>). Logs: ${RUNS}/l2-chain.log, ${RUNS}/queue-counted.log, ${RUNS}/queue-extra.log.

The result as the orchestrator read it (check it, do not trust it):
${RESULT_TEXT}

Where things are:
- Record (source of truth): ${REC}/README.md. Tools beside it (analyze.py, pairs-table.py, engine-split.py, load-summary.py, places.py, kernel-pair.py, tls_read.py). Patches: ${REC}/patches.
- Page generator: ${PAGE}/gen_page.py (about 3,370 lines) writes ${PAGE}/pr5022-bisect.html. Print check: ${PAGE}/print_check.py. Read the head comment of both before you use them.
- The state before this test (the live page of 2026-12-04 02:36 UTC is exactly this html, sha256 cc50f0857786f696...): ${EVID}/page-before/pr5022-bisect.html, gen_page.py, print_check.py, README.md. Never change these copies.
- Builds on this machine. C: /home/jhan/workspace/ai-runs/amd-regress-20261127-debs/unpacked/b35build.a-1a7e0b63/opt/positron/bin/rinzler. D: the same path with b35build.b-67a380d9. The others: /home/jhan/workspace/ai-runs/pr5022-bisect-20261202-stage/unpacked/swdbuild.<tag>/opt/positron/bin/rinzler with <tag> = g-67a380d9, n-67a380d9, o-67a380d9, l-67a380d9.
- tron source: /home/jhan/workspace/tron, READ ONLY (git -C ... show <commit>:<path>). Never checkout, commit or change anything there.

Rules:
- Never use "cd" in a shell command (a hook prints a file list). Use absolute paths and "git -C".
- This machine gives 6 CPUs. Run heavy commands (objdump, readelf or sha256sum on a 155 MB build, the print check) one at a time.
- Do not log in to a test machine (andoria-*, delphi-*) or the build machine, and start nothing there. Post nothing to Slack. Do NOT publish the page: the orchestrator does that.
- All prose follows the plain-english rules of your instructions: short sentences, one claim per sentence, no idioms, every code name and term defined at first use or in the word list, every number with its unit, a label of the project records is not a plain word, a verb has its object. Say "build" and "decode perf", write "prompt length 1024 tokens" and never "ctx", and name a step by what it does.
- Ground every claim in a file or a command output that you saw. When a value is not in a file, say "Insufficient data" and name the measurement that would give it.
- The question why this stack place is slow on the AMD CPU and not on the Intel CPU is NOT answered by this test. No text may say or imply that it is.
- Surgical changes: change only what your task names. Fail loud: when a step cannot be done, say so in your output. Never drop a point silently.`

const DONE = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    done: { type: 'array', items: { type: 'string' } },
    not_done: { type: 'array', items: { type: 'string' }, description: 'each spec item that was dropped, moved or changed, with the reason' },
    files_changed: { type: 'array', items: { type: 'string' } },
    checks: { type: 'string', description: 'outputs of the checks that you ran (generator, print check), quoted word for word' },
    notes_for_next: { type: 'array', items: { type: 'string' } },
  },
  required: ['summary', 'done', 'not_done', 'files_changed'],
}

const REVIEW = {
  type: 'object',
  properties: {
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          severity: { type: 'string', enum: ['must fix', 'should fix', 'note'] },
          where: { type: 'string' },
          text: { type: 'string', description: 'the text as it stands' },
          problem: { type: 'string' },
          evidence: { type: 'string', description: 'the file line or command output that shows the problem' },
          fix: { type: 'string', description: 'the corrected text or the action' },
        },
        required: ['severity', 'where', 'problem', 'fix'],
      },
    },
    checked: { type: 'string', description: 'what you checked and how, with counts' },
    verdict: { type: 'string' },
  },
  required: ['findings', 'checked', 'verdict'],
}

const RECOMPUTE = {
  type: 'object',
  properties: {
    summary: { type: 'string', description: 'Short version, at most three sentences' },
    rates: { type: 'string', description: 'markdown table: one row per arm, one column per pass, decode perf in tokens per second, and the mean' },
    pairs: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          pair: { type: 'string', description: 'for example "C to o"' },
          per_pass_percent: { type: 'array', items: { type: 'number' } },
          mean_percent: { type: 'number' },
          sd_percent: { type: 'number' },
          interval_low: { type: 'number' },
          interval_high: { type: 'number' },
          verdict_by_the_rule: { type: 'string' },
          against_zero: { type: 'string' },
          equals_the_analysis_file: { type: 'boolean' },
          difference: { type: 'string', description: 'empty when equal; else the two values' },
        },
        required: ['pair', 'per_pass_percent', 'mean_percent', 'interval_low', 'interval_high', 'verdict_by_the_rule', 'equals_the_analysis_file'],
      },
    },
    rounds: { type: 'string', description: 'per-round values: any run with a round that lies far from its other rounds, with the numbers; and the same pairs computed without that run or with medians, as a sensitivity check' },
    engines: { type: 'string', description: 'the pairs C to o, C to p, C to l, C to g, C to D per engine (2 engines), from the run records' },
    method: { type: 'string', description: 'which fields of which files you read, and the formula of the interval' },
    findings: { type: 'array', items: { type: 'string' }, description: 'every difference to the analysis file or to the result text of the orchestrator, and every doubt' },
  },
  required: ['summary', 'rates', 'pairs', 'method', 'findings'],
}

// ------------------------------------------------------------------ phase 1: verify (three independent agents) and, beside them, the page
const SPEC = `PAGE SPEC. Part 1 of the page = the answer (at most 2 printed letter pages, 45 px or more free on each, measured by print_check.py; at present it has 45 px and 47 px free, so it has NO room for new text). Part 2 = the record.
Rules of the generator that you must keep: every number of the page is read from a file (analysis-*.json, places.json, README, code/, patches/, summary.json, and now ${RUNS}/${ANALYSIS} and ${EVID}/desk/desk-facts.json): never type a measured number into a text. Every code line is found with find()/expect() in code/ or patches/ (the two new patches are in ${REC}/patches). A text that the page takes from the README goes through said(). A verdict that the prose was written for goes through need(), so a new run cannot leave old prose beside new numbers. Add a load of desk-facts.json with checks that stop the generator when a number does not hold what the prose says (for example: build o has 2 buffers P and a TLS block of 16,497 bytes, build l has 1 and 14,449 bytes, the kernel of build o has 0 calls of AMX functions).

T-1 (must). Part 2, section G (checks behind the finding "code changes taken out of the PR"), a new sub-section at its end: "Test of jhan of 2026-12-04: the gate set to return false (passes ${PASSES})". Content, in this order:
  a. The task text of jhan, verbatim, in quotation marks, at the top of the sub-section (jhan's rule: every report quotes his prompt). Take it through said() from the README.
  b. A short version of the sub-section: at most three sentences, a newcomer must follow them.
  c. The four statements (a) to (d) that the task text holds, as a table: statement, verdict, the evidence in one or two short sentences. (a), (b), (d) come from the desk read, (c) from the runs. Use the verdicts of the README section. Do not make a verdict stronger than the README.
  d. The code: the patch of build o with its surrounding code (the lines 157 to 161 of h/tron/kernels/amx_attn_iface.hpp, from patches/gate-return-false.patch), and the patch of build l (the explicit instantiations at the end of src/tron/kernels/amx_attn.cpp, from patches/no-16-head-instantiations.patch), in the code figure style of section K (function code_block and friends), with a short note at the changed lines.
  e. What the compiled builds hold: one table for the builds C, D, g, o, l from desk-facts.json (TLS block bytes, count of buffers P, count and bytes of the AMX kernel functions in the build, calls to them, frame bytes and instruction count of the attention kernel of Muse Glimmer, calls of AMX functions in it). Then why the second P stays, in short sentences (the explicit instantiation makes the compiler emit the 16-head function with or without a caller; each compiled function has its own P; the link step removes nothing because the build file holds no --gc-sections; the tron source comment at src/CMakeLists.txt lines 170 to 172 says that the macros gc_sections() and lto() do nothing at present).
  f. The stack place: predicted and measured for the arms o and l (places.json), beside g and C: build o lies at the place of build g, build l at the place of build C.
  g. The result: a table of the pairs with the prediction that the README fixed before the runs, the measured mean, the 97.5 % interval, the values per pass, the verdict of the rule and the column "Against 0" (reuse pairs_table() and predictions() of the generator when they fit). A figure in the style of section L (forest_svg: one row per pair, dot = mean, bar = interval, limit lines) for the pairs C to D, C to g, C to o, C to p, C to l, g to o, o to p, o to l, with a caption that states the takeaway in one plain sentence.
  h. The reading by the rule that was fixed before the runs: what jhan expected, what the orchestrator predicted, and which of the three outcomes of the rule the result is (statement (c) holds / the prediction holds / not decided). Say plainly what build l shows and what it cannot show (it cannot separate the data in the build from the stack place: both change at once; name the two earlier tests that separate them, C to W and C to Q, with their numbers from the analysis files).
  i. The machine load during these runs and the check against the other work on the machine, from the README results sub-section and the load files.
  j. Limits of this test, from the README ("limits" sub-section and the results), including: one machine, one cell, arm g ran as one copy, and the open question on the AMD CPU against the Intel CPU.
T-2 (must). Section B (table of the builds and their places): rows for the builds o and l (places.json has them now), with the same columns as the other rows. Section B text: keep.
T-3 (must). Section E (the checks in the order of their time): one entry for this test. Section J (machine load): the passes ${PASSES} in the same form as the earlier passes, if that section lists passes. Section O shows the State table of the README: check that the new rows show correctly.
T-4 (must). Section M (what this search cannot show) and section N (what waits for jhan): add what the README section of this test says there (for N: the new arm folders l2-arm-o, l2-arm-p, l2-arm-l and the script copy scripts-07 on andoria-07; the two work trees swd-r1 and swd-r2 on the build machine). Keep the existing items.
T-5 (must). Word list (folded): entries that the new sub-section needs and the list does not have yet (for example "gate set to return false", "--gc-sections", "desk read"). Reuse the wording of the README word list of the section.
T-6 (must). Counts: the generator counts every run record below pass 9000, so every count of counted runs and of builds changes. Find every such count in part 1 and part 2 and check that the new number is right and that the sentence around it is still true (for example a sentence "N builds" or "N counted runs in M passes").
T-7 (should). Part 1: ONE pointer of at most one short sentence to the new sub-section, in the bullet list of the finding "taken out of the PR", ONLY if part 1 then still fits on 2 pages with 45 px or more free on each. To make room you may shorten another sentence of the same finding without losing a fact. If it does not fit, leave part 1 as it is (except the counts of T-6) and report it. Never shrink a font or a margin.
T-8 (must). The reference list: a new reference for the evidence folder ${EVID} and the two patches.
Do NOT change: the figures 1 to 13 except what T-6 needs, the numbers of any earlier result, the decision rule, the order of the sections, the CSS except what a new table or figure needs, any text that the spec does not name.`

phase('Verify')
const verifyThunks = [
  () => agent(`${COMMON}

YOUR TASK: compute the result of the counted passes ${PASSES} AGAIN from the raw run records, with a script of your own. You are a second, independent computation.
1. Find out how a run record holds the decode perf: read ONE record under ${RUNS}/l2 (G__C__p601.json and the files beside it) and the part of ${REC}/analyze.py that reads a record, ONLY to learn the field names, the unit and which rounds count. Then write your own script under ${EVID}/verify-results/recompute.py (plain python3, standard library, statistics by your own formula: mean and sample standard deviation of the paired differences in percent of the first arm, one value per pass; the 97.5 % confidence interval of the mean with the t value for n-1 degrees of freedom, 4.1765 for 4 values and 2.8412 for 8 values; do not import analyze.py). Do not call analyze.py or pairs-table.py before your own numbers stand in a file.
2. Compute the 14 pairs: C:D, C:g, C:o, C:p, C:l, g:o, g:p, o:p, D:g, D:o, D:p, D:l, o:l, p:l. Verdict words: for the pairs C:o, C:p, C:l, g:o, g:p, o:p (judged in both directions): "stable" when the whole interval lies between -0.85 % and +0.85 %, "loss" when it lies below -0.85 %, "gain" when it lies above +0.85 %, "open" otherwise. For the other pairs: "loss" when the whole interval lies below -0.85 %, "no loss of the nightly size" when it lies above -0.85 %, "open" otherwise. "Against 0": "shows a loss" when the whole interval lies below 0, "shows a gain" when above 0, "contains 0" otherwise.
3. Only then compare with ${RUNS}/${ANALYSIS}: every mean, interval end and verdict. Report each difference above 0.005 percentage points.
4. Sensitivity: list the 4 round values of every run. Name every run in which one round lies more than 1 % from the median of its rounds. Compute the pairs C:o, C:p, C:l, C:g, C:D again (i) with the median of the rounds in place of the mean, (ii) without the first round of every run. Do the verdicts change?
5. Per engine: each run has 2 engines. Compute the pairs C:o, C:p, C:l, C:g, C:D per engine from the records (see ${REC}/engine-split.py for where the per-engine values are, write your own computation). Do both engines show the same picture?
6. Compare with the README: the numbers of the results sub-section of the test section, and the result text of the orchestrator above. Report every number that differs.`, { label: 'verify:recompute', phase: 'Verify', schema: RECOMPUTE }),

  () => agent(`${COMMON}

YOUR TASK: check the INTEGRITY of the runs of the passes ${PASSES} and of the two sampler runs (9601, 9602), from the files only (no login on a machine). Write scratch files under ${EVID}/verify-integrity. For each point give the file and the value that you saw.
1. Build and setting of every run: the run record names the build, its sha256 and the environment. Expected: C b35build.a-1a7e0b63 ed403f1ec3e95919, D b35build.b-67a380d9 c84f3bacabc40b83, g swdbuild.g-67a380d9 c73d6bac9be82552, o and p swdbuild.o-67a380d9 e977044844b727c0, l swdbuild.l-67a380d9 5aa7eda895568e5c, all with GLIBC_TUNABLES=glibc.rtld.optional_static_tls=3968, and no other environment difference between the arms. Compute the sha256 of the staged builds o and l on this machine yourself and compare (one heavy command at a time).
2. Completeness: every pass has exactly one run per arm, every run ended with return code 0, no run was repeated (or name the repeats and which attempt was counted). The arm order per pass from ${RUNS}/l2-chain.log. Does any arm always run first or last? Does the position inside the pass correlate with the decode perf (give the numbers)?
3. Times: start and end of every run in UTC. No two runs overlap. Is there any gap where something else could have run?
4. Load: what did the run scripts record before and after each run (busy share of all CPUs, largest other process, logins)? Use ${REC}/load-summary.py ${RUNS} ${PASSES} and read at least 6 raw load files yourself. Name the largest values and the run they belong to.
5. Other work on the machine: another AI agent session of jhan used andoria-07 until 06:02 UTC on this day (its work folder: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203, results /home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07, its session record /home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/62013e3d-656a-4524-adf5-03b755751b4e.jsonl, a JSON-lines file of about 50 MB: read it with python line by line, do not load it into your context). Did that session or any file of its work show activity between the first run start and the last run end of our queue (time stamps of its records, of its tool calls with "andoria-07" in the command, of files in its two folders)? Run the tool ${EVID}/design-review/collision-check.py (read its head comment first) and judge its output yourself.
6. Stack place and AMX use: ${RUNS}/places.json rows o and l against the prediction in the README. The attention statistics of the runs (if the run records hold them): amx_available and the count of AMX visits for every arm.
7. Memory node of the program copies: the files ${RUNS}/filepages-l2-20261204T16*.txt against the earlier files filepages-l2-*.txt of this folder: on which memory node do the code pages of each arm copy lie, and does it differ between the arms?
8. Huge pages and hygiene, from the files only: ${RUNS}/hugepages-before.txt and hugepages-after.txt, if present.
Report every point that weakens a pair of this test, with how much it could move a pair (with numbers where you can), and every point that is clean.`, { label: 'verify:integrity', phase: 'Verify', schema: REVIEW }),

  () => agent(`${COMMON}

YOUR TASK: adversarial review of the READING. You did not write the record. The README section of the test fixed predictions and a reading rule before the runs (sub-section "predicted results and the reading rule", with the notes sub-section after it), and now holds a results sub-section. Do not edit any file. Write scratch files under ${EVID}/verify-reading.
1. Read ${RUNS}/${ANALYSIS} yourself. For each of the 14 pairs: the prediction as written before the runs, the result, and whether the prediction held (mean inside the predicted range AND the predicted verdict words). Compare your table with the table of the README. Report every cell that differs or that is called "held" too kindly.
2. Apply the reading rule word for word to the result: does statement (c) of jhan hold, does the prediction of the orchestrator hold, or is the result "not decided"? Does the README say exactly that, no more? Was the rule on the 4 more passes followed (when one of the pairs C to o and C to p was "open" after the passes 601 to 604, the passes 605 to 608 had to run, and the readings then come from all 8 passes)?
3. Try to REFUTE the conclusions of the results sub-section. For each conclusion: is there another explanation that the data cannot exclude? Candidates to test with the data of this record: (i) the loss of build o comes from code addresses that differ from build C and not from the stack place (what do the pairs g to o and o to p, and the earlier pairs C to Q and C to W of analysis-same.json and analysis-fixed.json say?); (ii) copies of one build differ by up to 0.9 % (pair o to p; earlier pair D to E), so how much of a difference of that size can be read as an effect of a build?; (iii) build l is fast for another reason than the stack place (it differs from build o in the three 16-head kernel functions, the second P and code addresses, all at once); (iv) a drift over the time of the queue or an effect of the position inside a pass. State for each conclusion: supported, supported with a limit (name it), or not supported.
4. Check every sentence of the results sub-section and of the verdicts on the statements (a) to (d) for a claim that is wider than its data. Check that the text says plainly that the cause inside the AMD CPU and the difference to the Intel CPU are not covered.
5. Wording: check the results sub-section and the short version of the section in Check mode of the plain-english rules (read /home/jhan/.claude/skills/plain-english/SKILL.md now). Report each violation with the exact phrase, the rule number and the corrected text.`, { label: 'verify:reading', phase: 'Verify', schema: REVIEW }),
]

const pageThunk = () => agent(`${COMMON}

YOUR TASK: the page side. Edit ${PAGE}/gen_page.py so that the result page holds the test of jhan of 2026-12-04. Then build the page and pass the print check. Three verifiers check the numbers of the README at the same time as you work: take every number from the result files through the generator, not from README prose.

${SPEC}

How to work:
1. Read the head comment of gen_page.py and of print_check.py. Read the README section of the test in full. Read the functions that you will change or reuse before you edit: p2_revert (section G), second_look, p2_asm (a sub-section that was added on 2026-12-03 after questions of jhan: use it as the model for a sub-section with quoted task text, tables from a data file and said() checks), p2_builds, p2_timeline, p2_load, p2_limits, pairs_table, predictions, forest_svg and FOREST_PARTS, code_block, the word list text, the reference list, checks().
2. Add the new analysis file to the sources (SRC and FILE) under a new key, and the load of desk-facts.json.
3. Edit in small steps. After each step run: BISECT_OUT=${EVID}/scratch/trial.html python3 -B ${PAGE}/gen_page.py. The generator stops with a message when a quoted line, a note width or a record text does not fit: fix the cause, never remove or weaken a check.
4. When all items are in, run the generator without BISECT_OUT (it writes ${PAGE}/pr5022-bisect.html), then python3 -B ${PAGE}/print_check.py --keep --png 1,2 (never with BISECT_OUT; a browser call can stall, the tool handles that; one run at a time). Part 1 must have at most 2 printed pages with 45 px or more free on each, part 2 must start on a fresh page, and no element may be wider than the text column. Look at the two PNG files of part 1 with the Read tool. Render the new sub-section too (print_check.py has options for a screenshot of part 2; or print the pages that hold the new sub-section to PNG) and look at it: the new tables and the new figure must be whole and readable, no label may overlap.
5. Compare the new page with ${EVID}/page-before/pr5022-bisect.html (text diff after tag removal) and confirm that only the places of the spec changed, plus the version time and the counts of T-6. List every changed passage in "done", each with its spec item.
6. Self-check the new texts against the plain-english rules: a short version first, one claim per sentence, every term defined at first use or in the word list, every number with its unit, no idioms, no label of the record used as a plain word (do not write "arm o" without saying what it is: say "the build with return false (build o)").
Report in "checks" the last output of the generator and of print_check.py word for word, and in "not_done" every spec item that you dropped, moved or changed, with the reason.`, { label: 'page', phase: 'Page', schema: DONE })

const [recompute, integrity, reading, page] = await parallel([...verifyThunks, pageThunk])
if (!page) throw new Error('the page agent returned nothing')
log('recompute: ' + (recompute ? recompute.summary : 'NO RESULT'))
log('integrity: ' + (integrity ? integrity.verdict : 'NO RESULT'))
log('reading: ' + (reading ? reading.verdict : 'NO RESULT'))
log('page: ' + page.summary)

const verifyFindings = [
  ...((recompute && recompute.findings) || []).map((t) => ({ reviewer: 'verify:recompute', severity: 'should fix', where: 'results', problem: t, fix: 'check the number against the raw records and correct the README and the page text where it is wrong' })),
  ...((integrity && integrity.findings) || []).map((f) => ({ reviewer: 'verify:integrity', ...f })),
  ...((reading && reading.findings) || []).map((f) => ({ reviewer: 'verify:reading', ...f })),
]

// ------------------------------------------------------------------ phase 3: review of the page
phase('Review')
const REVIEWERS = [
  {
    key: 'facts',
    prompt: `YOUR TASK: review of FACTS on the new page. You did not write it. Make the text diff between ${EVID}/page-before/pr5022-bisect.html and ${PAGE}/pr5022-bisect.html (tags removed). For EVERY changed or new sentence, table cell, note and caption that states a fact or a number: find the source (${RUNS}/${ANALYSIS}, places.json, desk-facts.json, the builds themselves, the evidence folders under ${EVID}, the tron source at the PR commit, the README) and check it with a command of your own. Check at least 5 numbers of the desk table directly on the builds o and l (readelf -lW for the TLS block, nm or readelf -sW for the buffers P and the kernel functions; one heavy command at a time). Check that every new number comes from a file that the generator reads and is not typed into gen_page.py (grep the generator for the digits). Check the verdicts of the four statements against the README and against the data: none may be stronger than its evidence. Check the pairs table and the new figure against the analysis file (every mean, interval end, verdict; the order and the labels of the rows; the limit lines). Check every count that changed (T-6). Check that nothing says or implies that the question "why is the place slow on the AMD CPU and not on the Intel CPU" is answered. Report each wrong, too strong or unsupported statement with the corrected text.`,
  },
  {
    key: 'plain-english',
    prompt: `YOUR TASK: review of the WORDING, in Check mode of the plain-english rules of your instructions (read /home/jhan/.claude/skills/plain-english/SKILL.md again now). Scope: only the new and changed text of the page. Make the text diff between ${EVID}/page-before/pr5022-bisect.html and ${PAGE}/pr5022-bisect.html (tags removed) and check every changed or new sentence, note, table head, table cell and caption. Also read the new sub-section once from top to bottom as jhan would, who asked the question and knows C++ and the PR but did not see the README: is the answer to each of his statements clear at first read? Is every term defined before or where it is used (build o, build l with a lower-case L, arm, pass, pair, "stable", "open", "loss", interval, limit, desk read, explicit instantiation, TLS block, stack place, --gc-sections)? Is any label of the record used as a plain word? Does the sub-section start with the task text and a short version? Report each violation with the exact phrase, the rule number and the corrected text. Report zero violations plainly when there are none.`,
  },
  {
    key: 'regression-layout',
    prompt: `YOUR TASK: review of REGRESSION and LAYOUT.
1. Diff. Make the text diff (tags removed) and the raw diff between ${EVID}/page-before/pr5022-bisect.html and ${PAGE}/pr5022-bisect.html. List every changed passage and sort it: asked by the spec below, or not asked. Anything not asked is a finding (a lost sentence, a changed number of an earlier result, a reordered section, a changed figure). No earlier result number may change. Counts of runs and builds may change (T-6): check each new count by counting the run records yourself.
2. Generator. Diff ${EVID}/page-before/gen_page.py against ${PAGE}/gen_page.py. Was a check (stop, find, expect, said, need) removed or weakened? Is a measured number typed into a text in place of a read from a file? Run the generator into a scratch file (BISECT_OUT=${EVID}/scratch/review.html python3 -B ${PAGE}/gen_page.py) and compare it with ${PAGE}/pr5022-bisect.html: equal except the version time?
3. Print and screen. Run python3 -B ${PAGE}/print_check.py --png 1,2 --shot once (never with BISECT_OUT, one run at a time, a browser call can stall and the tool handles it). Report its output word for word. Look at the PNG files of the two pages of part 1 and at the screenshot with the Read tool: nothing may overlap or be cut, part 1 must end with the rule "End of part 1", and each page of part 1 must have 45 px or more free. Render the printed pages that hold the new sub-section of section G to PNG (the PDF that print_check.py keeps, with PyMuPDF: python3 -c "import fitz") and look at them: tables whole, the figure whole with readable labels, no table head alone at the bottom of a page, no element wider than the text column.
4. HTML. Check with python html.parser that the tags of the new page are balanced, that every [RefN] in the body has an entry in the reference list and the other way round, that every link #sec-x has its target, and that the page has a light background only.
5. Record. The table of "## State" in ${REC}/README.md still parses (three columns, a time stamp at the start of every row), and the README has exactly one heading that starts with "## State".
The spec that the page agent had:
${SPEC}`,
  },
]

const reviews = await parallel(REVIEWERS.map((r) => () =>
  agent(`${COMMON}

The page agent finished. Its report:
${JSON.stringify(page, null, 1)}

${r.prompt}

Do not edit the page, the generator or the README. Write scratch files only under ${EVID}/scratch/review-${r.key}.`, { label: `review:${r.key}`, phase: 'Review', schema: REVIEW })
    .then((res) => (res ? { key: r.key, ...res } : null))))

const got = reviews.filter(Boolean)
const all = [...verifyFindings, ...got.flatMap((r) => r.findings.map((f) => ({ reviewer: r.key, ...f })))]
log(`${got.length} of ${REVIEWERS.length} page reviews came back; ${all.length} findings in all (${all.filter((f) => f.severity === 'must fix').length} must fix)`)

// ------------------------------------------------------------------ phase 4: fix and final check
phase('Fix')
let fix = null
let final = null
let open = all
for (let round = 1; round <= 2 && open.some((f) => f.severity !== 'note'); round++) {
  fix = await agent(`${COMMON}

YOUR TASK: apply findings, round ${round}. Three verifiers read the results and the README, and three reviewers read the new page. Their findings are below. For each finding: check it yourself first (a reviewer can be wrong). Apply it when it holds. When you reject one, give the reason and the evidence. You may edit ${PAGE}/gen_page.py and, in ${REC}/README.md, ONLY the results sub-section of the test section, the short version of that section and the State rows of 2026-12-04 from 17:00 on. NEVER change the two sub-sections that were fixed before the runs ("predicted places", "predicted results and the reading rule"), nor a number of a result. A correction of a README sentence gets one new State row at the end of the table ("2026-12-04 HH:MM | correction of this record after the review | what changed"), with the clock time from the command date -u. Then build the page (python3 -B ${PAGE}/gen_page.py) and pass the print check (python3 -B ${PAGE}/print_check.py --keep --png 1,2; part 1 at most 2 pages with 45 px or more free on each; look at the two PNG files). In "done" list each finding with "applied" or "rejected: reason". In "checks" quote the last output of the generator and of the print check word for word.

${SPEC}

FINDINGS (JSON):
${JSON.stringify(open, null, 1)}`, { label: `fix:round-${round}`, phase: 'Fix', schema: DONE })
  if (!fix) break
  final = await agent(`${COMMON}

YOUR TASK: final check after fix round ${round}. You did not write the page. A fixer applied or rejected the findings below.
1. For each finding of severity "must fix" or "should fix": look at the page ${PAGE}/pr5022-bisect.html and the README now. Is it resolved? If the fixer rejected it, is the reason right? Report every finding that is still open as a finding of yours with its severity.
2. Run python3 -B ${PAGE}/gen_page.py into a scratch file (BISECT_OUT=${EVID}/scratch/final.html) and compare with the page: equal except the version time? Run python3 -B ${PAGE}/print_check.py --png 1,2 once and quote its output word for word in "checked". Look at the two PNG files of part 1.
3. Read the new sub-section of section G once from top to bottom as jhan would, with his task text in mind. Report anything that is wrong, unclear, wider than its data or in contradiction with another place of the page. Check that the two README sub-sections that were fixed before the runs are byte for byte as in the copy ${EVID}/README-at-launch.md.
4. Give in "verdict" one line: "ready to publish" or "not ready: <reason>", then the sha256 of ${PAGE}/pr5022-bisect.html, its size, the number of printed pages and the free px of the two pages of part 1.
Do not edit anything.

FINDINGS THAT WENT TO THE FIXER:
${JSON.stringify(open, null, 1)}

REPORT OF THE FIXER:
${JSON.stringify(fix, null, 1)}`, { label: `final:round-${round}`, phase: 'Fix', schema: REVIEW })
  open = final ? final.findings.map((f) => ({ reviewer: 'final', ...f })) : []
  log(`round ${round}: ${open.filter((f) => f.severity !== 'note').length} findings still open`)
}

return { recompute, integrity, reading, page, reviews: got, fix, final, still_open: open }

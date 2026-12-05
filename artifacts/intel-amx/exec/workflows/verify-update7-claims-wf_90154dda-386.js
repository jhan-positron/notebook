export const meta = {
  name: 'verify-update7-claims',
  description: 'Check the new report claims (Intel shows the place effect too, about 20 times smaller) against the raw run files, then verify each finding',
  phases: [
    { title: 'Find', detail: 'four independent checkers, each with its own lens' },
    { title: 'Verify', detail: 'one skeptic per checker tries to refute its findings' },
  ],
}

const X = '/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203'
const RES = '/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203'

const COMMON = `
You check claims of an investigation report before it is published. Work read-only.

HARD RULES
- Do NOT use ssh. Do NOT run any command on another machine. Do NOT start any measurement. Local files only.
- Do NOT edit any file under ${X} or ${RES}. If you need notes or scripts, write them under
  /tmp/claude-0/-home-jhan-workspace-intel-AMX-muse-glimmer/62013e3d-656a-4524-adf5-03b755751b4e/scratchpad/verify7/ (create it).
- Never use cd in a shell command. Use absolute paths. Shell commands are pinned to 6 CPUs, keep to light scripts.
- Compute, do not estimate: when a number can be recomputed from a file, recompute it with a script.

CONTEXT (short)
- A C program (lab copy kvmini4.load3, source ${X}/hello/kvmini4_load3.c) has "lab threads" that repeat the work
  of an attention kernel visit (a row loop over stored key rows, then a softmax step that writes a 4 KiB array W)
  and "stream threads" that load the memory system (KV_STREAM = read, fill, nt, copy).
- A step of a run prints the visit time with W at a first offset ("slow?") and at a second offset ("fast?") and
  the pair value: visit(first) minus visit(second) in percent, with a standard error, plus one line per lab thread.
- Machines: andoria-07 (AMD EPYC 9654) and delphi-3b35 (Intel Xeon 6962P).
- Run files (raw text; a .json and .table.txt beside each, made by ${X}/hello/load3_read.py):
  AMD:   ${RES}/andoria-07/hello/kvmini4-run11.txt, kvmini4-run12.txt, kvmini4-run13.txt
  Intel: ${RES}/delphi-3b35/hello/kvmini4-run6.txt, kvmini4-run7.txt, kvmini4-run8.txt
  Earlier Intel scan without stream load: ${RES}/delphi-3b35/hello/kvmini4-run3.txt ; earlier Intel read-load test: kvmini4-run5.*
  Earlier AMD runs: ${RES}/andoria-07/hello/kvmini4-run1.txt (scan without stream threads), kvmini4-run10.* (headline result)
  Scan comparison: ${RES}/scan-compare.json (tool ${X}/hello/scan_compare.py)
  AMD counter read-outs: ${RES}/andoria-07/perf/perf-c7n-L4.txt, perf-p7n-L4.txt, perf-c7a-L4.txt, perf-p7a-L4.txt,
  perf-c8n-L4.txt, perf-p8n-L4.txt, perf-c8f-L4.txt, perf-p8f-L4.txt (and .json; tool ${X}/hello/perf_kv_report.py)
- The claims under check are in two spec files for the report writer:
  ${X}/report/update7.md and ${X}/report/update7b.md. update7b.md OVERRIDES update7.md where they differ
  (for example the size ratio: "about 20 times" replaces "about 50 times"; do not report the overridden text).
- The record of the runs: ${X}/README.md, rows dated 2026-12-04 03:57 to 04:34 (the last 14 rows or so).
- Two measures of a load state: M1 = lab visit with W at 1,088 under the load divided by the visit without stream
  threads; M2 = rate of a stream thread under the load divided by the rate of ONE stream thread alone in that mode.

WHAT TO RETURN
A list of findings. A finding is a concrete defect of a claim in the spec files (part 1 texts first: Short version,
answer table rows, Finding 2 heading and bullets, Finding 3 table, wrong predictions, open points; then part 2 texts).
For each: quote the claim, say what is wrong, give the evidence (file, step label, the value you computed), and a
corrected wording. Do not report style taste. Do not pad: an empty list is a valid result. Rank by how much the
defect could mislead the reader.
`

const FINDINGS = {
  type: 'object',
  properties: {
    checked: { type: 'string', description: 'what you checked and how, in 3 to 8 sentences' },
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          claim: { type: 'string', description: 'the claim, quoted from the spec file, with the file and section' },
          problem: { type: 'string' },
          evidence: { type: 'string', description: 'file, step label, values computed' },
          kind: { type: 'string', enum: ['wrong-number', 'overclaim', 'missing-control', 'contradiction', 'unclear-wording', 'missing-source', 'other'] },
          weight: { type: 'string', enum: ['high', 'medium', 'low'] },
          fix: { type: 'string', description: 'corrected wording or the check that would settle it' },
        },
        required: ['claim', 'problem', 'evidence', 'kind', 'weight', 'fix'],
      },
    },
  },
  required: ['checked', 'findings'],
}

const VERDICTS = {
  type: 'object',
  properties: {
    verdicts: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          index: { type: 'integer', description: 'index of the finding in the list you were given, from 0' },
          verdict: { type: 'string', enum: ['confirmed', 'partly', 'refuted'] },
          evidence: { type: 'string', description: 'what you computed or read yourself, with file and step' },
          fix: { type: 'string', description: 'the wording you would print in the report, or empty when refuted' },
        },
        required: ['index', 'verdict', 'evidence', 'fix'],
      },
    },
  },
  required: ['verdicts'],
}

const LENSES = [
  {
    key: 'numbers',
    prompt: `${COMMON}
YOUR LENS: NUMBERS. Recompute every number of update7b.md (sections 0, 2, 3) and of the parts of update7.md that
update7b.md leaves in force (section 2.3, bullet 1 and bullet 3 of section 2.4, section 2.5 with its four-state
table, section 3) from the RAW run text files, with your own parser (do not trust the .json files: check them
against the raw text for a sample too). Cover: pair values and standard errors, visit times, time differences in
ns, per-thread ranges, the row-loop share (difference of the row loop time divided by the difference of the visit
time), M1 and M2, the means over the 34 scan offsets, the ratios of the size table, the counts ("five starts",
"four starts", "all 34 values positive", "11 of the 12 lab threads"), the correlations in scan-compare.json
(recompute Pearson and rank correlation from the scans), and the counter values of the four-state table from the
perf read-out files. Report each mismatch with both values. A rounding difference in the last printed digit is
not a finding.`,
  },
  {
    key: 'intel-effect',
    prompt: `${COMMON}
YOUR LENS: TRY TO REFUTE THE INTEL CLAIM. The spec says: under a copy load the Intel CPU shows the same kind of
place effect as the AMD CPU (W at 2,560 against 1,088 = +2.03 to +2.07 %, control -0.03 %, none without the load,
the sign turns when the pair is swapped, 97 to 105 % of it in the row loop, a prefetch request removes it), about
20 times smaller than on the AMD CPU in time for each visit. Look for another explanation and for gaps:
- Read ${X}/hello/kvmini4_load3.c in full. How are the two sides of a pair measured (order, alternation, rounds,
  warm-up)? Can the order of the two sides, a drift of the stream threads, a frequency change or the main thread
  give a difference of this size? Does the control (W 1,088 on both sides) cover these?
- When W moves, does anything else move (the offsets of S and Q, the stack, the K blocks)? Read how the offsets
  are set. If something else moves with W, the claim "place of W" is too narrow: say what moves.
- Are the stream threads placed so that a lab core shares a core with a stream thread in some steps and not in
  others (read the CPU lists in the run files and scripts ${X}/hello/kvmini4-3b35-6.sh, -7.sh, -8.sh)?
- Is "the same kind" supported, or only "an effect with some shared marks"? List the marks that are shared and
  the marks that differ (offset curve: rank correlation 0.43; ordinary stores give no clear Intel effect). Judge
  the wording of the Short version sentence 2, the answer table row 6 and the Finding 2 heading.
- Is "about 20 times smaller" a fair summary of the size table in update7b.md section 0? Is "like for like" fair
  when the rule fixed before the run (README row of 03:57) was not met and the comparison was defined afterwards?
- Is the per-thread picture consistent (every lab thread, the same threads small in each start)? What about the
  thread on CPU 104 in the swapped step?
- Does the claim "a prefetch request removes it" hold in the data (run8), and is "gone" fair given the standard
  errors? Does the request change the load state (M1, M2) so that the comparison is not like for like?
Report only what the data or the source code supports. Mark a suspicion that you could not check as weight low.`,
  },
  {
    key: 'amd-and-counters',
    prompt: `${COMMON}
YOUR LENS: TRY TO REFUTE THE AMD CLAIMS AND THE COUNTER TABLE. The spec says (update7.md section 2.4 bullet 1,
section 2.5; update7b.md): on the AMD CPU the delay comes when other cores read lines through the caches (reading
threads +138 to +154 % with 6 loaded cache groups, +25 % with 5, +0.1 % with 4; ordinary stores +162 % with 3
groups; copy +102 % with 4; non-temporal stores -0.4 to -1.1 % although they slow the lab visit 1.77 times), and
in four load states the delay and a drop of the hardware prefetch requests come together (four-state table).
Check:
- Do run11, run12 and run13 support each number and the general sentence "comes when other cores read lines
  through the caches"? The fill and copy values are not monotonic in the number of groups (fill: 3 groups +162 %,
  4: +67 %, 5: +122 %, 6: +52 %). Does the spec hide that? Is a sentence too general for 23 steps on one machine?
- Is "non-temporal stores give none" safe (three steps, values -0.40 to -1.12 %: a negative pair value needs a
  word too)?
- The four-state table: read the eight perf read-out files (and the README rows of 04:18 and of the perf7 result)
  and check each cell: which counter is "prefetch requests to memory", which is "demand reads from memory", are
  the ratios per 1,000 stores or per visit, and does the slow place have more stores per run (spin wait) so that
  a ratio per 1,000 stores misleads? Is "association, not a cause" stated wherever the table is used?
- The prefetch request on the AMD CPU (run13: +107.69 % to +12.98 %): is "88 % less" right, and does the request
  change the load state?
- The limits: one AMD machine, the weakest memory system in the records. Is that stated where a general claim
  about "the AMD CPU" is made? Report where "the AMD CPU" should read "this AMD machine".`,
  },
  {
    key: 'wording-and-gaps',
    prompt: `${COMMON}
YOUR LENS: WORDING, RULES AND GAPS. Read update7b.md and update7.md as the texts that will be printed in part 1
of the report (Short version, answer table rows 1, 4, 6, Finding 2 heading, figure text and bullets, the Finding 3
bullet and table, wrong predictions, open points). Check:
- The user's report rules (they are in your CLAUDE.md context): every claim tied to test data or an external
  source; a claim that cannot be tied is a labeled hypothesis with the measurement that would confirm it;
  estimates carry "est." and units; every number has a unit; a problem that shows on one system only needs a
  proved difference between the two systems, and the report must say whether that is covered.
- Plain English (the plain-english rules in your context): idioms or metaphors, a term used before it is defined
  (K rows, W, row loop, lab thread, stream thread, loaded cache group, non-temporal store, pair value, control,
  M1/M2 must not appear in part 1 texts as bare labels), sentences with two claims that should be split.
- Contradictions between update7.md and update7b.md that the override does not settle, and between the spec and
  the README rows of 2026-12-04 03:57 to 04:34.
- Gaps: a claim without a named source step; an earlier statement of the record that is now wrong and that the
  spec does not withdraw (for example "the Intel CPU shows no slow place", "the delay needs a loaded memory
  path", the open point on all 72 cores); a wrong prediction that the spec does not list (compare the
  expectations E1 to E3 and Ea to Ef in the README design rows with the result rows).
- The open points: is each one something the user must decide or provide, and is the reason given?
Give for each finding the corrected sentence.`,
  },
]

const results = await pipeline(
  LENSES,
  l => agent(l.prompt, { label: `find:${l.key}`, phase: 'Find', schema: FINDINGS }),
  (found, l) => {
    if (!found || !found.findings || found.findings.length === 0) return { lens: l.key, checked: found ? found.checked : 'no result', findings: [] }
    const list = found.findings.map((f, i) => `FINDING ${i}\nclaim: ${f.claim}\nproblem: ${f.problem}\nevidence given: ${f.evidence}\nkind: ${f.kind}, weight: ${f.weight}\nproposed fix: ${f.fix}`).join('\n\n')
    return agent(`${COMMON}
YOUR TASK IS DIFFERENT: you are a skeptic. Another checker (lens "${l.key}") reported the findings below against
the spec files. For EACH finding, try to refute it: open the files yourself, recompute the values with your own
script, read the spec text in full (remember that update7b.md overrides update7.md, so a finding against a text
that update7b.md replaced is refuted). Verdict "confirmed" only when your own reading of the data supports the
finding. "partly" when the defect is real but smaller or different than stated: say what is true. "refuted" when
the claim in the spec is right or the finding rests on a misreading. Give for each confirmed or partly confirmed
finding the wording that should be printed.

${list}`, { label: `verify:${l.key}`, phase: 'Verify', schema: VERDICTS })
      .then(v => ({
        lens: l.key,
        checked: found.checked,
        findings: found.findings.map((f, i) => {
          const vd = v && v.verdicts ? v.verdicts.find(x => x.index === i) : null
          return { ...f, verdict: vd ? vd.verdict : 'not verified', verifier_evidence: vd ? vd.evidence : '', verifier_fix: vd ? vd.fix : '' }
        }),
      }))
  }
)

const out = results.filter(Boolean)
const all = out.flatMap(r => r.findings.map(f => ({ lens: r.lens, ...f })))
log(`${all.length} findings; confirmed ${all.filter(f => f.verdict === 'confirmed').length}, partly ${all.filter(f => f.verdict === 'partly').length}, refuted ${all.filter(f => f.verdict === 'refuted').length}`)
return { checked: out.map(r => ({ lens: r.lens, checked: r.checked })), findings: all }

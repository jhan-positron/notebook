export const meta = {
  name: 'verify-rate-claims',
  description: 'Adversarial desk review of the late results: short C program, rate test, matched-rate test on both machines',
  phases: [
    { title: 'Review', detail: 'three independent reviewers try to refute the late claims from the files on disk' },
    { title: 'Verify', detail: 'one verifier per reviewer checks each major finding against the files' },
  ],
}

const X = '/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203'
const RES = '/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203'
const TRONSCAN = '/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3/es-G-scan.txt'
const SCR = '/tmp/claude-0/-home-jhan-workspace-intel-AMX-muse-glimmer/62013e3d-656a-4524-adf5-03b755751b4e/scratchpad/verify-B'

const COMMON = `
You are an independent reviewer. Your job is to try to REFUTE the claims below from the files on disk. Do not trust the record text: recompute from the raw output files.

Background (plain words):
- tron is an inference program. Its attention kernel works page by page: a "row loop" computes dot products of 16 query rows with 64 stored key rows (K rows, 256 bytes each) and stores the scores in a small array S; then a "softmax step" per query row writes a second small array W and sums value rows (V rows). On the AMD EPYC 9654 CPU the row loop is slower when W starts 0 to 640 bytes after a 4 KiB boundary. On the Intel Xeon 6962P no such effect was measured in tron.
- The short C program ${X}/hello/kvmini4.c (421 lines) imitates one such page visit per thread ("visit"), with K and V rows on 1 GiB pages, 128 MiB per thread, each visit 211 blocks ahead (so the K rows come from memory). Its two settings differ ONLY in the offset of W inside its 4 KiB page: default pair W at 64 ("slow") against W at 1,088 ("fast"). It prints per setting the row loop time, the time of the softmax and V part, and the visit time in ns, and the difference of the visit time with a standard error over 30 rounds of the order slow, fast, fast, slow.
- Lab copies made on 2026-12-04: ${X}/hello/kvmini4_rate.c (argument 5 = busy work in one register after every K row, to slow the row loop without a memory access; binary kvmini4.rate) and ${X}/hello/kvmini4_heads.c (build switch -DNHEADS=n = number of query rows; binaries kvmini4.h16, h8, h4, h2, h1).
- Machines: andoria-07 = AMD (2 x EPYC 9654; third-level cache of 32 MiB per group of 8 cores; "24 threads" there = 2 per cache group on socket 1; "48 threads as 4 per cache group"). delphi-3b35 = Intel (Xeon 6962P; one third-level cache of 432 MiB for the 72 cores of a socket; 24 threads on the CPUs 96-119, 48 threads on 96-143; the other half of that machine is used by another user).
- Record: ${X}/README.md, "## State" table, rows with time stamps 2026-12-04 02:25 to 02:39 UTC (and the design rows 02:28 and 02:31, fixed before the runs).
- Output files: ${RES}/andoria-07/hello/kvmini4-run1.txt (first runs and scan), kvmini4-run2.txt (rate test), kvmini4-run3.txt and kvmini4-run4.txt (fewer query rows on AMD); ${RES}/delphi-3b35/hello/kvmini4-run3.txt (the same builds on Intel), and the look files look-and-start-kvmini4-run*.txt in ${RES}/andoria-07/. Scripts: ${X}/hello/kvmini4-a07-1.sh to kvmini4-a07-4.sh and kvmini4-3b35-3.sh. tron's own offset scan: ${TRONSCAN} (32 offsets, last field = ticks of the row loop per visit). Scan of the lab program kvhello level 4 on AMD: ${RES}/andoria-07/hello/scan-h4-w.json. Mirror of kvhello level 4 on Intel: ${RES}/delphi-3b35/hello/scan-h4-w.txt and .json.

Hard rules for you:
- Desk work only. Do NOT use ssh. Do NOT start any program on a test machine. Do not send messages to other agents or to any outside service. You MAY compile and run the C programs on this desk machine for code checks (it has another CPU and no 1 GiB pages, so desk times prove nothing about the effect); use at most 2 threads and CPUs from the list 26-31.
- You may run python3 with ONE process for recomputation. Never cd in a shell command; use absolute paths.
- Do not edit or create any file outside your scratch folder (given below). Create it with mkdir -p first.
- A finding must name the file (and the line) that shows it. If you cannot show it from a file, give it severity "note" and say what measurement would decide it.
- "major" = the claim as worded is wrong or not supported, or a number is wrong by more than rounding. "minor" = wording wider than the data, a missing limit, a small number slip. "note" = an idea or a risk without proof.
- In "recomputed", list every number you recomputed yourself, with the reported and the recomputed value.
- Write plain English: short sentences, no idioms.
`

const REVIEW_SCHEMA = {
  type: 'object',
  properties: {
    overall: { type: 'string', enum: ['holds', 'holds_with_limits', 'refuted'] },
    summary: { type: 'string' },
    recomputed: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          quantity: { type: 'string' },
          reported: { type: 'string' },
          recomputed: { type: 'string' },
          match: { type: 'boolean' },
          source_file: { type: 'string' },
        },
        required: ['quantity', 'reported', 'recomputed', 'match'],
      },
    },
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          id: { type: 'string' },
          severity: { type: 'string', enum: ['major', 'minor', 'note'] },
          claim: { type: 'string' },
          problem: { type: 'string' },
          evidence: { type: 'string' },
          fix: { type: 'string' },
        },
        required: ['id', 'severity', 'claim', 'problem', 'evidence', 'fix'],
      },
    },
  },
  required: ['overall', 'summary', 'recomputed', 'findings'],
}

const VERDICT_SCHEMA = {
  type: 'object',
  properties: {
    verdicts: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          id: { type: 'string' },
          confirmed: { type: 'boolean' },
          reason: { type: 'string' },
          corrected_statement: { type: 'string' },
        },
        required: ['id', 'confirmed', 'reason', 'corrected_statement'],
      },
    },
  },
  required: ['verdicts'],
}

const CLAIMS = `
CLAIMS (all from 2026-12-04):
K1. kvmini4 on the AMD machine, default pair, 24 threads, 3 runs: visit +6.58, +5.92, +6.23 % (+381.9, +343.3, +361.4 ns), all in the row loop (+360.4, +327.4, +344.4 ns; softmax and V part +21.5, +15.9, +17.0 ns). Scan of 32 offsets of W against 1,088: slow 0 to 640 (+2.19 to +6.90 %), near zero 768 to 1,536, second peak 2,560 (+5.76 %) and 2,688 (+3.82 %). Correlation of the scan with tron's scan (row loop ticks): 0.825 (visit), 0.826 (row loop part), rank correlation 0.791; with kvhello level 4: 0.976. With a prefetch request 8 rows ahead +1.52 %. 1 thread +0.26 %, 12 threads as 1 per cache group +0.45 %, 48 threads on the CPUs 96-143 +4.23 %, 48 threads as 4 per cache group +13.98 %.
K2. Rate test (kvmini4.rate, AMD): control (delay 0) +366.6 and +475.2 ns (+6.27, +8.05 %); at delay 32 the row loop takes 1.24 times the control and the difference is +131.9 and +181.9 ns (37 % of the mean control difference of 420.9 ns); at delay 64 (1.90 times) +19.9 and +12.9 ns (4 %); delay 128: +15.3, +19.4 ns; delay 256: +9.8, +8.8 ns. With 48 threads as 4 per cache group: delay 0 +1,555.9 ns (+18.03 %); delay 64 (1.47 times) +1,690.8 ns; delay 128 (2.34 times) +413.1 ns; delay 256 (4.29 times) +8.5 ns. Conclusion: "the effect is gone when the AMD row loop runs at about the rate of the Intel CPU, so the mirror of the program on the Intel machine alone does not show that the Intel CPU is free of the effect".
K3. Fewer query rows (AMD; row loop with W at 1,088, then the two visit differences with 24 threads): 16 query rows 3,263 ns, +5.03, +5.75 %; 8: 2,738 ns, +10.95, +11.32 %; 4: 2,660 ns, +2.68, +2.99 %; 2: 2,084 ns, +0.86, +0.80 %; 1: 2,087 ns, -0.06, -0.15 %.
K4. The same binaries on the Intel machine: 16 query rows 5,657 and 5,670 ns, -0.02, -0.05 %; 8: 3,357 and 3,322 ns, -0.11, -0.11 %; 4: 2,514 and 2,516 ns, -0.34, -0.12 %; 2: 2,092 and 2,070 ns, +0.08, -0.15 %; 1: 1,660 and 1,700 ns, -0.28, -0.12 %. Short scans of 12 offsets: 8 query rows -0.15 to +0.13 %, 4 query rows -0.27 to -0.02 %. 48 threads: +0.04, +0.07, +0.05, -0.27, -0.19 % for 16, 8, 4, 2, 1 query rows, with row loop times 5,698, 3,542, 2,810, 2,487, 1,959 ns.
K5. Conclusion drawn: "At the same read rate of the K rows (Intel with 8 query rows: row loop 3.34 us; AMD with 16: 3.26 us) and at higher rates, the Intel CPU shows no offset effect (every value inside +-0.34 %), and the AMD CPU loses +5 to +11 %. So the effect is a property of the AMD system, not of tron's code, the build or the read rate. Which part of the AMD system causes it is not named." Also: "the Intel memory supply was under load in these runs: its row loop is 6 to 20 % slower with 48 than with 24 threads for 8 to 1 query rows".
K6. Labeled hypothesis (not claimed as shown): "with 4 to 16 query rows the row loop depends on the hardware prefetch for the K rows (the instruction window of the core holds few rows), and at the slow offset the hardware prefetch brings them later; with 1 or 2 query rows the core issues the loads of many rows ahead by itself."
`

const REVIEWERS = [
  {
    key: 'numbers',
    prompt: `${COMMON}
Your scratch folder: ${SCR}/numbers
${CLAIMS}
YOUR TASK: a complete numbers audit of K1 to K5 and of the README State rows with time stamps 02:25 to 02:39 UTC. Recompute every number from the raw output files (parse the lines "W at offset ..." and "difference of the visit time ..."), every percentage and ratio (1.24 times, 1.90 times, 37 %, 4 %, the correlations 0.825, 0.826, 0.791, 0.976 with Pearson's and Spearman's formulas, "6 to 20 % slower with 48 than with 24 threads"). Check the check sums of the runs against each other (equal check sum for equal build and thread count). Check that every run used 1 GiB pages, and the load averages written in the files. Report every mismatch. Also list any statement in these README rows that the files do not support.`,
  },
  {
    key: 'code',
    prompt: `${COMMON}
Your scratch folder: ${SCR}/code
${CLAIMS}
YOUR TASK: review the programs and scripts for faults that could CREATE or HIDE the measured effect.
- kvmini4.c: is the claim "the two settings differ only in the offset of W" true in the code? Does the timing (rdtsc placement, the conversion to ns, the order slow, fast, fast, slow, the warm-up, the per-thread sums) favour one setting? Is the difference line computed correctly, and is its standard error sound? Could the pool layout make W share lines or pages with S, Q or the slot block at some offsets (for example W at 64 against 1,088)? Does the 'place' function give the stated offsets? Is anything undefined or racy (threads start a batch together through g_epoch and g_done)?
- kvmini4_rate.c: does the delay loop touch memory, or change the compiled row loop or softmax code in a way that matters? Compile it and kvmini4.c with the build line in the file header and compare the function batch with objdump (the earlier check found: other registers, a few more 8-byte stack accesses per query row, equal loop over the pairs of V rows). Is "busy work after every K row" a fair model of "the CPU runs the same loop slower"? Name what it does not model.
- kvmini4_heads.c: with fewer query rows the arrays S, Q and W shrink (256 bytes per query row). Does anything else change (the slot block, the results area, the lookup, the check sum)? Is it fair to call the Intel run with 8 query rows "the read rate of the AMD CPU with 16"? What else differs between those two runs?
- Scripts kvmini4-a07-1.sh to -4.sh and kvmini4-3b35-3.sh: thread lists, order of runs (drift), guards. On Intel the script pins itself to the CPUs 72-74; on AMD the main thread is not pinned. Could the spinning main thread disturb the workers differently on the two machines?
- Read K6 against the code: is "the instruction window holds few rows" a fair statement for 16 query rows (count the instructions of one row from the objdump listing)?
Report each fault as a finding with the file and line.`,
  },
  {
    key: 'logic',
    prompt: `${COMMON}
Your scratch folder: ${SCR}/logic
${CLAIMS}
YOUR TASK: attack the reasoning of K2, K5 and K6. The owner of this work has a standing rule: "a problem that shows on AMD and not on Intel needs a proved difference between the two systems". Decide whether K5 meets that rule and how far.
- Is "matched read rate" enough to compare the two machines? List every other difference that could explain "AMD yes, Intel no" and that the data on disk does not exclude: memory bandwidth and latency of each machine, the load of the other user on the Intel machine (load average 61 to 76 from the other socket), the size and sharing of the third-level cache, the first-level cache (AMD 32 KiB with 8 ways, Intel 48 KiB with 12 ways), thread placement (2 threads per 8-core cache group on AMD against 24 cores of one 72-core cache on Intel), frequency, the pages (1 GiB on both: check the files), the memory node of the pages. For each: which stored number speaks for or against it, and which measurement would decide it.
- "The Intel memory supply was under load": is "row loop 6 to 20 % slower with 48 than with 24 threads" a sound sign of that? Compare with the AMD numbers (1, 12, 24, 48 threads in kvmini4-run1.txt).
- K2: does "the effect is gone at 1.9 times the row loop time" really mean that the Intel mirror says nothing? Could the busy work itself remove the effect for another reason (for example by giving the hardware prefetcher idle time after every row, which a uniformly slower loop would not give)?
- K3: the AMD row loop time is 3,263, 2,738, 2,660, 2,084, 2,087 ns for 16, 8, 4, 2, 1 query rows, and the effect is largest with 8 and absent with 1. Is K6 the best reading? Give at least two other readings and say what would separate them.
- Give the wording of K5 that you would defend, and the list of limits that must stand beside it. Say plainly whether "why only on the AMD CPU" is answered, partly answered or not answered by these tests.
Use the stored vendor texts if they help: /home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/vendor-texts.md and /home/jhan/workspace/ai-runs/intel-prefetch-docs-20261202 (SOURCES.txt first). Do not use the web.`,
  },
]

const results = await pipeline(
  REVIEWERS,
  r => agent(r.prompt, { label: `review:${r.key}`, phase: 'Review', schema: REVIEW_SCHEMA }),
  (review, r) => {
    if (!review) return { key: r.key, review: null, verdicts: [] }
    const majors = review.findings.filter(f => f.severity === 'major')
    if (!majors.length) return { key: r.key, review, verdicts: [] }
    return agent(`${COMMON}
Your scratch folder: ${SCR}/verify-${r.key}
${CLAIMS}
A reviewer of the area "${r.key}" reported the major findings below. Your job: check EACH finding against the files yourself. Default to confirmed=false unless you can reproduce the problem from a file. For each finding give: confirmed (true or false), the reason with the file and the number you found, and a corrected statement that the report can use (the exact sentence with the right number or the right limit). If the finding is half right, set confirmed=true and write the narrower corrected statement.

Findings (JSON):
${JSON.stringify(majors, null, 1)}
`, { label: `verify:${r.key}`, phase: 'Verify', schema: VERDICT_SCHEMA })
      .then(v => ({ key: r.key, review, verdicts: v ? v.verdicts : [] }))
  }
)

return results.filter(Boolean)

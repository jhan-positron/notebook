export const meta = {
  name: 'verify-followup-claims',
  description: 'Adversarial desk review of the main claims of the Intel against AMD follow-up (hello-world repro, perf capture, Intel queue, record numbers, mechanism alternatives), with a verifier per reviewer',
  phases: [
    { title: 'Review', detail: 'five independent reviewers try to refute the claims from the files on disk' },
    { title: 'Verify', detail: 'one verifier per reviewer checks each major finding against the files' },
  ],
}

const X = '/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203'
const RES = '/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203'
const TRONSCAN = '/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3/es-G-scan.txt'
const SCR = '/tmp/claude-0/-home-jhan-workspace-intel-AMX-muse-glimmer/62013e3d-656a-4524-adf5-03b755751b4e/scratchpad/verify-A'

const COMMON = `
You are an independent reviewer. Your job is to try to REFUTE the claims below from the files on disk. Do not trust the record text: recompute from the rawest files you can find.

Background (plain words):
- tron is an inference program. Its attention kernel for the model Muse Glimmer 30B (function apply_page_tok) works page by page. One page holds 64 stored tokens. Per page visit it runs a "row loop": dot products of the query with 64 stored key rows (K rows, 256 bytes each) for 16 heads, with a store of each score into a small array S (in tron: s_pages). Then a "softmax step" per head writes a second small array W, and sums value rows (V rows). Q is the small array with the query copies (in tron: dot_q).
- Known from earlier work on the AMD EPYC 9654 CPU: the row loop is slower when the array that the softmax step writes starts 0 to 640 bytes after a 4 KiB boundary. tron's own measurement of this is the scan "ES" in ${TRONSCAN} (32 offsets in steps of 128 bytes). On the Intel Xeon 6962P no such offset effect was measured. A software prefetch request 8 K rows ahead removed 71 % of the layer time loss on AMD.
- This follow-up (folder ${X}, results ${RES}, record ${X}/README.md with design sections and a "## State" table of time-stamped rows) has these items: (1) measure the prefetch fix on the Intel machine delphi-3b35, (3) test the Intel CPU with AMX on (AMX = the Intel matrix instruction set; production has it on), (4) a perf capture aimed at the K-row reads on AMD (and Intel if possible), (5) reproduce the delay with a simple C program. The C programs: kvhello (lab program with levels 0 to 6; source ${X}/hello/kvhello.c) and kvmini (short program, ${X}/hello/kvmini.c). The AMD test machine is andoria-07 (2 x EPYC 9654).
- A "setting" of kvhello is one triple of offsets S:Q:W inside a 4 KiB page. The rule fixed before the runs: a setting is "slow" when its paired difference against the median setting has its whole 97.5 % interval above +1.0 % of the median visit time.

Hard rules for you:
- Desk work only. Do NOT use ssh. Do NOT start any program on a test machine. Do not send messages to other agents or to any outside service.
- Read files freely under ${X}, ${RES} and /home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130. You may run python3 with ONE process for recomputation. Never cd in a shell command; use absolute paths.
- Do not edit or create any file outside your scratch folder (given below). Create it with mkdir -p first.
- A finding must name the file (and the line or the JSON key) that shows it. If you cannot show it from a file, give it severity "note" and say what measurement would decide it.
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

const REVIEWERS = [
  {
    key: 'hello',
    prompt: `${COMMON}
Your scratch folder: ${SCR}/hello

CLAIMS TO REFUTE (item 5, the hello-world experiment, chain 4 and chain 4b on andoria-07, 2026-12-04 01:37 to 01:52 UTC):
H1. kvhello level 4 (binary ${X}/hello/kvhello.h4; level 4 = level 3 plus tron's exact memory accesses after the row loop), 24 threads (2 per third-level cache group), W alone moved while S and Q stay at offset 2,304: the row loop part of the visit time as a function of the W offset has Pearson correlation 0.844 with tron's scan ES (loop ticks by offset) over the 32 common offsets, Spearman 0.833. Over the 26 offsets outside 0 to 640 the correlation is 0.508. No circular shift of the kvhello curve gives more than 0.592. Level 3 had 0.20. Against tron's layer time the correlation is 0.740.
H2. Slow W offsets by the rule: 0, 64, 128, 192, 448, 512, 576, 640, then 2,496 to 2,688, and 4,032. Maximum +6.14 % of the visit at offset 64. Fast band 768 to 1,600 (-0.51 to -0.87 %). The second peak at 2,496 to 2,688 (+1.64 to +3.70 %) is NOT in tron's scan (tron there: +0.04 to +0.49 %).
H3. Offset by offset (kvhello visit %, tron loop ticks %): 0: +5.72, +4.23; 128: +4.77, +5.29; 256: +0.40, +1.07; 384: +1.27, +2.19; 512: +4.17, +3.63; 640: +2.22, +2.63; 768: -0.73, -1.31; 1,024: -0.76, -2.71; 2,304: +0.15, +0.53.
H4. Level 5 (tron's per-row code and load order): correlation 0.852, maximum +5.95 %. Level 6 (job mode, gap 50 us): 0.820, visit up to +16.42 %. 48 neighbour CPUs 0.823. 71 threads 0.809.
H5. What the level 4 effect needs (chain 4b; level 4, W alone, 32 offsets in steps of 128; values = median visit ns, minimum %, maximum % against the median setting, slow settings): 24 threads 5,706.5 ns, -0.74, +5.28 %, slow 0, 128, 512, 640, 2,560, 2,688; its repeat 5,719.2, -0.64, +6.14; 1 thread 5,214.4, -0.18, +0.14, none slow; 2 threads in one cache group 5,330.3, -0.36, +0.81, none; 12 threads (1 per group) 5,313.1, -0.20, +0.50, none; 48 threads (4 per group) 8,485.9, -0.43, +13.34, same slow settings; 96 threads 15,914.2, -1.44, +0.54, none; prefetch request 8 rows ahead 5,693.2, -0.23, +1.78, slow 0 and 128; 4 KiB pages 5,964.4, max +0.90, none; transparent huge pages 5,910.0, max +0.33, none; 32 MiB per thread 5,250.6, max +0.34, none; 8 MiB per thread 4,781.4, max +0.27, none.
H6. Conclusion drawn: "a plain C program reproduces tron's AMD delay, and follows tron's own offset rule (same slow band 0 to 640), with these limits: a second peak that tron lacks; rule 3 of the design fails by its letter; rule 5 fails."

Files: results ${RES}/andoria-07/hello/ (scan-h4-w.txt/.json, scan-h4-all.txt/.json, scan-h4b-w.txt/.json, scan-h4b-tog.txt/.json, h4b-split/, ladder-h4-*-L?.txt raw files, chain-h4.log, chain-h4b.log, list-h4-used.txt). Tools ${X}/hello/kvhello_scan.py, h4_tools.py, run-ladder.sh, chain-h4.sh, kvhello.c. Design: README section "### Chain 4 on the AMD machine" (rules 1 to 7, fixed before the run) and the State rows from 01:37 UTC on.

Attack lines to try (and any other you find):
- Recompute the correlations and the slow settings from the RAW ladder files, not from the scan JSON. Check the pairing, the median setting, the interval, and the mapping from setting number to offset.
- Is 0.844 driven by few points? Leave-one-out, rank correlation, the band 0 to 640 against the rest. Is the comparison with tron's scan fair (same offsets, same quantity, tron measured on another machine of the same CPU model)?
- Was the level picked after seeing the data (levels 4, 5, 6 and many scans)? Check the design text and time stamps: which rules were fixed before the run, which read-outs were added after.
- Trap known: run-ladder.sh always adds its own scan of 64 settings (-S 64) when a list gives fewer than 64 settings. Check that chain 4b numbers come from the right settings.
- Does the code of level 4 in kvhello.c do what the record says (tron's exact step after the row loop)? Check for a bug that would create an offset effect of another kind (for example an alignment fault of the program itself, a split-line store at some offsets, a timer placed inside the wrong part).
- Does "row loop part" hold all of the effect? Compare the parts.`,
  },
  {
    key: 'perf',
    prompt: `${COMMON}
Your scratch folder: ${SCR}/perf

CLAIMS TO REFUTE (item 4, the perf capture on the AMD machine andoria-07, IBS = instruction-based sampling of AMD, and counters):
P1. tron itself (probe build E; both work arrays at offset 512 = slow, against 2,304 = fast; 4 runs in the order slow, fast, fast, slow; 2026-12-04 00:52 to 01:13 UTC): K-row reads that missed the first-level data cache (L1): 6.49, 6.60 % (slow) against 1.62, 1.72 % (fast), ratio 3.93. Of these misses 79.1, 79.7 % against 57.8, 54.8 % also missed L2. Cache-miss wait per K-row read 15.47, 15.29 against 7.75, 7.29 cycles. By block of 16 rows: block 0 7.67 against 3.72 %; blocks 1 to 3 5.83 to 6.36 % against 0.79 to 1.12 %.
P2. TLB: L1 TLB misses of K-row reads 25 of 134,572 (0.019 %, slow) against 35 of 143,037 (0.024 %, fast). L2 TLB misses 0 of 277,609. Six TLB counters have slow/fast ratios 0.978 to 1.060. Fill stores of s_pages with a TLB miss: 35 of 4,251 (0.82 %) against 12 of 4,675 (0.26 %), an upper bound of 0.27 % against 0.22 % of the kernel cycles (est.).
P3. Decode rate of these runs: 77.03, 77.04 (slow) against 79.55, 79.60 (fast) tokens per second per user (-3.19 %). Data reads that missed L2: x 1.52.
P4. Positive control of the method: kvhello level 3 on 4 KiB pages shows TLB misses of the K-row loads (L1 TLB 0.7412 %, L2 TLB 0.6151 %; block 0: 2.96 / 2.46 %); on 1 GiB pages 0.0000 %.
P5. kvhello level 4 (W at 64 slow against 1,088 fast, two captures per side): K-row loads missing L1 3.66, 3.72 % against 2.01, 2.07 %; block 0 8.06, 8.07 against 6.99, 7.13 %; blocks 1 to 3 2.06 to 2.29 % against 0.30 to 0.44 %, with an L2-miss share of 84 to 90 % against 25 to 33 % and a mean wait of 390 to 460 against 68 to 95 cycles; TLB misses 0.0000 %; stores into W that miss L1 56.12, 57.57 % against 13.25, 13.78 %. Counters per 1,000 stores (slow, fast): visit 6,008.8 / 5,649.0 ns; cycles in which a load was not complete 2,533.9 / 1,887.3 (+34.3 %); data reads that missed L2 16.53 / 7.80; prefetch requests that went to memory, all classes 173.87 / 186.99 (-7.0 %); prefetch requests that found the line in L2: L2 up/down 23.62 / 4.04, L2 stride 18.40 / 9.12, L1 stride 21.62 / 15.00; L1 TLB misses 0.0034 / 0.0032; loads blocked by an older store (ls_bad_status2.stli_other) 85.98 / 86.19.
P6. Conclusion drawn: "On the AMD CPU the delay is in the cache supply of the K rows: at the slow offset the rows of the later blocks are not yet in L1 (and mostly not in L2) when the loop reads them. It is not a page-map (TLB) delay." The owner of the task expected a TLB miss to be the main cause, so this conclusion must be solid. Labeled hypothesis (NOT claimed as proved): "the hardware prefetch of the K rows keeps less lead at the slow place".

Files: record ${X}/amd-capture.md (results in its section 12); ${RES}/andoria-07/tron-cap/ (verdict.txt, readout.txt, readout.json, timesplit.txt, tlbcheck.txt, l2/, logs); tools ${X}/a07/kcap_readout.py, kcap_verdict.py, kcap_timesplit.py, kcap_tlbcheck.py, ibs_parse2.py, specs/kcapw.spec. kvhello captures: ${RES}/andoria-07/perf/ (ibs-i3k-L3.report.txt/.json, ibs-i5-L4.report.txt/.json, ibs-i5-L4-arrays.txt/.json, perf-c4-L3.txt/.json, perf-c5-L4.txt/.json, perf-c5p-L4.txt/.json) with tools ${X}/hello/ibs-kv.sh, ibs_parse.py, ibs_kv_report.py, ibs_small_arrays.py, perf-kv.sh, perf-kv-pf.sh, perf_kv_report.py. README State rows from 00:50 UTC on.

Attack lines to try (and any other you find):
- Recompute the shares from the sample lists or the JSON. Check the denominators and how a sample is assigned to "K-row read" (address range, instruction address). Could the assignment differ between the slow and the fast run?
- Does the parser read the right bits of the IBS registers for "L1 miss", "L2 miss", "L1 TLB miss", "L2 TLB miss" and the miss latency? Check against the AMD register layout as far as the stored vendor texts allow (${RES}/../amd-mech-20261130/vendor-texts.md), and name every bit you could not check.
- Could a TLB cost hide where the samples do not look: on the stores, on the page walk itself, on the small arrays (they lie on 4 KiB stack pages), in the kernel? Is the bound of P2 sound?
- Is "cache supply, not TLB" the only reading? Name other mechanisms that give late K rows without a TLB miss, and say for each whether a file on disk speaks for or against it.
- Sampling bias: the sample windows of the tron runs lie at different tokens between slow and fast (the record says prediction 8 failed for this reason). Which numbers survive this, which do not?
- Check every failed prediction that the record lists (1, 4, 7, 8): is each stated plainly, and does any failure weaken P6?`,
  },
  {
    key: 'intel',
    prompt: `${COMMON}
Your scratch folder: ${SCR}/intel

CLAIMS TO REFUTE (items 1 and 3, the queue "fq" of 115 runs on the Intel machine delphi-3b35, ended 2026-12-04 02:13:26 UTC). Design and rules (fixed before the run): ${X}/intel-queue.md. Read-out: ${RES}/delphi-3b35/fq-readout.txt and fq-readout.json, made by ${X}/fq-readout.py. Raw runs: ${RES}/delphi-3b35/l2/ (per run .json, .txt, .ok), chain log ${RES}/delphi-3b35/l2-chain.log, run list ${RES}/delphi-3b35/queue-extra-fq.spec, load snapshots load-snapshot-*.txt.
I1. Part 1, fix build (the software prefetch request for the K rows) against base build, 8 pairs each, difference fix minus base in percent of base, 97.5 % interval:
  - 4 users, AMX on: layer time -0.114 % (-0.757 to +0.530); decode rate -0.005 % (-0.784 to +0.774).
  - 4 users, AMX off: layer time -0.379 % (-0.748 to -0.010); decode rate +0.267 % (-0.168 to +0.703).
  - 16 users, AMX on: layer time -0.002 % (-0.375 to +0.370); decode rate -0.513 % (-1.270 to +0.243), verdict "open" by the rule.
  - 16 users, AMX off: layer time -1.519 % (-1.727 to -1.311); decode rate +1.044 % (+0.654 to +1.435).
  Conclusion drawn: "The prefetch fix shows no regression on the Intel CPU: no layer-time loss of the yardstick size (+1.17 %) in any of the 4 cases; the decode rate shows no loss of the yardstick size (-0.85 %) in 3 cases and is open in 1 case (16 users, AMX on: the interval includes 0 and reaches below the limit)."
I2. Part 2, probe build with AMX on, the softmax-written array at offset 512 (A, slow on AMD) and 2,304 (B, fast on AMD), without (0) and with (8) the prefetch request, 6 rounds per cell:
  - A0 - B0: 4 users layer time +0.321 % (-0.137 to +0.780), 16 users +0.087 % (-0.196 to +0.371).
  - A8 - A0: 4 users +0.032 % (-0.419 to +0.483), 16 users -0.084 % (-0.243 to +0.076). Decode rate 4 users -0.308 % (-0.564 to -0.053), the only interval of part 2 for layer time or decode rate that excludes 0.
  - B8 - B0: 4 users +0.324 % (-0.056 to +0.703), 16 users -0.069 % (-0.393 to +0.256).
  Conclusion drawn: "With AMX on, the Intel CPU shows no offset effect of the yardstick size: all six layer-time verdicts are 'same' (inside +-1.17 %). Of the six decode-rate verdicts two are 'same' and four are 'open' (interval wider than +-0.85 %). The prediction 'all twelve same' failed for these four by the letter of the rule."
I3. Limit stated: with AMX on, the dot-product loop that the probe switches move works on about 3.7 % of the key tokens (AMX share 96.28 to 96.31 %), so part 2 does not test the arrays of the AMX code path. Every run has tron's timers on (pilot runs).
I4. The three reference runs span 0.59 % of their mean layer time (limit 1.17 %), so the queue is not noisy by its rule. Machine load before the runs: busy_all 21.2 to 21.5 %, busy_node0 42.4 to 42.6 % (another user's half), busy_node1 0.0 to 0.35 % (our half).

Attack lines to try (and any other you find):
- Recompute every mean, sd and interval from the raw run files, not from the read-out JSON. Check the factor (1.0045 for 8 pairs, 1.2914 for 6 pairs: which t quantile is it, and is "97.5 % interval" the right name?).
- Check the pairing and the order (which build ran first in which round), and that both arms of a pair ran next to each other in time (chain log time stamps).
- Check per run: the sha256 of the build, the environment (TRON_AMX_DISABLE, probe switches), the AMX share, the number of users and tokens. Look for a run that should have been left out.
- Does the fix build really hold the prefetch instructions in the code that runs in each case? With AMX on, how much of the work can the fix touch at all? Is "no regression with AMX on" then a weak statement, and is that said?
- Is the yardstick fair? Would a regression of 0.5 % in the decode rate pass unseen? State the smallest loss that this queue would have found per case.
- Does busy_node1 show that our half was quiet in every run? Any outlier run (for example pair 3 of 4 users AMX on with +1.39 %)?`,
  },
  {
    key: 'record',
    prompt: `${COMMON}
Your scratch folder: ${SCR}/record

TASK (a numbers audit, not a claim review): the record ${X}/README.md has a "## State" table. Take every row with a time stamp from 2026-12-04 00:50 UTC to the end of the table. For every number in the detail text of these rows, find the read-out or raw file it comes from and compare. Sources: ${RES}/andoria-07/hello/ (kvmini-run4.txt, kvmini-run5.txt, scan-h4-*.txt/.json, scan-h4b-*.txt/.json, h4b-split/), ${RES}/andoria-07/perf/ (ibs-i3k-L3.report.*, perf-c4-L3.*, ibs-i5-L4.report.*, ibs-i5-L4-arrays.*, perf-c5-L4.*, perf-c5p-L4.*), ${RES}/andoria-07/tron-cap/ (verdict.txt, readout.txt, readout.json, timesplit.txt, tlbcheck.txt), tron's scan ${TRONSCAN}, and for cache geometry any stored lscpu or sysfs dump under ${RES}/andoria-07/.
Report in "recomputed" every number that you checked (quantity, reported, recomputed, match). Aim to check all of them; if you must stop early, say in the summary how many rows you covered and which you did not.
Report as findings: every mismatch above rounding (major), every number that has no source file on disk (minor), every time stamp in a row text that contradicts the files' own time stamps or logs (minor), every statement of a row that a later row contradicts without a correction note (minor).
Also check two derived statements: (a) "about 70 % less" for the prefetch request at level 4 (peak +1.78 % against +5.28 to +6.14 %), (b) "-7.0 %" for the prefetch requests that went to memory at level 4.`,
  },
  {
    key: 'mechanism',
    prompt: `${COMMON}
Your scratch folder: ${SCR}/mechanism

TASK (a completeness review of the reasoning, the question is "why only on the AMD CPU"): read the chain of inference from the offset effect to the hypothesis, and list what is NOT excluded.
State of the reasoning that the report will give:
- Observed on AMD (tron and the C program kvhello level 4): at the slow offset of the softmax-written array, K rows of the later blocks of a page miss L1 3 to 7 times as often, most of these also miss L2, there is no TLB difference, loads blocked by an older store are equal, prefetch requests that reach memory drop by 2 to 7 %, and three prefetcher classes (L2 up/down, L2 stride, L1 stride) answer more requests that find the line in L2.
- The effect needs: load on the third-level cache group (2 or 4 threads per group of 8 cores, not 1, not all), K and V rows on 1 GiB pages, K rows from memory (not with 8 or 32 MiB per thread), and it shrinks by about 70 % with a software prefetch request 8 rows ahead.
- Level 3 form (kvmini, another offset rule than tron): the effect stays when the whole L1 content is replaced after the softmax step (build x5), it moves when the row order of W is reversed, and with a decoy softmax pass the delay follows the pass that ran last (36 threads).
- Labeled hypothesis: "the hardware prefetch of the K rows from memory keeps less lead at the slow place, because the softmax pass leaves a state in the hardware prefetchers". Deciding test proposed: switch single prefetchers off with MSR C000_0108 on an AMD machine (needs root).
- Intel side so far: no offset effect in tron (AMX off and AMX on); the mirror of the C program on the Intel machine is running now.

Your task:
1. Check each observation above against the files (README State rows from 2026-12-03 on; ${RES}/andoria-07/perf/, ${RES}/andoria-07/hello/, ${RES}/andoria-07/tron-cap/, ${X}/amd-capture.md). Flag any that the files do not support as worded.
2. List alternative mechanisms that could give the same observations, for example: partial address match between stores and loads (4 KiB aliasing), the linear-address way predictor of the AMD L1 data cache, set conflicts in L1 or L2 between the small arrays and the K rows, the stream prefetchers stopping at a 4 KiB boundary of the small arrays, the up/down and stride prefetchers training on the softmax writes and taking request slots (miss address buffers) from the K-row stream, effects of the two threads of a core, memory bandwidth under load. For each: which stored observation speaks for it, which against it, and which measurement (without root if possible, with root if needed) would decide it. Use the stored vendor texts: /home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/vendor-texts.md and the folder /home/jhan/workspace/ai-runs/intel-prefetch-docs-20261202 (SOURCES.txt first). Do not use the web.
3. Say whether the hypothesis as worded is the best supported reading, and give the wording you would defend. Say which of the listed needs (load, 1 GiB pages, memory) the hypothesis explains and which it does not.
4. Say what a proved difference between the AMD and the Intel system would need, and whether the planned tests give it.
Report each alternative and each unsupported observation as a finding (severity by the rules above; an alternative that no file excludes is "minor" when the report must name it as open, "note" otherwise).`,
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

A reviewer of the area "${r.key}" reported the major findings below. Your job: check EACH finding against the files yourself. Default to confirmed=false unless you can reproduce the problem from a file. For each finding give: confirmed (true or false), the reason with the file and the number you found, and a corrected statement that the report can use (the exact sentence with the right number or the right limit). If the finding is half right, set confirmed=true and write the narrower corrected statement.

Findings (JSON):
${JSON.stringify(majors, null, 1)}

Context of the reviewer's area (the claims it reviewed and the file list):
${r.prompt.split('Hard rules for you:')[1].split('Your scratch folder:')[1]}
`, { label: `verify:${r.key}`, phase: 'Verify', schema: VERDICT_SCHEMA })
      .then(v => ({ key: r.key, review, verdicts: v ? v.verdicts : [] }))
  }
)

return results.filter(Boolean)

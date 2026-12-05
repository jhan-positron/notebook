export const meta = {
  name: 'review-aq2-tools',
  description: 'Review the run list, sampler hooks, register rules, read-out and planned conclusions of the second run queue (aq2) before it starts, then try to refute each finding',
  phases: [
    { title: 'Review', detail: 'four reviewers with different lenses read the tools, the design note and the listings' },
    { title: 'Verify', detail: 'one skeptic per finding tries to refute it' },
  ],
}

const X = '/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203'
const RES = '/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203'
const SCR = '/tmp/claude-0/-home-jhan-workspace-intel-AMX-muse-glimmer/62013e3d-656a-4524-adf5-03b755751b4e/scratchpad'

const COMMON = `
You review the tools of a timing experiment BEFORE its second run queue starts. A finding of yours can still change that queue, so concrete and checked findings matter more than many findings.

Background:
- "tron" is an inference program. "rinzler" is its server program. With AMX (an instruction set of the Intel CPU) on, the "AMX code" of tron handles about 96.3 % of the key tokens of the model Muse Glimmer 30B (16 query heads per KV head). It has five work arrays: Q (packed query, heap, 4096 bytes per token), T (s_transposed, stack of the first kernel qk_rowmajor_128x4, 4096 bytes), S (s_pages, stack of the calling function apply_dense_amx_page, 4096 bytes), P (thread-local P of the second kernel weights_times_v_128x4, 2048 bytes), O (amx_o, stack of the calling function, 8192 bytes).
- Question of the experiment: does the place of these arrays inside a 4096-byte page (the "offset" = address modulo 4096) change the layer time or the decode rate on an Intel Xeon (test machine delphi-3b35)? On an AMD machine the place of the score array S of ANOTHER code path (512 slow against 2304 fast) changed its time.
- Test build YB = probe build Y (tron commit 8ea3868a3f) plus one environment switch per array (TRON_PROBE_AMX_Q_OFFSET, _T_, _S_, _P_, _O_; multiples of 64 from 0 to 4032). The patch itself is reviewed already (record: ${X}/build-ya-review.md). Do NOT review the patch again.
- Queue aq (123 runs: part A = S at 512 against 2304; part B = a scan of 40 random placements against placement 0) is RUNNING on the test machine now. Queue aq2 (89 runs) starts after it: part C (slowest against fastest placement of the scan, 6 pairs per cell), then in each of 6 rounds and each cell a chain of five settings DY, DB, E0, N, N2 (forward in rounds 1, 4, 5 and reversed in rounds 2, 3, 6), then one reference run and four "position runs".
  - Cells: T = 4 users, X = 16 users; prompt 2048 tokens in both.
  - DY = probe build Y. DB = build YB at the places that probe build Y has (Q 3968, T 3968, S 0, P 1472 est., O 0). E0 = build YB at placement 0 of the scan (Q 3968, T 64, S 2880, P 640, O 1664).
  - N = build YB at the places that I read for the nightly build y from stored register samples (T 3008, S 512, P 1792, O 512; Q 3968 for all workers, although the nightly build gives each worker its own Q offset). N2 = N with the three stack arrays moved together by 1792 bytes (T 704, S 2304, O 2304).
  - Comparisons: part D = DB - DY in percent of DY (control of the patch), part E = DB - E0, part F = N - E0, part G = N - N2. Rule for each: 6 pair differences in percent, interval = mean +- 1.2914 x sd; "same" when the interval lies inside the yardstick (+-1.17 % for the layer time, +-0.85 % for the decode rate), "differs" when it lies outside, "open" otherwise. These rule values are FIXED (written before the runs). Check the implementation against the note. Do not propose other values.
  - Position runs: the server runs under a register sampler (spsample, ptrace) and gives no time value. The tool amx-places.py reads from the samples where the arrays stand in the two builds WITHOUT switches (nightly build y, probe build Y).

Paths:
- Design note: ${X}/intel-queue.md, section "## Part 3: the arrays of the AMX code" (line 673 to the end). Its subsection "### Changes after the reading of the nightly places" (about line 815) describes N, N2 and the position runs. "### Rules of part 3" (about line 871) holds the rules.
- Run list tool: ${X}/make-aq-spec.py. A TRIAL run list of the queue aq2 with dummy picks is at ${SCR}/trial-aq2.spec (made with: python3 -B ${X}/make-aq-spec.py part-c T:7:21 X:13:30 wrap=/var/tmp/jhan/intel-amd-followup-20261203/scripts-04). The real list will differ in the two placement numbers per cell only. The run list of the running queue is ${X}/i3b35/specs/aq.spec.
- Queue scripts (they run on the test machine from a staged copy of this folder): ${X}/i3b35/queue-extra.sh, l2-chain.sh, l2-run.sh, l2-start.sh, l2-stop.sh, l2-load.py, fq-stage.sh, fq-start.sh, settings-delphi-3b35.sh, spwrap.sh, spwrap-x.sh, spsample (binary; its source is in /home/jhan/workspace/intel-AMX/exec/pr5666-intel-amd-20261201/sampler-c).
- Read-out: ${X}/aq-readout.py (it loads ${X}/fq-readout.py and ${X}/amx-places.py). Register rules: ${X}/amx-places.py and ${X}/qaddr.py.
- Results of the running queue (READ ONLY; new files appear while you read): ${RES}/delphi-3b35/l2/ (one .txt, .json and .ok file per finished run; older runs of earlier queues are there too).
- Stored register samples of 2026-12-01: /home/jhan/workspace/intel-AMX/exec/results/pr5666-intel-amd-20261201/delphi-3b35/l2/sp/H__y__p39107.tsv and H__y__p39107.maps.0 (nightly build y as rinzler, 4 users, prompt 1024, AMX on). Stored outputs of my read-out: ${RES}/stored/amx-places-H__y__p39107.txt, ${RES}/stored/qaddr-H__y__p39107.txt and the listing ${RES}/stored/nightly-y-amx-kernels.s.
- Programs on this machine: nightly build y rinzler = /home/jhan/workspace/ai-runs/amd-regress-20261127-debs/unpacked/2026.11.26-d78690db/opt/positron/bin/rinzler (sha256 starts 83fc3961befa17d9, no symbols). Probe build Y rinzler = /home/jhan/workspace/ai-runs/amd-mech-20261130-build/swd-y/gen/rinzler (sha256 starts a0b197549f9e764e). Test build YB rinzler = /home/jhan/workspace/ai-runs/amd-mech-20261130-build/swd-yb/gen/rinzler (sha256 starts 5f2af43037274685). Source trees: /home/jhan/workspace/ai-runs/amd-mech-20261130-build/swd-y and swd-yb (h/tron/models/self_attention.hpp and the kernel headers that it includes).
- Synthetic test data (NOT measurements: random values that follow the plan): ${SCR}/fake13/clean and ${SCR}/fake13/candidate (each holds an l2 folder, queue-extra-aq2.spec, aq-readout.json, report-inputs.json). The read-out runs on them as: python3 -B ${X}/aq-readout.py --l2 ${SCR}/fake13/clean/l2 --json YOUR_FOLDER/out.json
- Time line measured in the running queue: cell T (4 users): the server port answers 14 to 16 s after the start, the first token comes 9.6 s after the load start, the load lasts 26 s. Cell X (16 users): port after 16 s, first token 30.7 s after the load start, the load lasts 72 to 73 s.

Hard rules:
- Do NOT run ssh, scp, rsync, curl or any command that reaches another machine. A timed queue runs on the test machine, and a side command there spoils it. Everything you need is on this machine.
- READ ONLY everywhere except your own new folder ${SCR}/review-aq2/YOUR_LABEL/. Do not edit, create or delete anything under ${X}, ${RES}, the other results folders or the build trees. Do not start a build. Do not run git commands that change a tree.
- Never use cd in a shell command (a hook prints a file list). Use absolute paths.
- At most 2 processes at a time. objdump on a 156 MB program: always with --start-address and --stop-address, one call at a time, and send its warnings to /dev/null (2>/dev/null).
- Counts, sizes, offsets and times: compute them with a command. Do not estimate.
- Report only what you checked yourself, with the command or the file and line that shows it. Say plainly what you did not check.
`

const FINDINGS_SCHEMA = {
  type: 'object',
  properties: {
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          title: { type: 'string' },
          severity: { type: 'string', enum: ['blocker', 'major', 'minor', 'note'] },
          file: { type: 'string' },
          line: { type: 'integer' },
          claim: { type: 'string' },
          evidence: { type: 'string' },
          suggested_fix: { type: 'string' },
        },
        required: ['title', 'severity', 'file', 'claim', 'evidence', 'suggested_fix'],
      },
    },
    checked_ok: { type: 'array', items: { type: 'string' } },
    not_checked: { type: 'array', items: { type: 'string' } },
  },
  required: ['findings', 'checked_ok', 'not_checked'],
}

const VERDICT_SCHEMA = {
  type: 'object',
  properties: {
    is_real: { type: 'boolean' },
    confidence: { type: 'string', enum: ['low', 'medium', 'high'] },
    reasoning: { type: 'string' },
    corrected_fix: { type: 'string' },
  },
  required: ['is_real', 'confidence', 'reasoning', 'corrected_fix'],
}

const LENSES = [
  {
    key: 'register-rules',
    prompt: `Your lens: the register rules of ${X}/amx-places.py (and of ${X}/qaddr.py for Q). The position runs of the queue aq2 are read with these rules, and the settings N and N2 were built from their result on the stored samples.
For EACH of the two programs (nightly build y, probe build Y) disassemble the two kernels at the addresses in the table PROGRAMS of amx-places.py (the first kernel is 0x4f7 bytes long in the nightly program, the second about 0x500) and check instruction by instruction:
(1) Are these the 16-head kernels and not the 4-head ones? Probe build Y may have symbols, or match it with the source. The nightly program has no symbols, so compare the instruction sequences of the two programs.
(2) For every rule (Q, S, T, caller in the first kernel; O, S, P in the second): does the register hold the array address at EVERY instruction pointer inside the range that the code tests? A sampled rip is the address of the next instruction, which has not run yet. Look for instructions inside a range that change the register (add, lea, mov, pop, xchg), for off-by-one errors at both ends of each range, and for a difference between the comment at the top of the file and the tests in the function read().
(3) Is the constant D right for each program (the lea after "mov %fs:0x0,%rax" in the second kernel), and does fs_base - D give the START of the thread-local array P of the 16-head kernel, not another thread-local object and not the 4-head copy? Probe build Y carries probe code: check that every rule still holds there, especially T = rsp, and say what stands at fs_base - D in probe build Y.
(4) Is s_transposed at rsp + 0 in both programs? Which stack objects of the calling function do rdx (first kernel) and rsi and rcx (second kernel) point to at the call sites? Find the call sites of the two kernels in each program and confirm that rdx is s_pages and rcx is amx_o.
(5) Run the tool on the stored table and compare with the stored output and with these numbers of the design note: T 3008 (35 threads), S 512 (41 threads), P 1792 (41 threads), O 512 (26 threads), caller 3136 (35 threads), thread pointer 1600 (41 threads), 71 sample lines in the first kernel and 44 in the second, 41 threads; Q (qaddr.py): 49 samples of 30 threads, 25 different offsets, none 0.
(6) The design note derives from the frame layout that in the nightly build T = S + 2496 and O = S (modulo 4096) at every stack position, so that a move of the whole stack by a multiple of 64 bytes moves T, S and O together. Check this derivation in the listing of the calling function of the nightly program. If a frame on the way is aligned to more than 64 bytes, the derivation fails: say so, with the instruction.
(7) Check the arithmetic of setting N2: (3008 + 1792, 512 + 1792, 512 + 1792) modulo 4096 against (704, 2304, 2304), and whether a real stack move of 1792 bytes is possible for the nightly build (64-byte alignment of the frames).
(8) Could a sample taken in the prompt pass (before the first token) differ from one taken in the decode steps for any rule? Could a worker thread run the 4-head kernel or another caller of the same kernels in this model?`,
  },
  {
    key: 'run-list-and-hooks',
    prompt: `Your lens: will the 89 lines of the run list of the queue aq2 run as planned, and will the four position runs give sample tables that the read-out can use?
(1) Format: read ${X}/i3b35/queue-extra.sh, l2-chain.sh, l2-run.sh, l2-start.sh, l2-stop.sh and settings-delphi-3b35.sh, and check every kind of line of ${SCR}/trial-aq2.spec against them: the fields, the arms (YB, Y, y), the cells (T, X, H), the hooks field "WRAP=...", the rounds field, the environment text. Is the environment text of a line with build Y or y handled as planned (the switches TRON_PROBE_AMX_* mean nothing to build Y and to the nightly build)?
(2) The hook: follow WRAP from the hooks field through queue-extra.sh and l2-run.sh into l2-start.sh. Is the folder of the sample table (the sp folder under the results folder) created? Does spsample accept "-o TABLE -- PROGRAM ARGS" together with -r -d -i -n -m (read its source)? What does each option do? Who stops the server at the end of a position run, and can the sampler leave the server stopped or leave a process behind (compare with the earlier position runs: ${X}/../pr5666-intel-amd-20261201 holds their scripts, and the tables are in /home/jhan/workspace/intel-AMX/exec/results/pr5666-intel-amd-20261201/delphi-3b35/l2/sp)? Does the pid that the scripts treat as the server (CPU pinning, the sha256 check of the run, the stop) point to the sampler or to rinzler in a wrapped run, and does every check still pass?
(3) Sample windows: with the measured time line (see above), does spwrap.sh (first sample 18 s after the start, 160 samples 250 ms apart) cover decode steps of cell T, and does spwrap-x.sh (40 s, 200 samples) cover decode steps of cell X? From which moment does the sampler count its delay? Compute the windows. With -r (only running threads are read) and 4 or 16 users: about how many sample lines in the two kernels can one expect? Use the stored table of 2026-12-01 as the yardstick (6085 lines, 71 in the first kernel, 44 in the second, cell H: 4 users, prompt 1024).
(4) Names: can a run name of the queue aq2 (cell__arm__pPASS) collide with a file that is already in ${RES}/delphi-3b35/l2/ or with a run of the queue aq? List the folder and check all 89 names. What does the queue do when a result file of that name exists?
(5) Balance: for each of the parts D, E, F, G and C, is the order of the two sides balanced over the 6 rounds, and how far apart in the chain are the two sides? Is any setting always directly after a run of another build (a build change may move page cache or frequency state)? Count it from the run list.
(6) Settings: are the offsets of DB, E0, N and N2 in the run list equal to the values named above? Does every line of build YB set all five switches with 4 digits, and is the environment text of all lines of builds YB and Y the same length?
(7) fq-stage.sh and fq-start.sh: will spwrap-x.sh be staged with its x bit, and does the expected-line count 89 match? Anything that makes the queue stop early or skip a line without an error?`,
  },
  {
    key: 'readout',
    prompt: `Your lens: the read-out ${X}/aq-readout.py with the functions of ${X}/fq-readout.py that it uses (one, show, same_word, loads_line), for the parts C to G and for the position runs. It was extended in a hurry, and its first form had two bugs that only the full path showed.
(1) Run it on both synthetic data sets (clean and candidate) and read the whole output. Compare each printed mean, interval and word with your own calculation from the synthetic result files for at least part F and part G of one cell (6 pair differences in percent of the second side, mean +- 1.2914 x sd, the yardsticks +-1.17 % and +-0.85 %).
(2) Signs and bases: is part D = DB - DY in percent of DY, part E = DB - E0 in percent of E0, part F = N - E0 in percent of E0, part G = N - N2 in percent of N2, as the design note says? Are the pairs formed by round number, and are the pass numbers of the two sides the ones of the run list?
(3) Void and incomplete: copy one synthetic data set into your folder and damage it, one case at a time: remove the .ok file of one run of part F; change the reported address of one array in one run of setting N; change the sha256 of one run; remove the sample table of one position run; make a position table with no line in the kernels. Does the read-out say so in each case, and does the JSON carry it so that a report cannot show a verdict? Does a void run of part F or G reach the list out["void"]?
(4) Position runs: is the rule set chosen by the arm (y: nightly-y, Y: probe-Y)? What does the read-out do with a thread that shows more than one offset for an array, and with an array that no sample shows? Is a position run kept out of every time comparison?
(5) The pick for part C (--pick): is "slow" the placement with the highest layer time and "fast" the lowest, and does it refuse a scan that is not complete or holds a void run?
(6) The summary lines at the end of main(): do they name every part, and can they print "complete" when a part of the queue aq2 is missing?
(7) The JSON keys that the report generator reads: ${X}/report/part10.py reads the read-out JSON. List every key of the parts F, G and positions that part10.py reads, and check that aq-readout.py writes it with the same name and type. You may generate a page from the synthetic inputs into your folder: REPORT_INPUTS=${SCR}/fake13/clean/report-inputs.json python3 -B ${X}/report/gen_report.py YOUR_FOLDER/page.html`,
  },
  {
    key: 'conclusions',
    prompt: `Your lens: what the planned comparisons can and cannot show. The user asked whether an offset effect exists on the Intel CPU with AMX on (their words on the missing test: "this is a worthy test"). Read the design note Part 3 and the source of the AMX code in the tree swd-yb (apply_page_tok, apply_dense_amx_page, the two kernels and their callers).
Report (a) each planned conclusion that the data cannot support, (b) each confound between the two sides of a comparison (parts A to G), (c) the smallest extra setting inside the queue aq2 (same builds, same machine, only switch values or run order changed) that would close a gap that matters.
Limits that I list already (do not report them again unless you can show that one is larger than stated): one Intel machine; 40 random placements; the K and V planes, v_star, m_star, s_star and three 64-byte stack arrays are not moved; build YB has 59 more instructions per page visit and a larger thread-local segment than build Y; all workers share one Q offset in build YB while the nightly build gives each worker its own; tokens were compared, not logits; N copies the places of the nightly build but not its code (other commit, other frame alignment).
Questions to test hard:
(1) Address pairs: the classic cause of an offset effect on an Intel CPU is a load whose address has the same low 12 bits as an earlier store that is still in flight (4K aliasing). For each kernel list from the source and the listing which arrays it reads and which it writes in the same loop, and at what distance in the loop. Then count over the 41 placements (python3 -B ${X}/make-aq-spec.py json prints them) and over the settings DB, N, N2, SA, SB: for each pair of arrays that one loop reads and writes, how many placements have the two offsets equal, or closer than 64, 128, 256 bytes modulo 4096 in the direction that matters. Say which pairs the scan covers and which it never brings close. Note that N, N2 and DB all have O = S modulo 4096 and E0 does not.
(2) Is N - E0 a fair test of "the places of the nightly build cost nothing with AMX on"? Is N - N2 the right counterpart of the AMD finding (S at 512 slow, 2304 fast) for the AMX code? On the AMD machine, which arrays moved together with S?
(3) The scan compares single runs against the mean of 8 runs of placement 0 with a limit of 1.17 %. Compute from the finished runs in ${RES}/delphi-3b35/l2/ (files T__YB__p970NN.json and X__YB__p980NN.json are the base runs; read-only, the queue still writes there) how large the run-to-run spread of the layer time of the base runs is so far, and say how small an effect one placement can show with one run. Do not print or interpret the values of single placements of the scan: that read-out is mine to do after the queue ends.
(4) Is there a cheap positive control: a setting that MUST show an effect if the method can see one (for example a placement that forces the known kind of conflict), so that "no difference" is not read from a method that cannot see a difference? Propose one only if you can argue from the code that it would show.`,
  },
]

const results = await pipeline(
  LENSES,
  lens => agent(COMMON + '\n\nYour label: ' + lens.key + '\n\n' + lens.prompt + '\n\nReturn your findings in the structured output. Severity: blocker = the queue would fail, a result would be read wrongly, or a planned conclusion would be false; major = likely to distort a result or to lose runs; minor = small risk; note = worth knowing, no change needed. In checked_ok list what you checked and found right (with the proof in a few words). In not_checked list what you could not check.',
    { label: `review:${lens.key}`, phase: 'Review', schema: FINDINGS_SCHEMA }),
  (review, lens) => {
    if (!review) return { lens: lens.key, findings: [], checked_ok: [], not_checked: [], failed: true }
    return parallel(review.findings.map((f, i) => () =>
      agent(COMMON + `\n\nYour label: verify-${lens.key}-${i}\n\nAnother reviewer (lens "${lens.key}") reported the finding below. Your task: try to REFUTE it. Read the cited lines and files yourself, repeat the reviewer's check with your own command, and decide whether the defect or risk is real for this use (the queue aq2 on the Intel machine, Muse Glimmer with 16 heads, 4 and 16 users). If you can, prove your verdict with a small test in your own folder. If the finding is real, give the smallest correct fix as exact replacement text (code, a run-list line, or a sentence of the design note). If it is not real, say exactly why.\n\nFinding:\nTitle: ${f.title}\nSeverity: ${f.severity}\nFile: ${f.file}${f.line ? ' line ' + f.line : ''}\nClaim: ${f.claim}\nEvidence: ${f.evidence}\nSuggested fix: ${f.suggested_fix}`,
        { label: `verify:${lens.key}:${i}`, phase: 'Verify', schema: VERDICT_SCHEMA })
        .then(v => ({ ...f, verdict: v }))
    )).then(vs => ({ lens: lens.key, findings: vs.filter(Boolean), checked_ok: review.checked_ok, not_checked: review.not_checked }))
  }
)

return { results }

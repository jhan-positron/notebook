export const meta = {
  name: 'scout-intel-amd-followup',
  description: 'Read-only scouts map the records, code, perf data and build recipes needed for the five follow-up tests',
  phases: [
    { title: 'Scout', detail: 'five read-only readers, one topic each' },
  ],
}

const COMMON = `
You are a READ-ONLY scout for an orchestrating agent. Your final text is consumed by that agent, not by a person.

Background. jhan investigates why tron's software attention kernel (tron = the inference program under test, rinzler = its production server, runtron = its command-line tool) loses about 2 % per attention layer on the AMD EPYC 9654 CPU and not on the Intel Xeon 6962P, when a per-thread work array (the "score array", s_pages, 4,096 bytes on the worker stack) starts 0 to 640 bytes after a 4 KiB page boundary (the "slow offset", e.g. 512; a "fast offset" is 2,304). The narrowest finding so far: at the slow offset the stored key rows (K rows) reach the dot-product loop late on the AMD CPU, and a software prefetch request for the K rows removes most of the loss. Records live under /home/jhan/workspace/intel-AMX (exec/<work>/README.md are the records, exec/results/<work>/ the result files, muse-glimmer/status/ the plans and handoffs).

Hard rules.
- Read only. Do NOT ssh to any machine. Do NOT edit, create or delete files under /home/jhan/workspace or /home/jhan/.claude. If you need a scratch file, use /tmp/claude-0/-home-jhan-workspace-intel-AMX-muse-glimmer/62013e3d-656a-4524-adf5-03b755751b4e/scratchpad/ only.
- Never use "cd" in a Bash command (a hook prints a long file list). Use absolute paths and "git -C <repo>".
- Do not check out branches or change any git state. Read other branches with "git -C <repo> show <rev>:<path>" or "git -C <repo> diff A B".
- Big files: read them in chunks or grep them. The records are long; read the parts that matter fully rather than guessing.
- Cite the file path (and section name or line number) for every fact. Write "not found" when the records do not say; never guess a number, a path or a command.
- Keep at most 6 busy processes; no heavy computation.

Output. One dense markdown report, at most about 2,000 words, structured by the numbered questions below. Exact paths, exact commands, exact numbers with units. End with a short list "Not found / uncertain".
`

const READERS = [
  {
    key: 'intel_runs',
    prompt: COMMON + `
TOPIC A: how the Intel test queues on delphi-3b35 were run, and what must change for two new queues.

Read:
- /home/jhan/workspace/intel-AMX/exec/intel-amd-diff-20261202/README.md : sections "Changes to the shared run scripts", "Test 2: build Y on the Intel CPU with AMX off", "Test 2b", "Test 3", "Test 9", "Test 10", "State", "References" (the file has 773 lines; the State table near the end is the source of truth for what ran and when).
- Scripts: /home/jhan/workspace/intel-AMX/exec/intel-amd-diff-20261202/i3b35/* (l2-chain.sh, l2-run.sh, l2-start.sh, l2-stop.sh, l2-prepare-arms.sh, queue-extra.sh, settings-delphi-3b35.sh, load-snapshot.py, l2-load.py, attnstats-summary.py, filepages.py) and i3b35/specs/*.spec; and in the parent folder make-k10-spec.py, k10-readout.py, make-users-spec.py, users-readout.py, make-test2-spec.py, test2-readout.py, sw-own-join.py, smoke-check.py, watch-queue-i3b35.sh, stage-scripts.sh.
- Result files: /home/jhan/workspace/intel-AMX/exec/results/intel-amd-diff-20261202/delphi-3b35/ (queue-*-start.txt, queue-extra-k10i.spec, head and tail of l2-chain.log and queue-extra.log, cleanup-and-load-*.txt, load-snapshot-*.txt, one run .json and .txt under l2/).
- Earlier Intel work: /home/jhan/workspace/intel-AMX/exec/pr5666-intel-amd-20261201/README.md and /home/jhan/workspace/intel-AMX/exec/amd-fix-20261128/README.md (search for "gscan", "AMX on", "delphi-3b35").

Questions.
1. Runbook from the records: the exact commands that staged the scripts to delphi-3b35 and started a queue there (copy them verbatim), where the staged script copies and the staged builds live on the machine, which marker files signal the end of a queue, how the watcher works, and how long one run takes.
2. Spec format: the fields of one spec line (cell, arm, pass id, environment, wrap...). The cells defined for delphi-3b35 (letter, engines, users, prompt length, generated tokens, huge pages, instance, port). Quote two real spec lines of the test 10 Intel queue.
3. AMX: how AMX off is selected (where is TRON_AMX_DISABLE set: settings file, spec line, arm?). Did ANY run in these records use AMX ON on the Intel CPU (which test, which result, which file)? Quote the numbers and the number of runs.
4. Arms and builds on delphi-3b35: arm letter -> build directory -> sha256 -> what it is (Y, Y2, E, nightly files x and y, others). How a new arm is added (l2-prepare-arms.sh, settings file), where the arm trees live on the machine.
5. Read-outs: what each read-out script computes (layer time, block ticks, share of slow blocks, join wait), the verdict words, the limits (2.6 us, 1.17 %, 37 ticks, others) and the interval factors for 4, 8 and 16 pairs. Does any script read the decode rate in tokens per second from a rinzler run (which field of which file)?
6. Guards and cleanup: what the run scripts check before a run (load snapshot, CPUs busy, cards open), what they refuse, what cleanup is done after a queue (huge page files, processes), and every recorded trap or lesson for delphi-3b35.
7. Proposal with concrete commands and spec lines for two new Intel queues, stating exactly which existing script or settings line must change: (i) AMX ON (production setting): the comparison "kernel as it is" at offsets 512 against 2,304 (TRON_PROBE_S_OFFSET / TRON_PROBE_Q_OFFSET of the probe builds) and the K prefetch request on against off (TRON_PROBE_K_PREFETCH=8), with 4 users and with 16 users; (ii) a base build against a build with the K prefetch fix, with AMX on and with AMX off, read as layer time and as decode rate. Say what the block timers of build Y can and cannot show with AMX on, if the records say.
`,
  },
  {
    key: 'kernel_code',
    prompt: COMMON + `
TOPIC B: the code of tron's software attention kernel, the probe builds, and the draft of the prefetch fix. The orchestrator will write a small standalone C program that imitates this loop, so be exact about sizes, strides, order of reads and writes.

Sources (read only, no checkout):
- tron repository: /home/jhan/workspace/tron . Branches of interest: jhan-attn-probe-y2 (commit 0b94c24945, probe build Y2), jhan-attn-probe-y (probe build Y), jhan-k-prefetch-draft (commit d75c66968e), tron main at da12ea94c2. List branches with "git -C /home/jhan/workspace/tron branch -a --list 'jhan-*'".
- Built trees: /home/jhan/workspace/ai-runs/amd-mech-20261130-build/swd-<letter> (source trees of the probe builds; swd-a holds the draft).
- Draft patch: /home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/draft-k-prefetch.patch
- Files: h/tron/models/self_attention.hpp (functions apply_page_range, apply_page_tok and callers), h/tron/kernels/amx_attn_iface.hpp, src/tron/kernels/amx_attn.cpp, and whatever they call for the dot products (the "dotter"), the softmax step and the weights-times-V step.
- Desk-read tools and their stored outputs: /home/jhan/workspace/intel-AMX/exec/amd-fix-20261128/kernel-listing.py , kernel-pair.py, and outputs under /home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/ ; /home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202/frame-read.py ; the record /home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/README.md (grep for "instructions", "vdpbf16ps", "cache lines", "frame", "dot_q", "s_pages").

Questions.
1. Shapes for Muse Glimmer 30B on the software (AVX) path: number of KV heads, query heads per KV head (kv_mul 16), head dimension, element type (bf16), bytes of one K row and of one V row, tokens per KV page (64), and how the K rows and V rows of one page are laid out in memory (contiguous? stride? alignment? in huge pages of 1 GiB? how far apart are the K block and the V block of a page?). Same for llama-3.1-8b in one line.
2. The loop nest of one kernel call in order, as pseudo-code with trip counts: copy of the query vectors into dot_q, the dot products per block of 16 key tokens (which lines of a K row are read, how many times, with which instruction; what is written to s_pages: element size, index order), the softmax or exp step (what it reads and writes, to which array), the weights-times-V step. How many pages does one call visit, and what is a "page visit" and a "job"?
3. The per-thread data: every array in the kernel stack frame (name, size, alignment, frame byte offset where recorded: s_pages, dot_q, others), every thread_local buffer the path touches (name, size). How is the frame aligned?
4. Threading: how a layer is split into jobs, how many worker threads an engine has, what the workers do while waiting (spin?), what "join wait" means in the timers.
5. The AMX path (Intel production): what apply_dense_amx_page does for a full page, which buffers it uses (stack or thread_local, sizes, e.g. the buffer P in weights_times_v_128x4), which pages still go through the AVX dot-product loop when AMX is on, and whether s_pages and dot_q are touched at all with AMX on.
6. The probe switches of builds Y and Y2: every environment variable (TRON_PROBE_*), its meaning, default, and how the offset placement of the arrays is implemented (e.g. alloca, over-allocated buffer plus an offset). Include the block timers: what a "block" is and how ticks are taken (rdtsc?).
7. The draft fix: quote the diff. Where does the prefetch sit, which address does it request (how many tokens ahead, which lines of the K row), which instruction results (prefetcht0?), in which kernels/models does it run (Muse Glimmer only? llama-3.1-8b?), and does that code run on the Intel CPU when AMX is on?
8. Compile facts: -march or target flags of the kernel, the instructions of the dot-product loop per key token if a listing is stored (count, loads, stores), and the measured pace (ns per key token) on each CPU if recorded.
`,
  },
  {
    key: 'amd_evidence',
    prompt: COMMON + `
TOPIC C: everything the AMD root-cause work established about WHEN the loss appears, which hypotheses were tested, and what a minimal reproducer must imitate.

Read fully (in chunks):
- /home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/README.md (1,108 lines, the record of the root-cause work; its state table near the end is the source of truth).
- /home/jhan/workspace/intel-AMX/muse-glimmer/status/12-1-handoff.md (the reviewed handoff; take numbers from it when it corrects the record).
- /home/jhan/workspace/intel-AMX/muse-glimmer/status/PR5666-root-cause.md (the plan with the hypotheses H1a, H1b, H1c, H7 ...).
- /home/jhan/workspace/intel-AMX/exec/intel-amd-diff-20261202/README.md sections "Test 9" and "Test 10" (hypotheses L and M).

Questions.
1. Table of established facts about the condition of the loss, each with its size (us per layer and percent), the machine, the build, the cell and the source: which array's position matters (score array s_pages, the array the softmax step writes, dot_q), the scan of offsets (which offsets are high, middle, low; step of the scan; is the curve relative to the page boundary or to another array), what TRON_PROBE_EXP_SEPARATE showed, what extra reads showed, "rows add up", "order in time has no role", "fetching the lines first halves the effect", the block timers (share of slow blocks, what a slow block is), the place in a call (first visit against next visits), the dependence on users and on the model (llama-3.1-8b).
2. Every hypothesis that was tested (H1a, H1b, H1c, H7, X2, X3, S1, M, W1 to W3, Y1, Y2, Z2, L, M and any other): one line each with the statement, the test, and the outcome in the record's words.
3. Counter runs (C1 and others): for every counted event the values at the slow and at the fast offset, with the run conditions and the source row. Say explicitly whether any data TLB event (first-level DTLB miss, second-level DTLB miss, page walks) was counted, and the result. Sampled reads (D1): the method, the machines, the numbers, and whether the samples say from which cache level or from memory a missing K row came.
4. Was "the same position plus 4,096 bytes" measured as a control (same speed)? Is there any result that says moving the data by 4 KiB or to another page changes the loss? Quote it.
5. Any standalone test program, microbenchmark or kernel harness in these records (for example "step 6" of the handoff, a "test program with the softmax step and several page visits per call"): its design, whether it was written or run, and its outcome. Also search /home/jhan/workspace/intel-AMX/exec for folders or C/C++ files that look like a standalone benchmark of the attention loop (use find/grep on names such as "bench", "repro", "micro", "harness", "*.c", "*.cpp" outside tron trees) and say what they are.
6. Your own inference, labelled as inference: the list of properties a small C program would need so that the AMD CPU shows the offset effect (data sizes, access pattern, number of threads, load on memory, the write pattern of the softmax step, page sizes of the K data), ordered from "most likely necessary" to "possibly necessary", each tied to a fact above.
`,
  },
  {
    key: 'perf_data',
    prompt: COMMON + `
TOPIC D: stored performance-counter and sample data, and the tooling for a new capture targeted at the instructions that read the K rows.

Read:
- /home/jhan/workspace/intel-AMX/exec/amd-fix-20261128/ (README.md; perf-mem-summary.py; array-address-check.py; kernel-listing.py; any script that runs "perf mem", "perf record" or "perf stat") and /home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/ .
- /home/jhan/workspace/intel-AMX/exec/amd-regress-20261127/ (l2-run.sh with its hooks such as PERFSP, tls-test-summary.py).
- /home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/ (README.md: grep "C1", "D1", "perf", "IBS", "counter", "tlb", "TLB"; specs/zen4-event-codes.tsv; spec-to-raw.py; the b1a3/ run scripts and their perf hooks) and /home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/ .
- /home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202/ (run scripts for andoria-07: start-queues.sh, settings-andoria-07.sh, the sampler hooks).

Questions.
1. Inventory of stored captures: for each, the path, size, kind (perf.data, "perf script" text, summary table), machine, build, array offset, date. Use find for names like "perf*.data*", "*.perf", "*mem*", "*ibs*", "*.script*" under /home/jhan/workspace/intel-AMX/exec/results and under /home/jhan/workspace/ai-runs (limit the depth; do not walk tron build trees). Say whether RAW samples still exist anywhere on this filer, or only summaries.
2. For the stored sampled-read data (D1): which fields each sample has (ip, data address, data source with cache level, TLB level, latency or weight, raw IBS registers). Can a table "K-row loads at the slow offset against the fast offset, split by cache level AND by data-TLB hit or miss" be computed from stored files right now? If the stored text dumps allow it, COMPUTE it with a small python script written to the scratch folder and report the table with the sample counts. If it needs the perf binary, check "which perf" on this machine and say so; do not ssh.
3. The exact commands of the D1 capture and of the C1 counter runs, verbatim from scripts or records (events, flags, how the capture was attached to the worker threads, duration), and the hooks of the run scripts that start them.
4. The Zen 4 raw event codes available in specs/zen4-event-codes.tsv (list all 35 names; flag the TLB-related ones and the load-store ones such as store-to-load forwarding or misaligned loads), which events were already counted in C1 and their results in one line each.
5. A proposed recipe for the new request "capture targeted at the code that reads the K rows; expected on the AMD CPU: many cycles of wait there, and first-level or second-level cache misses or data-TLB misses; the same capture on the Intel CPU": (a) AMD, kernel 6.8 (andoria-07): the perf commands (IBS op sampling or perf mem, with which fields), the counters for first-level and second-level DTLB misses and page walks, and the post-processing by instruction address inside the dot-product loop; (b) AMD, kernel 5.15 (andoria-b1a3, no IBS per task): what is possible there; (c) Intel Xeon 6962P: the equivalent events (precise load sampling with latency, second-level TLB miss loads, page-walk events, first-level and second-level miss events). Mark every command you did not find in the records as "proposed, not from the records".
`,
  },
  {
    key: 'builds',
    prompt: COMMON + `
TOPIC E: how tron builds are made and staged for the test machines, and which builds already exist.

Read:
- Memory notes: /home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/memory/sw-dev-01-tron-build-container.md , tron-build-machine-rule.md , builds-need-no-go.md , tron-commit-hook-on-agentsrv.md , say-build-not-file.md (same folder).
- Build scripts: /home/jhan/workspace/intel-AMX/exec/amd-fix-20261128/build-swdev.sh , /home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202/build-swdev.sh and build-revert-chain.sh , and any build script under /home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/ and /home/jhan/workspace/intel-AMX/exec/intel-amd-diff-20261202/ (grep -l "cmake\\|ninja\\|swdbuild").
- Inventories: list /home/jhan/workspace/ai-runs/amd-mech-20261130-build/ and /home/jhan/workspace/ai-runs/amd-fix-20261128-build/ (top level only, plus "ls gen" of two trees), find staged builds named "swdbuild.*" or "w55build.*" (use "find /home/jhan/workspace/ai-runs -maxdepth 3 -name 'swdbuild.*'" and the same under /home/jhan/workspace/intel-AMX/exec/results with maxdepth 4), and the records that list their sha256 (grep "sha256" in the READMEs of exec/amd-mech-20261130, exec/intel-amd-diff-20261202, exec/pr5022-bisect-20261202).
- The draft fix: /home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/draft-k-prefetch.patch , branch jhan-k-prefetch-draft (commit d75c66968e) of /home/jhan/workspace/tron ("git -C /home/jhan/workspace/tron log --oneline -3 jhan-k-prefetch-draft", "git -C /home/jhan/workspace/tron worktree list").

Questions.
1. The exact recipe to build rinzler (and runtron when wanted) for a given commit plus optional patch files on the build machine sw-dev-01: how the build machine or its container is reached from this agent machine (verbatim command), the script arguments and environment (TREE, PATCHES, registry with 2 models ...), the parallelism it uses, the time one build takes, where the outputs land, and the staging layout (what "swdbuild.<letter>-<commit8>" contains and where it lives).
2. Inventory of existing builds: letter, commit, what the build is (which probe switches), sha256 prefix of rinzler, path of the staged build and of the source tree. In particular Y, Y2, E, P, X, the builds of plain tron main (which commit), and whether a compiled build of the draft fix (branch jhan-k-prefetch-draft / tree swd-a) exists and with which base commit. Which staged builds contain runtron and which only rinzler?
3. How a staged build reaches a test machine: is the home folder a shared filer on delphi-3b35, andoria-07 and andoria-b1a3, and which script copies a build into a local arm tree (/var/tmp/jhan/l2-arm-<arm>), with the files a build needs at run time.
4. The rules and traps for builds on this agent machine (CPU limit, guard) and on the build machine, and jhan's rule on whether a build needs a go.
5. A concrete command sequence (not executed) to produce two comparable builds for a regression test on the Intel CPU: "base" = tron main at the base commit of the draft, and "fix" = base plus draft-k-prefetch.patch, both as rinzler builds with the Muse Glimmer and llama-3.1-8b models, plus the desk check that compares their kernels (kernel-pair.py).
`,
  },
]

phase('Scout')
const results = await parallel(READERS.map(r => () =>
  agent(r.prompt, { label: `scout:${r.key}`, phase: 'Scout' })
    .then(text => ({ key: r.key, text }))
))
const out = {}
for (const r of results.filter(Boolean)) out[r.key] = r.text
const missing = READERS.map(r => r.key).filter(k => !(k in out))
if (missing.length) log(`scouts without a result: ${missing.join(', ')}`)
return out

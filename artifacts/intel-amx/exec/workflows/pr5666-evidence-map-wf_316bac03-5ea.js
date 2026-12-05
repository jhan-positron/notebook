export const meta = {
  name: 'pr5666-evidence-map',
  description: 'Map all stored evidence for the Intel-vs-AMD placement question of tron PR 5666, with adversarial checks',
  phases: [
    { title: 'Read', detail: 'six readers over the stored records, the tron source and vendor texts' },
    { title: 'Verify', detail: 'adversarial check of the three number-heavy readers' },
  ],
}

const SCRATCH = '/tmp/claude-0/-home-jhan-workspace-intel-AMX-muse-glimmer/bcce4ec2-7119-4cba-beb7-37dbeb925f9a/scratchpad'
const X = '/home/jhan/workspace/intel-AMX/exec'

const CTX = `
CONTEXT. tron is an inference program (GitHub positron-ai/tron). Its draft PR 5666 gives two stack arrays of the software attention kernel a constant offset inside a 4096-byte memory page. The arrays are \`s_pages\` (the score array) and \`dot_q\` (the copy of the query vectors) in \`apply_page_tok\` / \`apply_page_range\` of \`h/tron/models/self_attention.hpp\`. Reason: on the AMD CPU (EPYC 9654) the layer time is about 2 % longer when \`s_pages\` starts 0 to 640 bytes after a page boundary. A reviewer comment on the PR of 2026-12-01 18:56 UTC asks:

"libtron is 1 binary and it runs at both Intel and AMD machines. The gist of this PR claims the problem of perf regression on AMD machine is because some function's local data are not placed at premium memory location. However AMD and Intel are generally compatible, do we have measurement indicating the same data were placed at different memory location between Intel and AMD? And Intel location is premium from speed perspective?"

The coordinating session must answer with measurements.
- Q1: where do the two arrays lie (address modulo 4096) on the Intel machine and on the AMD machines for the same program file, and is that measured or only computed?
- Q2: does the speed on the Intel CPU depend on that place, and is the place that the Intel CPU gets a fast one?

Machines. AMD: andoria-11, andoria-07, andoria-b1a3 (2 x EPYC 9654 each). Intel: delphi-3b35 (2 x Xeon 6962P). Build host: sw-dev-01. Agent machine: agentsrv (you are here).
Records. Fix work: ${X}/amd-fix-20261128 (README.md with a long "State" table) and results ${X}/results/amd-fix-20261128. Debug work: ${X}/amd-regress-20261127 and ${X}/results/amd-regress-20261127. Root-cause work of a peer session (active today): ${X}/amd-mech-20261130 and ${X}/results/amd-mech-20261130. tron source at the PR head 31d665ab90: /home/jhan/workspace/ai-runs/pr5666-review-20261130/tron (base commit d78690dbf6, readable with git -C <tree> show d78690dbf6:<path>). Test build trees: /home/jhan/workspace/ai-runs/amd-fix-20261128-build/swd-<letter>. Staged program files: /home/jhan/workspace/ai-runs/amd-fix-20261128-stage/unpacked/swdbuild.<letter>-<commit8>.

RULES FOR YOU.
- Read only. Do not log in to any machine (no ssh, no scp). Do not post anywhere (no gh write call, no Slack). Do not run a git command that changes a work tree. Write files only under ${SCRATCH}/evidence-map/ (create it if needed).
- Never use cd in a shell command (a hook prints a file list). Use absolute paths and git -C.
- Shell commands are pinned to 6 CPUs. Keep commands light. No builds of tron.
- Ground every fact in a file: give the path and the line number, the table row time, or the JSON key. When a number can be recomputed from a JSON or log file, recompute it with a small script and report both.
- Label every fact with one kind: controlled (rule fixed before the run, repeated pairs), exploring (single runs, leads), computed (from a formula, not measured), documented (vendor text or source code), hypothesis.
- If a fact is not in the files, say "not found" and name where you looked. Do not fill a gap by inference.
- Large README files: read them in parts (the Read tool refuses more than about 25,000 tokens per call; use offset and limit, or grep -n first).
- Your final answer is data for the coordinator, not a text for a human. Be exact and complete, not polished.
`

const FACTS_SCHEMA = {
  type: 'object',
  properties: {
    summary: { type: 'string', description: 'At most 12 sentences: what the sources establish for Q1 and Q2, and what they do not.' },
    facts: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          id: { type: 'string' },
          claim: { type: 'string', description: 'One fact, with its numbers and units.' },
          kind: { type: 'string', enum: ['controlled', 'exploring', 'computed', 'documented', 'hypothesis'] },
          machine: { type: 'string' },
          program_file: { type: 'string', description: 'Build letter, program (rinzler or runtron), sha256 prefix if known; or n/a.' },
          source: { type: 'string', description: 'Absolute path plus line number, table row time or JSON key.' },
          recomputed: { type: 'string', description: 'What you recomputed and the result, or "no".' },
        },
        required: ['id', 'claim', 'kind', 'source'],
      },
    },
    gaps: { type: 'array', items: { type: 'string' }, description: 'What a rigorous answer needs and the sources do not hold; name the measurement that would close each gap.' },
    notes_for_coordinator: { type: 'array', items: { type: 'string' }, description: 'Traps, contradictions between sources, stale statements, practical details (command lines, paths, durations).' },
  },
  required: ['summary', 'facts', 'gaps', 'notes_for_coordinator'],
}

const VERDICT_SCHEMA = {
  type: 'object',
  properties: {
    overall: { type: 'string', description: 'At most 8 sentences.' },
    checks: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          fact_id: { type: 'string' },
          verdict: { type: 'string', enum: ['confirmed', 'wrong', 'imprecise', 'not_verifiable'] },
          correction: { type: 'string', description: 'The correct statement with source, or empty.' },
        },
        required: ['fact_id', 'verdict'],
      },
    },
    missed_facts: { type: 'array', items: { type: 'string' }, description: 'Facts in the sources that the reader missed and that change or sharpen the answer to Q1 or Q2. With sources.' },
    refutation_attempts: { type: 'array', items: { type: 'string' }, description: 'How you tried to refute the main conclusions, and what came out.' },
  },
  required: ['overall', 'checks', 'missed_facts', 'refutation_attempts'],
}

const READERS = [
  {
    key: 'intel',
    verify: true,
    prompt: `${CTX}
YOUR TASK: the stored measurements on the Intel machine delphi-3b35.
Sources: ${X}/amd-fix-20261128/README.md (State table: every row that names delphi-3b35, S7, "gscan", "Intel"); ${X}/results/amd-fix-20261128/delphi-3b35/ (gscan-m.json, gscan.log, s7-*.json, s7.log, identity.txt, rt-results.txt, load/, rt/); the scripts queue-3b35-gscan.sh, queue-3b35-s7.sh, rt-one.sh, rt-summary.py, rt-pairs.py, stage-runtron.sh in ${X}/amd-fix-20261128; the listings in ${X}/results/amd-fix-20261128/build/ (kernel-pair-*.txt) and ${X}/results/amd-fix-20261128/kernel-listing.txt; older Intel A/B work ${X}/pr5022-amxoff-ab-20261126 (README) with ${X}/results/pr5022-amxoff-ab-20261126; machine facts ${X}/3b35-inspect-20261112.
Deliver as facts:
1. The two exploring scans of build M over 8 glibc settings (AMX on, AMX off; both models). For every setting: the tunable value, the decode rate per model, the repeat run. Recompute the span in percent of the mean from gscan-m.json. Say which in-page positions each setting gives (stack pointer in the kernel, offset of s_pages, offset of dot_q) and whether the record measured them on this machine or computed them from the AMD formula. Say whether at least one of the 8 settings must fall into the AMD slow range (s_pages 0 to 640 bytes after a page boundary) if the Intel positions equal the computed ones.
2. Every other Intel comparison that speaks to a dependence on the place of the arrays: build M against S, F, E, I, G and the arms of G, with AMX on and off: difference, 97.5 % interval, verdict, number of passes. For each pair say which array offsets differ between the two builds (from the listings).
3. Was any data address or stack pointer measured on the Intel machine in any stored run? Search the logs and scripts for perf, sp, address, IBS, PEBS.
4. How the Intel runs were made: the runtron command line and environment (TRON_AMX_DISABLE, GLIBC_TUNABLES, USE_HW_ATTN, TRON_PROBE_*, SYSTEM_CONFIG, huge pages), users, prompt length, generated tokens, seconds per run, which metric (TPS, TTFT), the staged paths on delphi-3b35, sha256 of the runtron files per build if recorded. Was TRON_ATTN_STATS=1 ever used with runtron? Where would its output go (search the scripts and the tron source tree /home/jhan/workspace/ai-runs/amd-fix-20261128-build/swd-e for TRON_ATTN_STATS and attn_stats: how is it switched on, where is it written, does runtron write it)?
5. The machine load recorded for those runs, and how the load is measured (script path).
6. Build E (work tree /home/jhan/workspace/ai-runs/amd-fix-20261128-build/swd-e): read its change against d78690dbf6 (git -C <tree> log --oneline -6; git -C <tree> diff d78690dbf6 -- h/tron/models/self_attention.hpp). Which environment variables does it read (names, defaults, valid range), which arrays do they move, for which model shapes, and is the AMX branch affected? Does a staged runtron of build E exist, and was build E run on delphi-3b35 (which runs)?
7. The number of worker threads of the engine in the Intel runs, if any log shows it (search rt/ and rt-results.txt for "worker", "threads", "app CPUs").`,
  },
  {
    key: 'amd',
    verify: true,
    prompt: `${CTX}
YOUR TASK: the stored measurements on the AMD machines that fix where the arrays lie and how the speed follows the place.
Sources: ${X}/amd-regress-20261127 (README.md and scripts) with ${X}/results/amd-regress-20261127; ${X}/amd-fix-20261128/README.md (State table) with ${X}/results/amd-fix-20261128 (andoria-11, andoria-07, array-address-check.txt, kernel-listing.txt, build/, check-plan-numbers.txt); the rows of 2026-12-01 12:39 to 13:01 UTC in the State table of ${X}/amd-mech-20261130/README.md (gate V1 on andoria-b1a3) with ${X}/results/amd-mech-20261130/andoria-b1a3/v1-G*.txt.
Deliver as facts:
1. Measured positions on AMD. For each program file with a measurement (nightly rinzler files x and y, own builds M, E, F, S, Y and others; say rinzler or runtron): the measured stack pointer inside the kernel modulo 4096, the measured offsets of s_pages and dot_q (lowest data addresses from IBS samples), the sample counts, the glibc setting of the run, the machine, the method (perf with --user-regs=sp, IBS memory samples) and the result file.
2. The position formula and its constants: which parts are read from the files (PT_TLS size, frame size, frame bytes of the arrays) and which constant is fitted. The TLS sizes and frame sizes per build.
3. Speed against position on AMD: the 32-position scan (range of layer times, where the slow range lies), the position swap test, the counted test with the nightly file at a fast position, the controlled test of build E with s_pages at 512 against 2,304 (and the dot_q test), and the gate V1 on andoria-b1a3 of 2026-12-01. Numbers with intervals and verdicts.
4. Program parity. Was any AMD run made with runtron (level L3) at a known slow position against a fast one? Did a runtron run on AMD ever show the position effect? Do runtron and rinzler of the same build have the same PT_TLS size and the same kernel frame (search for "TLS", "PT_TLS", "16,497", "2,112", "runtron" in both READMEs and in results/*/build)? Would runtron of build M land at the same position as rinzler of build M?
5. Machine facts per AMD machine: glibc version, kernel version, any recorded hash of libc.so.6 or of the loader, perf_event_paranoid.
6. Load cells: the exact definition of cells G, L and C (engines, cards per engine, users, prompt, generated tokens), the number of worker threads per engine, and the layer time values.
7. Everything in these records about the Intel CPU and the stack position (for cross-checking another reader).`,
  },
  {
    key: 'mechanics',
    verify: true,
    prompt: `${CTX}
YOUR TASK: the mechanics that decide where the two arrays lie, from the source code and from the program files. The question behind it: can the same program file put s_pages and dot_q at different addresses modulo 4096 on two machines, and under which conditions?
Sources: the tron source tree at the PR head (/home/jhan/workspace/ai-runs/pr5666-review-20261130/tron) and the base commit; the staged program files (readelf -lW for PT_TLS, readelf -d for NEEDED, file, nm where symbols exist; both rinzler and runtron in /home/jhan/workspace/ai-runs/amd-fix-20261128-stage/unpacked/swdbuild.m-d78690db and swdbuild.e-311138e0 and swdbuild.s-*; list the folder first); the earlier tools ${X}/amd-fix-20261128/kernel-listing.py, sp-check.py, tls-test-summary.py, array-address-check.py; the note on the formula in ${X}/amd-regress-20261127/README.md. For glibc 2.35 internals (nptl/allocatestack.c, struct pthread, static TLS surplus, the tunable glibc.rtld.optional_static_tls) use the web if you have a web tool, and say when you rely on memory instead of a text you read.
Deliver as facts:
1. How tron creates the worker threads that run the attention kernel (std::thread or pthread_create, any pthread attribute, stack size, custom stack memory) with file and line. The call chain from the thread entry to apply_page_range, and whether any frame on that chain has a size that depends on run-time data (alloca, variable length array) or on the CPU.
2. CPU-dependent paths. Where the AMX path is selected (run-time check, TRON_AMX_DISABLE), and whether the dotter loop with s_pages and dot_q is the same machine code on the AMD CPU and on the Intel CPU with AMX off. With AMX on, which page visits take the AMX branch and which still take the dotter loop (full pages, the newest partial page, the pending pass)? Is libtron built once for both CPUs (compiler flags, -march, function multi-versioning, ifunc)?
3. The inputs of the address modulo 4096 of a local array in a worker thread for one program file: static TLS size (PT_TLS of the program and of every shared object loaded at start, alignment), the glibc surplus and its tunables, sizeof(struct pthread), stack size and guard size, the frames of the callers. For each input: can it differ between two machines that run the same program file (another glibc package build, another version of a shared library that has TLS, environment variables such as GLIBC_TUNABLES or LD_PRELOAD, the kernel, CPU features such as the xsave size with AMX or AT_MINSIGSTKSZ)?
4. Linking: is libtron linked statically into rinzler and runtron or loaded as a shared object (CMake files, readelf -d of the staged files)? PT_TLS size and alignment of rinzler and of runtron of the same build. Which NEEDED libraries exist, and which of them carry a TLS segment on this machine (readelf -lW of the system libraries here, glibc 2.35-0ubuntu3.14; the Intel machine has 2.35-0ubuntu3.15)?
5. A small experiment on this machine is welcome (light CPU use, files only under ${SCRATCH}/evidence-map/): a C program with 4 threads that prints the address modulo 4096 of a local array and of the thread pointer, run with the default setting and with GLIBC_TUNABLES=glibc.rtld.optional_static_tls=1024, 2560 and 4608, to show how the setting moves the frames. Report the raw output.
6. Your conclusion for Q1: the conditions under which one program file gives equal offsets on the Intel machine and on the AMD machines, the conditions that would break it, and what a direct measurement on the Intel machine would have to record (the Intel machine has no perf access; a tool that reads rip, rsp and fs_base of the worker threads by ptrace is being built).`,
  },
  {
    key: 'pr',
    verify: false,
    prompt: `${CTX}
YOUR TASK: what the PR and its conversation say, so that the new reply is consistent with them.
Sources: the PR body in ${SCRATCH}/pr5666-body.md; all conversation comments (gh api repos/positron-ai/tron/issues/5666/comments --paginate), review comments (gh api repos/positron-ai/tron/pulls/5666/comments --paginate) and reviews (gh api repos/positron-ai/tron/pulls/5666/reviews --paginate) in full (GET calls only); the diff (gh pr diff 5666 --repo positron-ai/tron), mainly the source Note and comments in h/tron/models/self_attention.hpp; the record of the peer session ${X}/amd-mech-20261130/README.md, sections "Where the time goes" (written 19:06 UTC) and "Build J" (19:44 UTC).
Deliver as facts:
1. Every sentence of the PR body, of the source Note and of the earlier replies that speaks about the Intel CPU against the AMD CPU, about where the data lies, or about a fast or slow place. Quote exactly, with the place (body section, comment id, file and line).
2. What the PR says is the cause of the regression, in its own words. Does any wording suggest that the data lies at another place on Intel than on AMD? Does the PR anywhere say why the Intel CPU shows no loss?
3. Every number in earlier replies and in the body that a new reply on Intel against AMD would repeat (layer times, intervals, scan spans, decode rates), with comment id or section, so that the new reply uses the same values.
4. The reasoning chain of the reviewer's comment, step by step, and for each step the evidence that would answer it. Note which premise of the comment is not what the PR claims.
5. Statements in the PR body or in earlier replies that the newest findings of the peer session contradict or make stale (the peer record says on 2026-12-01 19:08 UTC that the loss shows as waiting in the join and not as kernel time per key token). List them with the exact sentence. Do not propose fixes.
6. The comment 7321713778 (18:52 UTC): what it asks, whether an earlier comment already asked it, and which reply answered that.
Kind for quotes: documented.`,
  },
  {
    key: 'peer',
    verify: false,
    prompt: `${CTX}
YOUR TASK: the findings of the peer session's root-cause work of 2026-12-01, read from its record. The coordinator must not contradict them in a PR reply.
Sources: ${X}/amd-mech-20261130/README.md, all of it (about 730 lines, 150 kB: read in parts); the result files of today in ${X}/results/amd-mech-20261130/andoria-b1a3/ (v1-G*.txt, p1-*.txt, c1-summary.txt, za-*.txt, the newest files; ls -lat first) and ${X}/results/amd-mech-20261130/*.txt, *.md; ${X}/amd-mech-20261130/window1_report_text.py. The file times of this machine are Pacific time (UTC-8).
Deliver as facts:
1. Each finding of 2026-12-01 with its status: verdict of a controlled comparison by the fixed rule (give pairs, mean difference, interval, verdict word), exploring read-out, refuted hypothesis, open hypothesis. Exact numbers and result files.
2. Everything in the record about the Intel CPU, about the question why only the AMD CPU shows the effect, and about differences between the two CPUs.
3. What the record says about where the lost time is (kernel time per key token against waiting in the join), with the tables of the sections written at 19:06 and 19:44 UTC, and which earlier sentences of the same record this corrects.
4. The timeline of the queues on andoria-b1a3 today (start, end, name), what is planned until the stop time 02:10 UTC of 2026-12-02, which queue is running at the newest file time, and whether the plan leaves any free slot.
5. The probe builds (letter, commit, what it changes, staged name), and which of them change only statistics.
6. Any sentence a PR reply could take from this record as a controlled result about the cause on the AMD CPU, word for word safe, and any sentence that it must not state yet.
7. The number of worker threads per engine and the layer period values that the record gives for cell G and cell L.`,
  },
  {
    key: 'cpu',
    verify: false,
    prompt: `${CTX}
YOUR TASK: documented differences between the two CPUs that matter for the sentence "the two CPUs run the same instructions, and the time of these instructions can still depend differently on where data lies". The coordinator will use at most three such facts in a PR reply and must not claim that any of them is the cause.
Sources: the stored vendor texts ${X}/results/amd-mech-20261130/vendor-texts.md (AMD documents gathered by the peer session; 116 kB, read in parts); the machine facts of the Intel machine in ${X}/3b35-inspect-20261112/ (ls first; lscpu, cache files) and of the AMD machines (${X}/results/amd-mech-20261130/andoria-b1a3-facts-20261201.txt, machine profiles under ${X}/results/amd-regress-20261127/ and ${X}/results/amd-fix-20261128/); for the Intel side the Intel 64 and IA-32 Architectures Optimization Reference Manual and other vendor texts through the web, if you have a web search or fetch tool (load one with ToolSearch if needed). Quote vendor texts exactly, with document name, section and link.
Deliver as facts:
1. Per CPU (AMD EPYC 9654, Zen 4 core; Intel Xeon 6962P, Granite Rapids, Redwood Cove core): first-level data cache size, ways, sets, line size; L2 size; L3 size and sharing; cores per socket and threads per core on our machines; memory channels. From measured machine files where they exist, from vendor texts otherwise.
2. Address-dependent mechanisms that each vendor documents: way prediction of the first-level data cache by linear-address tags (AMD), 4K aliasing between loads and stores (both), store-to-load forwarding rules, hardware prefetchers and their behaviour at a 4096-byte page boundary (L1 stream and stride prefetchers, L2 prefetchers, next-page prefetcher), fill buffers or miss address buffers. For each: the exact vendor sentence and whether the other vendor documents the same.
3. Any vendor sentence that says performance can depend on data alignment or on the low 12 bits of addresses.
4. What the records say was measured about these mechanisms on the AMD machines (counter runs C1, IBS samples) in one line each with the file.
Mark each fact documented or measured (controlled or exploring). Mark anything that links a mechanism to our effect as hypothesis.`,
  },
]

const results = await pipeline(
  READERS,
  r => agent(r.prompt, { label: `read:${r.key}`, phase: 'Read', schema: FACTS_SCHEMA }),
  (res, r) => {
    if (!res) return null
    if (!r.verify) return { key: r.key, reader: res, verdict: null }
    return agent(`${CTX}
YOUR TASK: adversarial verification of another agent's report on "${r.key}". That agent had this brief:
---
${r.prompt.slice(CTX.length)}
---
Its report (JSON):
${JSON.stringify(res)}

Do this:
1. For every fact: open the cited source and check the value, the unit, the machine, the program file and the kind. Recompute numbers with a script where the source is JSON or a log. Verdict per fact: confirmed, wrong (give the correction with source), imprecise (give the precise form), or not_verifiable.
2. Try to refute the main conclusions of the summary. Look for stored data that speaks against them, for a confusion of machines, builds, programs (rinzler against runtron) or AMX modes, for an estimate presented as a measurement, and for a "not found" that is in fact in the files (list the newest files of the result folders again).
3. List facts that the reader missed and that change or sharpen the answer to Q1 or Q2.
Default to "wrong" or "imprecise" when the source does not carry the statement as written.`,
      { label: `verify:${r.key}`, phase: 'Verify', schema: VERDICT_SCHEMA })
      .then(v => ({ key: r.key, reader: res, verdict: v }))
  },
)

const out = {}
for (const item of results.filter(Boolean)) out[item.key] = item
const missing = READERS.map(r => r.key).filter(k => !out[k])
if (missing.length) log(`Readers without a result: ${missing.join(', ')}`)
return out

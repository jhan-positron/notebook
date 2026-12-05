export const meta = {
  name: 'pr5022-page-update',
  description: 'Bring the checks of the compiled builds into the record and the result page of the PR 5022 block search, then review the new page',
  phases: [
    { title: 'Record', detail: 'summary data of the builds, README section, corrections, State rows' },
    { title: 'Page', detail: 'generator edits, new page, print check' },
    { title: 'Review', detail: 'facts, plain English, regression and layout' },
    { title: 'Fix', detail: 'apply the review findings, final check' },
  ],
}

const REC = '/home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202'
const RESULTS = '/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202'
const EVID = RESULTS + '/asm-check-20261203'
const PAGE = '/home/jhan/workspace/intel-AMX/muse-glimmer/pr5022-bisect'

const QUESTIONS = `jhan's three questions on the result page, 2026-12-03 (verbatim):

Q1. "The gate line impact does not make sense to me: this testing code change, '154 + return model_head_size == HEAD_SIZE_128 && (model_kv_mul == GROUP_HEADS_4 || model_kv_mul == 16);' essentially removed the function call to group_heads_ok. However I'd expect compiler would inline that simple function and thus the product binary has no function call either. If not done yet, please poke the binary assembly and confirm whether the function is indeed kept as function or inlined."

Q2. "h/tron/kernels/amx_attn_transpose.hpp has code changes, is it part of the 5 blocks as you experimented reverting? If not, why not?"

Q3. (on the page note "second P: thread-local block 14,449 -> 16,497 bytes" at the code line 253 "template void weights_times_v_128x4<GROUP_HEADS_16>(") "I am confused at your explanation, 'second P: thread-local block 14,449 -> 16,497 bytes', what is second P? weights_times_v_128x4 is a template function declaration here."`

const COMMON = `CONTEXT (read all of it).
You work for jhan on the record and the result page of a finished performance investigation, the block search of tron PR 5022 on the AMD CPU. Your output is data for the orchestrator.

Words: tron = the inference program under test. rinzler = its production server. A "build" = one compiled rinzler (write "build", never "file" or "binary", for it). PR 5022 (merge commit 67a380d9c0, the commit before it is 1a7e0b637e) lets the AMX code (Intel tile-matrix instructions) serve the model Muse Glimmer (16 query heads per KV head). The search split the product code of the PR into 5 blocks: 1 gate line, 2 kernels as templates, 3 transpose in a header, 4 no zero fill, 5 view in place of a copy. Result: the decode perf loss on the AMD CPU comes from two changes that move stack data: the gate line (block 1) and a second thread-local buffer P that block 2 creates.

${QUESTIONS}

What happened today. Four checks answered the three questions, each repeated by a verifier, and a critic read all results. All results with every claim, verdict and correction: ${EVID}/workflow-result.json (keys "checks" (list of {key, finding, verdict}) and "critic" ({answer_q1, answer_q2, answer_q3, open_points, contradictions, page_changes})). Read it with python and json, it has about 340 KB. The raw evidence of each check lies in ${EVID}/<key> and ${EVID}/verify-<key>. Where a verifier corrected a claim, the correction counts, not the first claim.

The verified answers, short:
- Q1. group_heads_ok, shape_ok and eligible are evaluated by the compiler only (every product use is an if constexpr condition, a static_assert, the initializer of a constexpr variable or a requires clause). No build holds a symbol, a call or an instruction of them. A new build j (the commit before the PR plus block 1 in the code form of the PR: constant GROUP_HEADS_16, function group_heads_ok, its call in shape_ok; patch patches/gate-line-pr-form.patch; record build/build-j.txt; staged as swdbuild.j-1a7e0b63) equals build S (the one-line test form) byte for byte: 155,342,768 bytes, sha256 891c56b0df0fb469.... What the gate line changes: its value is true for Muse Glimmer, so the compiler adds the AMX page code (apply_dense_amx_page, inlined) and a run-time test in front of it to the attention function of Muse Glimmer: 1,771 to 2,328 instructions (2,316 in the PR build), 0 to 6 calls into tron::amx_attn_h128g4, stack frame 9,408 to 13,824 bytes. The AMX page code never runs on the AMD CPU. The test in front of it runs on every CPU (per call of the attention function: 1 call of available(), a zero fill of a 128-byte bitset, 1 byte store, 1 byte compare at the exit. Per query token and page: 1 byte compare and 1 pointer test), and the compiled loop per key token has 208 instructions in build S against 204 in build C. So the record sentence "Neither change acts through instructions that run" (README about line 878) is too strong. The runs bound the cost of that code (gate line alone: -0.20 %, interval -0.46 to +0.05), they do not measure it as zero. The conclusion of the record does not rest on that sentence: it rests on the fixed-place runs.
- Q2. amx_attn_transpose.hpp is block 3. All 67 code lines of the file lie in block 3. Build h takes block 3 out (patches/revert-3-transpose.patch removes the include and the call, and puts the old loop of 33 lines, 28 code lines, and the constant TILE_FP32S back; the header file stays on disk and is not compiled into build h). Build h keeps the loss. Block 3 lives only in the two compiled copies of the AMX kernel qk_rowmajor_128x4, which never run on the AMD CPU. Build h is not a copy of the PR build: other build machine, and its 16-head QK kernel is 216 bytes larger.
- Q3. "Second P" = the second copy of the thread-local buffer P (2,048 bytes), the copy of the 16-head compiled function of weights_times_v_128x4. P is declared once (line 198 of src/tron/kernels/amx_attn.cpp, unchanged by the PR). The lines 251 to 254 are two explicit instantiation definitions. They declare no new function (jhan read that correctly): each makes the compiler emit the compiled code of the template for one head count. Each compiled function has its own copy of a thread_local variable declared inside it. The statement for 16 heads creates the second P without any caller (build g holds no reference to the 16-head function and still holds both P). Thread-local block 14,449 to 16,497 bytes.

Where things are:
- Record (source of truth): ${REC}/README.md. Tools beside it (frame-read.py, kernel-pair.py, tls_read.py, text-compare.py, block-map.py, revert-patches.py). Patches: ${REC}/patches. Blocks: ${REC}/code/blocks.json and blocks.md (written by block-map.py).
- Results: ${RESULTS}/andoria-07 (analysis-*.json, places.json), ${RESULTS}/build (build-<tag>.txt).
- Page generator: ${PAGE}/gen_page.py (2,755 lines) writes ${PAGE}/pr5022-bisect.html. Print check: ${PAGE}/print_check.py. Read the head comment of both before you use them.
- The state before today's edit (the live page of 2026-12-03 07:48 UTC is exactly this html, sha256 a2bd3f84b94d64f6...): ${EVID}/page-before/pr5022-bisect.html, gen_page.py, README.md. Never change these three copies.
- Builds on this machine. C: /home/jhan/workspace/ai-runs/amd-regress-20261127-debs/unpacked/b35build.a-1a7e0b63/opt/positron/bin/rinzler. D: the same path with b35build.b-67a380d9. The others: /home/jhan/workspace/ai-runs/pr5022-bisect-20261202-stage/unpacked/swdbuild.<tag>/opt/positron/bin/rinzler with <tag> = s-1a7e0b63 (S), t-1a7e0b63 (T), u-1a7e0b63 (U), j-1a7e0b63 (j), g-67a380d9, b-67a380d9, n-67a380d9, h-67a380d9, f-67a380d9, m-67a380d9.
- Source: /home/jhan/workspace/tron, READ ONLY (git -C ... show <commit>:<path>). Never checkout, commit or change anything there.

Rules:
- Never use "cd" in a shell command (a hook prints a file list). Use absolute paths and "git -C".
- This machine gives 6 CPUs. Run heavy commands (nm, objdump, readelf, sha256sum on a 155 MB build, the print check) one at a time.
- Do not touch a test machine (andoria-*, delphi-*) or the build machine. Post nothing to Slack. Do NOT publish the page: the orchestrator does that.
- All prose follows the plain-english rules of your instructions: short sentences, one claim per sentence, no idioms, every code name and term defined at first use or in the word list, every number with its unit, a label of the project records is not a plain word, a verb has its object. Say "build", "decode perf", and name a step by what it does.
- Surgical changes: change only what your task names. Do not reword, reorder or reformat anything else.
- Fail loud: when a step cannot be done, say so in your output. Never drop a point silently.`

const DONE = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    done: { type: 'array', items: { type: 'string' } },
    not_done: { type: 'array', items: { type: 'string' }, description: 'each spec item that was dropped or changed, with the reason' },
    files_changed: { type: 'array', items: { type: 'string' } },
    checks: { type: 'string', description: 'outputs of the checks that you ran (generator, print check), quoted' },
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

// ------------------------------------------------------------------ phase 1: the record
phase('Record')
const record = await agent(`${COMMON}

YOUR TASK: the record side. Three parts, in this order.

PART 1. A script that measures the facts of today's checks again, and its data file.
Write ${REC}/asm-check.py (plain python3, standard library, head comment in plain English with the words it uses). It reads the 12 builds C D S T U j g b n h f m, one heavy command at a time, and writes ${EVID}/summary.json and a readable ${EVID}/summary.md. Per build:
  - first 16 digits of the sha256, size in bytes, memory size of the thread-local block (program header PT_TLS);
  - number of symbols of group_heads_ok, shape_ok and eligible THEMSELVES in .symtab and .dynsym (names that start with _ZN4tron15amx_attn_h128g414group_heads_okE, ...8shape_okE, ...8eligibleI), and the number of symbols that mention group_heads_ok only inside the constraint of another name, split into functions and thread-local objects;
  - the attention function of Muse Glimmer as the record tool kernel-pair.py finds it (import or reuse its code, do not copy a number): size, instructions, frame, and the calls into the namespace tron::amx_attn_h128g4 (count and names);
  - the compiled functions of weights_times_v_128x4 (count, size of each, template argument), and the thread-local buffers P, P_second, pv_weights_one_buffer (name, offset in the block, size);
  - the compiled functions of qk_rowmajor_128x4 (count, size of each).
Pairs: S against j byte for byte (cmp or a hash), with the full sha256 of both.
Facts that come from a listing or a debug reader of today's agents and that your script does not measure again go into summary.json under a key "from_evidence": each with value, unit, the sentence it supports and the evidence file (absolute path) that you opened and in which you saw the value. Needed there: the test code that the gate line adds on every CPU (per call: 1 call of available(), zero fill of a 128-byte bitset, 1 byte store, 1 byte compare at the exit; per query token and page: 1 byte compare, 1 pointer test), the loop per key token 208 against 204 instructions (builds S and C), the stack objects that the gate switches on (12,608 bytes: 4,096 + 8,192 + 3 x 64 + 128), the frame bytes of the arrays (score array of the normal path 576 to 1,472, query-vector copies 5,248 to 9,664, also in places.json), the debug line data of amx_attn_transpose.hpp (build D: 147 rows, build h: 0 rows), the 29,178 functions that lie 16 bytes off modulo 64 in build h, the attention statistics (amx_available false in all 340 statistics files of the search, 0 AMX visits in the 36 files of the sampler runs), the 0 references to the 16-head function in build g. If you cannot find a value in an evidence file, leave it out and report it.
The script stops with a clear message when a number differs from the verified results (for example a gate symbol count above 0, or S and j not equal). Run it. Quote its summary.md in your output.

PART 2. The texts of the block list. The page takes the column "What the lines do" from ${REC}/code/blocks.json, which ${REC}/block-map.py writes. Read block-map.py. Change these texts there, run the tool again (it reads the PR diff with git show, read only), and check that blocks.json and blocks.md changed in these texts only (diff against a copy you keep in ${EVID}/page-before):
  - block 1, line 160: "shape_ok asks group_heads_ok ..." becomes: shape_ok uses group_heads_ok in place of == GROUP_HEADS_4 (the gate line itself). The compiler evaluates both forms, and neither leaves a call in a build.
  - block 2, lines 245-254 of amx_attn.cpp: add after "(6 explicit instantiations)": The statement at the lines 253 to 254 creates the 16-head PV kernel, and with it the second buffer P.
  Keep the format of the texts (the README and the page show them with code marks).

PART 3. ${REC}/README.md. Read its sections "Short version", "Words used here", "The code changes of PR 5022 that reach rinzler", "Revert builds", "What the results say" and "State" first, to match its style and its words.
  a. New section "## Check of the compiled builds after three questions of jhan (2026-12-03)", placed directly before "## State". Content: the three questions verbatim, each as a subtitle (###), with the verified answer under it in short sentences and with the numbers of summary.md (tables where they help). Then "### Build j" (patch, start and end time from ${RESULTS}/build/build-j.log, build time, sha256, tree, that it equals build S, that it never ran on a test machine and that every result of build S holds for it). Then "### What these checks do not cover" (from critic.open_points of the workflow result: keep the points that bear on the three answers, each in one or two sentences with the check that would close it; state plainly that why the place is slow on the AMD CPU and not on the Intel CPU is not answered). Then "### State left behind": the build tree swd-s on sw-dev-01 now holds the source of build j, not of build U; the tron repository holds one unreferenced blob 300eff4041 from a scratch index of the patch check (no work tree file and no branch changed); the evidence folder ${EVID} with its sub-folders.
  b. Corrections in place, each also as a State row "correction of this record":
     - the item "Neither change acts through instructions that run." (about line 878): replace by a correct item: The second buffer changes no instruction of the attention kernel (1,771 instructions, equal in the builds of the arms C and T). The gate line changes instructions: it adds the AMX page code, which never runs on the AMD CPU, and a test in front of it that runs on every CPU, and the compiled loop per key token has 208 against 204 instructions. The fixed-place runs separate the stack place from these instruction changes (name the pairs C to V, C to K, C to W with their numbers as the README already has them). Keep the two sentences on the frame and the TLS block.
     - the table row of block 1, line 160 (about line 126) and the row of lines 245-254: the same texts as PART 2 (the README tables are copies of blocks.md).
     - about lines 983 to 984 (the pair D to h used as a sign that copies of one build differ): add that build h is not a copy of the PR build (other build machine, 16-head QK kernel 216 bytes larger, code behind it shifted), so this pair is weaker support than a pair of two copies.
     - about lines 384 to 385 ("in, test form" in the build matrix legend): add that both forms give the same build (build j equals build S byte for byte).
     - the row of build h in the table of the revert builds (about line 444, "The new header stays in the tree, unused"): say that the header file stays on disk and is not compiled into build h.
  c. Section "Short version" of the README: add one sentence with jhan's task text. Find the verbatim text first: grep -rn "Binary search" /home/jhan/workspace/intel-AMX/muse-glimmer/status and ${REC}. The memory of the orchestrator quotes jhan (2026-12-02) as: "Binary search of PR5022 code changes and identify the smallest change causing the regression". Use the text of a file when you find one, and say in your output which source you used.
  d. New rows at the end of the table of "## State" (the page shows this table as its section O, so keep the three columns and a time stamp "2026-12-03 HH:MM" or "2026-12-04 HH:MM" at the start of each first cell): jhan's three questions and the start of the checks (the first agent started at 23:04 UTC; take the times from the evidence files and from build-j.log), build j (23:05 to 23:11), the results of the four checks in one row each, the corrections, the tool asm-check.py with its data file. Do not write a row for a page publication.
After your edits run the generator once into a scratch file to see whether the README still passes its checks: BISECT_OUT=<a new file under ${EVID}/scratch> python3 -B ${PAGE}/gen_page.py. Do not edit gen_page.py. If it stops, quote the message in notes_for_next: the next agent fixes the generator side.`, { label: 'record', phase: 'Record', schema: DONE })

if (!record) throw new Error('the record agent returned nothing')
log('record: ' + record.summary)

// ------------------------------------------------------------------ phase 2: the page
const SPEC = `PAGE SPEC. P = part 1 of the page (at most 2 printed letter pages, 45 px or more free on each, measured by print_check.py). R = part 2 (the record).
Rules of the generator that you must keep: every number of the page is read from a file (analysis-*.json, places.json, README, code/, patches/, and now ${EVID}/summary.json): never type a measured number into a text. Every code line is found with find()/expect(). A text that the page takes from the README goes through said(). Add a load of summary.json with checks that stop the generator when a number does not hold what the prose says (gate symbols 0 in every build, S and j equal, thread-local block and buffer counts).

P-1 (must). Figure 2, notes at the right edge of the code lines (a note must pass the width check of code_block):
  - line 150 (head of group_heads_ok), new note: compile-time helper: leaves no code in the build
  - line 151: keep "4 or 16 query heads per KV head"
  - line 160 (the gate line): "the gate line: a compile-time test, no call" (the frame sizes move to the caption)
  - line 198 (buffer P): keep the note, or "buffer P: 2,048 bytes, one per compiled function" if it fits
  - line 251: compiles the function for 4 heads, with its own P
  - line 253: a note that says: compiles the function for 16 heads, this gives the second P, +2,048 bytes
  - panel title of the test build with the gate line: say that the line is the same condition in 1 code line, in place of line 150 of the commit before the PR.
P-2 (must). Figure 2, caption. Keep the first two sentences (code sources, colours, notes). Replace the sentences on the two changes by text with this content, as short as the content allows:
  Gate line: shape_ok and group_heads_ok are tests that the compiler evaluates. No build holds them as a function, a call or an instruction. Since PR 5022 the test is true for the shape of Muse Glimmer. So the compiler adds the AMX branch to its attention function: stack frame 9,408 to 13,824 bytes. The AMX page code of the branch never runs on the AMD CPU. The test build writes the same condition in one line, because the commit before the PR has no group_heads_ok. The code form of the PR gives the same build, byte for byte (build j, section I).
  Second buffer: P is declared once, at line 198. The lines 251 to 254 are explicit instantiations: each one makes the compiler compile the function for one head count, and each compiled function has its own P. The second P is the P of the 16-head function. It makes the thread-local block 2,048 bytes larger (14,449 to 16,497 bytes).
P-3 (must). Word list (folded): entries "Gate line", "Second thread-local buffer" (also name it "second P"), "Template", new entry "Explicit instantiation", entry "AMX" and new entry "AMX branch". Use the texts of critic.page_changes (workflow result) for these entries, shortened where a sentence repeats another entry. "AMX branch" must say what never runs on the AMD CPU (the AMX page code and the AMX kernels) and what runs on every CPU (the test in front of it).
P-4 (must, jhan's rule of 2026-12-03 for every report file: quote the prompt above the Short version). One line above the Short version of part 1 with jhan's task text, as the README now holds it (take it through said()). Form: Task (jhan, 2026-12-02): "...".
P-5 (should). Name the file of block 3 in part 1: in the legend of Figure 1 ("3 transpose in a header (new file amx_attn_transpose.hpp)") or in the bullet of Finding 2 on the blocks 3, 4 and 5. One place only.
P-6 (should). How the gate line reaches decode perf, in the bullet of Finding 2 that says "Added alone, the gate line shows no loss": the gate line counts only together with the second buffer. Alone it moves the score array from byte 1,984 to byte 2,560, and both places are fast. With the second buffer it moves the array from byte 4,032 to byte 512, the slow place. (Bytes from places.json.)
If part 1 does not fit on 2 pages with 45 px free on each: first shorten your own new texts, then move P-6 and then P-5 to part 2 (section F or C) with a short pointer. Never drop P-1 to P-4. Never shrink a font or a margin. Report what you moved.

R-1 (must). Section I, new sub-section at its start or end: "The compiled builds, read after three questions of jhan (2026-12-03)". Under it the three questions as subtitles (the first sentence of each question, verbatim, in quotation marks), each with the answer in a few short sentences. One table "per build" from summary.json for the 12 builds (letter, what it is, symbols of the three gate functions, instructions and frame of the attention function, calls of AMX functions in it, compiled PV kernel functions, buffers, thread-local block). Build j: what it is, that it equals build S byte for byte (sizes and the first 16 digits of the sha256 from summary.json), that it never ran. Block 3: where its code lives, the kernel sizes with and without it, the header not compiled into build h. A line "Not covered" (nightly builds have no symbol table, so the check is weaker there; the cost of the test code that the gate line adds is bounded, not measured as zero; why the place is slow on the AMD CPU only is not answered). A new reference for the evidence folder and for asm-check.py.
R-2 (must). Section K. (a) "Change 1: the gate line": the paragraph says that the compiler evaluates both forms, that neither leaves a function, a call or an instruction in a build, and that build j equals the test build. (b) K1 title and the notes "eligible() calls shape_ok()" at the code lines 175 and 1881: no call exists. New: title "... and eligible, which uses it at compile time", notes "evaluated by the compiler: no call in the build". (c) Paragraph "What the gate line switches on in the attention function": remove "This is a reading of the source, not a measurement" and "Which local variable takes which part of the ... bytes was not read". New content: what the compiler adds (measured: instructions, calls of AMX functions, frame), the frame growth (the new stack objects have 12,608 bytes by the source, the frame grows by 4,416 bytes, in the listing the AMX arrays share frame bytes with the arrays of the normal path, the score array of the normal path moves from frame byte 576 to 1,472), and what runs on the AMD CPU (the AMX page code never; the test in front of it on every call). Numbers from summary.json and places.json. (d) Notes of K3 to K6 only where they said something that is now wrong or too wide. (e) "Change 2: the second thread-local buffer": the paragraph names the lines (template head 183 to 185, P at 198 unchanged, explicit instantiations 251 to 254), says that they declare no new function, and that the statement for 16 heads creates the second P without any caller (build g). K7 title and the notes at 251 and 253 as in P-1. (f) K9 title: "the gate line of block 1 taken out" and one sentence that the constant GROUP_HEADS_16 and the function group_heads_ok stay in the source of build g, because block 2 uses them, and that they leave no code in a build.
R-3 (must). Section C. The table of the 12 files gets a column "Block, and the build that takes it out" (computed from blocks.json and the revert builds: amx_attn_transpose.hpp is block 3, build h, and so on). The heading row of block 3 names the build that takes it out, and says that the header file stays on disk and is not compiled into build h. Footnote a: both forms are the same compile-time condition, and build j equals build S byte for byte. The list item on the sets added to the commit before the PR: the blocks 3, 4 and 5 were not added there, and block 3 as the PR wrote it does not compile on that commit (its header needs group_heads_ok of block 1, its call needs the template parameter of block 2; checked with g++ 11.4, not with the clang 19 of the builds), so it was tested in the other direction only (build h). One sentence in the section: "1 code line" and "2 code lines" are the sizes of the two test patches; in the PR the gate line is block 1 (7 code lines added, 1 removed) and the second buffer is not a changed line.
R-4 (must). Section G. The row of build h (the header stays on disk and is not compiled in). The sentence "Block 3 taken out changes no instruction of the attention function": add where block 3 lives and the kernel sizes. The sentence "Third, the attention function of build h is equal ...": add that build h is not a copy of the PR build (other build machine, 16-head QK kernel 216 bytes larger), so this pair is weaker support than a pair of two copies.
R-5 (must). Section I, list "Errors of mine, and what they touched": new item "Fifth" with three faults, each checked against ${EVID}/page-before/pr5022-bisect.html and README.md before you name it: the record sentence "Neither change acts through instructions that run" was too strong for the gate line (say what is true); the page notes "eligible() calls shape_ok()" and the K1 title said "calls" where no call exists in a build; the page note "second P: thread-local block ..." stood on a code line that shows no P and did not say what the line does. No number of a result was touched.
R-6 (should). Section M: one item on the test code that the gate line adds on every CPU (its cost is bounded by the pairs, not measured as zero), one item that the pair from the PR build to build h mixes block 3 with the build machine and a code shift, and the item on the builds b and h on a CPU with AMX (for build h the compiled build now shows it). Section I, check "Builds of two build machines": the six revert builds come from sw-dev-01 too. Section B: one sentence that the thread-local block of the nightly builds grows by 2,112 bytes (numbers of the rows x and y), of which the second P gives 2,048, and that the other 64 bytes are not attributed.
R-7 (should). Section E (the checks in the order of their time): one entry for today's check, if the structure of that section takes one without a rewrite.
Do NOT change: figures 1 and 3 to 13 except the legend of P-5, the numbers of any result, the decision rule, the order of the sections, the CSS except what a new table needs.`

phase('Page')
const page = await agent(`${COMMON}

YOUR TASK: the page side. Edit ${PAGE}/gen_page.py so that the page holds today's checks and no longer invites the three misreadings. Then build the page and pass the print check. The record agent finished before you. Its report:
${JSON.stringify(record, null, 1)}

${SPEC}

How to work:
1. Read the head comment of gen_page.py and of print_check.py. Read the functions that you will change (fig_code_part1, p2_code, p2_blocks, p2_other, p2_revert, p2_limits, part1, the WORDS text, the reference list) before you edit. Read critic.page_changes in the workflow result: it holds proposed texts for most spec items. The spec above decides what is applied. Where the spec and a proposal differ, the spec counts.
2. Edit in small steps. After each step run: BISECT_OUT=${EVID}/scratch/trial.html python3 -B ${PAGE}/gen_page.py. The generator stops with a message when a quoted line, a note width or a record text does not fit: fix the cause, never remove a check.
3. When all items are in, run the generator without BISECT_OUT (it writes ${PAGE}/pr5022-bisect.html), then python3 -B ${PAGE}/print_check.py --keep --png 1,2 (never with BISECT_OUT; a browser call can stall, the tool handles that; one run at a time). Part 1 must have at most 2 printed pages with 45 px or more free on each, part 2 must start on a fresh page, and no element may be wider than the text column. Look at the two PNG files of part 1 with the Read tool: no note may overlap its code line, and the legend of Figure 1 must not be broken. Iterate until the check passes.
4. Compare the new page with ${EVID}/page-before/pr5022-bisect.html (text diff after tag removal) and confirm that only the places of the spec changed, plus the version time. List every changed passage in your output (done), each with the spec item.
5. Self-check the new and changed texts against the plain-english rules.
Report in "checks" the last output of the generator and of print_check.py word for word, and in "not_done" every spec item that you dropped, moved or changed, with the reason.`, { label: 'page', phase: 'Page', schema: DONE })

if (!page) throw new Error('the page agent returned nothing')
log('page: ' + page.summary)

// ------------------------------------------------------------------ phase 3: review
phase('Review')
const REVIEWERS = [
  {
    key: 'facts',
    prompt: `YOUR TASK: review of FACTS. You are a reviewer who did not write the page. Find every new or changed statement of the page and of the README and check it against its source.
How: make the text diff between ${EVID}/page-before/pr5022-bisect.html and ${PAGE}/pr5022-bisect.html (tags removed), and between ${EVID}/page-before/README.md and ${REC}/README.md. For EVERY changed or new sentence that states a fact or a number: find the source (summary.json, the builds themselves, places.json, analysis-*.json, the evidence folders, the tron source at the two commits) and check it with a command of your own. Run ${REC}/asm-check.py logic checks by hand for at least 4 builds (your own nm or readelf command, not the script). Check that the verifier corrections of the workflow result were used and not the uncorrected first claims (for example 12,608 bytes and not 12,480; 33 lines and 28 code lines; "declare no new function" and not "are not declarations"; "46 sections" or no section count; the attention statistics wording). Check that every number on the page that is new comes from a file read by the generator and is not typed into gen_page.py (grep the generator for the digits). Check that the new item of "Errors of mine" names only faults that the page-before copies really hold. Check that nothing says or implies that the question "why is the place slow on the AMD CPU and not on the Intel CPU" is answered. Report each wrong, too strong or unsupported statement with the corrected text.`,
  },
  {
    key: 'plain-english',
    prompt: `YOUR TASK: review of the WORDING, in Check mode of the plain-english rules of your instructions (read /home/jhan/.claude/skills/plain-english/SKILL.md again now: it changed today; note the new part of Rule 1 on labels of the project records and on verbs without an object). Scope: only the new and changed text. Make the text diff between ${EVID}/page-before/pr5022-bisect.html and ${PAGE}/pr5022-bisect.html (tags removed), and between ${EVID}/page-before/README.md and ${REC}/README.md, and check every changed or new sentence, note, table head and caption. Also read the changed texts as jhan would, with the three questions in mind: would the note at the code line 253, the note at line 160 and the two caption paragraphs of Figure 2 now be understood at first read by an engineer who knows C++ but not this project? Is "explicit instantiation" defined before or where it is used? Is there any place left on the page that says "calls" for the gate functions, or that calls the lines 251 to 254 a declaration of P? (grep the whole new page for "calls shape_ok", "second P", "never runs", "asks group_heads_ok".) Report each violation with the exact phrase, the rule number and the corrected text. Report zero violations plainly when there are none.`,
  },
  {
    key: 'regression-layout',
    prompt: `YOUR TASK: review of REGRESSION and LAYOUT.
1. Diff. Make the text diff (tags removed) and the raw diff between ${EVID}/page-before/pr5022-bisect.html and ${PAGE}/pr5022-bisect.html. List every changed passage and sort it: asked by the spec below, or not asked. Anything not asked is a finding (a lost sentence, a changed number of a result, a reordered section, a changed figure). Count the numbers of part 1 and of the tables of section D before and after: no result number may change.
2. Generator. Diff ${EVID}/page-before/gen_page.py against ${PAGE}/gen_page.py. Was a check (stop, find, expect, said, need) removed or weakened? Is a measured number typed into a text in place of a read from a file? Run the generator into a scratch file (BISECT_OUT=${EVID}/scratch/review.html python3 -B ${PAGE}/gen_page.py) and compare it with ${PAGE}/pr5022-bisect.html: equal except the version time?
3. Print and screen. Run python3 -B ${PAGE}/print_check.py --png 1,2 --shot once (never with BISECT_OUT, one run at a time, a browser call can stall and the tool handles it). Report its output word for word. Look at the PNG files of the two pages of part 1 and at the screenshot with the Read tool: notes at the right edge of code lines must not overlap the code, no text may be cut, the legend and the labels of Figure 1 must be whole, part 1 must end with the rule "End of part 1", and each page of part 1 must have 45 px or more free.
4. HTML. Check with python html.parser that the tags of the new page are balanced, that every [RefN] in the body has an entry in the reference list and the other way round, that every link #sec-x has its target, and that the page still has a light background only.
5. Record. ${REC}/README.md against ${EVID}/page-before/README.md: only the asked places changed; the table of "## State" still parses (three columns, a time stamp at the start of every row); blocks.json and blocks.md changed in the two asked texts only.
The spec that the page agent had:
${SPEC}`,
  },
]

const reviews = await parallel(REVIEWERS.map((r) => () =>
  agent(`${COMMON}

The record agent and the page agent finished. Their reports:
RECORD: ${JSON.stringify(record, null, 1)}
PAGE: ${JSON.stringify(page, null, 1)}

${r.prompt}

Do not edit the page, the generator or the README. Write scratch files only under ${EVID}/scratch/review-${r.key}.`, { label: `review:${r.key}`, phase: 'Review', schema: REVIEW })
    .then((res) => (res ? { key: r.key, ...res } : null))))

const got = reviews.filter(Boolean)
const all = got.flatMap((r) => r.findings.map((f) => ({ reviewer: r.key, ...f })))
log(`${got.length} of ${REVIEWERS.length} reviews came back with ${all.length} findings (${all.filter((f) => f.severity === 'must fix').length} must fix)`)

// ------------------------------------------------------------------ phase 4: fix and final check
phase('Fix')
let fix = null
let final = null
let open = all
for (let round = 1; round <= 2 && open.some((f) => f.severity !== 'note'); round++) {
  fix = await agent(`${COMMON}

YOUR TASK: apply review findings, round ${round}. Reviewers read the new page and the README. Their findings are below. For each finding: check it yourself first (a reviewer can be wrong). Apply it when it holds. When you reject one, give the reason and the evidence. Edit ${PAGE}/gen_page.py, ${REC}/README.md, ${REC}/asm-check.py or ${REC}/block-map.py as needed, with the rules of the spec (numbers from files, checks stay, surgical changes). Then build the page (python3 -B ${PAGE}/gen_page.py) and pass the print check (python3 -B ${PAGE}/print_check.py --keep --png 1,2; part 1 at most 2 pages with 45 px or more free on each; look at the two PNG files). In "done" list each finding with "applied" or "rejected: reason". In "checks" quote the last output of the generator and of the print check word for word.

${SPEC}

FINDINGS (JSON):
${JSON.stringify(open, null, 1)}`, { label: `fix:round-${round}`, phase: 'Fix', schema: DONE })
  if (!fix) break
  final = await agent(`${COMMON}

YOUR TASK: final check after fix round ${round}. You did not write the page. A fixer applied or rejected the review findings below.
1. For each finding of severity "must fix" or "should fix": look at the page ${PAGE}/pr5022-bisect.html and the README now. Is it resolved? If the fixer rejected it, is the reason right? Report every finding that is still open as a finding of yours with its severity.
2. Run python3 -B ${PAGE}/gen_page.py into a scratch file (BISECT_OUT=${EVID}/scratch/final.html) and compare with the page: equal except the version time? Run python3 -B ${PAGE}/print_check.py --png 1,2 once and quote its output word for word in "checked". Look at the two PNG files of part 1.
3. Read part 1 of the new page once from top to bottom as jhan would, with the three questions in mind, and the new sub-section of section I. Report anything that is wrong, unclear or contradicts another place of the page.
4. Give in "verdict" one line: "ready to publish" or "not ready: <reason>", then the sha256 of ${PAGE}/pr5022-bisect.html, its size, the number of printed pages and the free px of the two pages of part 1.
Do not edit anything.

FINDINGS THAT WENT TO THE FIXER:
${JSON.stringify(open, null, 1)}

REPORT OF THE FIXER:
${JSON.stringify(fix, null, 1)}`, { label: `final:round-${round}`, phase: 'Fix', schema: REVIEW })
  open = final ? final.findings.map((f) => ({ reviewer: 'final', ...f })) : []
  log(`round ${round}: ${open.filter((f) => f.severity !== 'note').length} findings still open`)
}

return { record, page, reviews: got, fix, final, still_open: open }
